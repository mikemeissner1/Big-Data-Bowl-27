"""One play, one player: follow a single snap through every table.

Purpose: show what the rows look like for the same player and the same snap across all nine
files, and put his Combine 40-yard-dash trace next to his in-game path and speed.

The example is fixed (not random): Brian Thomas Jr. (WR, 2024 draft, first round), Week 5 of
2024, JAX vs IND, play 1380: an 85-yard touchdown catch. It was chosen as a clear, deep
play by a Combine player with a 40-yard-dash trace.

Run: ``uv run python -m bdb27.walkthrough`` prints the rows and saves the figure.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # draw to files only; no window needed
import matplotlib.pyplot as plt
import numpy as np
import polars as pl

from bdb27.paths import DATA_INTERIM, FIGURES

NFL_ID = 57144  # Brian Thomas Jr.
GAME_ID = 2024100604
PLAY_ID = 1380
SEASON = 2024
YD_S_TO_MPH = 3600 / 1760  # 1 yard per second = 2.045 mph

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#e4e3df"
OFFENSE = "#2a78d6"
DEFENSE = "#eb6834"

# Event labels shown on the figure (pass_arrived is a few frames from the catch, so it is dropped).
EVENT_LABELS = {
    "ball_snap": "snap",
    "pass_forward": "pass thrown",
    "pass_outcome_caught": "catch",
    "touchdown": "touchdown",
}
# (dx, dy, ha) offsets for the start-of-play player labels so they do not overlap.
LABEL_OFFSETS = {
    "SLOT_WR": (1.5, 2.2, "left"),
    "EDGE": (-1.5, 0.3, "right"),
    "T": (1.5, -3.2, "left"),
}


def load_walkthrough() -> dict[str, pl.DataFrame]:
    """Return the rows for the example from each table, keyed by table name."""
    i = DATA_INTERIM
    out: dict[str, pl.DataFrame] = {}
    out["players"] = pl.read_parquet(i / "players.parquet").filter(pl.col("nfl_id") == NFL_ID)
    out["combine_results"] = pl.read_parquet(i / "combine_results.parquet").filter(
        pl.col("nfl_id") == NFL_ID
    )
    out["player_career_successes"] = pl.read_parquet(i / "player_career_successes.parquet").filter(
        pl.col("nfl_id") == NFL_ID
    )
    out["games"] = pl.read_parquet(i / "games.parquet").filter(pl.col("game_id") == GAME_ID)
    out["player_play"] = pl.read_parquet(i / "player_play.parquet").filter(
        (pl.col("game_id") == GAME_ID) & (pl.col("play_id") == PLAY_ID)
    )
    # The big file is scanned lazily and filtered before it is loaded.
    out["game_tracking"] = (
        pl.scan_parquet(i / f"game_tracking_{SEASON}.parquet")
        .filter((pl.col("game_id") == GAME_ID) & (pl.col("play_id") == PLAY_ID))
        .sort("nfl_id", "time")
        .collect()
    )
    out["combine_tracking"] = (
        pl.scan_parquet(i / "combine_tracking.parquet")
        .filter(pl.col("nfl_id") == NFL_ID)
        .sort("event_id", "time")
        .collect()
    )
    return out


def path_length(df: pl.DataFrame) -> np.ndarray:
    """Cumulative distance travelled (yards) from x, y. Not the `dis` column (see audit)."""
    x, y = df["x"].to_numpy(), df["y"].to_numpy()
    steps = np.hypot(np.diff(x), np.diff(y))
    return np.concatenate([[0.0], np.cumsum(steps)])


def forty_trace(t: dict[str, pl.DataFrame]) -> pl.DataFrame:
    """The player's 40-yard-dash trace with seconds from the first frame and speed in mph."""
    f = t["combine_tracking"].filter(pl.col("drill_name") == "FORTY_YARD_DASH").sort("time")
    secs = (f["time"] - f["time"][0]).dt.total_milliseconds() / 1000
    return f.with_columns(secs.alias("t")).with_columns((pl.col("s") * YD_S_TO_MPH).alias("mph"))


