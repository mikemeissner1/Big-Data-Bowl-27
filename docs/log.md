# Session log

Newest entries at the bottom. At the end of each working session, append an entry.

## Template

```
### YYYY-MM-DD: short title
- **Done:** what was completed
- **Found:** what we learned (including null or surprising results)
- **Open:** unresolved questions and next step
```

## Entries

### 2026-11-08: Repo scaffold
- **Done:** project layout, uv environment, ruff/pytest config, docs skeleton, data-loading stub.
- **Found:** n/a
- **Open:** run `make setup` locally; then data audit (playbook step 1).

### 2026-11-14: CSV to Parquet conversion (8 of 9 files)
- **Done:** ran `bdb27.data.csv_to_parquet` on all 9 raw CSVs (raw untouched). 8 converted to `data/interim/`, row counts match raw line counts minus header; each took about 1 s or less (the 1 GB `game_tracking_2025` took 1.0 s, peak memory about 1.3 GB). Parquet is about 5-6x smaller for the big files. I deleted the truncated `player_play.parquet` the failed run left behind.
- **Found:** **`player_play.csv` failed**: `NA` appears in `pre_snap_home_team_win_probability` (loader inferred Float64 from the first 10k rows; `NA` is a missing-value marker). Also, `NA` is read as the literal string in all columns of `combine_results` (forty, vertical, broad_jump, three_cone, short_shuttle, ten_yd_split, bench_reps, two ngs scores) and `players` (draft_round, draft_pick_within_round, draft_overall_pick), so they are String, not numeric. Timestamps (`time`) and `birth_date` are String, not Datetime. Not fixed, on instruction.
- **Open:** decide how to treat `NA` (add `null_values=["NA"]` in the loader) and whether to parse dates; then re-run `player_play`. Needs a note in `docs/decisions/`. Then the data audit.

### 2026-11-14: Fix `NA` handling and re-run conversion (9 of 9)
- **Done:** Mike approved `null_values=["NA"]` (docs/decisions/0002). Added it to `csv_to_parquet` in `src/bdb27/data.py`; re-ran `convert_all(overwrite=True)`: all 9 CSVs converted in 2.6 s, `player_play.parquet` now exists (314,197 rows, 64 cols). Row counts of the other 8 are unchanged. pytest, ruff check and ruff format pass. Raw files untouched.
- **Found:** the cause of the failure was `NA` text in `pre_snap_home_team_win_probability` (first `NA` at row 24,107, past the 10,000-row type guess). `NA` columns in `combine_results` and `players` are now numeric. `game_tracking.event` is now null for about 93% of frames.
- **Open:** `player_play.rush_yards` is still String with the 10,000-row guess (full-file guess gives Int64); `time` and `birth_date` are still String. Both need a decision note. Then the data audit.

- **Update (same day):** Mike also approved the full-file type guess. `csv_to_parquet` now uses `infer_schema_length=None`; re-ran all 9 (37.4 s total, versus 2.6 s before). `player_play.rush_yards` is now Int64. 
- **Update 2 (same day):** Mike approved date parsing. Added `try_parse_dates=True`; only `time` (4 tracking files) becomes Datetime and `players.birth_date` becomes Date; `game_clock` stays text. Checked: parsed `time` round-trips exactly to the raw text (milliseconds kept), no null times, frames 100 ms apart, `birth_date` has no nulls. Re-ran all 9 (133.7 s total; parsing makes the run slower, and it only needs to run once). Row counts unchanged.
- **Open:** data audit (playbook step 1). Branch and PR for these changes are with the facilitator.

### 2026-11-15: Data audit (playbook step 1)
- **Done:** profiled all 9 Parquet files with polars; wrote `docs/research/data-audit.md` (6 questions, surprises, open questions, one-page summary). New code: `src/bdb27/audit.py` (all tables, `python -m bdb27.audit`) and `src/bdb27/audit_figures.py` (2 figures in `reports/figures/`). Work is on branch `research/data-audit`, not committed. No topic proposed.
- **Found:** only 510 Combine players (classes 2023-25) exist, and game tracking contains **only those players** (no opponents, teammates or ball). IDs link perfectly (0 orphans; 13 players never played, confirmed by the NFL career file). Only the 40-yard dash has broad coverage (418 sensor traces, 82%); 3-cone/shuttle/bench missing for 60-65%. 109 players (21%) have no regular-season snap; median rookie has 102. WR/TE rows are pass plays only; DBs in coverage have no outcome column. Combine `dis` disagrees with `s` and positions (game-file `dis` is fine). Sensor 40 times correlate 0.91 with official but run 0.36 s slower. 8% of career snaps not in the data.
- **Open:** how the 510 were selected; definitions of Combine `dis`, `blitzing` and the 40 sensor clock; whether OL/DB drill traces include a sprint phase; how many very short 3-cone/shuttle traces exist. Next: playbook step 2 (literature) or whatever Mike redirects to. Branch, commit and PR are with Mike.

