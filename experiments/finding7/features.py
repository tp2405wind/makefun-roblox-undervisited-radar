"""Finding 7: feature computation + separation (AUC) for every eligible game.
Eligible = visits < 25,000. Pooled over p01-p12 (2,325 games, 68 breakouts).
AUC is Mann-Whitney, computed in stdlib (no external libs). Higher feature
value -> breakout-like, except required_growth (lower is better; 1-AUC shown).
Also reports the same table restricted to steady-classified games (n=320, 41 BO).

Run: python3 experiments/finding7/features.py
Writes: experiments/finding7/features_pooled.json (counts + age-bucket medians)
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

def theil_sen(xs, ys):
    s = []
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            if xs[j] != xs[i]:
                s.append((ys[j] - ys[i]) / (xs[j] - xs[i]))
    return statistics.median(s) if s else 0.0

def auc(pos, neg):
    if not pos or not neg:
        return float("nan")
    w = t = 0
    for p in pos:
        for n in neg:
            if p > n: w += 1
            elif p == n: t += 0.5
    return (w + t) / (len(pos) * len(neg))

def age_bucket(age):
    return "age<=7" if age <= 7 else "8-30" if age <= 30 else "31-180" if age <= 180 else ">180"

def features(g):
    d = g["daily_visits"]; v = g["visits"]
    fav = g["favorites"] / v if v else 0
    n = len(d)
    logd = [math.log1p(x) for x in d]
    slope_log, _ = trend(logd)
    def mom(k):
        if n >= 2 * k:
            a = sum(d[-k:]) / k; b = sum(d[-2 * k:-k]) / k
            return math.log1p(a) - math.log1p(b) if b > 0 else 0.0
        return 0.0
    h = n // 2
    s1, _ = trend(logd[:h]) if h >= 2 else (0.0, 0.0)
    s2, _ = trend(logd[h:]) if n - h >= 2 else (0.0, 0.0)
    mean_d = sum(d) / n if n else 0
    sd_d = statistics.pstdev(d) if n > 1 else 0.0
    up = sum(1 for i in range(1, n) if d[i] > d[i - 1]) / (n - 1) if n > 1 else 0.0
    level = (d[-1] + sum(d[-3:]) / 3) / 2 if n >= 3 else (d[-1] if d else 0)
    need = max(0.0, 100_000 - v)
    def fut(r): return level * sum((1 + r) ** k for k in range(1, 31))
    if fut(0) >= need: req = 0.0
    elif fut(0.5) < need: req = 0.5
    else:
        lo, hi = 0.0, 0.5
        for _ in range(40):
            mid = (lo + hi) / 2
            if fut(mid) >= need: hi = mid
            else: lo = mid
        req = hi
    c = (n - 1) / 2; xm = sum(logd) / n
    sxx = sum((i - c) ** 2 for i in range(n))
    resid = [logd[i] - (xm + slope_log * (i - c)) for i in range(n)]
    sig2 = sum(r * r for r in resid) / max(1, n - 2)
    ciw = 2 * 1.96 * math.sqrt(sig2 / sxx) if sxx else 0.0
    return {
        "momentum_3d": mom(3), "momentum_7d": mom(7),
        "acceleration_log": s2 - s1,
        "theil_sen_log": theil_sen(list(range(len(logd))), logd),
        "ols_log_slope": slope_log,
        "spike_concentration": (max(d) / mean_d) if mean_d else 0.0,
        "volatility_cv": (sd_d / mean_d) if mean_d else 0.0,
        "trend_consistency": up,
        "required_growth": req,
        "fav_rate": fav,
        "session": g["avg_session_min"],
        "level": level,
        "slope_ci_width": ciw,
    }

NAMES = ["momentum_3d", "momentum_7d", "acceleration_log", "theil_sen_log",
         "ols_log_slope", "spike_concentration", "volatility_cv",
         "trend_consistency", "required_growth", "fav_rate",
         "fav_age_adjusted", "session", "level", "slope_ci_width"]

def main():
    rows = []
    for cid in CASES:
        games = json.loads((KIT / "examples" / "input" / f"{cid}.in").read_text())["games"]
        ref = json.loads((KIT / "examples" / "reference" / f"{cid}.out").read_text())
        bo = set(ref.get("breakouts", []))
        for g in games:
            if g["visits"] >= 25_000: continue
            f = features(g)
            f["is_bo"] = g["id"] in bo
            f["age_bucket"] = age_bucket(g["days_since_release"])
            rows.append(f)
    med = {}
    for b in sorted({f["age_bucket"] for f in rows}):
        med[b] = statistics.median([f["fav_rate"] for f in rows if f["age_bucket"] == b])
    for f in rows:
        f["fav_age_adjusted"] = f["fav_rate"] / med[f["age_bucket"]] if med[f["age_bucket"]] else 0.0
    print("age-bucket median fav rate:", {b: round(m, 4) for b, m in med.items()})
    print(f"pooled eligible: n={len(rows)} BO={sum(f['is_bo'] for f in rows)}")
    print(f"{'feature':20s} {'med BO':>9s} {'med nonBO':>10s} {'AUC':>6s}")
    table = {}
    for nm in NAMES:
        pos = [f[nm] for f in rows if f["is_bo"]]
        neg = [f[nm] for f in rows if not f["is_bo"]]
        a = auc(pos, neg); table[nm] = round(a, 3)
        print(f"{nm:20s} {statistics.median(pos):9.4f} {statistics.median(neg):10.4f} {a:6.3f}"
              + ("  <- lower is better; 1-AUC=%.3f" % (1 - a) if nm == "required_growth" else ""))
    Path(__file__).resolve().parent.joinpath("features_pooled.json").write_text(json.dumps(
        {"n": len(rows), "n_bo": sum(f["is_bo"] for f in rows),
         "age_bucket_median_fav": med, "auc_all_eligible": table}, indent=1))
    # steady-classified subset
    sub = []
    for cid in CASES:
        games = json.loads((KIT / "examples" / "input" / f"{cid}.in").read_text())["games"]
        ref = json.loads((KIT / "examples" / "reference" / f"{cid}.out").read_text())
        bo = set(ref.get("breakouts", []))
        for g in games:
            if g["visits"] >= 25_000: continue
            d = g["daily_visits"]
            slope, r2 = trend(d)
            if sum(x > 0 for x in d) >= 7 and slope > 0.07 and r2 > 0.6:
                f = features(g); f["is_bo"] = g["id"] in bo
                f["fav_age_adjusted"] = f["fav_rate"] / med[age_bucket(g["days_since_release"])]
                sub.append(f)
    print(f"\nsteady-classified subset: n={len(sub)} BO={sum(f['is_bo'] for f in sub)}")
    for nm in NAMES:
        pos = [f[nm] for f in sub if f["is_bo"]]
        neg = [f[nm] for f in sub if not f["is_bo"]]
        print(f"{nm:20s} medBO={statistics.median(pos):9.4f} medNB={statistics.median(neg):10.4f} AUC={auc(pos, neg):.3f}")

if __name__ == "__main__":
    main()
