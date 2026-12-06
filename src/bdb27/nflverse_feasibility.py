# ruff: noqa: E501  (long report lines in print statements)
"""Feasibility check: can public nflverse data build an "expected by draft pick" bar for OL?

What this does, in plain terms
------------------------------
1. Downloads a few public, free nflverse files (draft picks, PFR snap counts, players, Combine)
   into ``data/external/nflverse/`` (inside the git-ignored ``data/`` folder; nothing is committed).
2. Builds, for every drafted offensive lineman in the 2013-2022 classes, his regular-season
   offensive snaps in year 1 and year 2 (zero if he never appears in the snap file).
3. Shows how wide the spread of snaps is at each draft round (the "bar").
4. Joins the 121 OL in our Combine cohort to nflverse by ``nfl_id`` and checks that the career
   snap counts agree with the competition's ``player_career_successes`` file.
5. Prototype only: gives each drafted cohort OL a percentile against historical OL taken near
   his pick, and counts how many players would be flagged as "missed the slot" at three
   thresholds. This is a sample-size check, not the final method (the method is a decision note).

No randomness is used anywhere, so there is no seed to set.

Run: ``uv run python -m bdb27.nflverse_feasibility``  (needs internet the first time)
"""

from __future__ import annotations

import urllib.request

import numpy as np
import pandas as pd

from bdb27.paths import DATA_INTERIM, ROOT

EXTERNAL = ROOT / "data" / "external" / "nflverse"
BASE = "https://github.com/nflverse/nflverse-data/releases/download"
OL_POS = ["T", "G", "C", "OL", "OT", "OG"]
HIST_CLASSES = (2013, 2022)  # year 2 is observed through 2024; snap files start with 2013
LAST_SEASON = 2025  # last season in the competition data
BANDWIDTH = 0.25  # kernel width on log(pick) for the "near this pick" comparison group
FILES = {
    "draft_picks.csv": "draft_picks/draft_picks.csv",
    "players.csv": "players/players.csv",
    "combine.csv": "combine/combine.csv",
    **{
        f"snap_counts_{y}.csv": f"snap_counts/snap_counts_{y}.csv"
        for y in range(2012, LAST_SEASON + 1)
    },
}


def fetch() -> None:
    """Download any missing file. Files are public (nflverse, from Pro Football Reference)."""
    EXTERNAL.mkdir(parents=True, exist_ok=True)
    for name, path in FILES.items():
        dest = EXTERNAL / name
        if not dest.exists():
            print(f"downloading {name}")
            urllib.request.urlretrieve(f"{BASE}/{path}", dest)  # noqa: S310 (fixed https URL)


def load_snaps() -> pd.DataFrame:
    """Regular-season offensive snaps per player-season."""
    frames = [pd.read_csv(EXTERNAL / f"snap_counts_{y}.csv") for y in range(2012, LAST_SEASON + 1)]
    sc = pd.concat([f for f in frames if len(f)])  # the 2012 file is header-only (empty)
    print("snap rows per season:", sc.groupby("season").size().to_dict())
    reg = sc[sc.game_type == "REG"]
    return reg.groupby(["pfr_player_id", "season"], as_index=False).offense_snaps.sum()


def snaps_in_year(picks: pd.DataFrame, ps: pd.DataFrame, year: int) -> np.ndarray:
    """Offensive snaps in season (draft season + year - 1); 0 when the player has no row."""
    t = ps.merge(
        picks[["pfr_player_id", "season"]].rename(columns={"season": "dy"}), on="pfr_player_id"
    )
    t = t[t.season == t.dy + year - 1]
    out = picks[["pfr_player_id"]].merge(t[["pfr_player_id", "offense_snaps"]], how="left")
    return out.offense_snaps.fillna(0).to_numpy()


def percentile_near_pick(hist: pd.DataFrame, pick: float, value: float, col: str) -> float:
    """Mid-rank percentile of ``value`` among historical OL, weighted by closeness in log(pick)."""
    w = np.exp(-0.5 * ((np.log(hist.pick.to_numpy()) - np.log(pick)) / BANDWIDTH) ** 2)
    h = hist[col].to_numpy()
    return float((w[h < value].sum() + 0.5 * w[h == value].sum()) / w.sum())


