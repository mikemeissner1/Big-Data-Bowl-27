# Decision 0004: Which movement traits to test for OL, and how to combine them

- **Date:** 2026-12-06
- **Status:** proposed (draft for Mike; nothing here is final until he fills in the last section)

## Question
From the 10 Hz Combine traces, which **3 to 5 movement traits** do we commit to **before looking at any outcome**, and how do we turn them into a
red-flag? Fixing the list up front is what stops us fishing through dozens of possible measures and reporting the lucky one.

## What the traces give us (121 cohort OL; counts are players, drafted OL in brackets; checked in the Parquet files, 2026-12-06)
| Drill (as named in the data) | Players | Typical trace | Notes |
|---|---|---|---|
| `FORTY_YARD_DASH` (sensor) | 95 (71) | 5.6 s, peak 9.4 yd/s | 1-2 traces per player; only the first 2 s needed for burst. Re-timing from motion onset drops the traces that stop short of 40 yd, but burst needs none of that |
| `PASS_RUSH_DROP` | 120 | 4.4 s, about 10 yd downfield, peak 6.1 yd/s | **two attempts per player** (one per hash) |
| `FIVE_YARD_WAVE_DRILL_SLIDE_AND_SHUFFLE` | 120 (88) | 15.4 s, shuffle then an end sprint | cue-paced; no cue timing exists |
| `PASS_PRO_MIRROR_DRILL` / `PASS_PRO-MIRROR_DRILL` | 121 (37 + 84) | 8.4-8.9 s | **same drill, two spellings: 2023 vs 2024-25.** Must be merged. Cue-paced |
| `OL_PULL_DRILL_FOLD_BLOCK_RIGHT` | 119 | 3.8 s, peak 7.1 yd/s | run-it drill, includes a turn |
| `OL_PULL_DRILL_LONG_PULL_RIGHT` / `..._DEEP_SHORT_PULL_LEFT` | 93 / 98 | 5.0 s / 4.4 s | run-it; peak 7.0 / 8.0 yd/s |
| `SCREEN_DRILL` | 119 | 6.7 s, peak 7.0 yd/s | change of direction, 10 yd wide |
| `THREE_CONE_DRILL` / `SHORT_SHUTTLE` | 48 / 54 | 8.1 s / 5.2 s | **coverage under 45%; not usable as a primary trait** |

Competition docs give no video and no written description of what each OL drill asks for, so **before approving, we view 10 or so traces per candidate
drill and confirm the movement is what the name suggests.** Game-speed context: OL median in-game speed is 3.2 yd/s and Combine top speed barely relates
to it (r = 0.14, interval -0.12 to 0.39), so **straight-line top speed is a weak football rationale for OL.**

## Candidate traits
| # | Trait (plain words) | How measured | Football reason | Risk | Players |
|---|---|---|---|---|---|
| T1 | **First-step burst** | speed at 1.0 s and 1.5 s after motion onset in the sensor 40 (onset = first frame above 1 yd/s, the host rule) | getting off the ball, reaching blocks | overlaps with the stopwatch 10-yd split (96 players have it), so the test is whether the trace adds anything | 95 |
| T2 | **Pass-set drop speed** | best of the two attempts (or the mean) of peak backward speed over the first 5 yd of `PASS_RUSH_DROP` | getting depth to meet an edge rusher | the exact movement is unconfirmed | 120 |
| T3 | **Lateral shuffle quickness** | peak sideways speed (the y component) during the shuffle phase of the wave or mirror drill | mirroring inside moves and counters | cue-paced: coach timing mixes reaction with speed; use only if it passes the reliability gate | 120 |
| T4 | **Pull speed through the turn** | speed kept after the direction change in `FOLD_BLOCK_RIGHT` (best coverage) | getting to the second level; run game (our snap outcome includes run snaps even though pass-pro grades do not) | needs the turn located in each trace; pulling is partly scheme-specific | 119 |
| T5 | End-sprint top speed of the wave drill | peak speed in the final sprint | none strong for OL | clean to measure but weak football reason; **exploratory only** | 120 |
| T6 | Change of direction from the 3-cone and shuttle | traces | Mike's interest | coverage under 45%, not at random | about 50 |
| T7 | Braking / stopping | none | would matter for blocking | `a` is a magnitude only (host) and `dis` is unreliable, so no clean deceleration signal | not measurable |

## Rules for a trait to be included (proposed)
1. Chosen and written here **before** the outcome percentiles are joined to the traces.
2. **Coverage of at least 75% of cohort OL.**
3. **Reliability reported.** Where a player has two attempts (T1 sensor 40, T2), report the agreement between attempts (ICC); include only if at least 0.5.
   Single-attempt drills have no such check, so for T3 and T4 we also report a within-trace sanity check (does the number change a lot if the phase is cut a little differently?).
4. **Body size is handled explicitly.** Heavier linemen are slower in every drill (the data checkpoint shows body size drives drills). The baseline model includes weight,
   height and arm length, so a trait only gets credit for what it adds **beyond size, pick and stopwatch times**.
5. Report **all** tested traits, including ones that do nothing.

## Sub-choice: how to combine the traits
1. **Separate traits in one regularized model** (ridge logistic regression, plus a continuous version). Uses the data fully; can say which trait matters.
2. **One pre-defined "weakest-link" flag:** a player is flagged if **any** trait is in the worst 20% of OL (size-adjusted). Matches the "floor" idea (bad at any one of them is the red flag) and gives a GM-readable list.
3. **Average score** (mean of the z-scores). Simple but hides a single glaring weakness, the opposite of the floor idea.

## Recommendation
- **Traits:** T1, T2, T3, T4 as the pre-specified four (T3 conditional on the reliability gate; if it fails, we run three and say why). T5 and T6 as clearly labelled exploratory. T7 dropped.
- **Combination:** option 1 for the prediction comparison (baseline vs plus traits), and option 2 as the GM-facing red-flag, whose cutoff (worst 20%) is fixed now. Option 3 only as a sensitivity check.
- **Primary hypothesis (one test, so no multiple-comparison problem):** the weakest-link flag identifies misses better than the baseline alone. The four separate traits are secondary, reported with Holm-adjusted intervals.
- **Sample-size warning:** moderate-threshold misses number about 15-36 (decision 0003), so we can afford **about two to four trait terms**, not twenty. That is a reason to keep the list short, not a reason to add traits.

How Mike would explain it to a GM: "We measured four things a lineman does in the drills, picked before we saw the results: how fast he gets out of his stance, how quickly he gets
depth in a pass set, how fast he slides sideways, and how much speed he keeps pulling around a turn. A red flag means he is in the bottom fifth at any of them, compared with
linemen his own size."

## Mike's decision
(Filled in by Mike: the final trait list, the combination rule, and any change to the 20% cutoff or the 0.5 reliability gate.)
