# nflverse feasibility check: can public data build an "expected by draft pick" bar for OL?

**Date:** 2026-12-06 · **Code:** `src/bdb27/nflverse_feasibility.py`
(`uv run python -m bdb27.nflverse_feasibility`; downloads public files into the git-ignored `data/external/nflverse/`).
Every number below comes from that script. It is a feasibility check, not the final method.

**Verdict: feasible, with four things to handle** (section 5). The bar can be built, it joins cleanly to our 121 OL, and
it measures snaps the same way the competition does.

## 1. What is allowed

Rule 2.6 of the competition allows public, free external data, and host Tom Bliss (HOST, 12 Oct 2026) wrote "feel free to
join the data to a public source such as nflreadr" ([thread 747108](https://www.kaggle.com/competitions/nfl-big-data-bowl-2027/discussion/747108)).
The host said it about play context, so the explicit permission is the rule, not that comment. **No PFF data** (Mike's
decision; also paid and not equal-access). See `bdb2027/rules-and-risks.md` in the project files for the verified rules.

## 2. What nflverse has (checked by downloading the files, 2026-12-06)

| File (nflverse-data release) | Source | What we use it for | Coverage found |
|---|---|---|---|
| `draft_picks` | Pro Football Reference (PFR) | pick, round, position, ids | 1980-2026; **OL drafted 2013-2025: 565** |
| `snap_counts_<year>` | PFR | offensive snaps per player per game | **2013-2026 only. The 2012 file is empty (header only)** although the nflreadr page says "starting with 2012" |
| `players` | nflverse | joins `nfl_id` (competition) to `pfr_id` (snaps) | 26,512 rows; every 2023-25 draftee has `nfl_id` and `pfr_id` |
| `combine` | PFR | stopwatch Combine results back to 2000 | OL 2013-2022 with a row: 365 of 426 drafted OL (40: 323, 3-cone: 257, shuttle: 270) |
| `historical_contracts` | OverTheCap | second-contract value (optional) | exists (parquet); not needed for the cohort, whose players are still on rookie deals |

Not usable as the main outcome: `draft_picks` career columns (`w_av`, `games`, `probowls`) are **cumulative career totals
with no per-season values**, so they cannot give a "year 1 / year 2" bar. Approximate Value is also a PFR-built estimate, not a
measurement, so we do not lean on it.

## 3. The bar: how wide is "what a pick usually becomes"? (OL drafted 2013-2022, n = 426)

Offensive snaps, regular season, zero when the player has no row in the snap file.

| Round | n | Year 1: 20th pct / median / 80th pct | Year 1 share with 0 snaps | Year 2: 20th / median / 80th | Year 2 share with 0 |
|---|---|---|---|---|---|
| 1 | 63 | 451 / 984 / 1,071 | 6% | 464 / 918 / 1,045 | 6% |
| 2 | 49 | 148 / 727 / 1,016 | 6% | 296 / 964 / 1,077 | 0% |
| 3 | 72 | 20 / 426 / 895 | 17% | 97 / 546 / 1,026 | 11% |
| 4 | 64 | 0 / 113 / 552 | 27% | 3 / 296 / 861 | 19% |
| 5 | 52 | 0 / 77 / 324 | 35% | 0 / 159 / 597 | 27% |
| 6 | 69 | 0 / 4 / 212 | 42% | 0 / 6 / 418 | 46% |
| 7 | 57 | 0 / 0 / 89 | 54% | 0 / 1 / 246 | 49% |

Spearman correlation of pick with snaps: -0.57 (year 1), -0.53 (year 2). Plain reading: **the pick matters but the spread
at every pick is huge**, and for rounds 4-7 "zero snaps" is a common outcome, which is exactly why a 7th-rounder should need very
bad traits to count as a miss. The cohort's own correlation between pick and snaps (-0.74, data checkpoint) is across all
positions and one season, so it is not comparable.

## 4. Join to the competition data (121 cohort OL)

- **121 of 121 matched on `nfl_id`**, and the draft pick agrees with nflverse for **89 of 89** drafted players.
- **Cohort OL: 121** (2023: 37, 2024: 46, 2025: 38). **89 drafted, 32 undrafted.** The undrafted group is 26% of the OL cohort and
  78% of them have zero offensive snaps, so "draft slot" does not exist for them.
- **The cohort covers 89 of the 139 OL drafted in 2023-25 (64%), and unevenly:** round 2 is 94% covered, rounds 6-7 about 45%.
  So conclusions are about Combine participants with enough tracked attempts, not all draftees.
- **nflverse snaps equal the competition's career snaps.** `career_offensive_snaps` vs nflverse regular-season snaps:
  correlation 1.0000, within 5 snaps for 98% of players. This also settles the open question about "never played":
  **30 cohort OL have zero offensive snaps through 2025 (5 drafted, 25 undrafted)**, and the career file is regular season only
  for OL. The "13 never played" in the earlier notes is a different count (probably players with no snaps of any kind, offense, defense or special teams; not checked).
- The historical bar and the cohort outcome are therefore **measured the same way**, which is the main thing we needed.

## 5. What we have to handle

1. **Season length and era.** The 17-game season started in 2021, so raw snaps from 2013-2020 are not comparable with 2021+ (the
   prototype's year-1 mean percentile is 0.59, not 0.50, partly for this reason). Fix: use **share of team offensive snaps** (team
   snaps per game can be recovered as `offense_snaps / offense_pct`), and treat 2020 (COVID) as a sensitivity check.
2. **The bar is itself estimated.** 426 players spread over 224 picks. We must carry its uncertainty (bootstrap the bar) into the
   percentile, not treat it as known.
3. **Undrafted players** need a separate treatment (decision note 0003).
4. **Opportunity is not talent.** A high pick on a stacked line may sit; a snap-based "miss" is partly a depth-chart fact.
   This is a threat to the claim "movement predicts underperforming", so the plan reports it openly (project plan, risks).

## 6. Prototype: how many "misses" would we have? (sample-size check)

Each drafted cohort OL gets a percentile against historical OL taken near his pick (kernel on log pick, bandwidth 0.25, mid-rank for
ties). My bandwidth choice is a placeholder and the method is not decided (note 0003).

| Window | Drafted cohort OL | With a 40 time | "Miss" if percentile < 20% | < 33% | < 50% |
|---|---|---|---|---|---|
| Year 1 (all three classes) | 89 | 71 | 6 (5 with a 40) | 20 (16) | 36 (30) |
| Year 2 (2023 and 2024 classes only) | 61 | 51 | 10 (8) | 21 (15) | 31 (25) |

**Honest reading:** at the strict 20% line there are 6-10 misses, far too few to estimate a model with even two predictors
(the usual rule of thumb is about 10 events per predictor; Peduzzi et al. 1996, cited from memory, to verify). The moderate and loose
lines give 15-36 events, enough for one to three predictors. With 89 players, a continuous outcome can detect a correlation of
about 0.29 at 80% power (two-sided 5%, Fisher z); with 61 players, about 0.35. Published OL Combine correlations sit around
0.15-0.33 (Cook 2019; Ryan et al. 2026), so **a clear-cut result is not guaranteed, and the plan treats a null as a reportable
outcome.**

## 7. Not checked

- Whether nflverse/PFR terms allow republishing derived tables in a public Kaggle Dataset (needed if the public notebook has no
  internet). **To verify before building the notebook.**
- Depth charts and team context (nflverse has `depth_charts` and `participation` files), which could help separate
  opportunity from talent. Not downloaded.
- Pass-blocking quality for historical OL. None of the files above has an individual OL pressure-allowed outcome; the
  competition's pressure columns exist only for the cohort.