### 2026-11-15: One play, one player walk-through and data guide
- **Done:** new branch `research/data-guide` (from merged main). Added `src/bdb27/walkthrough.py` (`uv run python -m bdb27.walkthrough`): follows Brian Thomas Jr. (WR, 2024 R1, `nfl_id` 57144) and his 85-yard TD (game 2024100604, play 1380) through all 9 tables and draws `reports/figures/walkthrough_thomas.png` (Combine 40 speed, in-game speed with events, field map of the four tracked players). Wrote `docs/research/data-guide.md` (plain-English tour of tables, keys, columns). Tests for the helpers in `tests/test_walkthrough.py`. No topic proposed; no modelling choice made.
- **Found:** (1) **Correction to the audit:** opponents are in the game data when they are also among the 510: 59% of the 114,954 plays have a tracked player on each team, 74% have 2+ tracked (26% exactly one). Never the ball, never all 22. (2) 27 `player_play` columns are identical for every player on the snap (play-level); the rest are filled only for the role they describe. `expected_points_added` is from the offense's view on every row (defenders need a sign flip); `yards_gained` is the play's result, `rec_yards` the receiver's. (3) **Sensor-40 gap (corrected later the same day):** my first check (first-frame speed) wrongly suggested lead-in did not matter. The coordinator's notes (host answers, Kaggle threads) pointed to the host's rule of starting the clock at the first frame above 1 yd/s; `src/bdb27/forty_check.py` shows that re-timing cuts the mean gap from +0.32 s (n=381 players) to +0.17 s (n=355), lifts the correlation with official time from 0.913 to 0.943, and shrinks the year drift (2023/24/25: +0.27/+0.33/+0.35 s to +0.13/+0.19/+0.19). 222 of 793 traces (28%) stop short of 40 yd from the new start and are dropped. It matches another participant's published result (median +0.17 s, 355 players). Thomas's gap with the first-frame start is +0.08 s. (4) One example only: his in-game top speed on that play was 22.2 mph vs 23.6 mph in his Combine 40.
- **Open:** the remaining +0.17 s and year drift in the sensor 40, and what the 222 dropped traces look like; Combine and game files share one coordinate system (host), so wording in the guide was fixed; the next looks Mike picks from the menu in the thread. Branch not yet pushed or PR'd (Mike asks).

### 2026-11-16: Look A, Combine drill traces by position
- **Done:** `src/bdb27/drill_figures.py` (`uv run python -m bdb27.drill_figures`): two figures (`drill_paths_by_position.png`, `drill_speed_by_position.png`; 4 positions x 3 drills, all players in grey, a deterministic "typical" trace in colour), median top speeds per drill, a speed-phase check of the OL wave and DB W-drill, and a count of very short 3-cone and shuttle traces. Data guide section 5 added; the seasons-per-player table added to section 3. Same branch `research/data-guide`.
- **Found:** (1) The end-of-drill sprint in OL and DB traces is part of the drill: host says the OL wave ends with a sprint from x = 45 to x = 30; data shows a fast phase from x 44.7 to 29.5 (median 15.9 yd, 2.5 s) at the end of all 120 OL-wave traces; the DB W-drill has the same shape (not described by the host). (2) Cue-paced drills (OL wave, mirror, DB W and box, DL four-bag) have a long coach-paced shuffle phase (OL wave median 15.3 s, sprint start anywhere from about 7 to 18 s), so total time is not an athlete measure there. (3) A drill name can hide two movements: DB back-pedal and 90-degree break (breaks to two sides), OL long pull right (42 of 93 end above y = 28, 51 below). (4) Very short traces are negligible: 3-cone 1 of 203 under 30 frames; shuttle 5 of 223. (5) Median top speeds (yd/s): WR go 10.1, WR slant 8.3, DB back-pedal/break 8.1, DL pass rush 7.7, OL pull 7.0. (6) Players are tracked in every season from their draft year on (2023 class: 123 of 158 in all 3 seasons; 2024: 156 of 175 in both).
- **Open:** which drills could support a per-player measure (needs segmenting by phase and direction); whether early-phase speed in cue-paced drills carries any athlete signal; what the in-game side looks like (look C). No topic proposed; no modelling choice made.

### 2026-11-20: Look B, the `player_play` outcome columns
- **Done:** `src/bdb27/outcome_columns.py` (`uv run python -m bdb27.outcome_columns`): fill rates by position group (all regular-season rows and dropback-only), value summaries, route and coverage label counts. Data guide section 6 is the role-by-role cheat sheet. Branch `research/data-guide`.
- **Found:** (1) "Empty" means three things: False when nothing happened (`target`, `blitzing`), empty unless the event happened (tackle credit, `rec_yards`, `time_to_pressure`), empty because the role does not apply (OL pass-block columns are empty on runs: 56.2% of all OL rows, 93.4% of OL dropbacks). (2) `tackle`/`assist` are filled only on credit (DL 6.6%, DB 8.7% of rows). (3) `quick_pressure` is True exactly when `time_to_pressure` <= 2.4 s (False from 2.5 s). (4) DB `cushion` is filled even without a coverage assignment and equals the receiver's in 28% of same-play WR/TE-DB pairs: likely the gap to the covered receiver (not confirmed). (5) `NO_ASSIGNMENT` is almost all DL pass rushers; 1,890 DL rows have real zone assignments. (6) No run-block outcomes for OL; no coverage outcome for DBs.
- **Open:** definitions for `peak_pressure_probability_allowed`, `dropback_duration`, `extended_sack_allowed`, `pass_rushers_encountered`, `expected_yards_after_catch` are plain readings only (no host answer in the notes). DB cushion not confirmed.
