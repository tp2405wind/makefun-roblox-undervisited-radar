# Finding 3 — Exponential Growth Risk: VERDICT

## Verdict (finding-level): CONFIRMED that the baseline over-predicts — but the obvious remedy (damping) is REFUTED

- Baseline geometric forecast over-predicts the true 30-day outcome for steady-classified
  true breakouts: **median pred/outcome = 1.26, mean 1.39, 30/41 over-predict, 8/41 by >2×**
  (`forecast_check.py`, p01–p12, n=41 steady-classified true breakouts).
- BUT the forecast is not used as a point estimate — it feeds a **150k gate**. Any shrinkage
  that pulls true breakouts below the gate destroys recall, and that is exactly what
  damping does. The risk is real as calibration, but **not fixable by damping alone**
  without re-tuning the gate (not tested here; re-tuning the gate on 13 cases would be
  overfitting — see Limits).

## Dev scores (eval_fast.py; baseline 13/13, 100/100, mean raw 0.7051)

| challenger | change (forecast only) | dev points | mean raw | per-case notes |
|---|---|---|---|---|
| `f3a_damped_phi090.py` | growth × 0.90^(d−1) | **24/100 (3/13)** | 0.2441 | 0 steady games pass the 150k gate at all |
| `f3a_damped_phi095.py` | growth × 0.95^(d−1) | **48/100 (6/13)** | 0.4523 | ex1, p01, p07, p09 score 0.00 (0–1 picks) |
| `f3b_holt_damped.py` | Holt damped trend, log daily (α=0.5, β=0.3, φ=0.9) | **24/100 (3/13)** | 0.2441 | same collapse; damped-Holt saturates (total growth bounded by exp(9·trend)) |
| `f3c_theilsen.py` | Theil–Sen slope instead of OLS log-slope | 100/100 (13/13) | 0.7015 | median ratio 1.32 (slightly *worse* over-prediction); +3 non-BO gate passes |
| `f3d_momentum7.py` | slope from last 7 days only | 100/100 (13/13) | 0.6882 | median ratio 1.19; BO gate passes 30/41 (vs 32 baseline) |
| `f3e_ensemble.py` | mean(baseline, damped-0.95, momentum-7) | **100/100 (13/13)** | **0.7259 (+0.021)** | see below |

## Forecast-vs-outcome detail (`forecast_check.py`, n=41 steady-classified true BOs)

| variant | median ratio | mean | over (>1) | >2× | <0.5 | BO gate ≥150k | all gate passes |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 1.26 | 1.39 | 30 | 8 | 4 | 32/41 | 57 |
| damped 0.90 | 0.40 | 0.42 | 1 | 0 | 28 | **0/41** | **0** |
| damped 0.95 | 0.54 | 0.60 | 8 | 0 | 17 | **8/41** | **10** |
| Holt damped | 0.40 | 0.41 | 1 | 0 | 29 | **0/41** | **0** |
| Theil–Sen | 1.32 | 1.41 | 30 | 8 | 4 | 32/41 | 60 |
| momentum-7 | 1.19 | 1.34 | 27 | 6 | 4 | 30/41 | 54 |
| **ensemble** | **1.01** | **1.11** | **21** | **3** | 7 | 28/41 | 43 |

Reading: damping "fixes" calibration (median 1.26 → 0.40–0.54) only by shrinking
*everything* below the gate. The ensemble is the only variant that improves calibration
(median 1.01, >2× over-predictions 8 → 3) while keeping most gate passes — but it still
loses 4 BO gate passes (28 vs 32) and 14 gate passes overall (43 vs 57).

## Why the ensemble gains on dev (mechanism, not magic)

- Ensemble picks: 46 total, 29 BO (precision 0.63) vs baseline 56 picks, 30 BO (0.54).
  It loses only **1 BO** while dropping **10 picks, 9 of them non-breakouts** — the gain
  comes from dropping borderline picks (fewer wrong picks diluting the nDCG denominator),
  not from better ranking.
- Per-case vs baseline: p03 +0.212 (0.5531→0.7654), p05 +0.143, p08 −0.064, p06 −0.021,
  p07 same score with fewer picks (8 vs 10), p09 same score (9 vs 10 picks).
  Gains and losses are both present; the +0.021 mean over 13 cases is **within noise**
  (see Limits). Verdict on the ensemble: **INCONCLUSIVE-but-promising** — the only
  F3 candidate worth carrying to a next version, with no claim it helps hidden data.

## Synthetic (`synthetic.py`, plausibility only — NOT hidden-score evidence)

- Decaying-growth grower (12%→2%/day, true outcome 18,451): baseline ratio 1.99,
  damped-0.95 1.30, ensemble 1.60 — damping wins *when growth truly decays*.
- Sustained-growth grower (10% flat, true outcome 73,713): baseline 0.92, damped-0.95 0.49,
  ensemble 0.77 — damping loses badly when growth sustains.
- Dev says growth sustains in this simulation (damped collapses the gate there), so the
  decaying synthetic case does **not** overturn the dev result.

## Per-challenger verdicts

| challenger | verdict |
|---|---|
| damped φ=0.90 / 0.95 | **REFUTED** — calibration improves, recall collapses (24–48/100) |
| Holt damped trend | **REFUTED** — same collapse (24/100); also more code/complexity for a worse result |
| Theil–Sen slope | **REFUTED** as an improvement — 100/100 but mean raw −0.004, *more* over-prediction |
| momentum-7 slope | **REFUTED** as an improvement — 100/100 but mean raw −0.017 |
| ensemble (base+damped95+mom7) | **INCONCLUSIVE** — 100/100, mean +0.021, mechanism understood, n too small to confirm |

## Limits

Dev set is 13 cases (p01–p12 + 2-game ex1); the ratio analysis rests on **41**
steady-classified true breakouts. A ±0.02 mean-raw move is one case's swing.
Do **not** re-tune the 150k gate to rescue damping on this sample — that would be
fitting the gate to 41 points. No claim is made about hidden weeks.
