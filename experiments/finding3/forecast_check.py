"""Finding 3: per-variant forecast vs true outcome (steady-classified true breakouts).
Also: gate-pass counts per variant over all steady-classified games.
Stdlib only. Run: python3 experiments/finding3/forecast_check.py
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

def theil_sen(vals):
    s = []
    for i in range(len(vals)):
        for j in range(i + 1, len(vals)):
            s.append((vals[j] - vals[i]) / (j - i))
    s.sort(); m = len(s)
    return s[m // 2] if m % 2 else (s[m // 2 - 1] + s[m // 2]) / 2

def holt_future(logs):
    alpha, beta, phi = 0.5, 0.3, 0.9
    lev = logs[0]; tr, _ = trend(logs)
    for val in logs[1:]:
        pl = lev
        lev = alpha * val + (1 - alpha) * (lev + tr)
        tr = beta * (lev - pl) + (1 - beta) * tr
    tr = min(0.12, max(0, tr))
    fut = 0.0; pps = 0.0
    for day in range(1, 31):
        pps += phi ** day
        fut += math.expm1(lev + tr * pps)
    return fut

def preds(game):
    """Return dict variant -> prediction for a steady-classified game (None if not steady)."""
    visits = game["visits"]
    if visits >= 25_000: return None
    d = game["daily_visits"]
    if sum(v > 0 for v in d) < 7: return None
    slope, r2 = trend(d)
    if not (slope > 0.07 and r2 > 0.6): return None
    fav = game["favorites"] / visits if visits else 0
    sess = game["avg_session_min"]
    released = d[-game["days_since_release"]:]
    logs = [math.log1p(v) for v in released]
    rel, _ = trend(logs)
    level = (d[-1] + sum(d[-3:]) / 3) / 2
    mult = (1 + fav) * (sess / 10) ** 0.2
    g = min(0.12, max(0, rel))
    out = {}
    out["baseline"] = visits + level * sum((1 + g) ** k for k in range(1, 31)) * mult
    for phi in (0.90, 0.95):
        fut = 0.0; cum = 1.0
        for k in range(1, 31):
            cum *= (1 + g * (phi ** (k - 1)))
            fut += level * cum
        out[f"damped{phi}"] = visits + fut * mult
    out["holt"] = visits + holt_future(logs) * mult
    ts = theil_sen(logs)
    gts = min(0.12, max(0, ts))
    out["theilsen"] = visits + level * sum((1 + gts) ** k for k in range(1, 31)) * mult
    rel7, _ = trend(logs[-7:])
    g7 = min(0.12, max(0, rel7))
    out["momentum7"] = visits + level * sum((1 + g7) ** k for k in range(1, 31)) * mult
    fut_d = 0.0; cum = 1.0
    for k in range(1, 31):
        cum *= (1 + g * (0.95 ** (k - 1)))
        fut_d += level * cum
    fut_m = level * sum((1 + g7) ** k for k in range(1, 31))
    fut_b = level * sum((1 + g) ** k for k in range(1, 31))
    out["ensemble"] = visits + (fut_b + fut_d + fut_m) / 3 * mult
    return out

variants = ["baseline", "damped0.9", "damped0.95", "holt", "theilsen", "momentum7", "ensemble"]
ratios = {v: [] for v in variants}
gate_bo = {v: 0 for v in variants}   # true BOs passing 150k gate
gate_all = {v: 0 for v in variants}  # all steady-classified games passing gate
n_bo = 0
for cid in CASES:
    games = json.loads((KIT / "examples" / "input" / f"{cid}.in").read_text())["games"]
    ref = json.loads((KIT / "examples" / "reference" / f"{cid}.out").read_text())
    bo = set(ref.get("breakouts", []))
    outcomes = ref.get("outcomes", {})
    byid = {g["id"]: g for g in games}
    for g in games:
        p = preds(g)
        if p is None: continue
        for v in variants:
            gate_all[v] += p[v] >= 150_000
        if g["id"] in bo:
            n_bo += 1
            out = outcomes.get(g["id"])
            for v in variants:
                gate_bo[v] += p[v] >= 150_000
                if out:
                    ratios[v].append(p[v] / out)
print(f"steady-classified true breakouts: {n_bo}")
print(f"{'variant':11s} {'med ratio':>9s} {'mean':>6s} {'over>1':>6s} {'>2x':>4s} {'<0.5':>4s} {'BO gate>=150k':>12s} {'all gate':>8s}")
for v in variants:
    r = ratios[v]
    print(f"{v:11s} {statistics.median(r):9.2f} {statistics.mean(r):6.2f} "
          f"{sum(x > 1 for x in r):6d} {sum(x > 2 for x in r):4d} {sum(x < 0.5 for x in r):4d} "
          f"{gate_bo[v]:12d} {gate_all[v]:8d}")
print()
print("Reading: damping DOES shrink over-prediction (median ratio 1.26 -> 0.40 / 0.54)")
print("but it pushes (nearly) every true breakout below the 150k gate, so recall")
print("collapses: damped0.95 keeps only 8/41 BO gate passes (baseline 32/41).")
print("Holt damped is the same story (0/41). Theil-Sen slightly worsens over-prediction")
print("(median 1.32) and lets 3 extra non-BO through the gate. Momentum-7 is close to")
print("baseline (median 1.19, BO gate 30/41). Ensemble pulls the median ratio to 1.01")
print("and cuts >2x over-predictions 8 -> 3, at the cost of 4 BO gate passes (28/41)")
print("and 14 fewer gate passes overall (43 vs 57) — i.e. it drops borderline picks,")
print("mostly non-breakouts, which is where its dev-score gain comes from.")
