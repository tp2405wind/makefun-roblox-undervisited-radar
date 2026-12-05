"""Finding 6: does Bayesian smoothing change ANYTHING on dev?
For each alpha: launch-gate passers (BO/non-BO), steady gate passers,
and games whose fav rate moves by >0.01. Stdlib only.
Run: python3 experiments/finding6/check.py
"""
import json, math, statistics
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
KIT = REPO.parent / "kit"
CASES = [f"p{i:02d}" for i in range(1, 13)]

def trend(v):
    c = (len(v) - 1) / 2; m = sum(v) / len(v)
    xv = sum((d - c) ** 2 for d in range(len(v)))
    yv = sum((x - m) ** 2 for x in v)
    cov = sum((d - c) * (x - m) for d, x in enumerate(v))
    return cov / xv, (cov ** 2 / (xv * yv) if yv else 0)

def run(alpha):
    """alpha=None -> raw fav. Returns (launch pass BO/NB, steady gate BO/NB, n fav moved>0.01)."""
    lp_bo = lp_nb = sg_bo = sg_nb = moved = 0
    for cid in CASES:
        games = json.loads((KIT / "examples" / "input" / f"{cid}.in").read_text())["games"]
        ref = json.loads((KIT / "examples" / "reference" / f"{cid}.out").read_text())
        bo = set(ref.get("breakouts", []))
        rates = sorted(g["favorites"] / g["visits"] for g in games if g["visits"])
        prior = rates[len(rates) // 2]
        for g in games:
            v = g["visits"]
            if v >= 25_000: continue
            raw = g["favorites"] / v if v else 0
            fav = (g["favorites"] + alpha * prior) / (v + alpha) if alpha is not None and v else raw
            if abs(fav - raw) > 0.01: moved += 1
            d = g["daily_visits"]; act = sum(x > 0 for x in d)
            sess = g["avg_session_min"]
            slope, r2 = trend(d)
            if act >= 7 and slope > 0.07 and r2 > 0.6:
                rel, _ = trend([math.log1p(x) for x in d[-g["days_since_release"]:]])
                level = (d[-1] + sum(d[-3:]) / 3) / 2
                gr = min(0.12, max(0, rel))
                fut = level * sum((1 + gr) ** k for k in range(1, 31))
                pred = v + fut * (1 + fav) * (sess / 10) ** 0.2
                if pred >= 150_000:
                    if g["id"] in bo: sg_bo += 1
                    else: sg_nb += 1
            elif act <= 4 and fav >= 0.06 and sess >= 12:
                last3 = sum(d[-3:]); vel = d[-1] / max(1, last3 / 3)
                tier = 1 + 0.1 * (fav >= 0.08) + 0.1 * (fav >= 0.10)
                score = last3 * (1 + 8 * fav) * sess * vel * tier
                if score >= 200_000:
                    if g["id"] in bo: lp_bo += 1
                    else: lp_nb += 1
    return lp_bo, lp_nb, sg_bo, sg_nb, moved

print(f"{'variant':10s} {'launch gate BO':>14s} {'launch gate NB':>14s} {'steady gate BO':>14s} {'steady gate NB':>14s} {'fav moved>0.01':>14s}")
for label, alpha in [("raw (base)", None), ("alpha=50", 50), ("alpha=200", 200), ("alpha=1000", 1000)]:
    lp_bo, lp_nb, sg_bo, sg_nb, moved = run(alpha)
    print(f"{label:10s} {lp_bo:14d} {lp_nb:14d} {sg_bo:14d} {sg_nb:14d} {moved:14d}")
print()
print("Prior (median fav rate) per case is ~0.045-0.05; the (1+fav) multiplier only")
print("spans ~1.04-1.16, so smoothing moves predictions by at most a few percent.")
print("If the gate counts above are identical across alphas, smoothing is a no-op on")
print("dev — its only possible value is insurance against a tiny-denominator launch")
print("in hidden data, which dev cannot confirm (see synthetic.py).")
