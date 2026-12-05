# Finding 9 — Execution Robustness

**Verdict: REFUTED in substance for in-spec inputs — with ONE confirmed
latent defect on out-of-spec input.** The baseline survives every
in-spec battery case (17/17 PASS, including empty snapshot, 340-game
snapshots, eligibility boundary, gate boundary, determinism, runtime),
with 10–40× headroom under the 2 s/case cap. The single failure found
needs a negative `daily_visits` value, which RULES.txt guarantees never
occurs (daily counts are ≥ 0); it is a real code hole (one malformed
game kills the whole case) but not a live risk on conforming hidden
snapshots. No fix is proposed for the entry (main.py must not be
changed in this review); the minimal fix is recorded in §4 for a
future recorded rebuild.

Battery: `robustness.py` in this directory. It runs the submitted
`main.py` (commit 6a3c772) via stdin/stdout under Python 3.13.18 and
checks the output contract from RULES.txt ("The task"): JSON array
(or `{"ranked": [...]}`), ≤ 10 ids, unique strings, each an eligible
game (`visits < 25000`) present in the snapshot. Synthetic inputs check
plausibility/stability ONLY — they are not evidence about hidden score.

Baseline re-verified before the battery: `eval_fast.py --baseline` →
13/13, 100/100, mean raw 0.7051.

## 1. Battery results (in-spec cases: 17/17 PASS)

| # | Case | Input | Output | Runtime | Verdict |
|---|---|---|---|---|---|
| 1 | empty-snapshot | `games=[]` | `[]` | 0.04 s | PASS |
| 2 | short-history-1-4d | 4 games, `days_since_release` 1–4, leading zeros, launch-shaped (fav 8%, sess 15) | `[]` (scores < 200k) | 0.05 s | PASS — no crash on len-1 `trend()` hazard (see §3) |
| 3 | zero-visits | 1 game, all daily 0, visits 0, fav 0 | `[]` | 0.04 s | PASS — `favorites/visits` guard holds |
| 4 | constant-daily | flat 100/day × 14, fav 500, sess 12 | `[]` | 0.04 s | PASS — slope 0, R² 0 |
| 5 | one-day-spike | `[0]×12 + [5000, 0]` | `[]` | 0.04 s | PASS — spike not picked as steady |
| 6 | rise-then-fall | ramp 100→1800 then fall to 380 | `[]` | 0.06 s | PASS — rollover shape, no crash |
| 7 | visits-24999 | strong grower, `visits=24999`, days=30 | `['gB1']` | 0.04 s | PASS — boundary eligible, picked |
| 8 | visits-25000 | identical grower, `visits=25000` | `[]` | 0.04 s | PASS — boundary ineligible, never picked |
| 9 | 340-junk | 340 games: 120 flat + 110 fading + 110 one-day spike | `[]` | 0.05 s | PASS — gate empties, fast |
| 10 | 340-mixed | 340 games: 300 junk + 20 steady growers (15%/day) | 7 picks (`gG0,gG1,gG10,…`) | 0.05 s | PASS — cap 7 (steady=20) respected |
| 11 | seven-day-history | ex1 format: 7 daily counts | `['g114']` | 0.04 s | PASS |
| 12 | zero-daily-old-game | daily all 0, visits 20000, fav 1500, sess 14, days=200 | `[]` | 0.04 s | PASS — launch score 0 |
| 13 | session-zero | strong grower, `avg_session_min=0` | `[]` | 0.04 s | PASS — `(0/10)^0.2 = 0`, no crash |
| 14 | huge-values | flat 10⁹/day, fav 10⁶, sess 20 | `[]` | 0.04 s | PASS — no overflow |
| 15 | gate-99-games | 1 strong grower + 98 flat fillers (99 games) | `['gG']` | 0.04 s | PASS — gate off below 100 games |
| 16 | gate-100-games | same grower + 99 fillers (100 games) | `[]` | 0.04 s | PASS — gate on: steady=1 < 3 → [] |
| 17 | zero-visits-fav-gt-0 | visits 0, fav 5 (violates fav ≤ visits) | `[]` | 0.04 s | PASS (out-of-spec input, still safe) |

Every output satisfied the contract (JSON array, ≤ 10, unique string
ids, only eligible games). No case crashed, timed out, or produced an
invalid answer. Total battery wall time ≈ 1 s for 17 subprocess runs
(incl. interpreter start each time).

## 2. Runtime + determinism (real-size inputs)

| Input | Run 1 | Run 2 | Byte-identical | Picks | Verdict |
|---|---|---|---|---|---|
| dev p08 (285 games, real case) | 0.04 s | 0.05 s | yes | 10 | PASS |
| synthetic 340-mixed (340 games) | 0.04 s | 0.04 s | yes | 7 | PASS |

Cap is 2 s/case **including interpreter start** (grader sandbox is
slower than this VM — SESSION.md already records 0.04–0.07 s/case on
the same machine). Even allowing a 5–10× sandbox slowdown, the entry
sits at ~0.2–0.5 s on the largest legal snapshot (340 games) — 4–10×
headroom. Determinism: two runs byte-identical on both inputs; the
code uses no randomness, no dict-order dependence (sorted outputs),
no time/env input. The `MAKEFUN_INPUT_DIR`/`MAKEFUN_OUTPUT_DIR`
file mode is exercised by grade-local, not by this battery (stdin
mode is what `eval_fast.py` uses); grade-local on commit 6a3c772
already passed 13/13 in process mode.

