"""Synthetic snapshot generator for Roblox Undervisited Radar verification.

Generates simulated snapshots in the same *shape* as the kit examples
(240-340 games, 14 daily counts, 8 fields/game) following RULES.txt
"How the snapshots are made": 4 week kinds (quiet/normal/viral/no-breakout),
5 archetypes (launch / steady grower / 1-day spike / fading / flat),
platform drift per week kind, staying power noisy in favorites share +
session length, and a few flat games that only start rising after the
snapshot. The future 30 days are simulated, so each snapshot ships with
its own ground-truth breakouts (visits + 30d >= 100_000, eligible only).

Fitted parameters come from the 13 dev cases (see synth-README.md for the
table and what is guesswork). The generator is deterministic per seed.

PURPOSE: plausibility / stability checks only (does a challenger behave
sanely on fresh simulated weeks? does the gate flip?). Synthetic scores
are NOT evidence about the hidden score: the hidden simulation's true
parameters are unknown, and this generator was fitted to 13 cases.

Usage:
    python3 synth.py --week quiet --seed 1 --out /tmp/synth-quiet-1.json
    python3 synth.py --sweep baseline.py --n 12   # score a candidate on
        12 synthetic snapshots per week kind (48 total), fixed seeds.
"""
import argparse
import json
import math
import random
import subprocess
import sys

# ---------------------------------------------------------------- fitted
# Archetype shares among ELIGIBLE games, per week kind, from the 13 dev
# cases (classifier: launch active<=4; steady raw-slope>0.07 & R2>0.6;
# spike max>=3x median & last-day<=0.5*max; fading slope<-0.05; else flat).
SHARES = {
    "quiet":   {"launch": 0.13, "steady": 0.13, "spike": 0.08, "fading": 0.43, "flat": 0.23},
    "normal":  {"launch": 0.14, "steady": 0.18, "spike": 0.08, "fading": 0.25, "flat": 0.35},
    "viral":   {"launch": 0.11, "steady": 0.27, "spike": 0.09, "fading": 0.13, "flat": 0.41},
    "nobreak": {"launch": 0.13, "steady": 0.05, "spike": 0.08, "fading": 0.50, "flat": 0.23},
}
# Breakout-count ranges per week kind (RULES.txt); a generated week is
# kept only when its breakout count falls in range (rejection sampling,
# as RULES describes the real simulation doing).
BO_RANGE = {"quiet": (2, 4), "normal": (4, 8), "viral": (11, 18), "nobreak": (0, 0)}
# Platform drift: additive log-growth per day applied to every game's
# future (and, weakly, to its snapshot trend). Fitted from the established
# games' log-slope per dev case: viral +0.019..+0.043, normal -0.006..+0.017,
# quiet +0.003..+0.013, nobreak -0.018..-0.011. Midpoints, rounded.
DRIFT = {"quiet": -0.002, "normal": 0.005, "viral": 0.030, "nobreak": -0.014}
# Per-archetype daily log-growth (mean, sd) fitted from dev rel-slopes
# (log-slope on released days): steady med 0.098, fading med -0.026,
# flat med 0.014, spike med 0.132 (spike's slope is pre-spike ramp),
# launch med 0.0 (wide spread).
GROWTH = {
    "launch": (0.00, 0.12),
    "steady": (0.10, 0.05),
    "spike": (0.05, 0.08),
    "fading": (-0.03, 0.02),
    "flat": (0.01, 0.02),
}
# Last-3-days level (median daily visits) per archetype, dev fit.
LEVEL = {"launch": 264, "steady": 226, "spike": 328, "fading": 65, "flat": 79}
# days_since_release: (low, median-ish, high) — sampled log-uniform-ish.
DSR = {"launch": (1, 4), "steady": (7, 60), "spike": (14, 200),
       "fading": (14, 400), "flat": (14, 400)}
