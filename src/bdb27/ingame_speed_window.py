"""Look C2: in-game speed restricted to snap-to-end-of-play, split by play type.

Why: look C (ingame_speed.py) took each player's top speed over every tracked frame, which
includes the second before the snap and the movement after the whistle. This version asks
how much those choices mattered, and how speed differs on pass plays and run plays.

Definitions (descriptive; no modelling choice):
- Window: from the `ball_snap` event to the last of these play-ending events:
  tackle, out_of_bounds, touchdown, pass_outcome_incomplete, qb_sack, qb_kneel, qb_spike,
  qb_slide, safety, touchback, qb_strip_sack. If a play has none of them (for example a
  touchdown catch whose last event is the catch itself), the window runs to the last
  tracked frame ("fallback" plays, counted below).
- Play type: pass = `pass_result` is not empty (the host's dropback rule: includes sacks and
  scrambles); run = `pass_result` empty. WR/TE rows are pass plays only by construction.
- Same cleaning as look C (regular season, glitch plays removed, 100+ clean plays for a
  player's in-game speed; here the minimum is per play type, MIN_PLAYS_TYPE).
- Also checks the game-file speed `s` against the speed implied by consecutive positions.

Run: ``uv run python -m bdb27.ingame_speed_window``
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # draw to files only; no window needed
import matplotlib.pyplot as plt
import numpy as np
import polars as pl

from bdb27.ingame_speed import (
    COLORS,
    GROUPS,
    _style,
    clean_regular_season,
    combine_top_speeds,
    corr_interval,
    player_play_summary,
)
from bdb27.paths import DATA_INTERIM, FIGURES

END_EVENTS = [
    "tackle",
    "out_of_bounds",
    "touchdown",
    "pass_outcome_incomplete",
    "qb_sack",
    "qb_kneel",
    "qb_spike",
    "qb_slide",
    "safety",
    "touchback",
    "qb_strip_sack",
]
MIN_PLAYS_TYPE = 50  # clean plays of one play type needed for a player's in-game speed
YEARS = (2023, 2024, 2025)


def frames() -> pl.LazyFrame:
    return pl.concat([pl.scan_parquet(DATA_INTERIM / f"game_tracking_{y}.parquet") for y in YEARS])


def play_windows() -> pl.DataFrame:
    """One row per play: snap time and end time, and whether the end is a fallback."""
    ev = (
        frames()
        .filter(pl.col("event").is_not_null())
        .select("game_id", "play_id", "time", "event")
        .collect()
    )
    snap = (
        ev.filter(pl.col("event") == "ball_snap")
        .group_by("game_id", "play_id")
        .agg(pl.col("time").min().alias("snap_t"))
    )
    end = (
        ev.filter(pl.col("event").is_in(END_EVENTS))
        .group_by("game_id", "play_id")
        .agg(pl.col("time").max().alias("end_t"))
    )
    last = (
        frames().group_by("game_id", "play_id").agg(pl.col("time").max().alias("last_t")).collect()
    )
    w = last.join(snap, on=["game_id", "play_id"], how="inner").join(
        end, on=["game_id", "play_id"], how="left"
    )
    return w.with_columns(
        pl.col("end_t").is_null().alias("fallback"),
        pl.coalesce("end_t", "last_t").alias("end_t"),
    ).filter(pl.col("end_t") > pl.col("snap_t"))


def windowed_summary(windows: pl.DataFrame) -> pl.DataFrame:
    """Per player-play: top speed and acceleration using only frames inside the window."""
    return (
        frames()
        .join(
            windows.select("game_id", "play_id", "snap_t", "end_t").lazy(),
            on=["game_id", "play_id"],
        )
        .filter((pl.col("time") >= pl.col("snap_t")) & (pl.col("time") <= pl.col("end_t")))
        .group_by("game_id", "play_id", "nfl_id")
        .agg(
            pl.len().alias("w_frames"),
            pl.col("s").max().alias("w_top_s"),
            pl.col("a").max().alias("w_top_a"),
        )
        .collect()
    )


def speed_vs_position_check() -> None:
    """Does `s` match the speed implied by the change in x, y between consecutive frames?"""
    d = (
        frames()
        .sort("game_id", "play_id", "nfl_id", "time")
        .with_columns(
            pl.col("x").diff().over("game_id", "play_id", "nfl_id").alias("dx"),
            pl.col("y").diff().over("game_id", "play_id", "nfl_id").alias("dy"),
            pl.col("time").diff().over("game_id", "play_id", "nfl_id").alias("dt"),
        )
        .filter(pl.col("dt") == pl.duration(milliseconds=100))
        .select(((pl.col("dx") ** 2 + pl.col("dy") ** 2).sqrt() / 0.1).alias("implied"), "s")
        .with_columns((pl.col("implied") - pl.col("s")).abs().alias("gap"))
        .collect()
    )
    r = float(np.corrcoef(d["implied"].to_numpy(), d["s"].to_numpy())[0, 1])
    print(
        f"\n`s` vs speed implied by positions, {d.height:,} consecutive frame pairs: "
        f"median |gap| {d['gap'].median():.3f} yd/s, 90th pct {d['gap'].quantile(0.9):.3f}, "
        f"99th pct {d['gap'].quantile(0.99):.3f}; correlation {r:.4f}"
    )


def build() -> tuple[pl.DataFrame, dict]:
    """Windowed, cleaned, regular-season player-plays with position group and play type."""
    summary = player_play_summary()
    clean, counts = clean_regular_season(summary)
    windows = play_windows()
    ws = windowed_summary(windows)
    ptype = pl.read_parquet(DATA_INTERIM / "player_play.parquet").select(
        "game_id",
        "play_id",
        "nfl_id",
        pl.when(pl.col("pass_result").fill_null("") != "")
        .then(pl.lit("pass"))
        .otherwise(pl.lit("run"))
        .alias("ptype"),
    )
    df = (
        clean.join(ws, on=["game_id", "play_id", "nfl_id"])
        .join(windows.select("game_id", "play_id", "fallback"), on=["game_id", "play_id"])
        .join(ptype, on=["game_id", "play_id", "nfl_id"])
    )
    info = {
        "windows": windows.height,
        "fallback_plays": int(windows["fallback"].sum()),
        "clean_player_plays": counts["kept"],
        "with_window_and_type": df.height,
    }
    return df, info


def main() -> None:
    pl.Config.set_tbl_width_chars(200)
    pl.Config.set_tbl_rows(60)
    df, info = build()
    print(info)
    print(f"\nplay window length: {df['w_frames'].median() / 10:.1f} s median player-play")

    print("\n== did the window change the top speed? (windowed vs all frames) ==")
    chg = df.with_columns(
        (pl.col("top_s") - pl.col("w_top_s")).alias("drop"),
        ((pl.col("top_s") - pl.col("w_top_s")) > 0.05).alias("outside"),
    )
    print(
        chg.group_by("grp")
        .agg(
            pl.len().alias("player_plays"),
            (100 * pl.col("outside").mean()).alias("pct_max_was_outside_window"),
            pl.col("drop").mean().alias("mean_drop"),
            pl.col("drop").quantile(0.99).alias("p99_drop"),
        )
        .sort("player_plays", descending=True)
    )

    comb = combine_top_speeds()
    d = df.join(comb, on="nfl_id").with_columns(
        (pl.col("w_top_s") >= 0.9 * pl.col("combine_top_s")).alias("ge90"),
        (pl.col("w_top_s") >= 0.8 * pl.col("combine_top_s")).alias("ge80"),
    )
    print("\n== snap-to-end top speed by position and play type ==")
    tab = (
        d.group_by("grp", "ptype")
        .agg(
            pl.len().alias("player_plays"),
            pl.col("nfl_id").n_unique().alias("players"),
            pl.col("w_top_s").median().alias("median_s"),
            pl.col("w_top_s").quantile(0.9).alias("p90_s"),
            pl.col("w_top_s").max().alias("max_s"),
            pl.col("w_top_a").median().alias("median_a"),
            (100 * pl.col("ge80").mean()).alias("pct_ge80_combine"),
            (100 * pl.col("ge90").mean()).alias("pct_ge90_combine"),
        )
        .with_columns(pl.col("grp").replace_strict({g: i for i, g in enumerate(GROUPS)}).alias("o"))
        .sort("o", "ptype")
        .drop("o")
    )
    print(tab)

    # per-player in-game speed by play type, vs Combine top speed
    res = pl.read_parquet(DATA_INTERIM / "combine_results.parquet").select(
        "nfl_id", pl.col("combine_weight").alias("weight")
    )
    pt = (
        d.group_by("nfl_id", "grp", "ptype")
        .agg(
            pl.len().alias("plays"),
            pl.col("w_top_s").quantile(0.95).alias("game_p95_s"),
            pl.col("combine_top_s").first().alias("combine_top_s"),
        )
        .filter(pl.col("plays") >= MIN_PLAYS_TYPE)
        .join(res, on="nfl_id")
    )
    rows = []
    for g in GROUPS:
        for t in ("pass", "run"):
            q = pt.filter((pl.col("grp") == g) & (pl.col("ptype") == t))
            if q.height < 8:
                continue
            x, y, w = (
                q["combine_top_s"].to_numpy(),
                q["game_p95_s"].to_numpy(),
                q["weight"].to_numpy(),
            )
            r = float(np.corrcoef(x, y)[0, 1])
            lo, hi = corr_interval(r, q.height)
            rx, ry = x - np.polyval(np.polyfit(w, x, 1), w), y - np.polyval(np.polyfit(w, y, 1), w)
            rows.append(
                {
                    "group": g,
                    "play_type": t,
                    "players": q.height,
                    "median_game_p95": float(np.median(y)),
                    "corr": r,
                    "ci_lo": lo,
                    "ci_hi": hi,
                    "corr_weight_removed": float(np.corrcoef(rx, ry)[0, 1]),
                }
            )
    print(
        "\n== Combine top speed vs in-game p95 (snap-to-end), "
        f"players with >= {MIN_PLAYS_TYPE} plays of that type =="
    )
    print(pl.DataFrame(rows))

    speed_vs_position_check()
    print("\nsaved", figure(d))


def figure(d: pl.DataFrame) -> str:
    fig, ax = plt.subplots(figsize=(10, 4.6), facecolor=SURFACE)
    _style(ax)
    pos, labels, k = [], [], 1
    for g in GROUPS:
        for t, off in (("pass", -0.18), ("run", 0.18)):
            v = d.filter((pl.col("grp") == g) & (pl.col("ptype") == t))["w_top_s"].to_numpy()
            if len(v) < 50:
                continue
            parts = ax.violinplot([v], positions=[k + off], showextrema=False, widths=0.34)
            for body in parts["bodies"]:
                body.set_facecolor(COLORS[g])
                body.set_alpha(0.85 if t == "pass" else 0.4)
                body.set_edgecolor(COLORS[g])
            ax.scatter([k + off], [np.median(v)], color=INK, s=12, zorder=3)
            ax.text(
                k + off,
                0.15,
                "pass" if t == "pass" else "run",
                ha="center",
                fontsize=7,
                color=INK_2,
            )
        pos.append(k)
        labels.append(g)
        k += 1
    ax.set_xticks(pos, labels)
    ax.set_ylabel("top speed, snap to end of play (yd/s)", color=INK_2, fontsize=9)
    ax.set_title(
        "In-game top speed per play, snap to end, by play type "
        "(dark = pass, light = run; dot = median)",
        loc="left",
        fontsize=9.5,
        color=INK,
    )
    fig.tight_layout()
    path = FIGURES / "ingame_speed_by_playtype.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return str(path)


SURFACE, INK, INK_2 = "#fcfcfb", "#0b0b0b", "#52514e"

if __name__ == "__main__":
    main()
