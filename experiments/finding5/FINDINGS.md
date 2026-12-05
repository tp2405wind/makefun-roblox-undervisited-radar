# Finding 5 — Ranking Bias (launches rank after steady, max 2 slots): VERDICT

## Verdict (finding-level): REFUTED as a ranking problem on dev — the real leak is upstream (qualification), not ordering

- Launches are almost never in play: across all 13 dev cases only **6 games qualify**
  as launches (score ≥ 200k), of which **1 is a true breakout** (p06 g75302 — picked).
- **Zero** qualifying launch breakouts were displaced by cap-2, by the steady-first
  order, or by the common cap. Zero qualifying launches were lost at all in breakout
  weeks (the only launch lost anywhere was a non-breakout in no-breakout week p12,
  via the empty-list gate).
- The "double penalty" (after steady + cap 2 + common cap) is **real as a mechanism**
  (proven by synthetic, below) but had **zero observed cost on dev**: in the viral
  weeks p07–p09 there were **0 qualifying launches at all**, while 4 steady
  breakouts were lost to the common cap (p07 g88768; p08 g52528, g12557; p09 g65397).
  The cap binds on steady games, not launches.

## Dev measurement (replicated baseline classification, all 13 cases)

| | qualify | of which BO | kept in list | of which BO |
|---|---:|---:|---:|---:|
| steady | 58 | 33 | 51 | 29 |
| launch | 6 | 1 | 5 | 1 |

- Launch precision among kept: 1/5 (20%) vs steady 29/51 (57%).
- Per case: p02 launch kept 1 (non-BO); p03 1 (non-BO); p05 1 (non-BO); p06 2 (1 BO);
  p07–p09 launch qualify 0; p10–p12 gate-empty (empty list is correct).
- BO classification over all 69 dev breakouts (incl. ex1): steady gate-pass 33,
  steady gate-fail 9, launch qualify 1, **launch score-fail 8**, **neither 18**
  (of which 8 active≤4 failing fav/session, 9 active≥7 failing slope/R², 1 active 5–6
  in the gap between branches). **Launch-archetype BOs total 17; only 1 qualifies.**
  The binding constraint is the launch entry bar (fav ≥ 0.06, session ≥ 12,
  score ≥ 200k), not where launches sit in the ranking. Re-ranking cannot recover
  games that never qualify. (Lowering the launch bar is a *different* experiment —
  not tested here; it would need its own ablation because the launch score's
  false-positive rate is already high: 5/6 qualifying launches are non-breakouts.)

## Dev scores (eval_fast.py; baseline 13/13, 100/100, mean raw 0.7051)

| challenger | change (ranking only) | dev points | mean raw | notes |
|---|---|---|---|---|
| `f5_unified.py` | one scale for all: steady by prediction, launches by launch score; no cap-2; common cap only; rollover steady still last | 100/100 (13/13) | 0.7014 (−0.004) | identical picks (56) and BO picked (30); only order changes: p05 0.4935→0.4539, p06 0.5399→0.5307 |
| `f5b_nocap2.py` | launches still after steady, but fill all remaining slots up to cap | 100/100 (13/13) | **0.7051 (identical)** | no-op on dev: no case ever had >2 qualifying launches (max was exactly 2, p06) |

Note on the unified score: it is **not a probability** and was not calibrated as one —
it is a heuristic rank key mixing two different magnitudes (forecast visits vs launch
score) that happen to share a ~150–200k scale. No probability language is used for it.

## Synthetic (`synthetic.py`, mechanism only — NOT hidden-score evidence)

- p08 has 14 qualifying steady games and cap 10. Inject one qualifying launch
  (visits 2000, fav 0.15, session 20, launch score 316,800):
  baseline **excludes** it (steady fills all 10 slots); `f5_unified` includes it at
  **rank 5**; `f5b_nocap2` still excludes it (steady-first order fills the cap).
- So the structural displacement is real *if* a hidden viral week contains a
  qualifying launch — dev contains no such week, so this cannot be scored.

## Per-challenger verdicts

| challenger | verdict |
|---|---|
| unified score | **REFUTED** as an improvement — no gain, small mean loss (−0.004), same picks |
| no cap-2 (steady-first kept) | **INCONCLUSIVE / no-op** — byte-identical dev output; only matters if a hidden week has >2 qualifying launches |

## Recommendation

Do **not** carry either F5 challenger into the next version on dev evidence. If the
parent wants to pursue the launch thread, the next experiment should be the launch
**qualification bar** (16/17 launch-archetype BOs never qualify), not the ranking —
with the caveat that launch precision is already only 1/6, so loosening the bar
risks flooding the list with non-breakouts.

## Limits

13 dev cases; 6 qualifying launches total is too few to estimate launch precision
(1/5 kept) reliably. Viral weeks p07–p09 had 0 qualifying launches — the hidden
viral weeks (6 of them) may differ, but dev gives no basis to assume so.
