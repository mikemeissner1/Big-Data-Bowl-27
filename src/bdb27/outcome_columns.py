"""Look B: who fills each player-level column of `player_play`, and how often.

For every column that is *not* identical across the players of one snap (the player-level
columns found in the data guide), report by Combine position group:
  fill:  share of that group's regular-season rows where the column has a value (not null)
  true:  for yes/no columns, the share of filled values that are True
  mean:  for number columns, the mean of the filled values
The dropback view (`pass_result` not empty, the host's rule) is printed as well, because
the host's NA rules are stated for dropbacks.

Run: ``uv run python -m bdb27.outcome_columns``
"""

from __future__ import annotations

import polars as pl

from bdb27.paths import DATA_INTERIM

GROUPS = ["WR", "TE", "OL", "DL", "DB"]

# Player-level columns, grouped by the role they describe (see data guide, section 2).
COLUMNS = {
    "receiver": [
        "route_ran",
        "target",
        "rec_yards",
        "yards_after_catch",
        "expected_yards_after_catch",
        "separation_at_pass_forward",
        "cushion",
        "in_motion_at_ball_snap",
    ],
    "pass blocker": [
        "pass_rushers_encountered",
        "dropback_duration",
        "pressure_allowed",
        "sack_allowed",
        "extended_sack_allowed",
        "peak_pressure_probability_allowed",
        "time_to_pressure_allowed",
    ],
    "pass rusher": [
        "blitzing",
        "player_get_off",
        "sack",
        "unblocked_pressure",
        "quick_pressure",
        "time_to_pressure",
        "time_to_qb_hurry",
    ],
    "tackler": ["tackle", "assist", "tackle_for_loss", "caused_forced_fumble", "recovered_fumble"],
    "coverage": ["coverage_assignment", "coverage_assignment_at_snap"],
}


def load() -> pl.DataFrame:
    pp = pl.read_parquet(DATA_INTERIM / "player_play.parquet")
    games = pl.read_parquet(DATA_INTERIM / "games.parquet").select("game_id", "season_type")
    res = pl.read_parquet(DATA_INTERIM / "combine_results.parquet").select(
        "nfl_id", pl.col("combine_position").alias("grp")
    )
    return (
        pp.join(games, on="game_id")
        .filter(pl.col("season_type") == "REG")
        .join(res, on="nfl_id")
        .with_columns((pl.col("pass_result").fill_null("") != "").alias("dropback"))
    )


def fill_table(df: pl.DataFrame, cols: list[str]) -> pl.DataFrame:
    """Rows = columns, one fill-rate column per position group, in percent."""
    out = []
    for c in cols:
        row = {"column": c}
        for g in GROUPS:
            d = df.filter(pl.col("grp") == g)
            row[g] = round(100 * d[c].is_not_null().mean(), 1)
        out.append(row)
    return pl.DataFrame(out)


def value_table(df: pl.DataFrame, cols: list[str]) -> pl.DataFrame:
    """For each column and group: filled rows, and True share (yes/no) or mean (numbers)."""
    out = []
    for c in cols:
        for g in GROUPS:
            d = df.filter((pl.col("grp") == g) & pl.col(c).is_not_null())[c]
            if d.len() == 0:
                continue
            if d.dtype == pl.Boolean:
                stat = f"{100 * d.mean():.1f}% True"
            elif d.dtype.is_numeric():
                stat = f"mean {d.mean():.2f}"
            else:
                stat = f"{d.n_unique()} distinct values"
            out.append({"column": c, "group": g, "filled": d.len(), "summary": stat})
    return pl.DataFrame(out)


def main() -> None:
    pl.Config.set_tbl_rows(200)
    pl.Config.set_tbl_cols(20)
    pl.Config.set_tbl_width_chars(200)
    df = load()
    print(f"regular-season player_play rows: {df.height:,}")
    print(df.group_by("grp").len().sort("len", descending=True))
    print(f"dropback rows (pass_result not empty): {df['dropback'].sum():,}")
    print("\n== % of rows filled, by Combine position group (all regular-season rows) ==")
    for role, cols in COLUMNS.items():
        print(f"\n-- {role} --")
        print(fill_table(df, cols))
    print("\n== % filled among dropback rows only ==")
    drop = df.filter(pl.col("dropback"))
    for role in ("pass blocker", "pass rusher", "coverage"):
        print(f"\n-- {role} --")
        print(fill_table(drop, COLUMNS[role]))
    print("\n== what is in the filled values ==")
    allcols = [c for cols in COLUMNS.values() for c in cols]
    print(value_table(df, allcols))
    print("\n== route_ran values (WR + TE) ==")
    print(
        df.filter(pl.col("route_ran").is_not_null())
        .group_by("route_ran")
        .len()
        .sort("len", descending=True)
    )
    print("\n== coverage_assignment values (DB + DL) ==")
    print(
        df.filter(pl.col("coverage_assignment").is_not_null())
        .group_by("coverage_assignment")
        .agg(pl.len().alias("n"), (pl.col("grp") == "DB").sum().alias("n_DB"))
        .sort("n", descending=True)
    )


if __name__ == "__main__":
    main()
