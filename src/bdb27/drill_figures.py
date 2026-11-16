"""Look A: what Combine position-drill traces look like, by position group.

Two figures (saved to ``reports/figures/``), each 4 rows (WR, DB, DL, OL) x 3 drills:
  drill_paths_by_position.png  paths on the field plane: every player in grey, one typical
                               player in colour (the trace whose length is the drill's median)
  drill_speed_by_position.png  speed over time for those same typical players

Plus a printed check of the OL 5-yard wave and DB W-drill speed phases against what the
host described (see docs/research/data-guide.md).

Rules: one trace per player per drill (his lowest attempt number); `s`, `x`, `y` only (never
the Combine `dis`); variant spellings of a drill are merged; the "typical" player is picked by
a deterministic rule (median frame count, ties broken by nfl_id), not by eye.

Run: ``uv run python -m bdb27.drill_figures``
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # draw to files only; no window needed
import matplotlib.pyplot as plt
import numpy as np
import polars as pl

from bdb27.paths import DATA_INTERIM, FIGURES

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#e4e3df"
GREY = "#b9b8b3"
GROUP_COLOR = {"WR": "#2a78d6", "DB": "#1baf7a", "DL": "#eb6834", "OL": "#8a5cc2"}

# Variant spellings seen in the audit are mapped to one name before counting.
MERGE = {
    "PASS_PRO-MIRROR_DRILL": "PASS_PRO_MIRROR_DRILL",
    "SPEED_OUT_LEFT": "SPEED_OUT_ROUTE_LEFT",
    "OVER_THE_SHOULDER_ADJUST": "OVER_SHOULDER_ADJUST",
    "LINE": "LINE_DRILL",
}

# (position group, drill, label for the panel title)
PANELS = [
    ("WR", "SLANT_ROUTE_LEFT", "slant route"),
    ("WR", "COMEBACK_ROUTE_RIGHT", "comeback route"),
    ("WR", "GO_ROUTE_RIGHT", "go route"),
    ("DB", "W_DRILL", "W-drill"),
    ("DB", "BACK_PEDAL_AND_90_DEGREE_BREAK_TO_BALL", "back-pedal, 90-degree break"),
    ("DB", "BOX_DRILL", "box drill"),
    ("DL", "PASS_RUSH_DRILL", "pass-rush drill"),
    ("DL", "RUN_THE_HOOP_DRILL", "run-the-hoop drill"),
    ("DL", "FOUR_BAG_AGILITY_DRILL", "four-bag agility drill"),
    ("OL", "FIVE_YARD_WAVE_DRILL_SLIDE_AND_SHUFFLE", "5-yard wave (slide, shuffle, sprint)"),
    ("OL", "PASS_PRO_MIRROR_DRILL", "pass-pro mirror"),
    ("OL", "OL_PULL_DRILL_LONG_PULL_RIGHT", "long pull right"),
]


def _style(ax: plt.Axes) -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(INK_2)
        ax.spines[side].set_linewidth(0.8)
    ax.grid(color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(colors=INK_2, labelsize=7.5)


def load_traces() -> pl.DataFrame:
    """One trace per (player, drill): all PLAYER frames of his lowest-numbered attempt."""
    ct = (
        pl.read_parquet(DATA_INTERIM / "combine_tracking.parquet")
        .filter(pl.col("entity_type") == "PLAYER")
        .with_columns(pl.col("drill_name").replace(MERGE))
    )
    first = (
        ct.group_by("nfl_id", "drill_name")
        .agg(pl.col("attempt").min().alias("attempt"))
        .join(ct, on=["nfl_id", "drill_name", "attempt"])
        .sort("nfl_id", "drill_name", "time")
    )
    return first.with_columns(
        (
            (
                pl.col("time") - pl.col("time").first().over("nfl_id", "drill_name")
            ).dt.total_milliseconds()
            / 1000
        ).alias("t")
    )


def typical_player(df: pl.DataFrame) -> int:
    """nfl_id of the trace whose frame count is the median (ties: lowest nfl_id)."""
    n = df.group_by("nfl_id").agg(pl.len().alias("n")).sort("n", "nfl_id")
    return int(n["nfl_id"][(n.height - 1) // 2])


def make_figures() -> list[str]:
    tr = load_traces()
    out = []
    for kind in ("paths", "speed"):
        fig, axes = plt.subplots(4, 3, figsize=(11, 12.5), facecolor=SURFACE)
        for ax, (group, drill, label) in zip(axes.ravel(), PANELS, strict=True):
            _style(ax)
            d = tr.filter(pl.col("drill_name") == drill)
            players = d["nfl_id"].n_unique()
            star = typical_player(d)
            col = GROUP_COLOR[group]
            for nid, p in d.group_by("nfl_id"):
                is_star = nid[0] == star
                if kind == "paths":
                    ax.plot(
                        p["x"],
                        p["y"],
                        color=col if is_star else GREY,
                        lw=2.4 if is_star else 0.6,
                        alpha=1 if is_star else 0.35,
                        zorder=3 if is_star else 1,
                    )
                else:
                    ax.plot(
                        p["t"],
                        p["s"],
                        color=col if is_star else GREY,
                        lw=2.2 if is_star else 0.6,
                        alpha=1 if is_star else 0.35,
                        zorder=3 if is_star else 1,
                    )
            ax.set_title(f"{group}: {label}  (n = {players})", loc="left", fontsize=9, color=INK)
            if kind == "paths":
                ax.set_aspect("equal", adjustable="datalim")
                ax.set_xlabel("x (yd)", fontsize=8, color=INK_2)
                ax.set_ylabel("y (yd)", fontsize=8, color=INK_2)
            else:
                ax.set_ylim(0, 12)
                ax.set_xlabel("seconds from first frame", fontsize=8, color=INK_2)
                ax.set_ylabel("speed (yd/s)", fontsize=8, color=INK_2)
        title = (
            "Combine position drills: paths on the field plane"
            if kind == "paths"
            else "Combine position drills: speed over time"
        )
        fig.suptitle(
            f"{title}\ngrey = every player with the drill; colour = the typical trace",
            x=0.06,
            ha="left",
            fontsize=11,
            color=INK,
        )
        fig.tight_layout(rect=(0, 0, 1, 0.95))
        path = FIGURES / f"drill_{kind}_by_position.png"
        FIGURES.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, dpi=150, facecolor=SURFACE)
        plt.close(fig)
        out.append(str(path))
    return out


def phase_check(tr: pl.DataFrame, drill: str, fast: float = 4.0) -> None:
    """For each trace: seconds, seconds above `fast` yd/s, and where the fast part runs."""
    rows = []
    for (nid,), p in tr.filter(pl.col("drill_name") == drill).group_by("nfl_id"):
        p = p.sort("t")
        s = p["s"].to_numpy()
        x, y = p["x"].to_numpy(), p["y"].to_numpy()
        idx = np.nonzero(s > fast)[0]
        if idx.size == 0:
            rows.append((nid, p["t"][-1], 0.0, np.nan, np.nan, np.nan, np.nan))
            continue
        i0, i1 = int(idx[0]), int(idx[-1])
        steps = np.hypot(np.diff(x[i0 : i1 + 1]), np.diff(y[i0 : i1 + 1]))
        rows.append(
            (nid, p["t"][-1], idx.size / 10, x[i0], x[i1], steps.sum(), i1 / max(len(s) - 1, 1))
        )
    df = pl.DataFrame(
        rows,
        schema=[
            "nfl_id",
            "secs",
            "fast_secs",
            "x_fast_start",
            "x_fast_end",
            "fast_len",
            "fast_ends_at_frac",
        ],
        orient="row",
    )

    def q(col: str, p_: float) -> float:
        return float(df[col].drop_nans().quantile(p_))

    never = int((df["fast_secs"] == 0).sum())
    print(f"\n{drill}: {df.height} traces; speed > {fast:g} yd/s")
    print(
        f"  total seconds: median {q('secs', 0.5):.1f} "
        f"(25-75%: {q('secs', 0.25):.1f}-{q('secs', 0.75):.1f})"
    )
    print(f"  seconds above {fast:g} yd/s: median {q('fast_secs', 0.5):.1f}; {never} never exceed")
    print(
        f"  fast phase: starts at x {q('x_fast_start', 0.5):.1f}, ends at x "
        f"{q('x_fast_end', 0.5):.1f} (medians)"
    )
    print(
        f"  fast phase length: median {q('fast_len', 0.5):.1f} yd "
        f"(25-75%: {q('fast_len', 0.25):.1f}-{q('fast_len', 0.75):.1f})"
    )
    print(f"  fast phase ends at {q('fast_ends_at_frac', 0.5):.0%} of the trace (median)")


def short_trace_counts() -> None:
    """Open question from the audit: how many 3-cone and shuttle traces are very short?"""
    ct = pl.read_parquet(DATA_INTERIM / "combine_tracking.parquet").filter(
        pl.col("entity_type") == "PLAYER"
    )
    ev = ct.group_by("event_id", "drill_name").agg(pl.len().alias("n"))
    for drill in ("THREE_CONE_DRILL", "SHORT_SHUTTLE"):
        d = ev.filter(pl.col("drill_name") == drill)
        qs = {k: d["n"].quantile(k / 100) for k in (5, 95)}
        print(
            f"\n{drill}: {d.height} traces; frames: min {d['n'].min()}, 5th pct {qs[5]:.0f}, "
            f"median {d['n'].median():.0f}, 95th pct {qs[95]:.0f}, max {d['n'].max()}"
        )
        for cut in (20, 30, 40):
            print(f"  shorter than {cut} frames ({cut / 10:.0f} s): {int((d['n'] < cut).sum())}")


def top_speeds(tr: pl.DataFrame) -> None:
    """Median and 5th-95th percentile of each player's top speed in each plotted drill."""
    print("\ndrill (players): top speed in yd/s, median (5th-95th pct); mph = yd/s x 2.045")
    for group, drill, label in PANELS:
        top = tr.filter(pl.col("drill_name") == drill).group_by("nfl_id").agg(pl.col("s").max())
        v = top["s"]
        print(
            f"  {group} {label} ({v.len()}): {v.median():.1f} "
            f"({v.quantile(0.05):.1f}-{v.quantile(0.95):.1f})"
        )


def main() -> None:
    tr = load_traces()
    for p in make_figures():
        print("saved", p)
    top_speeds(tr)
    phase_check(tr, "FIVE_YARD_WAVE_DRILL_SLIDE_AND_SHUFFLE")
    phase_check(tr, "W_DRILL")
    short_trace_counts()


if __name__ == "__main__":
    main()
