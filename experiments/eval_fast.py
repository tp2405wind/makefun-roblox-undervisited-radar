"""Fast evaluator: run a candidate main.py on the 13 dev cases and score
with the official node checker. Mirrors grade-local scoring (nDCG-style,
bar 0.4 on p01-p12, 1.0 on ex1) WITHOUT the sandbox/determinism checks;
use grade-local to confirm finalists.

Usage:
  python3 eval_fast.py <candidate_main.py> [--out-dir DIR] [--cases ex1 p01 ...]
  python3 eval_fast.py --baseline        # the branch's own main.py

Output: per-case score, pass/fail, picks, breakouts; totals: cases passed,
dev points (/100), mean raw score. Exit 0 always (scores are data, not pass).
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
KIT = REPO.parent / "kit"
PY = "/home/hatch/.local/share/uv/python/cpython-3.13.18-linux-x86_64-gnu/bin/python3.13"
CASES = ["ex1"] + [f"p{i:02d}" for i in range(1, 13)]
BARS = {"ex1": 1.0, **{f"p{i:02d}": 0.4 for i in range(1, 13)}}
POINTS = {"ex1": 4, **{f"p{i:02d}": 8 for i in range(1, 13)}}


def run_candidate(candidate: Path, cases):
    """Run candidate main.py on each case via stdin/stdout; return {case: picks}."""
    results = {}
    for cid in cases:
        inp = KIT / "examples" / "input" / f"{cid}.in"
        data = inp.read_bytes()
        proc = subprocess.run(
            [PY, str(candidate)], input=data, capture_output=True, timeout=30
        )
        if proc.returncode != 0:
            raise RuntimeError(f"{cid}: candidate exit {proc.returncode}: {proc.stderr.decode()[:500]}")
        raw = proc.stdout.decode("utf-8").strip()
        try:
            ans = json.loads(raw) if raw else []
        except json.JSONDecodeError:
            raise RuntimeError(f"{cid}: candidate output is not JSON: {raw[:200]!r}")
        picks = ans if isinstance(ans, list) else ans.get("ranked", [])
        results[cid] = picks
    return results


def score_case(cid, picks):
    """Score one case with the official checker; return (score, passed, note)."""
    ref = KIT / "examples" / "reference" / f"{cid}.out"
    inp = KIT / "examples" / "input" / f"{cid}.in"
    with tempfile.NamedTemporaryFile("w", suffix=".out", delete=False) as f:
        json.dump(picks, f)
        out_path = f.name
    try:
        proc = subprocess.run(
            ["node", str(KIT / "examples" / "reference" / "checker" / "pack" / "main.ts"),
             str(inp), str(ref), out_path],
            capture_output=True, text=True, timeout=30, cwd=str(KIT),
        )
        txt = (proc.stdout + proc.stderr).strip()
        # e.g. "score 0.6131, bar 0.4: pass" or "rejected: ..."
        if txt.startswith("score"):
            sc = float(txt.split()[1].rstrip(","))
            return sc, sc >= BARS[cid] - 1e-9, txt
        return 0.0, False, txt
    finally:
        os.unlink(out_path)


def evaluate(candidate: Path, cases=CASES):
    picks = run_candidate(candidate, cases)
    total_pts = 0
    passed = 0
    rows = []
    for cid in cases:
        ref = json.loads((KIT / "examples" / "reference" / f"{cid}.out").read_text())
        n_bo = len(ref.get("breakouts", ref.get("ranked", [])))
        sc, ok, note = score_case(cid, picks[cid])
        if ok:
            passed += 1
            total_pts += POINTS[cid]
        rows.append((cid, sc, ok, len(picks[cid]), n_bo, note))
    return rows, passed, total_pts


def main():
    args = sys.argv[1:]
    cases = CASES
    if "--cases" in args:
        i = args.index("--cases")
        cases = args[i + 1:]
        args = args[:i]
    if args and args[0] == "--baseline":
        candidate = REPO / "main.py"
    elif args:
        candidate = Path(args[0]).resolve()
    else:
        candidate = REPO / "main.py"
    rows, passed, total_pts = evaluate(candidate, cases)
    print(f"candidate: {candidate}")
    print(f"{'case':5s} {'score':>7s} {'pass':>5s} {'picks':>5s} {'breakouts':>9s}")
    for cid, sc, ok, n_pick, n_bo, note in rows:
        print(f"{cid:5s} {sc:7.4f} {'PASS' if ok else 'FAIL':>5s} {n_pick:5d} {n_bo:9d}")
    mean_raw = sum(r[1] for r in rows) / len(rows)
    print(f"passed {passed}/{len(cases)}  dev points {total_pts}/100  mean raw {mean_raw:.4f}")


if __name__ == "__main__":
    main()