NOISE_SD = 0.55        # multiplicative lognormal noise on daily visits.
# Dev daily series are noisy: among eligible active>=7 games the raw-trend
# R2 median is 0.27 and only 27% exceed 0.6. sd 0.25 made series far too
# smooth (steady counts 2-3x dev); 0.55 reproduces the dev R2 profile.
# Week-type shift of every game's log-growth (platform drift shows up in
# growth, not just in the future): fitted so P(rel-slope>0.09 | steady
# passer) matches dev -- quiet ~0.35, normal ~0.72, viral ~0.70,
# nobreak ~0.0 (dev fast counts: quiet 5-11, normal 18-21, viral 30-40,
# nobreak 0). Without the shift, nobreak weeks grew fast growers and the
# gate never fired on synthetic nobreak weeks.
GSHIFT = {"quiet": -0.03, "normal": 0.015, "viral": 0.01, "nobreak": -0.10}
FUTURE_NOISE_SD = 0.15  # noise on the 30 simulated future days
# Future growth persists only partially: a game's snapshot growth fades
# (calibrated so breakout counts land in the RULES ranges: without decay
# the generator produced 6-21 breakouts even in quiet weeks, vs 2-4 in
# dev). Launches fade fastest (many die the next day, per RULES/model
# notes); spikes decay outright.
PERSIST = {"launch": 0.30, "steady": 0.60, "spike": 0.0,
           "fading": 0.60, "flat": 0.60}
ESTABLISHED_SHARE = 0.35  # ~1/3 of games have >=25_000 visits (RULES)
LATE_RISER_P = 0.025   # flat games that only start rising after snapshot
LATE_RISER_SLOPE = 0.10
# Staying power: favorites share / session. Dev medians are nearly
# identical across archetypes (fav ~0.05, sess ~13), so the signal lives
# in the tails; future breakouts get a modest boost (GUESS, see README).
FAV_MU, FAV_SD = 0.055, 0.035
SESS_MU, SESS_SD = 13.5, 5.0
BO_FAV_BOOST, BO_SESS_BOOST = 0.03, 4.0


def _lognorm(rng, median, sigma):
    return median * math.exp(rng.gauss(0, sigma))


def _daily_series(rng, archetype, dsr, level_last, growth, drift, week_type):
    """14 daily counts, oldest first. Leading zeros before release.

    Dev series are (roughly) LINEAR/concave ramps in raw space, not
    geometric: a steady passer can have raw R2 0.6-0.9 with a recent
    log-slope of only 0.01-0.08 (e.g. p10 g81721, p12 g53071). A pure
    log-geometric generator couples raw-R2 passing to high rel-slope, so
    nearly every synthetic steady passer was also "fast" -- unlike dev,
    where fast/steady is ~0.35 quiet, ~0.72 normal, ~0.70 viral, 0.0
    nobreak. So the snapshot series is a concave ramp
    L * (a + (1-a) * ((i+1)/14)^0.7) with multiplicative noise; the
    starting fraction `a` is flatter in slow weeks (nobreak) and steeper
    for steady growers. `growth` still drives the FUTURE (with
    persistence), not the snapshot shape.
    """
    # The snapshot ramp must be COUPLED to the same growth that drives the
    # future: in dev, a game's snapshot log-slope predicts its future
    # (noisily). An earlier version drew the ramp shape independently of
    # `growth`, which made the baseline's rel-slope signal pure noise and
    # synthetic breakout weeks nearly unwinnable (baseline quiet raw 0.0).
    # Linear ramp from a*L to L has log-slope ~ ln(1/a)/13, so
    # a = exp(-13*g) ties the two; a lognormal jitter keeps the link noisy.
    if archetype in ("steady", "launch"):
        g_snap = max(0.005, growth)
        a = min(0.95, max(0.08, math.exp(-13 * g_snap) * math.exp(rng.gauss(0, 0.35))))
    elif archetype == "flat":
        a = rng.uniform(0.80, 0.97)
    else:  # fading / spike: flattish base, spike overrides below
        a = rng.uniform(0.70, 0.95)
    noise_sd = {"steady": 0.15, "launch": 0.25, "spike": 0.20,
                "fading": 0.30, "flat": 0.35}[archetype]
    vals = []
    for i in range(14):
        shape = a + (1 - a) * ((i + 1) / 14.0)  # linear ramp (p=1)
        if archetype == "fading":
            shape = (2 - a) - (1 - a) * ((i + 1) / 14.0)  # declines
        vals.append(level_last * shape * math.exp(rng.gauss(0, noise_sd)))
    if archetype == "spike":
        j = rng.randint(3, 10)
        base = vals[j]
        vals[j] = base * rng.uniform(3.0, 6.0)
        for i in range(j + 1, 14):
            vals[i] = vals[j] * math.exp(-0.45 * (i - j)) + base * 0.3
        vals[13] = max(0.0, base * rng.uniform(0.2, 0.6))
    active_days = min(14, dsr)
    for i in range(14 - active_days):
        vals[i] = 0.0
    return [max(0, int(round(v))) for v in vals]


