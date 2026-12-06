# Decision 0003: How to define "missed the slot" for an offensive lineman

- **Date:** 2026-12-06
- **Status:** proposed (draft for Mike; nothing here is final until he fills in the last section)

## Question
For each drafted OL in our Combine cohort, how do we decide that he **underperformed where he was drafted**? The definition is the
target of the whole project, so it has to survive a skeptical GM. Four sub-choices: what we measure (outcome), over what time window,
compared with what (the bar), and where we draw the line (conservative vs loose).

Evidence base: `docs/research/nflverse-feasibility.md` (all numbers below come from `src/bdb27/nflverse_feasibility.py`).

## Sub-choice A: the outcome measure
1. **Offensive snap share** (his offensive snaps divided by his team's offensive snaps, regular season, from PFR snap counts). Same source and
   definition as the competition's career file (correlation 1.0000, 98% within 5 snaps for our 121 OL). Available for every historical OL from 2013.
2. **Snap share plus starts** (a start = a game with at least half the team's offensive snaps; our own proxy). Probably tracks snaps closely for OL (not tested), so it adds a second number more than new information.
3. **Approximate Value (PFR).** Only career totals are public, no per-season values, and it is a constructed estimate. Rejected.
4. **Pass-protection quality** (pressure and sack allowed, shrunk for small samples). Exists only for our cohort (about 93% of pass blocks), so it has
   **no historical bar** and cannot define "missed his slot" on its own. Mike's guidance: one piece, not the headline.
5. **Contract value (OverTheCap).** Rookie-deal players have no market value yet. Rejected for the cohort.

## Sub-choice B: the time window
| Window | Players (drafted cohort OL) | Pros | Cons |
|---|---|---|---|
| Year 1 only | 89 | most players; all three classes | heavily affected by depth chart and injuries |
| Year 2 only | 61 (classes 2023, 2024) | more signal about the player | one fewer class; lowest power |
| **Window-matched:** each player over the seasons he has (1, 2 or 3), compared with historical players at similar picks over the **same number of seasons** | 89 | uses everyone; no mixing of unlike windows in the bar | noisier for the 2025 class (one season) |

## Sub-choice C: the bar (expected outcome at his pick)
Fit, on 2013-2022 drafted OL, the distribution of the outcome as a function of pick (**quantile regression** or a local weighted version, as in the
prototype). Each player gets a **percentile within his pick's range**: 0.50 = typical for that slot, 0.10 = worse than 90% of OL taken near him. Check it on
held-out classes (fit 2013-2019, test 2020-2022) before trusting it. Ties at zero snaps use the **mid-rank**, so a 7th-rounder with 0 snaps sits at about
the 27th percentile (about half of 7th-rounders get none), not at the bottom. That is the "a 7th-rounder needs very bad traits" idea built into the math.
The bar's own uncertainty is carried forward by bootstrapping the historical players.

## Sub-choice D: where the line is (Mike: depends how conservative a team wants to be)
| Label | Rule | Misses at year 1 (n = 89) | Misses at year 2 (n = 61) | Reading |
|---|---|---|---|---|
| Strict | percentile below 20% | 6 | 10 | clear busts; too few events to model |
| Moderate | below 33% | 20 | 21 | roughly the bottom third of what his slot usually gives |
| Loose | below 50% | 36 | 31 | below the typical outcome for his slot |

These are prototype counts with a placeholder bandwidth. **Primary analysis should use the continuous percentile** (no information thrown away),
with moderate as the headline yes/no and strict and loose reported as a sensitivity table, so results are shown to hold (or not) at every conservatism level.

## Sub-choice E: undrafted OL (32 of 121; 78% have zero snaps)
1. **Exclude from the slot analysis; describe separately** ("made it onto the field at all").
2. Give them an "undrafted pick" of about 260 and fold them in. The bar for UDFAs is not in the draft file and would need a separate build.

## Trade-offs
| | Snap share + window-matched percentile | Add pass-pro quality to the definition | Year-1-only snaps |
|---|---|---|---|
| Strength | uses all 89, has a validated historical bar, same measure as competition data | measures quality, not just playing time | simplest |
| Weakness | playing time reflects opportunity (a stacked line) as well as skill | no historical bar; defines "miss" with data only 2023-25 | noisy, ignores development |
| Easy to explain to a GM? | Yes: "he played less than similar-slot linemen usually do" | Moderately | Yes |

## Recommendation
- **A:** snap share (option 1). Report pass-protection quality as a **secondary outcome** and as a "played but struggled" check, not inside the definition.
- **B:** window-matched (third row). Year 2 only is the robustness check.
- **C:** quantile-based bar, validated on held-out classes, with mid-rank ties and a bootstrapped bar.
- **D:** continuous percentile as primary; moderate (below 33%) as the headline flag; strict and loose as sensitivity.
- **E:** option 1 (exclude, describe separately), because inventing a slot for UDFAs would add an assumption without evidence.

How Mike would explain it to a GM: "For every pick we know the range of playing time a lineman taken there usually gets. A miss is a player who lands
in the bottom third of his own slot's range, so a 1st-rounder who barely plays is a miss and a 7th-rounder who barely plays mostly is not."

Known limitation to state in the writeup: playing time mixes talent with opportunity, so a "miss" is "didn't earn the snaps his slot predicts", not
proof he was bad.

## Mike's decision
(Filled in by Mike: chosen option for A to E, and any conditions.)