## 3. The latent defect (out-of-spec only): `log1p` on a negative daily value

**Status: CONFIRMED as a code hole; NOT a live risk on conforming inputs.**

Trigger: a game that passes the steady test (`active ≥ 7`,
raw slope > 0.07, R² > 0.6) while one of its released days is negative.
Example (verified): daily
`[100, -1, 220, 320, 470, 680, 990, 1400, 1800, 2300, 2900, 3600, 4400, 5300]`
(raw slope 389.9, R² 0.902 → steady). Result: exit 1, empty stdout,
the whole case scores 0:

```
File "main.py", line 43, in shortlist
    relative_slope, _ = trend([math.log1p(value) for value in released_days])
ValueError: math domain error
```

(`math.log1p(-1)` is log(0).) There is no try/except anywhere in
`main.py`, so one bad game kills the entire snapshot — no partial
output, no fallback to `[]`.

Why it cannot fire on a conforming hidden snapshot: RULES.txt fixes
`daily_visits` to "14 integers, at least 0". The hidden snapshots are
simulated by make.fun under those rules, and the second checker program
validates every snapshot against the format. A negative daily value
would be a generator/checker bug, not a normal input.

Related hazards checked and **not** present:

- `trend()` on a 1-element list divides by zero (`x_variance = 0`) —
  **unreachable**: the only len-1 call would be `relative_slope` on
  `released_days`, but steady requires `active ≥ 7`, and a game
  released < 7 days ago has at most `days_since_release` non-zero days
  in the 14-day window, so `len(released_days) ≥ 7` whenever the branch
  runs. `trend(daily)` always sees 14 values (7 in ex1),
  `trend(daily[-4:])` always 4. Verified by case 2 (1–4-day histories
  pass) — but note the guard is implicit, not in the code: if the
  input contract ever changed (e.g. `days_since_release = 0`, which
  the spec forbids — `daily[-0:]` is the whole list, no crash but
  wrong window), this would need revisiting.
- `favorites / visits` with `visits = 0` — guarded (`if visits else 0`),
  case 3/17 pass.
- `avg_session_min = 0` — `(0/10)**0.2 = 0.0`, no crash (case 13).
- `daily` all zeros — `trend` returns slope 0, R² 0 (y_variance 0 →
  guarded), cases 3/12 pass.
- Empty snapshot — `statistics.median` never reached (no steady loop
  output needed); `shortlist([])` returns `[]` (case 1). Note the
  code never calls `median` at all in the replay entry (unlike v6's
  drift), so the empty-median hazard does not exist here.
- A negative value that does **not** reach the steady branch is
  harmless: daily `[…, 3600, -1, 5300]` (R² 0.547 < 0.6) returns `[]`
  with exit 0 — the crash needs the game to be steady-classified
  first. The battery's `negative-daily-OOS` case covers this.

## 4. Minimal fix (NOT applied — main.py must not change in this review)

If a future recorded rebuild wants belt-and-braces against malformed
input, the smallest change is to clamp the log argument at the single
call site (line 43), keeping every in-spec result identical (clamp is
a no-op when all values are ≥ 0):

```python
relative_slope, _ = trend([math.log1p(max(0, value)) for value in released_days])
```

Optionally, wrap the per-game loop body so one bad game is skipped
instead of killing the case — but that changes control flow and would
need re-grading; the one-line clamp fixes the only demonstrated crash
with zero effect on conforming inputs. Do **not** "fix" this by
changing thresholds or the gate.

## 5. What Finding 9 does NOT cover

- The file mode (`MAKEFUN_INPUT_DIR`/`MAKEFUN_OUTPUT_DIR`) is not
  exercised here; it is covered by grade-local (13/13 on 6a3c772).
- Memory (1024 MB) and process limits: the entry is pure stdlib,
  O(games) memory, single process — no risk identified; not measured
  under cgroup limits in this battery.
- Malformed JSON / missing keys / wrong types in the snapshot: outside
  the input contract (the grader mounts well-formed snapshots); the
  entry would raise `KeyError`/`TypeError` and lose the case, like any
  entry. Not tested — out of scope for this finding.

## Reproduction

```
cd experiments/finding9
/home/hatch/.local/share/uv/python/cpython-3.13.18-linux-x86_64-gnu/bin/python3.13 robustness.py
# exit 0; prints the per-case table + determinism section
```

Rerun 2026-12-05: exit 0, "ALL IN-SPEC CASES PASS". The negative-steady
probe is case `negative-daily-steady-OOS` (reported INFO, excluded
from the verdict) — reproduce standalone:

```
python3 -c "..."  # or see /tmp/verify/negfull.py (scratch)
# daily=[100,-1,220,320,470,680,990,1400,1800,2300,2900,3600,4400,5300]
# -> exit 1, ValueError: math domain error, main.py line 43
```