def play_trace(t: dict[str, pl.DataFrame]) -> pl.DataFrame:
    """Per-player in-game frames with seconds since the ball_snap event."""
    tr = t["game_tracking"]
    snap_time = tr.filter(pl.col("event") == "ball_snap").select("time").row(0)[0]
    secs = (tr["time"] - snap_time).dt.total_milliseconds() / 1000
    return tr.with_columns(secs.alias("t")).with_columns((pl.col("s") * YD_S_TO_MPH).alias("mph"))


def sensor_forty_time(f: pl.DataFrame) -> float:
    """Seconds from the first frame until the player has run 40 yards forward (x), by
    linear interpolation. The first frame is not necessarily the start of motion."""
    x = f["x"].to_numpy()
    reach = x[0] + 40.0
    k = int(np.argmax(x >= reach))
    if x[k] < reach:
        return float("nan")
    frac = (reach - x[k - 1]) / (x[k] - x[k - 1])
    return float(f["t"][k - 1] + frac * (f["t"][k] - f["t"][k - 1]))


def _style(ax: plt.Axes) -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(INK_2)
        ax.spines[side].set_linewidth(0.8)
    ax.grid(color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(colors=INK_2, labelsize=9)
    ax.xaxis.label.set_color(INK_2)
    ax.yaxis.label.set_color(INK_2)


def make_figure() -> tuple[str, dict[str, float]]:
    """Draw the figure; return its path and the numbers quoted in the guide."""
    t = load_walkthrough()
    res = t["combine_results"].row(0, named=True)
    f = forty_trace(t)
    p = play_trace(t)
    me = p.filter(pl.col("nfl_id") == NFL_ID)
    events = me.filter(pl.col("event").is_in(list(EVENT_LABELS)))

    fig = plt.figure(figsize=(11, 8.6), facecolor=SURFACE)
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.15], hspace=0.38, wspace=0.18)

    # A: Combine 40
    ax = fig.add_subplot(gs[0, 0])
    _style(ax)
    ax.plot(f["t"], f["mph"], color=OFFENSE, lw=2)
    top_f = f["mph"].max()
    ax.set_ylim(0, 27)
    ax.set_xlabel("seconds since first sensor frame")
    ax.set_ylabel("speed (mph)")
    ax.set_title(
        f"Combine 40-yard dash: top speed {top_f:.1f} mph\nofficial time {res['forty']:.2f} s",
        loc="left",
        fontsize=10,
        color=INK,
    )

    # B: in-game speed, same y scale
    ax2 = fig.add_subplot(gs[0, 1], sharey=ax)
    _style(ax2)
    ax2.plot(me["t"], me["mph"], color=OFFENSE, lw=2)
    for row in events.iter_rows(named=True):
        ax2.axvline(row["t"], color=INK_2, lw=0.7, ls=":")
        ax2.text(
            row["t"],
            25.6,
            EVENT_LABELS[row["event"]],
            rotation=90,
            va="top",
            ha="right",
            fontsize=7.5,
            color=INK_2,
        )
    top_g = me["mph"].max()
    ax2.set_xlabel("seconds since ball snap")
    ax2.set_title(
        f"The 85-yard TD catch: top speed {top_g:.1f} mph", loc="left", fontsize=10, color=INK
    )
    plt.setp(ax2.get_yticklabels(), visible=False)

    # C: field map of the play, all four tracked players
    axm = fig.add_subplot(gs[1, :])
    _style(axm)
    axm.grid(False)
    axm.axvspan(0, 10, color="#ecebe6")
    axm.axvspan(110, 120, color="#ecebe6")
    for yd in range(10, 111, 10):
        axm.axvline(yd, color=GRID, lw=0.6, zorder=0)
    pp = t["player_play"].select("nfl_id", "team_abbr", "lined_up_position")
    for nid, d in p.group_by("nfl_id", maintain_order=True):
        nid = nid[0]
        info = pp.filter(pl.col("nfl_id") == nid).row(0, named=True)
        offense = info["team_abbr"] == "JAX"
        col = OFFENSE if offense else DEFENSE
        if nid == NFL_ID:
            axm.plot(d["x"], d["y"], color=col, lw=3.2, alpha=0.9, solid_capstyle="round")
        else:
            axm.plot(d["x"], d["y"], color=col, lw=1.6, ls="--" if offense else "-", alpha=0.8)
        axm.scatter(d["x"][0], d["y"][0], s=30, color=col, zorder=3)
        label = f"{info['team_abbr']} {info['lined_up_position']}"
        dx, dy, ha = LABEL_OFFSETS.get(info["lined_up_position"], (1.5, 2.0, "left"))
        axm.text(d["x"][0] + dx, d["y"][0] + dy, label, fontsize=8, color=col, ha=ha)
    for row in events.filter(pl.col("event") != "ball_snap").iter_rows(named=True):
        axm.scatter(row["x"], row["y"], s=45, facecolor=SURFACE, edgecolor=INK, zorder=4)
        axm.text(
            row["x"],
            row["y"] - 3.3,
            EVENT_LABELS[row["event"]],
            fontsize=7.5,
            color=INK,
            ha="center",
        )
    axm.set_xlim(0, 120)
    axm.set_ylim(0, 53.3)
    axm.set_aspect("equal")
    axm.set_xlabel("x: yards along the field (offense drives toward x = 0)")
    axm.set_ylabel("y: yards across")
    axm.set_title(
        "Same play on the field: Thomas (thick blue) and the other three tracked players",
        loc="left",
        fontsize=10,
        color=INK,
    )
    fig.suptitle(
        "One player, one play: Brian Thomas Jr., Combine vs. Week 5 2024 (JAX vs IND, 2nd qtr)",
        x=0.07,
        ha="left",
        fontsize=12,
        color=INK,
    )
    FIGURES.mkdir(parents=True, exist_ok=True)
    path = FIGURES / "walkthrough_thomas.png"
    fig.savefig(path, dpi=160, facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)

    facts = {
        "combine_top_mph": float(top_f),
        "combine_top_yds": float(f["s"].max()),
        "combine_frames": float(f.height),
        "sensor_40_secs": sensor_forty_time(f),
        "official_40": float(res["forty"]),
        "game_top_mph": float(top_g),
        "game_top_yds": float(me["s"].max()),
        "game_frames": float(me.height),
        "game_path_yards": float(path_length(me.sort("time"))[-1]),
    }
    return str(path), facts


