# Learning notes

One entry per method we use. Goal: understand it well enough to explain it to an NFL GM.

## Template

```
## Method name
- **What it is (plain English):**
- **Why we use it here:**
- **How to read the result:**
- **Watch out for:**
- **How to explain it to a GM:** (1-2 sentences, no jargon)
- **Source:**
```

## Entries

## Binomial standard error of a rate
- **What it is (plain English):** if a player has 250 chances and succeeds 8.4% of the time, pure luck alone would move that percentage by about `sqrt(p(1-p)/n)`, here 1.8 points.
- **Why we use it here:** to judge, before modelling, whether one player's measured rate (pressures allowed, targets per route) can be told apart from luck at realistic snap counts (data audit, section 6).
- **How to read the result:** compare it with how much players really differ. If the gap between a good and a bad player is smaller than the standard error, the rate cannot rank them.
- **Watch out for:** it assumes every snap is an independent coin flip. Opponents, teammates and game situation make real noise larger, so it is a lower bound.
- **How to explain it to a GM:** "How much would his number move if he played the same snaps again? Over 250 snaps, about two points on a pressure rate."
- **Source:** standard result for a proportion (any introductory statistics text).

## Agreement check between two measures of the same thing
- **What it is (plain English):** line up two measurements of the same quantity (sensor 40 time vs official 40 time) and report both the average gap (bias) and how well they move together (correlation).
- **Why we use it here:** to see whether the Combine sensor traces can be trusted as a faithful record of the published results (data audit, section 2).
- **How to read the result:** high correlation (0.91) with a consistent offset (+0.36 s) means the two rank athletes the same way but define the clock differently. A drifting offset (+0.30 to +0.41 s by year) means the definition is not constant.
- **Watch out for:** correlation hides bias, and bias hides drift. Report all three. My start rule was crude, so part of the offset is my method.
- **How to explain it to a GM:** "The sensor and the stopwatch agree on who is fastest, but the sensor clock starts earlier, by about a third of a second."
- **Source:** standard method-comparison practice (Bland and Altman, 1986, Lancet 327:307-310).


## Percentile within a pick's range (window-matched, mid-rank)
- **What it is (plain English):** instead of asking "did he beat the average player?", ask "where does he rank among players drafted near the same pick, over the same number of seasons?". Ties (many late-round players have exactly 0 snaps) get the middle of the tied block, so zero snaps is not automatically "worst".
- **Why we use it here:** it turns "success relative to draft slot" into one number per player that is comparable across picks (decision 0003).
- **How to read the result:** 0.50 is typical for his slot; 0.10 means worse than 90% of comparable players. If the bar is right, percentiles of players the bar never saw should be spread evenly from 0 to 1.
- **Watch out for:** the bar is estimated from a finite sample, so each percentile has its own uncertainty (bootstrap the bar). Era and season length change raw snaps, so use snap share.
- **How to explain it to a GM:** "Where did he land among linemen taken around the same spot?"
- **Source:** the probability-integral transform and mid-rank for ties are standard statistics; the specific use here is our design (not from a paper).

## Quantile regression
- **What it is (plain English):** ordinary regression predicts the average outcome; quantile regression predicts a chosen point of the range, such as the 20th or 80th percentile, so it describes the whole spread at each pick.
- **Why we use it here:** to build the "range at each pick" bar (layer 1) and to test whether a trait moves the floor more than the ceiling (H2).
- **How to read the result:** compare a trait's slope at the 10th percentile with its slope at the 90th. Steep at the bottom and flat at the top means "floor, not ceiling".
- **Watch out for:** quantile fits at the extremes are unstable with small samples, and curves for different quantiles can cross; zero-heavy outcomes (many players with 0 snaps) pile up at the lowest quantiles.
- **How to explain it to a GM:** "Not just what a typical pick-75 lineman gets, but the worst-case and best-case range."
- **Source:** Koenker and Bassett (1978), "Regression Quantiles", *Econometrica* 46(1):33-50 (cited from memory; verify).

## Events per variable and detectable effect size
- **What it is (plain English):** a yes/no model needs enough "yes" cases per input to be trustworthy; a common rule of thumb is about 10. For a continuous outcome, the smallest correlation you can reliably detect shrinks only slowly with sample size (about 0.29 at n = 89, 80% power).
- **Why we use it here:** with 6 to 36 misses depending on the threshold, it tells us how many traits we can afford and how to read a null.
- **How to read the result:** if the effect we could detect is as big as the effects in the literature (OL r = 0.15 to 0.33), a flat result means "inconclusive", not "no effect".
- **Watch out for:** the rule of thumb is crude; newer sample-size formulas for prediction models exist. Detectable correlation here uses Fisher z with a two-sided 5% test.
- **How to explain it to a GM:** "With about 90 linemen we can only see a fairly strong signal. A flat result tells us the signal is not big, not that it is zero."
- **Source:** Peduzzi et al. (1996), *J Clin Epidemiol* 49(12):1373-1379; Riley et al. (2020), *BMJ* 368:m441 (both from memory; verify).

## Test-retest reliability (ICC)
- **What it is (plain English):** if the same athlete does the same drill twice, how close are the two numbers compared with the differences between athletes? The intraclass correlation (ICC) puts that on a 0 to 1 scale.
- **Why we use it here:** a trait that changes a lot between two attempts cannot predict anything stable (decision 0004 gate).
- **How to read the result:** near 1 means the trait is a stable property of the player; below about 0.5 means mostly noise.
- **Watch out for:** only drills with two attempts (sensor 40, pass-rush drop) allow this check; there are several ICC versions, so state which one.
- **How to explain it to a GM:** "If he ran it again tomorrow, would we get the same number?"
- **Source:** Shrout and Fleiss (1979), *Psychological Bulletin* 86(2):420-428 (from memory; verify).
