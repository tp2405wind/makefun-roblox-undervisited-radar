# Finding 8 — Shortlist Optimization

**Verdict: CONFIRMED (mechanism + cost on dev) — but the 4/7/10 cap schedule
itself is NOT the lever.** The checker's denominator penalty is real and
costs the baseline 0.41 raw score on dev, concentrated in two quiet weeks.
The baseline cap tiers, however, almost never bind on dev (the
prediction filter already limits lists), so changing the cap schedule
alone does not recover that loss; the loss comes from tail picks the
prediction filter admits. Fixed-cap and predicted-count remedies were
tested and fail; a dynamic stop (prediction < 0.4× top) gains a little
(+0.011 mean raw) but lives in a narrow, fragile band.

Scope: dev set only, 13 cases (ex1 + p01–p12), n=13. Hidden has 17 weeks
with a different breakout-count mix (6 quiet 2–4 BO, 3 normal 4–8,
6 viral 11–18, 2 no-breakout). Nothing here is evidence about hidden
score. Baseline reproduced first: 13/13, 100/100, mean raw 0.7051.

## 1. Scoring mechanics (verified against the official checker)

`kit/examples/reference/checker/pack/main.ts` + RULES.txt "The score":
pick at rank i (1-based) earns `1/log2(i+1)` if breakout else 0; score =
gain / Σ `1/log2(i+1)` for i = 1..max(|L|, min(|T|,10)). Consequences:

- Every pick beyond |T| grows the denominator without any possible gain.
- A wrong pick above a correct pick also pushes the correct pick down.
- Empty list scores 1 iff T empty, else 0; any pick scores 0 when T empty.
- A longer list can still win if its extra picks are breakouts placed
  high — length is not bad per se, *wrong* length is.

Worked check from RULES (recomputed, matches): T={A,B}: [A] ≈ 0.61,
[A,X] ≈ 0.61 (denominator n=max(2,2)=2 either way), [A,X,B] ≈ 0.70,
[A,B,X,Y] ≈ 0.64. The penalty for extra picks only bites once
|L| > min(|T|,10).

## 2. Oracle analysis: optimal length per case (baseline ranking, prefix-optimal)

For each case, take the baseline's ranked list *before* the cap
(uncapped = all steady with prediction ≥ 150k, rollover-demoted, +
up to 2 launches) and score every prefix k = 0..len. `best_k` is the
best prefix length for that ranking — the most any length-only policy
could recover without re-ranking.

| case | \|T\| | steady | cap | base len | base score | best_k | best score | loss |
|---|---|---|---|---|---|---|---|---|
| ex1 | 1 | 1 | 4 | 1 | 1.0000 | 1 | 1.0000 | 0.0000 |
| p01 | 2 | 18 | 7 | 1 | 0.6131 | 1 | 0.6131 | 0.0000 |
| p02 | 2 | 23 | 7 | 2 | 0.6131 | 1 | 0.6131 | 0.0000 |
| p03 | 3 | 27 | 7 | 5 | 0.5531 | 2 | 0.7654 | **0.2122** |
| p04 | 5 | 31 | 10 | 4 | 0.5087 | 3 | 0.5087 | 0.0000 |
| p05 | 4 | 23 | 7 | 6 | 0.4935 | 2 | 0.6367 | **0.1432** |
| p06 | 7 | 27 | 7 | 7 | 0.5399 | 7 | 0.5399 | 0.0000 |
| p07 | 15 | 41 | 10 | 10 | 0.5806 | 11 | 0.6049 | 0.0243 |
| p08 | 14 | 53 | 10 | 10 | 0.7859 | 10 | 0.7859 | 0.0000 |
| p09 | 16 | 57 | 10 | 10 | 0.4787 | 11 | 0.5089 | 0.0302 |
| p10 | 0 | 5 | 4 | 0 | 1.0000 | 0 | 1.0000 | 0.0000 |
| p11 | 0 | 6 | 4 | 0 | 1.0000 | 0 | 1.0000 | 0.0000 |
| p12 | 0 | 9 | 4 | 0 | 1.0000 | 0 | 1.0000 | 0.0000 |
| **Total loss vs prefix-optimal** | | | | | | | | **0.4098** (mean 0.0315/case) |

Reading:

- The loss is **not** a cap problem. In p03 the cap is 7 and the list
  has 5 picks; the optimal prefix is 2 — picks 3–5 are misses admitted
  by the prediction filter (predictions 175,561 / 172,021 / launch
  207,684, all misses). In p05 the cap is 7, list 6, optimal 2 — same
  story (tail predictions 259k/160k/159k are misses; the launch pick
  at rank 6 is also a miss). Shortening the *cap* cannot fix these
  without also cutting good picks elsewhere; what would fix them is a
  stricter prediction filter (cf. threshold-origins §5: pred ≥ 180k
  reaches exactly the p03/p05 optima, 0.7654/0.6367) or a dynamic stop.
