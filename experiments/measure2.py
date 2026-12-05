"""Finding 5 re-measurement (corrected) + Finding 7 feature separation.
Stdlib only. Run: python3 experiments/measure2.py
"""
import json, math, statistics
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
KIT = REPO.parent / "kit"
CASES = ["ex1"] + [f"p{i:02d}" for i in range(1, 13)]
PY_CASES = [f"p{i:02d}" for i in range(1, 13)]  # stats cases (ex1 is a 2-game toy)

def trend(v):
    c = (len(v) - 1) / 2; m = sum(v) / len(v)
    xv = sum((d - c) ** 2 for d in range(len(v)))
    yv = sum((x - m) ** 2 for x in v)
    cov = sum((d - c) * (x - m) for d, x in enumerate(v))
    s = cov / xv; r2 = cov ** 2 / (xv * yv) if yv else 0
    return s, r2

def load(cid):
    inp = json.loads((KIT / "examples" / "input" / f"{cid}.in").read_text())
    ref = json.loads((KIT / "examples" / "reference" / f"{cid}.out").read_text())
    return inp["games"], ref

def auc(pos, neg):
    if not pos or not neg: return float("nan")
    w = t = 0
    for p in pos:
        for n in neg:
            if p > n: w += 1
            elif p == n: t += 0.5
    return (w + t) / (len(pos) * len(neg))

# ---------- F5 corrected ----------
print("=" * 70)
print("FINDING 5 (corrected) — qualifying launches vs kept launches")
print("=" * 70)
tot_q_launch = tot_q_launch_bo = tot_kept = tot_kept_bo = 0
tot_q_steady = tot_q_steady_bo = tot_steady_kept = tot_steady_kept_bo = 0
for cid in CASES:
    games, ref = load(cid)
    bo = set(ref.get("breakouts", ref.get("ranked", [])))
    steady_q, launch_q = [], []  # (sortkey, id)
    sc = fc = 0
    for g in games:
        v = g["visits"]
        if v >= 25_000: continue
        d = g["daily_visits"]; act = sum(x > 0 for x in d)
        fav = g["favorites"] / v if v else 0; sess = g["avg_session_min"]
        slope, r2 = trend(d)
        if act >= 7 and slope > 0.07 and r2 > 0.6:
            sc += 1
            rel, _ = trend([math.log1p(x) for x in d[-g["days_since_release"]:]])
            fc += rel > 0.09
            level = (d[-1] + sum(d[-3:]) / 3) / 2
            growth = min(0.12, max(0, rel))
            fut = level * sum((1 + growth) ** k for k in range(1, 31))
            pred = v + fut * (1 + fav) * (sess / 10) ** 0.2
            if pred >= 150_000:
                roll = trend(d[-4:])[0] < 0
                steady_q.append((roll, -pred, g["id"]))
        elif act <= 4 and fav >= 0.06 and sess >= 12:
            last3 = sum(d[-3:]); vel = d[-1] / max(1, last3 / 3)
            tier = 1 + 0.1 * (fav >= 0.08) + 0.1 * (fav >= 0.10)
            score = last3 * (1 + 8 * fav) * sess * vel * tier
            if score >= 200_000:
                launch_q.append((-score, g["id"]))
    gate_empty = len(games) >= 100 and (sc < 3 or fc < 3)
    cap = 0 if gate_empty else (10 if sc >= 30 else 7 if sc >= 18 else 4)
    s_sorted = [gid for _, _, gid in sorted(steady_q)]
    l_sorted = [gid for _, gid in sorted(launch_q)]
    ranked = (s_sorted + l_sorted[:2])[:cap] if not gate_empty else []
    kept_l = [x for x in ranked if x in l_sorted]
    kept_s = [x for x in ranked if x in s_sorted]
    lost_l = [x for x in l_sorted if x not in ranked]  # displaced by order+cap (or gate)
    lost_s = [x for x in s_sorted if x not in ranked]
    tot_q_launch += len(l_sorted); tot_q_launch_bo += sum(x in bo for x in l_sorted)
    tot_kept += len(kept_l); tot_kept_bo += sum(x in bo for x in kept_l)
    tot_q_steady += len(s_sorted); tot_q_steady_bo += sum(x in bo for x in s_sorted)
    tot_steady_kept += len(kept_s); tot_steady_kept_bo += sum(x in bo for x in kept_s)
    print(f"{cid}: gate_empty={gate_empty} cap={cap} | steady qualify {len(s_sorted)} "
          f"(BO {sum(x in bo for x in s_sorted)}), kept {len(kept_s)} (BO {sum(x in bo for x in kept_s)}), "
          f"lost-to-cap {len(lost_s)} (BO {sum(x in bo for x in lost_s)} { [x for x in lost_s if x in bo] }) | "
          f"launch qualify {len(l_sorted)} (BO {sum(x in bo for x in l_sorted)}), kept {len(kept_l)} "
          f"(BO {sum(x in bo for x in kept_l)}), lost {len(lost_l)} (BO {sum(x in bo for x in lost_l)} { [x for x in lost_l if x in bo] })")
