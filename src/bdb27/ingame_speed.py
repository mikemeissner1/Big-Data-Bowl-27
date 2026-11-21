"""Look C: in-game speed and acceleration by position, next to the Combine 40 top speeds.

Steps (all descriptive; no modelling choice):
1. Scan the three game-tracking files lazily and reduce every player-play to: number of
   frames, top speed `s`, top acceleration `a`, and largest one-frame step `dis`.
2. Drop "glitch" player-plays (the audit found 396): any frame with speed above 12 yd/s,
   acceleration above 12 yd/s^2, or a one-frame step above 1.5 yd.
3. Keep regular-season games and attach the Combine position group.
4. Combine side: each player's top speed in the 40-yard dash (max `s` over his 40 traces).

Note: `a` is an acceleration *magnitude* (host), so it cannot show braking.

Figures (``reports/figures/``):
  ingame_speed_by_position.png   per-play top speed and top acceleration by position group,
                                 with the Combine 40 top-speed range alongside
  ingame_vs_combine_speed.png    each player's Combine 40 top speed vs his in-game speed

Descriptive choice (not a decision note): a player's "in-game speed" is the 95th percentile of
his per-play top speeds, for players with at least MIN_PLAYS plays. A single maximum would
rise with snap count; this value is much steadier. Alternatives can be tried later.

Run: ``uv run python -m bdb27.ingame_speed``
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # draw to files only; no window needed
import matplotlib.pyplot as plt
import numpy as np
import polars as pl

from bdb27.paths import DATA_INTERIM, FIGURES

GROUPS = ["WR", "TE", "DB", "DL", "OL"]
COLORS = {"WR": "#2a78d6", "TE": "#c9a227", "DB": "#1baf7a", "DL": "#eb6834", "OL": "#8a5cc2"}
SURFACE, INK, INK_2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
MIN_PLAYS = 100  # regular-season plays needed for a player to get an in-game speed
YD_S_TO_MPH = 3600 / 1760


def _style(ax: plt.Axes) -> None:
    ax.set_facecolor(SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(INK_2)
        ax.spines[side].set_linewidth(0.8)
    ax.grid(color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.tick_params(colors=INK_2, labelsize=8.5)


def player_play_summary() -> pl.DataFrame:
    """One row per (game, play, player): frames, top speed, top acceleration, biggest step."""
    scans = [
        pl.scan_parquet(DATA_INTERIM / f"game_tracking_{y}.parquet") for y in (2023, 2024, 2025)
    ]
    return (
        pl.concat(scans)
        .group_by("game_id", "play_id", "nfl_id")
        .agg(
            pl.len().alias("frames"),
            pl.col("s").max().alias("top_s"),
            pl.col("a").max().alias("top_a"),
            pl.col("dis").max().alias("max_step"),
        )
        .collect()
    )


def clean_regular_season(summary: pl.DataFrame) -> tuple[pl.DataFrame, dict[str, int]]:
    """Regular season only, glitch plays removed, position group attached."""
    games = pl.read_parquet(DATA_INTERIM / "games.parquet").select("game_id", "season_type")
    res = pl.read_parquet(DATA_INTERIM / "combine_results.parquet").select(
        "nfl_id", pl.col("combine_position").alias("grp")
    )
    reg = summary.join(games, on="game_id").filter(pl.col("season_type") == "REG")
    bad = (pl.col("top_s") > 12) | (pl.col("top_a") > 12) | (pl.col("max_step") > 1.5)
    counts = {
        "all_summary": summary.height,
        "regular": reg.height,
        "glitch": reg.filter(bad).height,
    }
    clean = reg.filter(~bad).join(res, on="nfl_id")
    counts["kept"] = clean.height
    return clean, counts


def combine_top_speeds() -> pl.DataFrame:
    """Per player: top speed over his 40-yard-dash traces, in yd/s (uses `s`, not `dis`)."""
    return (
        pl.scan_parquet(DATA_INTERIM / "combine_tracking.parquet")
        .filter((pl.col("drill_name") == "FORTY_YARD_DASH") & (pl.col("entity_type") == "PLAYER"))
        .group_by("nfl_id")
        .agg(pl.col("s").max().alias("combine_top_s"))
        .collect()
    )


def player_table(clean: pl.DataFrame, combine: pl.DataFrame) -> pl.DataFrame:
    """Per player: plays, in-game speed (95th percentile of per-play top speeds), Combine speed."""
    return (
        clean.group_by("nfl_id", "grp")
        .agg(
            pl.len().alias("plays"),
            pl.col("top_s").quantile(0.95).alias("game_p95_s"),
            pl.col("top_s").max().alias("game_max_s"),
        )
        .join(combine, on="nfl_id")
        .join(
            pl.read_parquet(DATA_INTERIM / "combine_results.parquet").select(
                "nfl_id", pl.col("combine_weight").alias("weight")
            ),
            on="nfl_id",
        )
    )


def figure_distributions(clean: pl.DataFrame, combine: pl.DataFrame) -> str:
    res = pl.read_parquet(DATA_INTERIM / "combine_results.parquet").select(
        "nfl_id", pl.col("combine_position").alias("grp")
    )
    comb = combine.join(res, on="nfl_id")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), facecolor=SURFACE)
    for ax, col, label in (
        (axes[0], "top_s", "top speed in the play (yd/s)"),
        (axes[1], "top_a", "top acceleration in the play (yd/s²)"),
    ):
        _style(ax)
        data = [clean.filter(pl.col("grp") == g)[col].to_numpy() for g in GROUPS]
        parts = ax.violinplot(data, showextrema=False, widths=0.85)
        for body, g in zip(parts["bodies"], GROUPS, strict=True):
            body.set_facecolor(COLORS[g])
            body.set_alpha(0.55)
        med = [float(np.median(d)) for d in data]
        ax.scatter(range(1, 6), med, color=INK, s=14, zorder=3)
        ax.set_xticks(range(1, 6), GROUPS)
        ax.set_ylabel(label, color=INK_2, fontsize=9)
        if col == "top_s":
            for i, g in enumerate(GROUPS, start=1):
                c = comb.filter(pl.col("grp") == g)["combine_top_s"].to_numpy()
                lo, hi = np.percentile(c, [5, 95])
                ax.plot([i + 0.34, i + 0.34], [lo, hi], color=INK, lw=2.2, solid_capstyle="butt")
                ax.scatter([i + 0.34], [np.median(c)], color=INK, s=22, marker="D", zorder=4)
    axes[0].set_title(
        "In-game top speed per play (violins, dot = median)\n"
        "black bar and diamond = Combine 40 top speed (5th-95th pct, median)",
        loc="left",
        fontsize=9,
        color=INK,
    )
    axes[1].set_title("In-game top acceleration per play", loc="left", fontsize=9, color=INK)
    fig.tight_layout()
    path = FIGURES / "ingame_speed_by_position.png"
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return str(path)


def corr_interval(r: float, n: int) -> tuple[float, float]:
    """Approximate 95% interval for a correlation (Fisher z transform; needs n > 3)."""
    z, se = np.arctanh(r), 1 / np.sqrt(n - 3)
    return float(np.tanh(z - 1.96 * se)), float(np.tanh(z + 1.96 * se))


def figure_scatter(players: pl.DataFrame) -> tuple[str, pl.DataFrame]:
    fig, axes = plt.subplots(1, 5, figsize=(14, 3.6), facecolor=SURFACE, sharey=True)
    stats = []
    for ax, g in zip(axes, GROUPS, strict=True):
        _style(ax)
        d = players.filter((pl.col("grp") == g) & (pl.col("plays") >= MIN_PLAYS))
        x, y = d["combine_top_s"].to_numpy(), d["game_p95_s"].to_numpy()
        ax.scatter(x, y, s=16, color=COLORS[g], alpha=0.75)
        r = float(np.corrcoef(x, y)[0, 1]) if len(x) > 2 else float("nan")
        slope = float(np.polyfit(x, y, 1)[0]) if len(x) > 2 else float("nan")
        lo, hi = corr_interval(r, len(x))
        w = d["weight"].to_numpy().astype(float)
        rx = x - np.polyval(np.polyfit(w, x, 1), w)
        ry = y - np.polyval(np.polyfit(w, y, 1), w)
        r_w = float(np.corrcoef(rx, ry)[0, 1]) if len(x) > 3 else float("nan")
        stats.append(
            {
                "group": g,
                "n": len(x),
                "corr": r,
                "ci_lo": lo,
                "ci_hi": hi,
                "slope": slope,
                "corr_weight_removed": r_w,
            }
        )
        ax.set_xlim(8.5, 12.0)
        ax.set_ylim(4.5, 10.5)
        ax.set_title(
            f"{g}  n = {len(x)}\nr = {r:.2f} ({lo:.2f} to {hi:.2f})",
            loc="left",
            fontsize=9,
            color=INK,
        )
        ax.set_xlabel("Combine 40 top speed (yd/s)", color=INK_2, fontsize=8.5)
    axes[0].set_ylabel(
        "in-game speed: 95th pct of per-play\ntop speeds (yd/s)", color=INK_2, fontsize=8.5
    )
    fig.suptitle(
        f"Each dot: a player with at least {MIN_PLAYS} regular-season plays (axes zoomed); "
        "r = correlation with 95% interval",
        x=0.07,
        ha="left",
        fontsize=10,
        color=INK,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    path = FIGURES / "ingame_vs_combine_speed.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return str(path), pl.DataFrame(stats)


def main() -> None:
    pl.Config.set_tbl_width_chars(200)
    pl.Config.set_tbl_rows(40)
    summary = player_play_summary()
    clean, counts = clean_regular_season(summary)
    print("player-plays:", counts)
    combine = combine_top_speeds()
    players = player_table(clean, combine)

    print("\n== per-play top speed and acceleration by position (kept plays) ==")
    print(
        clean.group_by("grp")
        .agg(
            pl.len().alias("player_plays"),
            pl.col("nfl_id").n_unique().alias("players"),
            pl.col("top_s").median().alias("median_top_s"),
            pl.col("top_s").quantile(0.9).alias("p90_top_s"),
            pl.col("top_s").max().alias("max_top_s"),
            pl.col("top_a").median().alias("median_top_a"),
            pl.col("top_a").quantile(0.9).alias("p90_top_a"),
        )
        .sort("player_plays", descending=True)
    )
    print("\n== Combine 40 top speed by position (players with a 40 trace) ==")
    res = pl.read_parquet(DATA_INTERIM / "combine_results.parquet").select(
        "nfl_id", pl.col("combine_position").alias("grp")
    )
    print(
        combine.join(res, on="nfl_id")
        .group_by("grp")
        .agg(
            pl.len().alias("players"),
            pl.col("combine_top_s").median().alias("median"),
            pl.col("combine_top_s").quantile(0.05).alias("p05"),
            pl.col("combine_top_s").quantile(0.95).alias("p95"),
        )
        .sort("median", descending=True)
    )

    # how often a play gets near the player's own Combine top speed
    near = clean.join(combine, on="nfl_id").with_columns(
        (pl.col("top_s") >= 0.9 * pl.col("combine_top_s")).alias("ge90"),
        (pl.col("top_s") >= 0.8 * pl.col("combine_top_s")).alias("ge80"),
    )
    print("\n== share of player-plays reaching 90% / 80% of the player's own Combine top speed ==")
    print(
        near.group_by("grp")
        .agg(
            pl.len().alias("player_plays"),
            (100 * pl.col("ge90").mean()).alias("pct_ge90"),
            (100 * pl.col("ge80").mean()).alias("pct_ge80"),
        )
        .sort("pct_ge90", descending=True)
    )
    print(f"\nplayers with >= {MIN_PLAYS} clean regular-season plays and a Combine 40 trace:")
    print(players.filter(pl.col("plays") >= MIN_PLAYS).group_by("grp").len().sort("len"))

    print("\nsaved", figure_distributions(clean, combine))
    path, stats = figure_scatter(players)
    print("saved", path)
    print(stats)
    pooled = players.filter(pl.col("plays") >= MIN_PLAYS)
    print(
        "\ngame_p95_s minus combine_top_s (yd/s), players with >= MIN_PLAYS: "
        f"median {np.median(pooled['game_p95_s'] - pooled['combine_top_s']):+.2f}"
    )


if __name__ == "__main__":
    main()
