# ruff: noqa: E501  (long report lines in print statements)
"""Look D: pairs of tracked players on the same snap, and whether they are real matchups.

Only the 510 Combine players are tracked, so an opponent appears only when he is also a
Combine player. This module finds the snaps where an offensive player and a defensive player
are both tracked, and asks whether the two were actually matched up.

Pair types (regular season; side = `team_abbr` equals `possession_team` means offense):
  WR/TE x DB: offense WR or TE (Combine position group) vs defense DB, on the same play.
  OL x DL:    offense OL vs defense DL.
Matchup evidence we can build from both players' positions:
  WR/TE x DB: distance at the `pass_forward` event, and whether the two cushion values are
              identical (look B: likely the NFL's pre-snap primary-coverage pair).
  OL x DL:    closest approach in the first 3 seconds after the snap.
Also: recompute separation from positions and compare it with the NFL's
`separation_at_pass_forward` (computed against all defenders, host).

Run: ``uv run python -m bdb27.pairs``
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # draw to files only; no window needed
import matplotlib.pyplot as plt
import numpy as np
import polars as pl

from bdb27.paths import DATA_INTERIM, FIGURES

YEARS = (2023, 2024, 2025)
ENGAGE_YD = 2.0  # OL-DL closest approach within this many yards counts as "engaged"
SEP_TOL = 0.05  # recomputed vs NFL separation agree within this many yards

SURFACE, INK, INK_2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE = "#2a78d6", "#eb6834"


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


def frames() -> pl.LazyFrame:
    return pl.concat([pl.scan_parquet(DATA_INTERIM / f"game_tracking_{y}.parquet") for y in YEARS])


def load_player_plays() -> pl.DataFrame:
    games = pl.read_parquet(DATA_INTERIM / "games.parquet").select(
        "game_id", "season", "season_type"
    )
    res = pl.read_parquet(DATA_INTERIM / "combine_results.parquet").select(
        "nfl_id", pl.col("combine_position").alias("grp")
    )
    return (
        pl.read_parquet(DATA_INTERIM / "player_play.parquet")
        .join(games, on="game_id")
        .filter(pl.col("season_type") == "REG")
        .join(res, on="nfl_id")
        .with_columns((pl.col("team_abbr") == pl.col("possession_team")).alias("offense"))
    )


def make_pairs(pp: pl.DataFrame, off_groups: list[str], def_group: str) -> pl.DataFrame:
    keep = [
        "game_id",
        "play_id",
        "season",
        "nfl_id",
        "grp",
        "cushion",
        "route_ran",
        "separation_at_pass_forward",
        "pass_result",
        "coverage_assignment",
        "team_coverage_man_zone",
        "pressure_allowed",
        "time_to_pressure",
        "blitzing",
        "unblocked_pressure",
        "pass_rushers_encountered",
    ]
    off = pp.filter(pl.col("offense") & pl.col("grp").is_in(off_groups)).select(keep)
    dfn = pp.filter((~pl.col("offense")) & (pl.col("grp") == def_group)).select(keep)
    o = off.rename({c: f"o_{c}" for c in keep if c not in ("game_id", "play_id", "season")})
    d = dfn.rename({c: f"d_{c}" for c in keep if c not in ("game_id", "play_id", "season")})
    return o.join(d, on=["game_id", "play_id", "season"])


def count_table(pairs: pl.DataFrame, label: str) -> None:
    print(f"\n== {label}: pairs of tracked players on the same snap (regular season) ==")
    print(
        pairs.group_by("season")
        .agg(
            pl.len().alias("pairs"),
            pl.struct("game_id", "play_id").n_unique().alias("plays"),
        )
        .sort("season")
    )
    print(
        f"total pairs {pairs.height:,}; plays {pairs.select('game_id', 'play_id').unique().height:,}; "
        f"distinct offensive players {pairs['o_nfl_id'].n_unique()}; "
        f"distinct defenders {pairs['d_nfl_id'].n_unique()}"
    )
    ident = pairs.group_by("o_nfl_id", "d_nfl_id").len()
    print(
        f"distinct player-vs-player pairs {ident.height:,}; snaps per pair: "
        f"median {ident['len'].median():.0f}, 90th pct {ident['len'].quantile(0.9):.0f}, max {ident['len'].max()}"
    )


def positions_at(frames_lf: pl.LazyFrame, plays: pl.DataFrame, event: str) -> pl.DataFrame:
    """x, y of every tracked player at the first `event` frame of each play in `plays`."""
    ev = (
        frames_lf.filter(pl.col("event") == event)
        .group_by("game_id", "play_id")
        .agg(pl.col("time").min().alias("t"))
        .join(plays.lazy(), on=["game_id", "play_id"])
    )
    return (
        frames_lf.join(ev, on=["game_id", "play_id"])
        .filter(pl.col("time") == pl.col("t"))
        .select("game_id", "play_id", "nfl_id", "x", "y")
        .collect()
    )


def wr_db_analysis(pairs: pl.DataFrame) -> pl.DataFrame:
    """Distances at pass_forward, cushion linkage, and the separation recomputation."""
    pf_plays = pairs.select("game_id", "play_id").unique()
    pos = positions_at(frames(), pf_plays, "pass_forward")
    o = pos.rename({"nfl_id": "o_nfl_id", "x": "ox", "y": "oy"})
    d = pos.rename({"nfl_id": "d_nfl_id", "x": "dx", "y": "dy"})
    j = (
        pairs.join(o, on=["game_id", "play_id", "o_nfl_id"])
        .join(d, on=["game_id", "play_id", "d_nfl_id"])
        .with_columns(
            ((pl.col("ox") - pl.col("dx")) ** 2 + (pl.col("oy") - pl.col("dy")) ** 2)
            .sqrt()
            .alias("dist_pf")
        )
        .with_columns(
            ((pl.col("o_cushion") - pl.col("d_cushion")).abs() < 1e-6)
            .fill_null(False)
            .alias("cushion_linked"),
            ((pl.col("dist_pf") - pl.col("o_separation_at_pass_forward")).abs() < SEP_TOL)
            .fill_null(False)
            .alias("nearest_is_tracked"),
        )
    )
    return j


def ol_dl_analysis(pairs: pl.DataFrame) -> pl.DataFrame:
    """Closest approach in the first 3 seconds after the snap, for each OL-DL pair."""
    snap = (
        frames()
        .filter(pl.col("event") == "ball_snap")
        .group_by("game_id", "play_id")
        .agg(pl.col("time").min().alias("snap_t"))
    )
    plays = pairs.select("game_id", "play_id").unique().lazy()
    fr = (
        frames()
        .join(plays, on=["game_id", "play_id"])
        .join(snap, on=["game_id", "play_id"])
        .filter(
            (pl.col("time") >= pl.col("snap_t"))
            & (pl.col("time") <= pl.col("snap_t") + pl.duration(seconds=3))
        )
        .select("game_id", "play_id", "nfl_id", "time", "x", "y")
        .collect()
    )
    o = fr.rename({"nfl_id": "o_nfl_id", "x": "ox", "y": "oy"})
    d = fr.rename({"nfl_id": "d_nfl_id", "x": "dx", "y": "dy"})
    pk = pairs.select("game_id", "play_id", "o_nfl_id", "d_nfl_id").unique()
    j = (
        pk.join(o, on=["game_id", "play_id", "o_nfl_id"])
        .join(d, on=["game_id", "play_id", "d_nfl_id", "time"])
        .with_columns(
            ((pl.col("ox") - pl.col("dx")) ** 2 + (pl.col("oy") - pl.col("dy")) ** 2)
            .sqrt()
            .alias("dist")
        )
    )
    closest = j.group_by("game_id", "play_id", "o_nfl_id", "d_nfl_id").agg(
        pl.col("dist").min().alias("min_dist")
    )
    return pairs.join(closest, on=["game_id", "play_id", "o_nfl_id", "d_nfl_id"])


def figure(wd: pl.DataFrame, od: pl.DataFrame) -> str:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), facecolor=SURFACE)
    ax = axes[0]
    _style(ax)
    bins = np.linspace(0, 40, 41)
    linked = wd.filter(pl.col("cushion_linked"))["dist_pf"].to_numpy()
    other = wd.filter(~pl.col("cushion_linked"))["dist_pf"].to_numpy()
    ax.hist(other, bins=bins, color="#b9b8b3", alpha=0.9, label=f"other pairs (n = {len(other):,})")
    ax.hist(
        linked, bins=bins, color=BLUE, alpha=0.85, label=f"identical cushion (n = {len(linked):,})"
    )
    ax.set_xlabel(
        "distance between receiver and DB when the pass is thrown (yd)", color=INK_2, fontsize=9
    )
    ax.set_ylabel("pairs", color=INK_2, fontsize=9)
    ax.legend(frameon=False, fontsize=8.5)
    ax.set_title("WR/TE vs DB, both tracked", loc="left", fontsize=9.5, color=INK)
    ax = axes[1]
    _style(ax)
    v = od["min_dist"].to_numpy()
    ax.hist(v, bins=np.linspace(0, 12, 49), color=ORANGE, alpha=0.9)
    ax.axvline(ENGAGE_YD, color=INK, lw=1, ls="--")
    ax.set_xlabel("closest approach in first 3 s after the snap (yd)", color=INK_2, fontsize=9)
    ax.set_ylabel("OL-DL pairs", color=INK_2, fontsize=9)
    ax.set_title(
        f"OL vs DL, both tracked (n = {len(v):,}); dashed = {ENGAGE_YD:g} yd",
        loc="left",
        fontsize=9.5,
        color=INK,
    )
    fig.tight_layout()
    path = FIGURES / "pairs_distances.png"
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    return str(path)


def main() -> None:
    pl.Config.set_tbl_width_chars(200)
    pl.Config.set_tbl_rows(40)
    pp = load_player_plays()
    all_plays = pp.select("game_id", "play_id").unique().height
    print(f"regular-season plays with a tracked player: {all_plays:,}")

    wr = make_pairs(pp, ["WR", "TE"], "DB")
    ol = make_pairs(pp, ["OL"], "DL")
    count_table(wr, "WR/TE x DB")
    count_table(ol, "OL x DL")

    # ---- WR/TE x DB: are they matchups? ----
    wr = wr.filter(
        pl.col("o_route_ran").is_not_null() & (pl.col("o_pass_result").fill_null("") != "")
    )
    wd = wr_db_analysis(wr)
    print(f"\n== WR/TE x DB on pass plays with a pass_forward frame: {wd.height:,} pairs ==")
    print(
        f"identical cushion (NFL-linked, likely primary coverage pair): {int(wd['cushion_linked'].sum()):,} "
        f"({100 * wd['cushion_linked'].mean():.1f}%)"
    )
    print(
        f"DB is the nearest defender at pass_forward (our distance = NFL separation within {SEP_TOL} yd): "
        f"{int(wd['nearest_is_tracked'].sum()):,} ({100 * wd['nearest_is_tracked'].mean():.1f}%)"
    )
    both = wd.filter(pl.col("cushion_linked") & pl.col("nearest_is_tracked")).height
    print(
        f"both: {both:,}; cushion-linked but not nearest at pass_forward: "
        f"{wd.filter(pl.col('cushion_linked') & ~pl.col('nearest_is_tracked')).height:,}; "
        f"nearest but not cushion-linked: {wd.filter(~pl.col('cushion_linked') & pl.col('nearest_is_tracked')).height:,}"
    )
    q = [0.1, 0.25, 0.5, 0.75, 0.9]
    for name, sub in (
        ("cushion-linked", wd.filter(pl.col("cushion_linked"))),
        ("other pairs", wd.filter(~pl.col("cushion_linked"))),
    ):
        print(
            f"distance at pass_forward, {name} (n={sub.height:,}): "
            + ", ".join(f"p{int(a * 100)} {sub['dist_pf'].quantile(a):.1f}" for a in q)
        )
    print(
        "\nby coverage type (DB team_coverage_man_zone), share of pairs that are cushion-linked / nearest:"
    )
    print(
        wd.group_by(pl.col("d_team_coverage_man_zone").fill_null("(none)").alias("coverage"))
        .agg(
            pl.len().alias("pairs"),
            (100 * pl.col("cushion_linked").mean()).alias("pct_cushion_linked"),
            (100 * pl.col("nearest_is_tracked").mean()).alias("pct_nearest"),
            pl.col("dist_pf").median().alias("median_dist"),
        )
        .sort("pairs", descending=True)
    )
    linked = wd.filter(pl.col("cushion_linked"))
    print(
        f"\ncushion-linked pairs: {linked.height:,}; distinct receivers {linked['o_nfl_id'].n_unique()}, "
        f"distinct DBs {linked['d_nfl_id'].n_unique()}, distinct player pairs "
        f"{linked.select('o_nfl_id', 'd_nfl_id').unique().height:,}"
    )
    print(
        "cushion-linked pairs by season:", linked.group_by("season").len().sort("season").to_dicts()
    )
    union = wd.filter(pl.col("cushion_linked") | pl.col("nearest_is_tracked"))
    print(
        f"union (cushion-linked or nearest at pass_forward): {union.height:,} pairs; distinct receivers "
        f"{union['o_nfl_id'].n_unique()}, DBs {union['d_nfl_id'].n_unique()}, distinct player pairs "
        f"{union.select('o_nfl_id', 'd_nfl_id').unique().height:,}"
    )
    # sanity: a tracked DB should never be closer than the NFL's 'nearest defender'
    has_sep = wd.filter(pl.col("o_separation_at_pass_forward").is_not_null())
    closer = has_sep.filter(pl.col("dist_pf") < pl.col("o_separation_at_pass_forward") - SEP_TOL)
    print(
        f"tracked DB closer than the NFL's 'nearest defender' by more than {SEP_TOL} yd: "
        f"{closer.height:,} of {has_sep.height:,} pairs ({100 * closer.height / has_sep.height:.2f}%)"
    )
    near = has_sep.filter(pl.col("dist_pf") <= pl.col("o_separation_at_pass_forward") + SEP_TOL)
    print(
        f"pairs where our distance is at most the NFL separation + {SEP_TOL}: {near.height:,}; "
        f"of those exactly matching: {near.filter(pl.col('nearest_is_tracked')).height:,}"
    )
    lt = linked.join(
        pp.filter(pl.col("target")).select(
            "game_id", "play_id", pl.col("nfl_id").alias("o_nfl_id")
        ),
        on=["game_id", "play_id", "o_nfl_id"],
    )
    print(f"cushion-linked pairs where that receiver was the target: {lt.height:,}")
    # how many targeted receivers have the nearest defender tracked
    tgt = (
        pp.filter(pl.col("offense") & pl.col("target"))
        .select("game_id", "play_id", "nfl_id")
        .unique()
    )
    t_pairs = wd.join(tgt.rename({"nfl_id": "o_nfl_id"}), on=["game_id", "play_id", "o_nfl_id"])
    print(
        f"\ntargeted receivers with a tracked DB on the play: {t_pairs.select('game_id', 'play_id', 'o_nfl_id').unique().height:,}; "
        f"of them the tracked DB is the nearest defender on {t_pairs.filter(pl.col('nearest_is_tracked')).select('game_id', 'play_id', 'o_nfl_id').unique().height:,} receiver-plays"
    )

    # ---- OL x DL: are they matchups? ----
    ol = ol.filter(
        pl.col("o_pass_rushers_encountered").is_not_null() & pl.col("d_blitzing").fill_null(False)
    )  # noqa: E712
    od = ol_dl_analysis(ol)
    od = od.with_columns((pl.col("min_dist") <= ENGAGE_YD).alias("engaged"))
    print(f"\n== OL x DL on dropbacks where the DL rushed: {od.height:,} pairs ==")
    print(
        f"closest approach within {ENGAGE_YD:g} yd ('engaged'): {int(od['engaged'].sum()):,} ({100 * od['engaged'].mean():.1f}%)"
    )
    print(
        "closest approach quantiles (yd): "
        + ", ".join(f"p{int(a * 100)} {od['min_dist'].quantile(a):.2f}" for a in q)
    )
    en = od.filter(pl.col("engaged"))
    print(
        f"engaged pairs: distinct OL {en['o_nfl_id'].n_unique()}, distinct DL {en['d_nfl_id'].n_unique()}, "
        f"distinct player pairs {en.select('o_nfl_id', 'd_nfl_id').unique().height:,}"
    )
    # does the OL's outcome agree with the DL's?
    od2 = od.with_columns(
        pl.col("d_time_to_pressure").is_not_null().alias("dl_pressure"),
        pl.col("o_pressure_allowed").alias("ol_allowed"),
    ).drop_nulls("ol_allowed")
    print("\nP(OL pressure_allowed) by engagement and whether the DL got pressure:")
    print(
        od2.group_by("engaged", "dl_pressure")
        .agg(pl.len().alias("pairs"), (100 * pl.col("ol_allowed").mean()).alias("pct_ol_allowed"))
        .sort("engaged", "dl_pressure")
    )
    print("\nsaved", figure(wd, od))


if __name__ == "__main__":
    main()
