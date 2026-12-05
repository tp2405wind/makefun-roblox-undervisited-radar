"""Measurement-only analysis for Findings 3/5/6/7 (no challenger logic here).
Reads kit dev cases + reference outcomes; replicates baseline formulas
from replay-codex/main.py (copied logic, read-only).
Stdlib only. Run: python3 experiments/measure.py
"""
import json, math, statistics
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
KIT = REPO.parent / "kit"
CASES = ["ex1"] + [f"p{i:02d}" for i in range(1, 13)]

def trend(values):
    center = (len(values) - 1) / 2
    mean = sum(values) / len(values)
    xv = sum((d - center) ** 2 for d in range(len(values)))
    yv = sum((v - mean) ** 2 for v in values)
    cov = sum((d - center) * (v - mean) for d, v in enumerate(values))
    slope = cov / xv
    r2 = cov ** 2 / (xv * yv) if yv else 0
    return slope, r2

def load(cid):
    inp = json.loads((KIT / "examples" / "input" / f"{cid}.in").read_text())
    refp = KIT / "examples" / "reference" / f"{cid}.out"
    ref = json.loads(refp.read_text()) if refp.exists() else {}
    return inp["games"], ref

def baseline_pred(game):
    """Return (kind, prediction) or (None, None). kind in steady/launch."""
    visits = game["visits"]
    if visits >= 25_000:
        return None, None
    daily = game["daily_visits"]
    active = sum(v > 0 for v in daily)
    fav = game["favorites"] / visits if visits else 0
    session = game["avg_session_min"]
    slope, r2 = trend(daily)
    if active >= 7 and slope > 0.07 and r2 > 0.6:
        released = daily[-game["days_since_release"]:]
        rel, _ = trend([math.log1p(v) for v in released])
        level = (daily[-1] + sum(daily[-3:]) / 3) / 2
        growth = min(0.12, max(0, rel))
        future = level * sum((1 + growth) ** d for d in range(1, 31))
        pred = visits + future * (1 + fav) * (session / 10) ** 0.2
        return "steady", pred
    if active <= 4 and fav >= 0.06 and session >= 12:
        last3 = sum(daily[-3:])
        vel = daily[-1] / max(1, last3 / 3)
        tier = 1 + 0.1 * (fav >= 0.08) + 0.1 * (fav >= 0.10)
        score = last3 * (1 + 8 * fav) * session * vel * tier
        if score >= 200_000:
            return "launch", score
    return None, None

def auc(pos, neg):
    """Simple Mann-Whitney AUC, higher feature = more breakout-like."""
    if not pos or not neg:
        return float("nan")
    wins = ties = 0
    for p in pos:
        for n in neg:
            if p > n: wins += 1
            elif p == n: ties += 0.5
    return (wins + ties) / (len(pos) * len(neg))

# ---------------- Finding 3 ----------------
print("=" * 70)
print("FINDING 3 — baseline prediction vs true 30-day outcome (true breakouts)")
print("=" * 70)
ratios_all, ratios_picked = [], []
rows = []
for cid in CASES:
    games, ref = load(cid)
    outcomes = ref.get("outcomes", {})
    bo = set(ref.get("breakouts", []))
    if not outcomes:
        continue
    byid = {g["id"]: g for g in games}
    for gid in bo:
        g = byid.get(gid)
        if g is None: continue
        kind, pred = baseline_pred(g)
        out = outcomes.get(gid)
        if kind == "steady" and pred and out:
            r = pred / out
            ratios_all.append(r)
            rows.append((cid, gid, round(pred), out, round(r, 2)))
        elif kind is None:
            rows.append((cid, gid, "NOT-STEADY-CLASSIFIED", out, "-"))
        elif kind == "launch":
            rows.append((cid, gid, f"launch-score {pred:.0f}", out, "-"))
