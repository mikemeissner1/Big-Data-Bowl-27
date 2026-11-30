# Data checkpoint: what this data can and cannot support

**Date:** 2026-11-29 · **Built from:** `data-audit.md`, `data-guide.md` (looks A to D), the host answers in the project
notes. **No topic is proposed here.** This page lists the facts a topic has to live with, so topics can be judged
against them. Numbers are regular season unless stated; see the guide for how each was computed.

## 1. The data in five lines

- **510 Combine players** from three draft classes (2023-25), each with scalar Combine results and 10 Hz sensor traces.
  They were chosen by having 6 or more tracked Combine attempts (host), not as a census of the draft.
- **Game tracking covers only those players**, every season from their draft year on (2023 class up to 3 seasons, 2024 up
  to 2, 2025 one). No ball and no non-cohort players, but about **59% of plays have a tracked player on each team**.
- **`player_play` adds the NFL's role-specific outcomes**, with no run-block outcome for OL and no coverage outcome for DBs.
- **Positions available:** WR, TE, OL, DL, DB (no QB, essentially no RB, no LB group).
- **Quality is good:** 10 Hz with no gaps, 0.13% glitch plays, game speed `s` agrees with positions. The Combine `dis`
  column is unreliable (use `s` and x, y).

## 2. Feasibility map by position group (the numbers a topic is limited by)

| Group | Players | With a 40 trace | Players with 100+ opportunities (rookie year only) | Main game outcomes (events) | Combine speed vs game speed |
|---|---|---|---|---|---|
| WR | 107 | 94 | 63 (52) | targets 6,513 (18% of routes), receptions 4,098, separation, YAC, route type | **0.60** (0.42-0.74) |
| TE | 42 | 34 | 21 (16) | targets 1,325, receptions 941 | 0.39, interval spans 0 (n = 19) |
| OL | 121 | 95 | 66 (56) | pressure allowed 4,104 (8.4% of pass blocks), sack allowed 561 | 0.10-0.16, spans 0 |
| DL | 118 | 93 | 68 (47) | sacks 396 (13 players with 10+), unblocked pressures 243, tackles for loss 542, pressure timing on 5% of rows | 0.62, **0.21 with weight removed** |
| DB | 122 | 102 | 67 (57) | tackles 3,869; **no coverage outcome** | 0.33 on pass plays, about 0 on runs |

"Opportunities" = routes (WR/TE), pass blocks (OL), pass rushes (DL), coverage snaps (DB). The effective sample is
**players, about 20-70 per group**, not snaps.

## 3. What the data supports

- **Within-position studies** with a Combine measure on one side and a game outcome or movement measure on the other.
- **OL-DL geometry:** blocking pairs are identifiable from positions (10,987 engaged pairs, 1,473 distinct pairs;
  engaged and DL pressure means the OL is charged 62% of the time vs 3.3% without pressure).
- **WR route work:** route type, separation and YAC from the NFL columns plus a tracked path; **6,527 plausible
  WR/TE-DB pairs** (109 receivers, 86 DBs) where we can also recompute separation from positions.
- **Position-drill traces** (about 100-120 players each for WR, DB, DL and OL) once segmented by phase and direction.
- **Game movement measures from tracking** (speed, acceleration magnitude, paths between the snap and the end of play).

## 4. What it does not support, or only with strong caveats

- **Rare events per player:** at 250 snaps the noise on a 1.4% sack rate is about half the rate. Sacks, tackles for
  loss and fumbles are not usable as individual rates.
- **Anything pooled across positions** without standardizing within group: body size dominates (40 time vs weight 0.87).
- **"Combine predicts performance" without controlling draft slot:** draft pick explains rookie snaps (Spearman -0.74).
- **Rookie-only samples** roughly halve every group.
- **Run-block grading, DB coverage outcomes, QB/RB/LB:** not in the data.
- **Whole-drill times for the coach-paced drills** (OL wave and mirror, DB W and box, DL four-bag): the pace is partly
  the coach's. Only the end sprint and the run-it drills are clean.
- **`ngs_*` scores as inputs:** composites that include draft expectation, and they double-count the drills.
- **Braking and deceleration:** `a` is a magnitude only.
- **Agility from the 3-cone or shuttle:** present for only 35-40% of players, not at random.

## 5. Traps to remember

Join on `nfl_id`, never name. Use `s` not Combine `dis`. Re-time the sensor 40 from motion onset (gap to official falls
from +0.32 s to +0.17 s). One drill name can hide two movements. `expected_points_added` is the offense's view on every
row. Empty `player_play` cells mean three different things. A tracked pair is not necessarily a matchup (about 22% of
WR/TE-DB pairs are).

## 6. Still open

Sensor-40 year drift and the 28% of traces dropped by the re-time; whether the cushion-linked rule is truly the NFL's
coverage pair; definitions of five `player_play` columns; why 8% of career snaps are missing (WR/TE run plays are the
leading candidate); per-player matchup sample sizes.

## 7. What a topic has to satisfy (a checklist, not a recommendation)

1. **One position group**, standardized within group.
2. **Enough players** (aim for 40+ with 100+ opportunities; the holdout must be whole players).
3. **An outcome or measure with enough signal per player**, or one that can be aggregated.
4. **A plan for draft slot and opportunity** (control, stratify, or choose a design where it does not matter).
5. **A Combine input with coverage**: the 40 (82% of players), position drills (about 100-120 per group, needs
   segmenting), or scalars; not the 3-cone or shuttle alone.
6. **A baseline and a likely honest null:** the guide's WR result (0.60) and the weak links elsewhere show a flat
   result is plausible, so the design needs to be worth reporting either way.
