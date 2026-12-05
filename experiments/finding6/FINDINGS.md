# Finding 6 — Engagement Reliability (favorites rate at low visits): VERDICT

## Verdict (finding-level): CONFIRMED that the raw rate is noisy at low visits — but Bayesian smoothing as implemented is a NO-OP on dev (INCONCLUSIVE as a remedy)

- The noise is real: at **visits < 1000**, 152 non-breakouts have fav rate ≥ 0.06 vs
  only 6 breakouts (median fav BO 0.080 vs non-BO 0.046, AUC 0.788 — the AUC looks
  good only because the base rate is tiny). A raw rate of 0.15 on 300 visits is 47
  favorites; on 60 visits it is 9.
- The launch gate's precision at low visits is poor: among games passing
  active≤4 & fav≥0.06 & session≥12, at visits<1000 it is **4 BO vs 42 non-BO (9%)**;
  at 1000–5000 it is 5 vs 32 (14%). High fav rate at low visits is mostly a false signal.
- BUT the (1+fav) multiplier only spans ~1.04–1.16, so smoothing moves any prediction
  by at most a few percent, and the launch *score* (≥200k) also needs last-3 volume,
  so tiny-visits games almost never qualify on score alone. Smoothing therefore has
  almost nothing to act on in this design.

## Dev measurement (fav-rate separation, pooled p01–p12, eligible games)

| visits bucket | BO n | median fav BO | non-BO n | median fav non-BO | AUC | non-BO with fav ≥ 0.06 |
|---|---:|---:|---:|---:|---:|---:|
| < 1000 | 6 | 0.080 | 457 | 0.046 | 0.788 | **152** |
| 1000–5000 | 29 | 0.075 | 886 | 0.046 | 0.698 | 296 |
| 5000–25000 | 33 | 0.066 | 915 | 0.047 | 0.678 | 316 |

## Dev scores (eval_fast.py; baseline 13/13, 100/100, mean raw 0.7051)

| challenger | change | dev points | mean raw |
|---|---|---|---|
| `f6_bayes_a50.py` | fav_smooth=(fav+50·prior)/(visits+50), prior = snapshot median fav rate; replaces raw fav in multiplier AND launch gate/tier | 100/100 (13/13) | 0.7051 (identical) |
| `f6_bayes_a200.py` | same, α=200 | 100/100 (13/13) | 0.7051 (identical) |
| `f6_bayes_a1000.py` | same, α=1000 | 100/100 (13/13) | 0.7051 (identical) |

Per-case scores are identical to baseline for all three alphas — not a single pick
changes on dev.

## What smoothing *does* change on dev (`check.py`, p01–p12)

| variant | launch-gate qualifiers BO | launch-gate qualifiers non-BO | steady gate BO | steady gate non-BO | games with fav moved >0.01 |
|---|---:|---:|---:|---:|---:|
| raw (baseline) | 1 | 5 | 32 | 25 | 0 |
| α=50 | 1 | 5 | 32 | 25 | 29 |
| α=200 | 1 | 5 | 32 | 25 | 128 |
| α=1000 | 1 | **3** | 32 | 25 | 472 |

- α=1000 removes 2 false launch qualifiers and loses 0 BO qualifiers — directionally
  right, but neither removed game was ever picked, so the output is unchanged.
  Steady gate counts are identical at every α.
- Conclusion: smoothing is **harmless insurance**, not an evidenced improvement.
  It can only be justified as protection against a tiny-denominator launch in hidden
  data, which dev cannot confirm.

## Synthetic (`synthetic.py`, mechanism only)

- Game A (visits 60, favorites 12, raw fav 0.20) vs Game B (visits 5000, favorites 250,
  raw 0.05): α=200 leaves A passing the fav gate (0.082); α=1000 flips A to fail
  (0.056) while B is untouched. So only α≈1000 bites, and only for visits of order ~100.
  Neither synthetic game is picked under baseline or α=1000 (last-3 volume too small
  for the 200k launch score) — confirming the fav gate is rarely the binding constraint.

## Calibration caveat (required)

No "confidence" in this experiment is a calibrated probability. The launch score,
the prediction, and any smoothed fav rate are heuristic rank keys, **not**
probabilities of breakout — they were never fitted to labelled outcomes (and with
68 dev breakouts, fitting one would be overfitting). Do not present them as
probabilities in README or comments. The challenger files contain no probability
language.

## Per-challenger verdicts

| challenger | verdict |
|---|---|
| Bayes α=50 / 200 | **INCONCLUSIVE** — literally zero dev effect (identical output) |
| Bayes α=1000 | **INCONCLUSIVE** — zero dev output effect; only directional gate-population benefit (2 fewer false launch qualifiers, 0 BO lost). Cheapest harmless insurance of the three if the parent wants it; do not claim a score gain |

## Limits

13 cases; 1 qualifying launch BO total, so the "0 BO lost" claim rests on n=1.
The prior (snapshot median fav rate, ~0.045–0.05) is a within-snapshot empirical
choice, not a fitted prior.