print(f"true breakouts with steady prediction: n={len(ratios_all)}")
for r in rows: print(" ", r)
if ratios_all:
    print(f"pred/outcome ratio: median={statistics.median(ratios_all):.2f} "
          f"mean={statistics.mean(ratios_all):.2f} min={min(ratios_all):.2f} max={max(ratios_all):.2f}")
    print(f"  over-predict (ratio>1): {sum(r>1 for r in ratios_all)}/{len(ratios_all)}; "
          f"ratio>2: {sum(r>2 for r in ratios_all)}; ratio<0.5: {sum(r<0.5 for r in ratios_all)}")
    # also: what fraction of steady-classified breakouts pass the 150k gate?
print()
print("F3b — steady-classified TRUE breakouts: how many pass pred>=150k gate?")
n_steady_bo = n_pass = 0
for cid in CASES:
    games, ref = load(cid)
    bo = set(ref.get("breakouts", []))
    byid = {g["id"]: g for g in games}
    for gid in bo:
        kind, pred = baseline_pred(byid[gid]) if gid in byid else (None, None)
        if kind == "steady":
            n_steady_bo += 1
            n_pass += pred >= 150_000
print(f"  steady-classified breakouts: {n_steady_bo}, pass 150k gate: {n_pass}")

# ---------------- Finding 5 ----------------
print()
print("=" * 70)
print("FINDING 5 — launches: picks, breakouts, cap/order displacement")
print("=" * 70)
# Replicate full baseline shortlist but keep kind labels + excluded launches
import importlib.util
spec = importlib.util.spec_from_file_location("base", str(REPO / "main.py"))
base = importlib.util.module_from_spec(spec); spec.loader.exec_module(base)

def baseline_detail(games):
    """Return (ranked, steady_ids, launch_kept, launch_excluded_by_cap2, launch_excluded_by_totalcap, steady_count, fast_count, cap)."""
    steady, launches = [], []
    steady_count = fast_count = 0
    for game in games:
        visits = game["visits"]
        if visits >= 25_000: continue
        daily = game["daily_visits"]
        active = sum(v > 0 for v in daily)
        fav = game["favorites"] / visits if visits else 0
        session = game["avg_session_min"]
        slope, r2 = base.trend(daily)
        if active >= 7 and slope > 0.07 and r2 > 0.6:
            steady_count += 1
            released = daily[-game["days_since_release"]:]
            rel, _ = base.trend([math.log1p(v) for v in released])
            fast_count += rel > 0.09
            level = (daily[-1] + sum(daily[-3:]) / 3) / 2
            growth = min(0.12, max(0, rel))
            future = level * sum((1 + growth) ** d for d in range(1, 31))
            pred = visits + future * (1 + fav) * (session / 10) ** 0.2
            if pred >= 150_000:
                roll = base.trend(daily[-4:])[0] < 0
                steady.append((roll, -pred, game["id"]))
        elif active <= 4 and fav >= 0.06 and session >= 12:
            last3 = sum(daily[-3:])
            vel = daily[-1] / max(1, last3 / 3)
            tier = 1 + 0.1 * (fav >= 0.08) + 0.1 * (fav >= 0.10)
            score = last3 * (1 + 8 * fav) * session * vel * tier
            if score >= 200_000:
                launches.append((-score, game["id"]))
    if len(games) >= 100 and (steady_count < 3 or fast_count < 3):
        return [], [], [], [], [], steady_count, fast_count, 0
    cap = 10 if steady_count >= 30 else 7 if steady_count >= 18 else 4
    ranked_steady = [gid for _, _, gid in sorted(steady)]
    ranked_launch = [gid for _, gid in sorted(launches)]
    kept_launch = ranked_launch[:2]
    excl_cap2 = ranked_launch[2:]
    ranked = ranked_steady + kept_launch
    excl_total = ranked[cap:] if len(ranked) > cap else []
    return ranked[:cap], ranked_steady, kept_launch, excl_cap2, excl_total, steady_count, fast_count, cap

