# Literature for the OL red-flag project

**Date:** 2026-12-06. Only sources I opened are described as "read". Anything cited from memory or only seen as a title is
labelled. Broader Combine literature and the full reading notes are in the project files (`bdb2027/literature-review-combine-movement.md`).

## What is known about OL Combine tests and NFL outcomes

1. **Cook (2019).** *The Relationship Between the NFL Scouting Combine and Game Performance Over a Five Year Period.* MS thesis,
   Georgia Southern University. [PDF](https://digitalcommons.georgiasouthern.edu/cgi/viewcontent.cgi?article=3054&context=etd). **Read.**
   1,537 Combine players, 2013-2017; outcome = average snaps per game by season. **OL:** overall Combine z-score correlates weakly with
   snaps (Spearman 0.15, 0.27, 0.19 in years 1-3; nothing significant in years 4-5). In regression the pro-agility shuttle was the only
   significant test (faster = more snaps) and the model explained about 5% of variance (adjusted R² 0.053). Limits the author states: public
   third-party data, only 53.5% completed all six tests, many correlations tested, snaps measure quantity not quality, position drills not
   public. *Use:* the closest precedent for our baseline, and the proof that stopwatch times are a low bar. The title and sample years match
   source 3 in the project's earlier review (J Strength Cond Res 2020, 34(9):2492-2499, authors unverified there); I think this is the thesis
   version of that paper but have not confirmed it.
2. **Ryan et al. (2026).** *Relationship Between the NFL Combine Measurables and Playing Time in the 2024 NFL Rookie Class.* The Sport Journal.
   [Page](https://thesportjournal.org/article/relationship-between-the-national-football-league-nfl-combine-measurables-and-playing-time-in-the-2024-nfl-rookie-class/).
   **Read in the earlier review (not re-read today).** OL n = 70; performance composite vs first-year snaps r = 0.33 for OL; only 8% of players
   completed all seven events. Lower-tier journal. *Use:* an upper-end effect size for OL; it sits at the edge of what our sample can detect.
3. **Asprey et al. (2020).** *A 10-year Evaluation of the NFL Combine. Do Combine Results Correlate with Career Longevity for NFL Offensive
   players?* [ResearchGate](https://www.researchgate.net/publication/345194467_A_10-year_Evaluation_of_the_NFL_Combine_Do_Combine_Results_Correlate_with_Career_Longevity_for_NFL_Offensive_players).
   **Title found in search; the page would not load, so findings are unread. Year and first author are from the search listing and not
   verified.** Worth reading before the writeup: it is the closest published work on OL and a "stays on the roster" outcome.
4. **Vincent, Blissmer & Hatfield (2019)**, *J Strength Cond Res* 33(1):104-111, and **Kuzmits & Adams (2008)**, *J Strength Cond Res*
   22(6):1721-1727. Neither covers OL (QB/RB/WR/LB/DE/DT and QB/RB/WR). They show the general result: modest, position-specific links.
   Details in the earlier review.

## Precedents for "performance vs expectation" and for OL pass protection

5. **Leonard, Ross, Maharana & Mehta (2023).** *In the Trenches: Quantifying Performance vs Expectation for NFL Offensive and Defensive
   Linemen*, Big Data Bowl 2023 student project (not peer reviewed).
   [Samford Sports Analytics](https://www.samford.edu/sports-analytics/fans/2023/In-the-Trenches-Quantifying-Performance-vs-Expectation-for-NFL-Offensive-and-Defensive-Linemen).
   **Read.** Expected performance from Combine and physical traits plus tracking speed measures; actual performance from a team-EPA-based
   stand-in; "SCRT" = actual minus predicted. Uses **PFF** data, which we will not. *Use:* shows judges have seen "expectation from physical
   traits"; ours differs by defining expectation from **draft slot** (what teams paid for) and testing *movement* traits, with a validated bar.
6. **Pipping-Gamón, Gebauer, Lee, Watts & Wyner (2026).** *Opponent-Adjusted Evaluation of NFL Pass Protection and Pass Rush.*
   [arXiv:2604.01491](https://arxiv.org/abs/2604.01491). **Read (abstract-level).** Bradley-Terry and multinomial models on 2021 Hudl tracking;
   blocker and rusher strengths estimated jointly; evaluated on held-out weeks with bootstrap intervals. *Use:* the template for adjusting a
   blocker's result for the rusher he faced, relevant to our ~11k engaged OL-DL pairs (a bonus layer, not the core).
7. **Brown (2008)**, *Annals of Applied Statistics* 2(1):113-152, and **Efron & Morris (1977)**, *Scientific American* 236(5):119-127.
   Shrinkage of small-sample rates toward the group mean (already in the earlier review). *Use:* for pressure-allowed rates on few snaps.

## Methods citations (from memory, **verify before the writeup**)

- Koenker & Bassett (1978), "Regression Quantiles", *Econometrica* 46(1):33-50. Quantile regression (the "range at each pick" and the
  floor-versus-ceiling test).
- Peduzzi et al. (1996), *J Clin Epidemiol* 49(12):1373-1379, about 10 events per variable for logistic models, and Riley et al. (2020),
  *BMJ* 368:m441, on sample size for prediction models. Used for the power discussion.

## Public, non-academic comparator

- **Relative Athletic Score (RAS)**, Kent Lee Platte: a single 0-10 athleticism number from Combine and pro-day results, widely quoted for OL
  (e.g. [Steelers Depot OL RAS tables](https://steelersdepot.com/2024/04/2024-draft-iol-prospects-relative-athletic-scores-ras-combine-edition)).
  Not peer reviewed and I did not read the method; mention only as the popular baseline a GM already knows (stopwatch-and-size composite).

## Gaps (what we can honestly claim as new)

- I found **no published work that uses 10 Hz Combine drill tracking** for OL, and none that frames the question as a **floor**
  ("who falls below what his slot implies") with a draft-slot-calibrated bar. That is a gap in what I could find, not proof nobody has done it.
- OL literature is thin and mostly thesis- or low-tier-journal level; effect sizes are small (r about 0.15-0.33).