def print_walkthrough() -> None:
    """Print the rows from each table, in the order a reader would follow them."""
    pl.Config.set_tbl_cols(40)
    pl.Config.set_tbl_rows(40)
    pl.Config.set_tbl_width_chars(220)
    pl.Config.set_fmt_str_lengths(70)
    t = load_walkthrough()
    for name in ("players", "combine_results", "player_career_successes", "games"):
        print(f"\n== {name} ({t[name].height} row) ==")
        print(t[name].transpose(include_header=True, column_names=["value"]))
    print(
        f"\n== player_play: {t['player_play'].height} rows (one per tracked player on this snap) =="
    )
    print(
        t["player_play"].select(
            "nfl_id",
            "team_abbr",
            "lined_up_position",
            "route_ran",
            "target",
            "pass_result",
            "rec_yards",
            "coverage_assignment",
            "blitzing",
        )
    )
    mine = t["player_play"].filter(pl.col("nfl_id") == NFL_ID).row(0, named=True)
    filled = {k: v for k, v in mine.items() if v is not None}
    print(f"\nThomas's player_play row: {len(filled)} of {len(mine)} columns filled:")
    print(filled)
    gt = t["game_tracking"]
    print(f"\n== game_tracking: {gt.height} rows for this snap ==")
    print(gt.group_by("nfl_id").agg(pl.len().alias("frames")).sort("nfl_id"))
    th = gt.filter(pl.col("nfl_id") == NFL_ID)
    print("Thomas, first 4 frames:")
    print(th.head(4))
    print("Thomas, frames with an event label:")
    print(th.filter(pl.col("event").is_not_null()).select("time", "event", "x", "y", "s", "dir"))
    ct = t["combine_tracking"]
    print(f"\n== combine_tracking: {ct.height} rows for Thomas, all drills ==")
    print(
        ct.group_by("drill_type", "drill_name", "attempt")
        .agg(pl.len().alias("frames"), pl.col("s").max().alias("top_s"))
        .sort("drill_type", "drill_name", "attempt")
    )
    f = forty_trace(t)
    print("40-yard dash, first 4 frames:")
    print(f.head(4).select("time", "x", "y", "s", "a", "dis", "dir"))


if __name__ == "__main__":
    print_walkthrough()
    fig_path, facts = make_figure()
    print("\nFigure:", fig_path)
    for k, v in facts.items():
        print(f"{k}: {v:.3f}")