- The cap *does* cost a little on viral weeks: p07/p09 uncapped lists
  have 11 picks and the 11th is a breakout in both (g88768, g65397);
  cap 10 loses 0.024/0.030 there. p08's uncapped list has 14 picks and
  cap 10 is optimal (extra picks are misses).
- Note p02: best_k=1 scores the same as the 2-pick list (denominator
  n=max(2,2)=2 either way) — the launch pick costs nothing there.
- Uncapped list lengths: 1,1,2,5,4,6,7,11,14,11,1,0,1. **The 4- and
  7-tiers of the cap never bind on dev**: the only binding truncations
  are p07/p08/p09 at cap 10. The tier thresholds (steady ≥ 30 → 10,
  ≥ 18 → 7) are untested by dev as truncations — the prediction filter
  already holds quiet/normal lists to ≤ 7. A cap schedule whose lower
  tiers never fire cannot be credited with (or blamed for) the dev
  score; on hidden, a quiet week with many prediction-passing games
  would be the first real test of tier 4.

## 3. Challengers (each a standalone main.py in this directory, baseline + one change)

Measured with `experiments/eval_fast.py` (official node checker).
Baseline for reference: 13/13, 100/100, mean raw 0.7051.

| Challenger | Change | Dev points | Mean raw | Per-case notes |
|---|---|---|---|---|
| `f8_cap4.py` | fixed cap 4 | 84 (11/13) | 0.6625 | **FAILS p07 (0.3437) and p09 (0.2489)** — viral weeks need length. Also helps p03/p05 (+0.084/+0.143) but the viral loss dominates. Fixed 4 refuted. |
| `f8_cap7.py` | fixed cap 7 | 100 (13/13) | 0.6951 | Worse than baseline: p08 0.7859→0.7223, p09 0.4787→0.4124 (drops good late picks). |
| `f8_cap10.py` | fixed cap 10 | 100 (13/13) | 0.7051 | **Byte-identical results to baseline on all 13 cases.** Confirms §2: the 4/7 tiers never bind on dev. |
| `f8_cap_pred.py` | cap = round(0.6 × #steady passing pred≥150k), max 10 | 92 (12/13) | 0.7024 | Helps p03 (0.7654, optimal) and p05 (0.6367) but **FAILS p04 (0.3392)**: cap 2 drops a breakout at rank 3. Expected-BO-count ≠ optimal list length — the cap truncates ordered picks whose marginal precision is still > 0. Refuted as implemented. |
| `f8_dynamic.py` | drop steady picks with prediction < 0.4 × top prediction (baseline cap kept) | 100 (13/13) | **0.7161** | Best challenger: p05 0.4935→0.6367; p07 10→8 picks, same score; no case worsened. See §4 for fragility. |
| `f8_gate_steady0.py` | empty iff steady_count == 0 | 84 (11/13) | 0.5513 | **FAILS p10 and p12** (returns 1 non-breakout pick each, score 0). |
| `f8_gate_nofast.py` | empty iff steady_count < 3 (drop fast_count) | 84 (11/13) | 0.5513 | **FAILS p10 and p12**, identical to above — fast_count is the operative gate on dev (see §5). |
| `f8_gate_drift.py` | empty iff platform drift (median relative log-slope, active≥7) < −0.012 | 100 (13/13) | 0.7051 | Identical to baseline on dev. Drift separates too (see §5) but on a thin margin. |

Dynamic-stop sensitivity (scratch variants, same harness):
factor 0.30 → 0.7051 (no-op), 0.35 → 0.7051 (no-op),
**0.40 → 0.7161**, 0.45 → 0.7164, **0.50 → 84pts (FAILS p04 0.3392,
p07 0.3437)**. The gain lives in 0.40–0.45 and is driven by p05 alone
(+0.143); 0.50 already breaks two cases. Fragile — do not adopt on
dev evidence alone.

## 4. Is the cap 4/7/10 optimal?

No — but not in the way "shorten the list" suggests:

- **As a schedule, it is untested, not optimal.** On dev it is
  indistinguishable from a flat cap 10. Its 4/7 tiers exist only as
  insurance for hidden weeks where many games pass the prediction
  filter in a quiet/normal week — a situation dev never produces
  (max uncapped list in quiet/normal weeks is 7, and only p06 hits 7).
  The tier cutoffs (steady 18/30) are not tied to any measured
  quantity: steady counts on dev are 18–27 (quiet/normal) and 41–57
  (viral), so the 18-boundary sits *inside* the quiet range (p01 has
  steady=18 → cap 7) and the 30-boundary sits between normal max (31
  in p04 — already cap 10) and viral min (41). The schedule's shape
  was chosen from steady counts, not from list-length optima.
- **The recoverable loss is a filter problem, not a cap problem.**
  Prefix-optimal gains (+0.212 p03, +0.143 p05) are achieved on dev by
  pred ≥ 180k or by the 0.4×top dynamic stop, both of which cut *tail*
  picks by confidence, not by position. A positional cap cannot
  distinguish p03's rank-3 miss (pred 175k) from p06's rank-3 hit
  (pred 217k) — only the prediction value can.
- **Fixed short caps are refuted for viral weeks.** Cap 4 fails two
  viral cases below bar; cap 7 loses 0.06–0.07 on p08/p09. Hidden has
  6 viral weeks (11–18 BO each, bar up to 0.6) — a short cap is the
  riskiest direction there. If anything, dev says the viral cap of 10
  is *slightly too short* (p07/p09 lose their 11th pick, a breakout).

## 5. When should the list be empty?

The empty list is worth 5 points per no-breakout hidden test and 0
otherwise (any pick in a no-breakout week scores 0; an empty list in
a breakout week also scores 0). The gate is therefore the highest
stakes binary decision in the entry: 10 hidden points ride on two
weeks, and a false empty in a breakout week loses that week's 6
points as well.

On dev, three gate policies all achieve 13/13:

| Policy | p10 | p11 | p12 | Breakout weeks |
|---|---|---|---|---|
| Baseline: `steady<3 or fast<3` (len≥100) | [] ✓ | [] ✓ | [] ✓ | all non-empty ✓ |
| Drift-only: median relative log-slope < −0.012 | [] ✓ | [] ✓ | [] ✓ | all non-empty ✓ |
| `steady<3` only, or `steady==0` only | [g81721] ✗ 0 | [] ✓ | [g9153] ✗ 0 | all non-empty ✓ |

- **fast_count is doing the work.** Under the replay (raw-slope)
  steady definition, no-breakout weeks have 5/6/9 steady growers —
  the v6 gate (`steady < 3`) cannot see them. fast_count (0,0,0 vs
  ≥ 5 in breakout weeks) is what empties p10/p12. Dropping it costs
  16 dev points. (See threshold-origins §3 for the fast plateau
  0.07–0.10 and the 0.12 failure.)
- **Drift also separates on dev, but thinly.** Median relative
  log-slope (active ≥ 7 eligible): breakout weeks −0.0076 (p01) to
  +0.0344 (p08); no-breakout weeks −0.0157 to −0.0162. The −0.012
  threshold sits mid-gap, but the gap is 0.008 in log-slope units and
  the quiet weeks (p01–p03, −0.0035…−0.0076) sit between the two
  groups — consistent with RULES ("quiet drifts down, no-breakout
  slower and weaker still"), but a hidden quiet week only slightly
  weaker than p01 would cross a drift-only gate. Drift is a usable
  *second* signal, not a replacement: it adds no separation beyond
  fast_count on dev, and its failure mode (false empty in a quiet
  breakout week) is the expensive one.
- **When to return []:** only when the evidence says "no breakout
  week" with margin — i.e. keep the current conjunctive gate
  (steady < 3 OR fast < 3), which requires *both* a small steady pool
  *and* few fast growers to stay non-empty… precisely: it empties
  unless steady ≥ 3 AND fast ≥ 3. Do not empty on steady count alone
  (too loose under the replay definition), do not empty on drift alone
  (thin margin), and never empty merely because the list would be
  short — a 1-pick list in a quiet week (p01: 1 pick, 0.6131) is worth
  far more than [] (0.0).

## 6. Recommendation (for the parent / Lam — NOT a change to the entry)

1. Keep the 4/7/10 cap for now: it is inert on dev, and the tested
   alternatives are worse or fragile. Do not shorten it.
2. The two candidate improvements (pred ≥ 180k, dynamic stop 0.4×top)
   both recover the same p03/p05 loss (+0.03 mean raw) but are fitted
   on n=13 with a knife-edge next door (0.50 fails; 250k fails).
   Either needs a synthetic stress test (cf. `experiments/synth.py`)
   before any adoption — and adoption would require a rebuild inside
   a recorded session anyway.
3. Keep the empty-list gate exactly as is (steady + fast). Consider
   drift only as a *tie-breaker* if a future challenger shows a case
   where steady/fast disagree — on dev they never do.
4. The structural fix for Finding 8 is ranking/filter quality in
   quiet weeks (why do 160–175k-prediction misses outrank nothing?),
   not list length. The cap is the wrong place to look.

## Reproduction

- Oracle table: `/tmp/verify/f8_oracle.py` (scratch; recomputes the
  uncapped ranking from `replay-codex/main.py` and scores every prefix
  with the checker's formula).
- Challengers: this directory, `f8_*.py` (each = baseline + one
  documented change). Run:
  `python3 experiments/eval_fast.py experiments/finding8/f8_<name>.py`.
- Dynamic 0.30/0.35/0.45/0.50 variants: scratch in
  `/tmp/verify/variants/f8_dyn*.py`, same harness.
