# Project plan: OL movement red flags

**Status:** draft for Mike, 2026-12-06. Direction chosen by Mike in the project chat (OL first; red-flag/floor framing; success judged against draft slot).
**Nothing below is a final modelling choice.** Method decisions are in `docs/decisions/` (0003, 0004 proposed; 0005 still to be drafted). Deadline: **Jan 6, 2027, 11:59 PM UTC**.

## 1. The question

> **Which Combine movement traits warn that an offensive lineman will underperform where he was drafted, beyond what his draft pick, size and
> stopwatch times already tell us?**

Two things make it different from "does the Combine predict success" (which the literature answers with "barely"; OL correlations around 0.15 to 0.33, `docs/research/ol-literature.md`):

1. **Success is relative to the slot.** A 7th-round OL who starts is a hit; a 1st-rounder who barely plays is a miss. We measure against what players taken at that pick usually become.
2. **We look for floors, not stars.** Hypothesis: movement is *necessary but not sufficient*. Bad movement traits should flag misses better than good traits flag hits. That is testable (section 5).

**Why a GM cares:** a team that already has a pick, size and 40 time wants to know if the movement drills add a warning the other numbers miss. A flag that moves the miss rate from, say, one in three to one in two would matter; one that does nothing is also worth knowing.

## 2. Hypotheses (written before looking at results)

- **H1 (value added):** adding the movement traits improves the prediction of "missed his slot" over a baseline of pick, size and stopwatch times.
- **H2 (asymmetry, the "cross off the bad ones" idea):** the traits move the *low end* of a player's outcome range more than the *high end*.
- **H0 (null):** neither. **This is a legitimate, reportable result** (project rule 10). The sample (89 drafted OL) can detect a correlation of about 0.29 at best (`nflverse-feasibility.md`, section 6).

## 3. Data (what we have for OL)

| Source | What | OL coverage |
|---|---|---|
| Combine sensor traces (10 Hz x/y/speed) | 40-yd dash; OL drills: 5-yard wave, pass-pro mirror, pass-rush drop, screen, three pull drills | 121 OL; 40: 95; wave/drop/screen/fold-block: 119-121; 3-cone/shuttle only 48/54. No video, **no cue timing** for OL drills |
| Combine results (stopwatch and body) | 40, 10-yd split, vertical, broad jump, bench, 3-cone, shuttle; height, weight, arm length, hand size, wingspan | arm length 121; 40: 95; vertical 100; 3-cone 61; bench 53 |
| Career file | snaps, games, starts, Pro Bowl, All-Pro (regular season for OL) | 121 |
| Game tracking (10 Hz, every snap, 2023-25) | positions, speed, direction | 121 OL, run and pass |
| `player_play` outcomes | pressure/sack allowed, time to pressure, rushers faced, on about 93% of dropbacks, against **any** opponent. **No run-block outcome** | 121 OL |
| Draft info | round, pick | 89 drafted, **32 undrafted** |
| **New, public (nflverse)** | draft picks, PFR snap counts 2013+, Combine results since 2000 | joins 121/121 on `nfl_id` |

**What the game tracking is for.** (1) Pressure and sack allowed give a *quality* outcome beyond playing time (one piece, not the headline). (2) The roughly 11,000
"engaged" OL-DL pairs (both players in our cohort) allow an opponent adjustment: a pressure against a top rusher counts less against the blocker. That is a bonus layer. It is **not** needed for the
core question, because the core outcome and the historical bar use snaps, which every OL has. The earlier statement that pressure is "charged to the whole line" was wrong; it is individual.

**The cohort is not every OL.** It is Combine participants with at least 6 tracked attempts: 89 of the 139 OL drafted in 2023-25 (round 2: 94% covered, rounds 6-7: about 45%).
Conclusions are about that group.

## 4. Method, in order (each step has a baseline before anything fancier; rule 7)

**Layer 1: the bar (historical, public data).** For OL drafted 2013-2022 (n = 426), fit the distribution of snap share against draft pick with quantile regression
("what range does a pick-75 OL land in?"). **Check:** fit on 2013-2019, test on 2020-2022; the predicted 20th/50th/80th percentiles should contain about 20/50/80% of held-out players.
Handle 16 vs 17-game seasons by using snap *share*.
*To a GM:* "For every pick, here is the range of playing time linemen at that pick actually got."

**Layer 2: grade the cohort.** Each drafted cohort OL gets a percentile inside his pick's range, over the seasons he has (window-matched). Missed the slot = low percentile at three levels of conservatism:
strict (below 20%), moderate (33%), loose (50%), with the continuous percentile as the primary outcome (decision 0003). The bar's uncertainty is bootstrapped through. Pass-protection quality (pressure and
sack rates, shrunk toward the group mean for small samples) is a secondary outcome.
*To a GM:* "A miss is a player in the bottom third of his own slot's range."

**Layer 3: do movement traits add a warning?** Four traits chosen in advance (decision 0004): first-step burst, pass-set drop speed, lateral shuffle quickness, pull speed through the turn.
1. **Naive baseline:** everybody gets the base miss rate (about 1 in 3 by construction at the moderate line).
2. **Simple baseline:** miss rate from pick, weight, height, arm length and available stopwatch times (40, 10-yd split, vertical, broad jump; 3-cone and shuttle with a missing-data indicator). Regularized logistic regression.
3. **Plus traits:** same model with the four traits (and a pre-fixed "worst 20% at any trait" flag for the GM-facing list).
4. **Only if it earns its place:** nothing fancier is planned. With about 20 to 40 events, boosted trees would be fitting noise. A Bayesian version of the regularized model (priors instead of a penalty) is the one advanced option that is explainable ("we assume most traits do nothing until the data says otherwise").

