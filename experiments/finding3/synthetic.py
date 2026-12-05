"""Finding 3 synthetic: two archetypal growers with KNOWN 30-day outcomes.
(a) decaying growth: daily growth 12% -> 2% (geometric decay of the rate);
(b) sustained growth: constant 10%/day.
Outcome = visits + sum of the next 30 daily visits under the true process.
Compares baseline / damped0.95 / ensemble prediction error.
This is a plausibility check only — NOT evidence about the hidden score.
Run: python3 experiments/finding3/synthetic.py
"""
import math, subprocess, sys, json
from pathlib import Path

PY = "/home/hatch/.local/share/uv/python/cpython-3.13.18-linux-x86_64-gnu/bin/python3.13"
HERE = Path(__file__).resolve().parent

def make_game(gid, daily, visits, fav_rate=0.07, sess=15.0, age=14):
    return {"id": gid, "name": gid, "creator": "syn", "visits": visits,
            "favorites": int(visits * fav_rate), "avg_session_min": sess,
            "days_since_release": age, "daily_visits": daily}

def gen_daily(start, growth_fn, n=14):
    out, level = [], float(start)
    for i in range(n):
        out.append(int(round(level)))
        level *= (1 + growth_fn(i))
    return out, level

def outcome_30(visits, last_level, growth_fn, start_day=14):
    total, level = visits, last_level
    for i in range(30):
        level *= (1 + growth_fn(start_day + i))
        total += level
    return total

def baseline_pred(g):
    d = g["daily_visits"]; v = g["visits"]
    fav = g["favorites"] / v; sess = g["avg_session_min"]
    logs = [math.log1p(x) for x in d[-g["days_since_release"]:]]
    n = len(logs); c = (n - 1) / 2; m = sum(logs) / n
    xv = sum((i - c) ** 2 for i in range(n))
    cov = sum((i - c) * (x - m) for i, x in enumerate(logs))
    rel = cov / xv
    level = (d[-1] + sum(d[-3:]) / 3) / 2
    gr = min(0.12, max(0, rel))
    mult = (1 + fav) * (sess / 10) ** 0.2
    base = v + level * sum((1 + gr) ** k for k in range(1, 31)) * mult
    fut = 0.0; cum = 1.0
    for k in range(1, 31):
        cum *= (1 + gr * (0.95 ** (k - 1)))
        fut += level * cum
    damp = v + fut * mult
    rel7_logs = logs[-7:]; n7 = len(rel7_logs); c7 = (n7 - 1) / 2; m7 = sum(rel7_logs) / n7
    xv7 = sum((i - c7) ** 2 for i in range(n7))
    cov7 = sum((i - c7) * (x - m7) for i, x in enumerate(rel7_logs))
    g7 = min(0.12, max(0, cov7 / xv7))
    mom = v + level * sum((1 + g7) ** k for k in range(1, 31)) * mult
    return base, damp, (base + damp + mom) / 3

# (a) decaying: growth rate decays 12% -> 2% exponentially over days
dec_fn = lambda i: 0.02 + 0.10 * (0.90 ** i)
daily_a, last_a = gen_daily(100, dec_fn)
out_a = outcome_30(5000, last_a, dec_fn)
ga = make_game("gDECAY", daily_a, 5000)
# (b) sustained: constant 10%
sus_fn = lambda i: 0.10
daily_b, last_b = gen_daily(100, sus_fn)
out_b = outcome_30(5000, last_b, sus_fn)
gb = make_game("gSUSTAIN", daily_b, 5000)

for label, g, out in [("decaying growth (12%->2%)", ga, out_a),
                      ("sustained growth (10% flat)", gb, out_b)]:
    base, damp, ens = baseline_pred(g)
    print(f"{label}: true 30-day outcome={out:,.0f}  breakout={out >= 100_000}")
    print(f"   baseline pred={base:,.0f} (ratio {base/out:.2f}) | "
          f"damped0.95={damp:,.0f} (ratio {damp/out:.2f}) | "
          f"ensemble={ens:,.0f} (ratio {ens/out:.2f})")
print()
print("Reading: damping wins when growth truly decays, loses badly when growth")
print("sustains. Dev data says growth sustains in this simulation (damped collapses")
print("the 150k gate there), so the synthetic decaying case does NOT overturn dev.")
