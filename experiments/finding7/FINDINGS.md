# Finding 7 — Feature Engineering: VERDICT

## Verdict (finding-level): INCONCLUSIVE — several features separate well, but none adds independent signal beyond what the baseline already uses; no challenger earns a place

Feature separation was measured as AUC (Mann–Whitney, stdlib) on pooled eligible
games (visits < 25,000), p01–p12: **n=2,325, BO=68**. Same table restricted to
steady-classified games (n=320, BO=41). Full code: `features.py`.

## Feature table (all eligible games; AUC > 0.5 = higher feature → breakout)

| feature | med BO | med non-BO | AUC | verdict |
|---|---:|---:|---:|---|
| level (last-day + mean last3)/2 | 754 | 117 | **0.843** | already the core of the baseline forecast — not new |
| required_growth (to reach 100k in 30d; *lower* is better) | 0.079 | 0.174 | 0.162 (1−AUC **0.838**) | reparam of level+visits — not new information |
| momentum_3d | 0.415 | 0.000 | 0.763 | separates, but duplicates level (see synthetic) |
| theil_sen_log | 0.129 | 0.000 | 0.769 | robust slope; tested as F3c — neutral/negative |
| momentum_7d | 0.860 | 0.000 | 0.732 | separates; subsumed by full-window slope |
| ols_log_slope | 0.195 | 0.027 | 0.741 | already in the baseline (relative_slope) |
| spike_concentration (max/mean daily) | 2.60 | 1.66 | 0.684 | **see warning below — not recommended** |
| volatility_cv (std/mean daily) | 0.766 | 0.309 | 0.682 | confounded with growth; no challenger built |
| trend_consistency (fraction of up days) | 0.615 | 0.385 | 0.684 | confounded with growth; no challenger built |
| fav_rate | 0.069 | 0.046 | 0.696 | already in the baseline |
| fav_age_adjusted (fav / age-bucket median) | 1.437 | 0.988 | 0.688 | **REFUTED as incremental** — worse than raw fav (0.696); age-bucket medians are nearly identical (0.044–0.048), so the adjustment adds nothing |
| session | 17.1 | 12.9 | 0.654 | already in the baseline |
| acceleration_log (2nd-half slope − 1st-half slope) | 0.027 | 0.013 | 0.542 | **REFUTED** — no separation |
| slope_ci_width (OLS slope CI width) | 0.054 | 0.054 | 0.559 | **REFUTED** — no separation |

Within steady-classified games (n=320, BO=41): level 0.870, required_growth 1−AUC 0.868,
momentum_3d 0.773, momentum_7d 0.740, spike_concentration 0.739, theil_sen 0.694,
fav_rate 0.697, acceleration 0.562, slope_ci_width 0.533 — same pattern.

## Spike-concentration warning

Spike concentration separates *positively* (BO median 2.44 vs 2.03 within steady) —
growing games have a high max/mean too. That is the opposite of using it as a
1-day-spike penalty, and the RULES archetype "1-day spike (dies in days)" would also
score high on it. Using it in either direction on this evidence would be guessing:
it is confounded with growth, and no challenger was built for it. **Not recommended.**

## Dev scores (eval_fast.py; baseline 13/13, 100/100, mean raw 0.7051)

| challenger | change (ranking only; gate unchanged) | dev points | mean raw | notes |
|---|---|---|---|---|
| `f7_momentum3.py` | steady sort key = prediction × (1 + 0.5·clip(mom3, 0, 1)) | 100/100 (13/13) | 0.7062 (+0.001) | same picks (56) and BO picked (30); p08 +0.005, p09 +0.013, p07 −0.004 — noise |
| `f7_reqgrowth.py` | steady sorted by required growth ascending | **92/100 (12/13)** | 0.6988 | **p06 FAILS (0.3834 < 0.4)**; gains p07 +0.060 / p04 +0.044, loses p05 −0.040 / p06 −0.157 |
| `f7_combo_mom3_req.py` | sort key log(pred) − 2·req + 0.5·clip(mom3, 0, 1) (heuristic weights, NOT fitted) | 100/100 (13/13) | 0.7016 (−0.004) | no gain |

Why required-growth ranking loses despite its 0.868 1−AUC: it is a reparam of
level+visits and *ignores* favorites/session, which carry independent signal
(fav AUC 0.697, session 0.646 within steady). Ranking by feasibility alone throws
that away — p06 is the case that pays for it.

## Synthetic (`synthetic.py`, mechanism only)

- Flat game (linear 1000→2040/day) vs surge game (same, then 2400/3000 in last 2 days),
  injected into p03: baseline ranks surge 3rd, flat 4th; momentum-3 keeps surge 3rd
  and demotes flat to 5th; required-growth ranks them 1st/2nd. The surge already wins
  under baseline because `level` uses last day + mean last3 — momentum-3 mostly
  duplicates information the baseline already uses, consistent with its ~zero dev effect.

## Per-feature verdicts

| feature | verdict |
|---|---|
| momentum_3d / momentum_7d | separates (AUC 0.73–0.77) but redundant with level; challenger **neutral (+0.001)** — INCONCLUSIVE |
| required_growth | separates best (1−AUC 0.84–0.87) but is a reparam of prediction inputs; as a ranking **REFUTED** (92/100, one case fails) |
| theil_sen_log | separates (0.77/0.69); as slope estimator tested in F3c — neutral/negative |
| acceleration_log | **REFUTED** (AUC 0.54–0.56) |
| slope_ci_width (forecast uncertainty) | **REFUTED** (AUC 0.53–0.56) |
| fav_age_adjusted | **REFUTED** as incremental (0.688 vs raw fav 0.696; age medians ~flat) |
| spike_concentration, volatility_cv, trend_consistency | separate (0.68–0.74) but growth-confounded; **INCONCLUSIVE, no challenger, not recommended** (spike direction is mechanistically risky) |
| level | already in baseline; not a new feature |

## Recommendation

Carry **no** F7 challenger forward. Momentum-3 is the only harmless one and its
effect is within noise (+0.001 mean raw, identical picks). The lesson of this finding
is negative but useful: the baseline's level + log-slope + fav + session already
capture most of the separable signal in these features; the remaining "good AUC"
features are reparams or correlates of growth, not new information.

## Limits

13 cases; AUCs pooled over 2,325 games but only 68 breakouts, and games within a
case share the week's platform drift, so effective n is smaller than 2,325.
Combo weights were set by hand, not fitted (fitting on 68 BOs would be overfitting).