def _future_30(rng, archetype, daily, growth, drift, late_riser=False):
    """Simulate 30 days after the snapshot; return total future visits."""
    level = float(daily[-1]) if daily[-1] > 0 else float(sum(daily[-3:])) / 3.0
    if level <= 0:
        return 0
    total = 0.0
    g = growth * PERSIST[archetype] + drift
    if archetype == "spike":
        g = -0.25  # spike fades within days (RULES)
    if archetype == "fading":
        g = min(g, -0.01)
    for d in range(1, 31):
        gg = g
        if late_riser and d >= 5:
            gg = LATE_RISER_SLOPE * PERSIST["flat"] + drift
        level = level * math.exp(gg + rng.gauss(0, FUTURE_NOISE_SD))
        total += max(0.0, level)
    return int(round(total))


def gen_snapshot(seed, week_type):
    """Return (snapshot_dict, outcomes_dict, breakouts_list). Deterministic."""
    rng = random.Random(seed)
    shares = SHARES[week_type]
    drift = DRIFT[week_type]
    lo, hi = BO_RANGE[week_type]
    for _attempt in range(300):
        n = rng.randint(270, 335)
        games, outcomes, breakouts = [], {}, []
        gid = 0
        for _ in range(n):
            gid += 1
            established = rng.random() < ESTABLISHED_SHARE
            if established:
                arch = rng.choice(["flat", "fading", "steady"])
                dsr = rng.randint(30, 900)
                level = _lognorm(rng, 200, 0.6)
                growth = rng.gauss(*GROWTH[arch]) + GSHIFT[week_type]
            else:
                arch = rng.choices(list(shares), weights=list(shares.values()))[0]
                dlo, dhi = DSR[arch]
                dsr = int(math.exp(rng.uniform(math.log(dlo), math.log(dhi))))
                level = _lognorm(rng, LEVEL[arch], 1.0)
                growth = rng.gauss(*GROWTH[arch]) + GSHIFT[week_type]
            daily = _daily_series(rng, arch, dsr, level, growth, drift, week_type)
            # visits: sum of window + pre-window history for old games
            s14 = sum(daily)
            if dsr <= 14:
                visits = s14
            else:
                visits = int(s14 * rng.uniform(2.0, 8.0))
            # force eligibility class by rescaling (preserves shape/growth)
            if established and visits < 25_000:
                scale = 30_000 / max(1, visits)
                daily = [int(round(v * scale)) for v in daily]
                visits = int(sum(daily) * rng.uniform(2.0, 8.0))
            if not established and visits >= 25_000:
                scale = 20_000 / max(1, visits)
                daily = [max(0, int(round(v * scale))) for v in daily]
                visits = sum(daily) if dsr <= 14 else int(sum(daily) * rng.uniform(2.0, 8.0))
                if visits >= 25_000:  # rescale once more, hard cap
                    scale = 20_000 / visits
                    daily = [max(0, int(round(v * scale))) for v in daily]
                    visits = sum(daily)
            # staying power; future breakouts get a tail boost (guess)
            fav_rate = min(0.35, max(0.005, rng.gauss(FAV_MU, FAV_SD)))
            sess = min(30.0, max(2.0, rng.gauss(SESS_MU, SESS_SD)))
            late = (arch == "flat" and rng.random() < LATE_RISER_P)
            future = _future_30(rng, arch, daily, growth, drift, late_riser=late)
            total = visits + future
            if not established and total >= 100_000:
                fav_rate = min(0.35, fav_rate + rng.uniform(0, BO_FAV_BOOST))
                sess = min(30.0, sess + rng.uniform(0, BO_SESS_BOOST))
            games.append({
                "id": f"g{gid}",
                "name": f"Game {gid}",
                "creator": f"creator{gid}",
                "visits": int(visits),
                "favorites": int(visits * fav_rate),
                "avg_session_min": round(sess, 1),
                "days_since_release": int(dsr),
                "daily_visits": daily,
            })
            outcomes[f"g{gid}"] = int(total)
            if not established and total >= 100_000:
                breakouts.append(f"g{gid}")
        if lo <= len(breakouts) <= hi:
            snap = {"snapshot_date": "2026-12-05", "games": games}
            return snap, outcomes, breakouts
    raise RuntimeError(f"could not generate {week_type} week in range {lo}-{hi}")