tot_launch_picked = tot_launch_bo = tot_launch_excl2 = tot_launch_excl2_bo = 0
tot_launch_excl_tot = tot_launch_excl_tot_bo = 0
for cid in CASES:
    games, ref = load(cid)
    bo = set(ref.get("breakouts", []))
    ranked, st, lk, e2, et, sc, fc, cap = baseline_detail(games)
    byid = {g["id"]: g for g in games}
    lk_bo = [g for g in lk if g in bo]
    e2_bo = [g for g in e2 if g in bo]
    et_bo = [g for g in et if g in bo]
    tot_launch_picked += len(lk); tot_launch_bo += len(lk_bo)
    tot_launch_excl2 += len(e2); tot_launch_excl2_bo += len(e2_bo)
    tot_launch_excl_tot += len(et); tot_launch_excl_tot_bo += len(et_bo)
    print(f"{cid}: steady_c={sc} fast_c={fc} cap={cap} picks={len(ranked)} "
          f"(steady {len([x for x in ranked if x in st])}, launch kept {len(lk)} of which BO {len(lk_bo)}) "
          f"launch excl-by-cap2 {len(e2)} (BO {len(e2_bo)}) excl-by-totalcap {len(et)} (BO {len(et_bo)}) "
          f"BO total {len(bo)}")
    if lk_bo: print(f"   launch BO picked: {lk_bo}")
    if e2_bo: print(f"   *** launch BO LOST to cap2: {e2_bo}")
    if et_bo: print(f"   *** BO lost to total cap: {et_bo}")
print(f"TOTAL: launch picked {tot_launch_picked}, of which BO {tot_launch_bo}; "
      f"excluded by cap2: {tot_launch_excl2} (BO {tot_launch_excl2_bo}); "
      f"excluded by total cap: {tot_launch_excl_tot} (BO {tot_launch_excl_tot_bo})")
print("Note: launch 'excluded by total cap' includes launches ranked after steady that overflow cap.")

# ---------------- Finding 6 ----------------
print()
print("=" * 70)
print("FINDING 6 — favorites rate reliability at low visits")
print("=" * 70)
for lo, hi, label in [(0, 1000, "visits<1000"), (1000, 5000, "1000<=v<5000"),
                      (5000, 25000, "5000<=v<25000")]:
    pos, neg = [], []
    false_high = []  # non-BO with fav>=0.06
    for cid in CASES:
        games, ref = load(cid)
        bo = set(ref.get("breakouts", []))
        for g in games:
            v = g["visits"]
            if not (lo <= v < hi): continue
            fav = g["favorites"] / v if v else 0
            (pos if g["id"] in bo else neg).append(fav)
            if g["id"] not in bo and fav >= 0.06:
                false_high.append((cid, g["id"], v, round(fav, 3)))
    print(f"{label}: BO n={len(pos)} median fav={statistics.median(pos) if pos else float('nan'):.4f} | "
          f"non-BO n={len(neg)} median fav={statistics.median(neg) if neg else float('nan'):.4f} | "
          f"AUC={auc(pos, neg):.3f} | non-BO with fav>=0.06: {len(false_high)}")
    if false_high[:6]: print("   examples:", false_high[:6])
print()
print("F6b — launch-gate population: active<=4 & fav>=0.06 & session>=12, split by visits")
for lo, hi, label in [(0, 1000, "v<1000"), (1000, 5000, "1000-5000"), (5000, 25000, "5000+")]:
    n_bo = n_nb = 0
    for cid in CASES:
        games, ref = load(cid)
        bo = set(ref.get("breakouts", []))
        for g in games:
            v = g["visits"]
            if not (lo <= v < hi): continue
            daily = g["daily_visits"]
            active = sum(x > 0 for x in daily)
            fav = g["favorites"] / v if v else 0
            if active <= 4 and fav >= 0.06 and g["avg_session_min"] >= 12:
                if g["id"] in bo: n_bo += 1
                else: n_nb += 1
    print(f"  {label}: pass launch gate BO={n_bo} non-BO={n_nb}")

# ---------------- Finding 7 ----------------
print()
print("=" * 70)
print("FINDING 7 — feature separation (eligible games only: visits<25000)")
print("=" * 70)
print("NOTE: 'eligible' here = visits<25000 (all games the program may pick).")
print("Features computed for every such game; AUC vs breakout label.")
