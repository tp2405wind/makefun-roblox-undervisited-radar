# Experiments — ChatGPT review verification (2026-12-05)

Branch: `review/chatgpt-20261205` (from entry commit `6a3c772`). This directory is
REVIEW-ONLY. It must never be part of a submission: a submission ships only
`main.py` + `README.md` + `LICENSE` (+ `.makefun/freshness.json` from kit init).

## Rules
- Never modify the branch's `main.py` (the submitted entry). Every challenger is
  a standalone `main.py` variant in its own `findingN/` directory.
- Never submit, push, or commit on behalf of the review. The coordinator commits.
- Dev set = 13 public cases only (ex1 + p01–p12). State the statistical limit
  (n=13) everywhere. Never overfit public examples.
- Synthetic tests check plausibility/stability only. They are NOT evidence about
  the hidden score. The hidden tests are 17 simulated snapshots (15 breakout
  weeks + 2 no-breakout weeks); no hidden data is accessed here.
- Code written in this review is a RESEARCH artifact. If Lam later adopts a
  challenger, it must be rebuilt inside a recorded Codex session (`makefun
  record`) before any submission — never submit code from this turn directly.

## Harness
- `eval_fast.py <candidate.py>`: runs the candidate on all 13 dev cases
  (stdin/stdout) and scores each with the official node checker.
  Baseline must reproduce: 13/13, 100/100, raw scores
  1, .6131, .6131, .5531, .5087, .4935, .5399, .5806, .7859, .4787, 1, 1, 1.
- `grade-local` (official): `cd replay-codex && PATH=/home/hatch/.local/share/uv/python/cpython-3.13.18-linux-x86_64-gnu/bin:$PATH node ../kit/cli/makefun.mjs grade-local --kit ../kit --bot <repo-dir> --driver process`
  (Python 3.13.18 installed durably via uv at ~/.local/share/uv/python/;
  the old /tmp/radar-runtime was wiped by a VM restart on 2026-12-05.)
- Scoring (checker `kit/examples/reference/checker/pack/main.ts`): nDCG-style,
  pick at rank i earns 1/log2(i+1) if breakout; denominator sums 1/log2(i+1)
  over i=1..max(|L|, min(|T|,10)). Empty list scores 1 iff T empty, else 0.
  Bars: 0.4 on p01–p12, 1.0 on ex1. Points: ex1=4, p01–p12=8 each (total 100).

## Layout
- `eval_fast.py` — fast dev evaluator (shared).
- `synth.py` — synthetic snapshot generator (fitted to dev examples; see synth-README.md).
- `threshold-origins.md` — origin + evidence for thresholds 0.07, 0.6, 0.09, 0.12, 150000, 200000.
- `finding1/` … `finding9/` — one directory per ChatGPT finding: challenger
  `.py` files + `FINDINGS.md` (verdict CONFIRMED / REFUTED / INCONCLUSIVE + data).
- `combos/` + `synthesis_check.py` — coordinator synthesis: combo challengers
  (F4a+F3e, F4a+F8-dynamic, F4a+F3e+F8-dynamic) and their dev + synthetic
  cross-check (same 48 synthetic weeks for every candidate).

## Synthesis (coordinator, 2026-12-05)

Verdicts (details in each `findingN/FINDINGS.md` and `threshold-origins.md`;
full table in `../HANDOFF.md` §17–§20):
- F1 gate: CONFIRMED risk, no dominating fix — keep gate.
- F2 150k: CONFIRMED no unique basis — keep 150k (180k wins dev but loses synthetic).
- F3 growth: CONFIRMED over-predict, damping REFUTED; ensemble wins dev (+0.021)
  but loses synthetic (18/48 vs 22/48) — DO NOT ADOPT.
- F4 5–6-day gap: CONFIRMED, harms exactly 1 game (p06 g13643) — **f4a_active5
  is the ONLY adopt candidate** (dev 100/100, mean 0.7112, synthetic 22/48 =
  baseline, grade-local sha `bbcbc717…`).
- F5 ranking bias: REFUTED as a ranking problem (leak is upstream: 16/17
  launch-archetype breakouts never qualify).
- F6 favorites reliability: finding CONFIRMED, remedy no-op (identical outputs).
- F7 features: INCONCLUSIVE — nothing worth adding; required-growth REFUTED (92/100).
- F8 shortlist: CONFIRMED mechanism; cap 4/7 never binds; dynamic stop wins dev
  but is knife-edge (0.50 → 84 FAIL) — do not adopt alone.
- F9 robustness: 17/17 in-spec PASS; 1 latent out-of-spec bug (negative daily →
  `ValueError` at `main.py:43`; fix `log1p(max(0, value))`, no-op on valid input).
- Thresholds: slope 0.07 is DEAD CODE in the entry (unit error log-slope →
  raw slope); R² 0.6 grounded; fast 0.09 grounded, narrow plateau; cap 0.12
  heuristic/tied; 150k grounded vs 120k; launch 200k unverified heuristic.
- Synthetic baseline (standard sweep, seed0=5000, deterministic, re-verified):
  22/48 (quiet 2/12, normal 5/12, viral 4/12, nobreak 11/12).