def main() -> None:
    fetch()
    dp = pd.read_csv(EXTERNAL / "draft_picks.csv")
    ps = load_snaps()
    lo, hi = HIST_CLASSES

    hist = dp[dp.position.isin(OL_POS) & dp.season.between(lo, hi)].copy()
    hist["y1"] = snaps_in_year(hist, ps, 1)
    hist["y2"] = snaps_in_year(hist, ps, 2)
    print(f"\nHistorical drafted OL {lo}-{hi}: {len(hist)} players")
    for col in ("y1", "y2"):
        g = hist.groupby("round")[col]
        tab = pd.DataFrame(
            {
                "n": g.size(),
                "p20": g.quantile(0.2),
                "median": g.median(),
                "p80": g.quantile(0.8),
                "share_zero": g.apply(lambda s: (s == 0).mean()),
            }
        ).round(2)
        print(f"\nOffensive snaps in {col} by draft round")
        print(tab.to_string())
        print("Spearman(pick, snaps):", round(hist.pick.rank().corr(hist[col].rank()), 3))

    # --- combine historical scalar coverage (for a larger stopwatch-only baseline) ---
    cb = pd.read_csv(EXTERNAL / "combine.csv")
    m = hist.merge(
        cb[["pfr_id", "wt", "forty", "cone", "shuttle"]],
        left_on="pfr_player_id",
        right_on="pfr_id",
        how="left",
    )
    print(
        "\nHistorical OL with Combine scalars: any row",
        int(m.pfr_id.notna().sum()),
        "| weight",
        int(m.wt.notna().sum()),
        "| 40",
        int(m.forty.notna().sum()),
        "| 3-cone",
        int(m.cone.notna().sum()),
        "| shuttle",
        int(m.shuttle.notna().sum()),
    )

    # --- join the competition cohort ---
    needed = [
        DATA_INTERIM / f"{n}.parquet"
        for n in ("players", "combine_results", "player_career_successes")
    ]
    if not all(p.exists() for p in needed):
        print("\nCohort parquet files not found in data/interim; skipping the cohort checks.")
        return
    pl_, cr, cs = (pd.read_parquet(p) for p in needed)
    c = pl_.merge(cr.drop(columns="draft_year"), on="nfl_id").merge(cs, on="nfl_id")
    ol = c[c.nfl_position.isin(OL_POS)]
    nv = pd.read_csv(EXTERNAL / "players.csv", low_memory=False)[["nfl_id", "pfr_id", "draft_pick"]]
    ol = ol.merge(nv, on="nfl_id", how="left")
    drafted = ol.draft_overall_pick.notna()
    print(
        f"\nCohort OL: {len(ol)} (by class {ol.groupby('draft_year').size().to_dict()}); drafted {int(drafted.sum())}, undrafted {int((~drafted).sum())}"
    )
    print(
        "matched to nflverse on nfl_id:",
        int(ol.pfr_id.notna().sum()),
        "| draft pick agrees:",
        int((ol[drafted].draft_overall_pick == ol[drafted].draft_pick).sum()),
        "of",
        int(drafted.sum()),
    )
    reg_career = ps[ps.season >= 2023].groupby("pfr_player_id").offense_snaps.sum().rename("nv_reg")
    ol = ol.merge(reg_career, left_on="pfr_id", right_index=True, how="left").fillna({"nv_reg": 0})
    diff = ol.career_offensive_snaps - ol.nv_reg
    print(
        f"career_offensive_snaps vs nflverse regular-season snaps: corr {ol.career_offensive_snaps.corr(ol.nv_reg):.4f}, within 5 snaps for {(diff.abs() <= 5).mean():.0%}"
    )
    zero = ol.career_offensive_snaps == 0
    print(
        f"zero offensive snaps through {LAST_SEASON}: {int(zero.sum())} (drafted {int((zero & drafted).sum())}, undrafted {int((zero & ~drafted).sum())})"
    )
    print("undrafted share with zero snaps:", round(float(zero[~drafted].mean()), 2))

    # --- prototype miss counts (sample-size check only) ---
    dr = ol[drafted].copy()
    for yr, col in ((1, "y1"), (2, "y2")):
        rows = ps[ps.pfr_player_id.isin(dr.pfr_id)]
        look = rows.set_index(["pfr_player_id", "season"]).offense_snaps
        dr[col] = [
            look.get((r.pfr_id, int(r.draft_year) + yr - 1), 0.0)
            if r.draft_year + yr - 1 <= LAST_SEASON
            else np.nan
            for r in dr.itertuples()
        ]
        d = dr[dr[col].notna()].copy()
        d["pct"] = [
            percentile_near_pick(hist, p, v, col)
            for p, v in zip(d.draft_overall_pick, d[col], strict=True)
        ]
        has40 = d.forty.notna()
        print(
            f"\n{col}: {len(d)} drafted cohort OL ({int(has40.sum())} with a 40 time); mean percentile {d.pct.mean():.2f}"
        )
        for q in (0.2, 0.33, 0.5):
            print(
                f"  missed slot (percentile < {q}): {int((d.pct < q).sum())} of {len(d)}; with a 40 time {int(((d.pct < q) & has40).sum())}"
            )


if __name__ == "__main__":
    main()