**H2 test:** quantile regression of the outcome percentile on each trait at the 10th, 20th, 50th, 80th, 90th percentile (Koenker and Bassett, 1978). If the trait's slope is steep at the bottom and flat at the top, movement is a floor, not a ceiling. Bootstrap intervals on the difference.

**Validation (rules 8, 9; design still to decide, section 8):** repeated cross-validation, with a sealed set of whole players opened once; calibration plot; bootstrap intervals for every headline number; leave-one-draft-class-out as a stability check;
the strict/moderate/loose table; permutation importance with the caveat that traits are correlated (and with body size).

## 5. What the writeup and notebook will show (budget: fewer than 10 figures or tables, 2,000 words)

| # | Figure or table | Message |
|---|---|---|
| 1 | The bar: snaps against pick with 20-80% bands, cohort players as dots | "Here is what each slot usually becomes, and where our linemen landed" |
| 2 | How a miss is defined (worked example at three pick positions) | the slot-relative definition, in one picture |
| 3 | Cohort and coverage table (121 OL, 89 drafted, drills, missingness) | honest scope |
| 4 | Trait gallery: small multiples of real traces annotated with each trait | the **visualization** centrepiece; interactive in the notebook (Plotly) if the Kaggle rules allow it |
| 5 | Baseline vs plus-traits: change in prediction quality with intervals | H1 |
| 6 | Quantile-slope plot across the outcome range | H2 (floor vs ceiling) |
| 7 | Calibration of the red-flag probabilities | can the number be trusted |
| 8 | GM red-flag table: "bottom 20% at any trait: X% missed vs Y% for the rest", with intervals, by conservatism level | the product |
| 9 | Sensitivity: strict/moderate/loose, window, drafted-only | robustness; also where a null shows |

Judging fit: Football (30) from the slot-relative framing and OL-specific traits; Data Science (30) from baselines, window-matched bar, validation, intervals, honest nulls; Writeup (20) from one plain question;
Visualization (20) from figures 1, 4, 8. Reusable code lives in `src/bdb27/`; figures are generated from code only.

## 6. Feasibility: what we checked and what is still missing

| Item | Status |
|---|---|
| Public data for the bar | **Done.** nflverse snap counts 2013+ and draft picks; joins 121/121; matches competition snaps (`nflverse-feasibility.md`) |
| Allowed by the rules | **Yes**, Rule 2.6 and host comment (thread 747108). No PFF |
| Definition of a miss | **Drafted** (0003), needs Mike |
| The trait list | **Drafted** (0004), needs Mike, plus a look at about 10 traces per drill |
| Enough misses to detect anything | **Borderline.** 6-10 at the strict line, 15-36 at moderate/loose. Plan: continuous outcome primary, short trait list |
| Literature | **Done** (`ol-literature.md`); Asprey et al. (OL longevity) still to be read |
| 17-game seasons, snap share | to build (small) |
| Undrafted OL (32 of 121) | decision 0003, sub-choice E |
| Opportunity is not talent (stacked lines, injuries) | open threat; consider a depth-chart control later |
| Public Kaggle notebook without internet | **To verify:** may need the nflverse extracts as a public Kaggle Dataset; check nflverse/PFR terms |
| Trace quality: two spellings of the mirror drill, multiple attempts, phase segmentation | to build and test |

## 7. Risks and what we do about them

1. **Null result.** Most likely single outcome given the literature. Mitigation: it is still the first public test of 10 Hz OL drill traces against a slot-relative outcome; report intervals and say plainly what the data can and cannot exclude.
2. **Too few misses.** Continuous percentile as primary; four traits at most; 0003 recommends moderate as the headline line.
3. **Selection.** Cohort is Combine participants with enough tracked attempts, skewed to early rounds. State it; compare cohort vs all drafted OL on pick.
4. **Snaps measure opportunity as well as talent.** State it; use pass-pro quality as a second view; consider team-context controls if time allows.
5. **Time.** About 5 hours a week, 4 weeks plus 3 days. Scope order if we slip: (must) bar, percentile outcome, baselines, T1 and T2; (should) T3, T4, H2; (could) engaged-pair adjustment, interactive trait gallery.

## 8. Decisions Mike still has to make

- **0003:** the definition of a miss (sub-choices A to E).
- **0004:** the traits and how to combine them.
- **0005 (not yet written): validation design.** Options: (a) seal the 2025 class (28 drafted OL, one season) as the untouched holdout, (b) seal a random fifth of whole players,
  (c) no sealed set, nested cross-validation only (breaks project rule 8 unless justified). The sample is so small that any sealed set mostly serves as a sanity check, not a power test; I would write this note once 0003 and 0004 are settled.

## 9. Weekly milestones (about 5 hours each)

| Week | Dates | Finish line (one visible thing) |
|---|---|---|
| 1 | Dec 7-13 | Decisions 0003/0004/0005 settled. The bar built and validated; **figure 1**; cohort percentiles and the strict/moderate/loose counts |
| 2 | Dec 14-20 | Traits extracted for T1 and T2 (plus T3/T4 if the traces check out), reliability numbers. **Naive + simple baseline + first model with traits, end to end** (this replaces the missed Dec 6 "working baseline" milestone) |
| 3 | Dec 21-27 | Final model, H2 quantile test, calibration, sensitivity table, pass-pro secondary outcome. Open the sealed set once. Figures 5-9 drafts |
| 4 | Dec 28-Jan 3 | Writeup draft (2,000 words), figure polish, public notebook runs top to bottom on Kaggle |
| Buffer | Jan 4-6 | Fixes only; **submit by Jan 5** to leave a day of margin |

Milestone check-ins: end of each week, one message with the finish line met or missed and the next small step.
