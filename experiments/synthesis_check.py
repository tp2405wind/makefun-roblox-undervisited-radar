"""Coordinator synthesis check (2026-12-05): build combo challengers and
cross-check the leading candidates on dev (eval_fast) + synthetic sweep.

Combos (each changes the noted parts only, replacements asserted exactly-once):
  combo_f4a_f3e       = F3e ensemble forecast + F4a steady active>=5
  combo_f4a_f8dyn     = F8 dynamic stop (0.4x top) + F4a steady active>=5
  combo_f4a_f3e_f8dyn = F3e + F4a + F8 dynamic stop

Usage: python3 experiments/synthesis_check.py [--sweep-only|--dev-only]
Prints: dev table (eval_fast) + synth sweep table (48 weeks, bar 0.4).
Synthetic is NOT hidden evidence; it only checks robustness of dev gains.
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
EXP = HERE
PY = "/home/hatch/.local/share/uv/python/cpython-3.13.18-linux-x86_64-gnu/bin/python3.13"

ACTIVE_OLD = "if active >= 7 and slope > 0.07 and r_squared > 0.6:"
ACTIVE_NEW = "if active >= 5 and slope > 0.07 and r_squared > 0.6:"
TAIL_OLD = "    ranked = [game_id for _, _, game_id in sorted(steady)]"
TAIL_NEW = """    # Dynamic stop (F8): drop steady picks whose prediction is < 40% of the top
    # prediction (the tail of the ranked list is mostly denominator cost).
    _top = max((-pred for _, pred, _ in steady), default=0)
    _steady_sorted = [t for t in sorted(steady) if -t[1] >= 0.4 * _top]
    ranked = [game_id for _, _, game_id in _steady_sorted]"""


def build_combo(src_path, replacements, out_name, note):
    src = (EXP / src_path).read_text()
    for old, new in replacements:
        assert src.count(old) == 1, f"{out_name}: {old[:60]!r} count={src.count(old)}"
        src = src.replace(old, new)
    out_dir = EXP / "combos"
    out_dir.mkdir(exist_ok=True)
    header = f"# COMBO (coordinator synthesis): {note}\n# Derived from baseline-derived challengers; review-only, never submit.\n"
    (out_dir / out_name).write_text(header + src)
    return out_dir / out_name


def build_combos():
    combos = {}
    combos["combo_f4a_f3e"] = build_combo(
        "finding3/f3e_ensemble.py", [(ACTIVE_OLD, ACTIVE_NEW)],
        "combo_f4a_f3e.py", "F3e ensemble forecast + F4a steady active>=5")
    combos["combo_f4a_f8dyn"] = build_combo(
        "finding8/f8_dynamic.py", [(ACTIVE_OLD, ACTIVE_NEW)],
        "combo_f4a_f8dyn.py", "F8 dynamic stop 0.4x top + F4a steady active>=5")
    combos["combo_f4a_f3e_f8dyn"] = build_combo(
        "finding3/f3e_ensemble.py",
        [(ACTIVE_OLD, ACTIVE_NEW), (TAIL_OLD, TAIL_NEW)],
        "combo_f4a_f3e_f8dyn.py", "F3e ensemble + F4a active>=5 + F8 dynamic stop 0.4x top")
    return combos


def dev_eval(candidate):
    r = subprocess.run([sys.executable, str(HERE / "eval_fast.py"), str(candidate)],
                       capture_output=True, text=True, timeout=120)
    lines = r.stdout.strip().splitlines()
    last = lines[-1] if lines else "?"
    per = {}
    for ln in lines[1:-1]:
        parts = ln.split()
        if len(parts) >= 2 and parts[0] in ("ex1",) + tuple(f"p{i:02d}" for i in range(1, 13)):
            per[parts[0]] = float(parts[1])
    return last, per


def synth_sweep(candidate):
    r = subprocess.run([sys.executable, str(HERE / "synth.py"), "--sweep", str(candidate), "--n", "12"],
                       capture_output=True, text=True, timeout=600)
    agg = {}
    total = ""
    for ln in r.stdout.splitlines():
        if ln.startswith(("quiet", "normal", "viral", "nobreak")) and "pass" in ln:
            parts = ln.split()
            agg[parts[0]] = (parts[2], parts[4])  # pass x/12, mean_raw
        if ln.startswith("TOTAL"):
            total = ln.strip()
    return agg, total, r.stdout


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else ""
    combos = build_combos()
    cands = [
        ("baseline", REPO / "main.py"),
        ("f3e_ensemble", EXP / "finding3/f3e_ensemble.py"),
        ("f4a_active5", EXP / "finding4/f4a_active5.py"),
        ("f8_dynamic", EXP / "finding8/f8_dynamic.py"),
        ("f1c_fast1", EXP / "finding1/f1c_fast1.py"),
        ("combo_f4a_f3e", combos["combo_f4a_f3e"]),
        ("combo_f4a_f8dyn", combos["combo_f4a_f8dyn"]),
        ("combo_f4a_f3e_f8dyn", combos["combo_f4a_f3e_f8dyn"]),
    ]
    if only != "--sweep-only":
        print("=== DEV (13 cases, eval_fast; baseline 13/13 100/100 mean 0.7051) ===")
        for name, path in cands:
            last, per = dev_eval(path)
            print(f"{name:22s} {last}")
            print(f"{'':22s} per-case: " + " ".join(f"{k}={v:.3f}" for k, v in per.items()))
    if only != "--dev-only":
        print("=== SYNTH SWEEP (48 weeks, 12/kind, bar 0.4; NOT hidden evidence) ===")
        for name, path in cands:
            agg, total, _ = synth_sweep(path)
            detail = " ".join(f"{k}:{v[0]} mean={v[1]}" for k, v in agg.items())
            print(f"{name:22s} {total} | {detail}")


if __name__ == "__main__":
    main()