print(f"TOTAL steady: qualify {tot_q_steady} (BO {tot_q_steady_bo}), kept {tot_steady_kept} (BO {tot_steady_kept_bo})")
print(f"TOTAL launch: qualify {tot_q_launch} (BO {tot_q_launch_bo}), kept {tot_kept} (BO {tot_kept_bo})")
print("Launch precision among kept:", f"{tot_kept_bo}/{tot_kept}" if tot_kept else "n/a",
      "| launch BO rate among qualifying:", f"{tot_q_launch_bo}/{tot_q_launch}" if tot_q_launch else "n/a")
print("Steady precision among kept:", f"{tot_steady_kept_bo}/{tot_steady_kept}",
      "| steady BO rate among qualifying:", f"{tot_q_steady_bo}/{tot_q_steady}")

# ---------- F7 features ----------
print()
print("=" * 70)
print("FINDING 7 — feature separation over eligible games (visits<25000), p01-p12")
print("BO n and non-BO n pooled across 12 cases; AUC>0.5 means higher feature -> breakout")
print("=" * 70)

def theil_sen(xs, ys):
    slopes = []
    n = len(xs)
    for i in range(n):
        for j in range(i + 1, n):
            if xs[j] != xs[i]:
                slopes.append((ys[j] - ys[i]) / (xs[j] - xs[i]))
    return statistics.median(slopes) if slopes else 0.0

def features(g):
    d = g["daily_visits"]; v = g["visits"]
    fav = g["favorites"] / v if v else 0
    sess = g["avg_session_min"]; age = g["days_since_release"]
    n = len(d)
    logd = [math.log1p(x) for x in d]
    slope_log, _ = trend(logd)
    # momentum: last-3 mean / previous-3 mean (log scale), and 7d vs prior 7d
    def mom(k):
        if n >= 2 * k:
            a = sum(d[-k:]) / k; b = sum(d[-2*k:-k]) / k
            return math.log1p(a) - math.log1p(b) if b > 0 else 0.0
        return 0.0
    # acceleration: slope 2nd half - 1st half on log daily
    h = n // 2
    s1, _ = trend(logd[:h]) if h >= 2 else (0.0, 0.0)
    s2, _ = trend(logd[h:]) if n - h >= 2 else (0.0, 0.0)
    ts = theil_sen(list(range(len(logd))), logd)
    mean_d = sum(d) / n if n else 0
    sd_d = statistics.pstdev(d) if n > 1 else 0.0
    up = sum(1 for i in range(1, n) if d[i] > d[i-1]) / (n - 1) if n > 1 else 0.0
    # required growth: daily rate r s.t. visits + level*sum((1+r)^k,k=1..30) >= 100k, level=(last+mean3)/2
    level = (d[-1] + sum(d[-3:]) / 3) / 2 if n >= 3 else (d[-1] if d else 0)
    need = max(0.0, 100_000 - v)
    # binary-search r in [0, 0.5]; if even r=0.5 insufficient -> cap value 0.5 (flag)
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
    # slope CI width: OLS on log daily; se(slope)=sqrt(sigma2/Sxx), width=2*1.96*se
    c = (n - 1) / 2; xm = sum(logd) / n
    sxx = sum((i - c) ** 2 for i in range(n))
    resid = [logd[i] - (xm + slope_log * (i - c)) for i in range(n)]
    sig2 = sum(r * r for r in resid) / max(1, n - 2)
    ciw = 2 * 1.96 * math.sqrt(sig2 / sxx) if sxx else 0.0
    return {
        "momentum_3d": mom(3),
        "momentum_7d": mom(7),
        "acceleration_log": s2 - s1,
        "theil_sen_log": ts,
        "ols_log_slope": slope_log,
        "spike_concentration": (max(d) / mean_d) if mean_d else 0.0,
        "volatility_cv": (sd_d / mean_d) if mean_d else 0.0,
        "trend_consistency": up,
        "required_growth": req,          # LOWER is easier -> breakout-like; AUC reported inverted below
        "fav_rate": fav,
        "session": sess,
        "level": level,
        "slope_ci_width": ciw,
        "age": age,
        "visits": v,
    }