def ndcg(picks, truth):
    T = set(truth)
    if not picks:
        return 1.0 if not T else 0.0
    gain = sum(1 / math.log2(i + 2) for i, p in enumerate(picks) if p in T)
    n = max(len(picks), min(len(T), 10))
    ideal = sum(1 / math.log2(i + 2) for i in range(n))
    return gain / ideal if ideal else 0.0


def run_candidate(candidate, snap):
    py = "/home/hatch/.local/share/uv/python/cpython-3.13.18-linux-x86_64-gnu/bin/python3.13"
    data = (json.dumps(snap) + "\n").encode()
    r = subprocess.run([py, str(candidate)], input=data, capture_output=True, timeout=30)
    if r.returncode != 0:
        raise RuntimeError(f"candidate failed: {r.stderr.decode()[:300]}")
    return json.loads(r.stdout.decode())


def sweep(candidate, n_per_kind=12, seed0=5000):
    """Score a candidate on n_per_kind fresh snapshots per week kind."""
    rows = []
    kind_idx = {"quiet": 0, "normal": 1, "viral": 2, "nobreak": 3}
    for kind in ["quiet", "normal", "viral", "nobreak"]:
        for i in range(n_per_kind):
            snap, outcomes, bo = gen_snapshot(seed0 + kind_idx[kind] * 1000 + i, kind)
            picks = run_candidate(candidate, snap)
            bar = 0.4
            sc = ndcg(picks, bo)
            rows.append((kind, i, sc, sc >= bar - 1e-9, len(picks), len(bo)))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--week", default="quiet")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="")
    ap.add_argument("--sweep", default="")
    ap.add_argument("--n", type=int, default=12)
    args = ap.parse_args()
    if args.sweep:
        rows = sweep(args.sweep, args.n)
        from collections import defaultdict
        agg = defaultdict(lambda: [0, 0, 0.0])
        for kind, i, sc, ok, npick, nbo in rows:
            agg[kind][0] += ok
            agg[kind][1] += 1
            agg[kind][2] += sc
            print(f"{kind:8s} seed#{i:2d} score={sc:.4f} {'PASS' if ok else 'fail'} picks={npick} BO={nbo}")
        print("--- summary (bar 0.4; synthetic only, NOT hidden evidence) ---")
        tot_p = tot_n = 0
        for kind in ["quiet", "normal", "viral", "nobreak"]:
            p, t, s = agg[kind]
            tot_p += p
            tot_n += t
            print(f"{kind:8s} pass {p}/{t} mean_raw {s / t:.4f}")
        print(f"TOTAL pass {tot_p}/{tot_n}")
        return
    snap, outcomes, bo = gen_snapshot(args.seed, args.week)
    print(f"week={args.week} seed={args.seed} games={len(snap['games'])} "
          f"breakouts={len(bo)} {bo}")
    if args.out:
        with open(args.out, "w") as f:
            json.dump(snap, f)
            f.write("\n")
        with open(args.out + ".truth.json", "w") as f:
            json.dump({"breakouts": bo, "outcomes": outcomes}, f)
        print(f"wrote {args.out} (+ .truth.json)")


if __name__ == "__main__":
    main()