# age-adjusted engagement: fav rate / median fav rate in same age bucket (pooled)
buckets = {}
allrows = []
for cid in PY_CASES:
    games, ref = load(cid)
    bo = set(ref.get("breakouts", []))
    for g in games:
        if g["visits"] >= 25_000: continue
        f = features(g)
        age = g["days_since_release"]
        b = "age<=7" if age <= 7 else "8-30" if age <= 30 else "31-180" if age <= 180 else ">180"
        f["age_bucket"] = b
        f["is_bo"] = g["id"] in bo
        f["case"] = cid
        allrows.append(f)
        buckets.setdefault(b, []).append(f["fav_rate"])
med = {b: statistics.median(v) for b, v in buckets.items()}
print("age-bucket median fav rate:", {b: round(m, 4) for b, m in med.items()})
for f in allrows:
    f["fav_age_adjusted"] = f["fav_rate"] / med[f["age_bucket"]] if med[f["age_bucket"]] else 0.0

names = ["momentum_3d", "momentum_7d", "acceleration_log", "theil_sen_log", "ols_log_slope",
         "spike_concentration", "volatility_cv", "trend_consistency", "required_growth",
         "fav_rate", "fav_age_adjusted", "session", "level", "slope_ci_width"]
print(f"pooled eligible games: {len(allrows)}, BO={sum(f['is_bo'] for f in allrows)}, "
      f"non-BO={sum(not f['is_bo'] for f in allrows)}")
print(f"{'feature':22s} {'med BO':>9s} {'med nonBO':>10s} {'AUC':>6s}  note")
for nm in names:
    pos = [f[nm] for f in allrows if f["is_bo"]]
    neg = [f[nm] for f in allrows if not f["is_bo"]]
    a = auc(pos, neg)
    note = ""
    if nm == "required_growth":
        note = "<- lower=better; 1-AUC=%.3f" % (1 - a)
    if nm == "spike_concentration":
        note = "<- high spike may mean 1-day spike archetype"
    print(f"{nm:22s} {statistics.median(pos):9.4f} {statistics.median(neg):10.4f} {a:6.3f}  {note}")
# also: separation restricted to steady-classified games (the population the forecast ranks)
print()
print("F7b — same features restricted to steady-classified games (active>=7, slope>0.07, R2>0.6)")
sub = []
for cid in PY_CASES:
    games, ref = load(cid)
    bo = set(ref.get("breakouts", []))
    for g in games:
        if g["visits"] >= 25_000: continue
        d = g["daily_visits"]; act = sum(x > 0 for x in d)
        slope, r2 = trend(d)
        if act >= 7 and slope > 0.07 and r2 > 0.6:
            f = features(g); f["is_bo"] = g["id"] in bo
            # age-adjusted needs pooled medians: reuse med
            b = "age<=7" if g["days_since_release"] <= 7 else "8-30" if g["days_since_release"] <= 30 else "31-180" if g["days_since_release"] <= 180 else ">180"
            f["fav_age_adjusted"] = f["fav_rate"] / med[b] if med[b] else 0.0
            sub.append(f)
print(f"steady-classified pooled: {len(sub)}, BO={sum(f['is_bo'] for f in sub)}")
for nm in names:
    pos = [f[nm] for f in sub if f["is_bo"]]
    neg = [f[nm] for f in sub if not f["is_bo"]]
    print(f"{nm:22s} medBO={statistics.median(pos):9.4f} medNB={statistics.median(neg):10.4f} AUC={auc(pos, neg):.3f}")
import json as _j
Path("experiments/finding7/features_pooled.json").write_text(_j.dumps(
    {"n": len(allrows), "n_bo": sum(f["is_bo"] for f in allrows),
     "age_bucket_median_fav": med}, indent=1))
