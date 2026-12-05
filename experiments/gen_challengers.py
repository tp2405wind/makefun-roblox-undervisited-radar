"""Generate all challenger main.py files from the baseline (read-only source).
Each challenger changes ONE thing; replacements are asserted exactly-once.
Run: python3 experiments/gen_challengers.py
Outputs: experiments/finding3/*.py, finding5/*.py, finding6/*.py, finding7/*.py
"""
import pathlib

REPO = pathlib.Path(__file__).resolve().parent.parent
BASE = (REPO / "main.py").read_text()
EXP = REPO / "experiments"

def make(subdir, name, replacements, header_note):
    src = BASE
    for old, new in replacements:
        assert src.count(old) == 1, f"{name}: replacement not unique/found: {old[:80]!r} (count {src.count(old)})"
        src = src.replace(old, new)
    header = ('"""Challenger: ' + header_note + '\n'
              'Derived from baseline main.py by experiments/gen_challengers.py; '
              'only the noted part differs. Stdlib only.\n"""\n')
    # insert header after baseline docstring: baseline starts with its own docstring;
    # prepend our header as a comment block instead to keep file simple.
    src = "# " + header_note + "\n# Derived from baseline main.py; only the noted part differs. Stdlib only.\n" + src
    out = EXP / subdir / name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(src)
    print("wrote", out)

FORECAST_OLD = """            level = (daily[-1] + sum(daily[-3:]) / 3) / 2
            growth = min(0.12, max(0, relative_slope))
            future = level * sum((1 + growth) ** day for day in range(1, 31))
            prediction = visits + future * (1 + favorites) * (session / 10) ** 0.2"""

REL_OLD = """            released_days = daily[-game["days_since_release"]:]
            relative_slope, _ = trend([math.log1p(value) for value in released_days])"""

# ---------------- Finding 3 ----------------
# (a) damped phi=0.90
make("finding3", "f3a_damped_phi090.py", [(
    FORECAST_OLD,
    """            level = (daily[-1] + sum(daily[-3:]) / 3) / 2
            growth = min(0.12, max(0, relative_slope))
            # Damped geometric forecast (phi=0.90): daily growth rate decays
            # as growth * phi**(d-1); future = level * sum of cumulative products.
            future = 0.0
            cumulative = 1.0
            for day in range(1, 31):
                cumulative *= (1 + growth * (0.90 ** (day - 1)))
                future += level * cumulative
            prediction = visits + future * (1 + favorites) * (session / 10) ** 0.2""")],
    "F3a damped trend phi=0.90 — only the 30-day forecast changes (classification/gate/cap untouched).")
# (a) damped phi=0.95
make("finding3", "f3a_damped_phi095.py", [(
    FORECAST_OLD,
    """            level = (daily[-1] + sum(daily[-3:]) / 3) / 2
            growth = min(0.12, max(0, relative_slope))
            # Damped geometric forecast (phi=0.95).
            future = 0.0
            cumulative = 1.0
            for day in range(1, 31):
                cumulative *= (1 + growth * (0.95 ** (day - 1)))
                future += level * cumulative
            prediction = visits + future * (1 + favorites) * (session / 10) ** 0.2""")],
    "F3a damped trend phi=0.95 — only the 30-day forecast changes.")
# (b) Holt damped trend on log daily
make("finding3", "f3b_holt_damped.py", [(
    FORECAST_OLD,
    """            # Holt damped trend on log1p(released days): alpha=0.5, beta=0.3,
            # phi=0.9. Forecast in log space, then expm1 and sum 30 days.
            # Trend clipped to baseline growth range [0, 0.12] for comparability.
            released = daily[-game["days_since_release"]:]
            logs = [math.log1p(v) for v in released]
            alpha, beta, phi = 0.5, 0.3, 0.9
            lev = logs[0]
            tr, _ = trend(logs)
            for val in logs[1:]:
                prev_lev = lev
                lev = alpha * val + (1 - alpha) * (lev + tr)
                tr = beta * (lev - prev_lev) + (1 - beta) * tr
            tr = min(0.12, max(0, tr))
            future = 0.0
            phi_pow_sum = 0.0
            for day in range(1, 31):
                phi_pow_sum += phi ** day
                future += math.expm1(lev + tr * phi_pow_sum)
            prediction = visits + future * (1 + favorites) * (session / 10) ** 0.2""")],
    "F3b Holt damped trend (alpha=0.5, beta=0.3, phi=0.9) on log daily — only the forecast changes.")
# (c) Theil-Sen robust slope
make("finding3", "f3c_theilsen.py", [
    ("""def trend(values):""",
     """def theil_sen(values):
    slopes = []
    n = len(values)
    for i in range(n):
        for j in range(i + 1, n):
            slopes.append((values[j] - values[i]) / (j - i))
    slopes.sort()
    m = len(slopes)
    return slopes[m // 2] if m % 2 else (slopes[m // 2 - 1] + slopes[m // 2]) / 2


def trend(values):"""),
    (REL_OLD,
     """            released_days = daily[-game["days_since_release"]:]
            relative_slope = theil_sen([math.log1p(value) for value in released_days])""")],
    "F3c Theil-Sen robust slope on log1p(released days) instead of OLS — slope estimator only (also feeds fast_count, same single change).")
# (d) recent momentum: last-7-day slope
make("finding3", "f3d_momentum7.py", [(
    REL_OLD,
    """            released_days = daily[-game["days_since_release"]:]
            relative_slope, _ = trend([math.log1p(value) for value in released_days[-7:]])""")],
    "F3d recent momentum — relative_slope from the last 7 days only, instead of all released days.")
# (e) ensemble: mean of baseline + damped(0.95) + momentum7 predictions
make("finding3", "f3e_ensemble.py", [(
    FORECAST_OLD,
    """            level = (daily[-1] + sum(daily[-3:]) / 3) / 2
            growth = min(0.12, max(0, relative_slope))
            future_base = level * sum((1 + growth) ** day for day in range(1, 31))
            # damped phi=0.95 component
            fut_d = 0.0
            cum = 1.0
            for day in range(1, 31):
                cum *= (1 + growth * (0.95 ** (day - 1)))
                fut_d += level * cum
            # momentum-7 component
            rel7, _ = trend([math.log1p(v) for v in daily[-game["days_since_release"]:][-7:]])
            g7 = min(0.12, max(0, rel7))
            fut_m = level * sum((1 + g7) ** day for day in range(1, 31))
            mult = (1 + favorites) * (session / 10) ** 0.2
            prediction = visits + (future_base + fut_d + fut_m) / 3 * mult""")],
    "F3e ensemble — prediction = mean of baseline + damped(0.95) + momentum-7 forecasts; gate uses the mean.")

# ---------------- Finding 5 ----------------
TAIL_OLD = """    ranked = [game_id for _, _, game_id in sorted(steady)]
    ranked.extend(game_id for _, game_id in sorted(launches)[:2])
    return ranked[:cap]"""
# unified interleaved score: prediction (steady) vs launch score on one scale
make("finding5", "f5_unified.py", [(
    TAIL_OLD,
    """    # Unified ranking: one scale for every qualifying game — steady games by
    # their forecast prediction, launches by their launch score (both are
    # 30-day-visits-magnitude numbers with thresholds 150k / 200k).
    # Rollover steady games still sort after non-rollover ones; launches count
    # as non-rollover. NO separate launch cap of 2; the common cap applies.
    # Tuples are (rollover, -value, id); ascending sort puts the largest value first.
    combined = [(r, neg, gid) for r, neg, gid in steady]
    combined += [(False, neg, gid) for neg, gid in launches]
    return [gid for _, _, gid in sorted(combined)[:cap]]""")],
    "F5 unified score — steady and launches ranked on one scale (prediction vs launch score), no cap-2, common cap only.")
# no cap-2, steady-first kept
make("finding5", "f5b_nocap2.py", [(
    "    ranked.extend(game_id for _, game_id in sorted(launches)[:2])",
    "    ranked.extend(game_id for _, game_id in sorted(launches))")],
    "F5b no launch cap-2 — launches still rank after steady, but fill all remaining slots up to the common cap.")

# ---------------- Finding 6 ----------------
FAV_OLD = """        favorites = game["favorites"] / visits if visits else 0"""
for alpha in (50, 200, 1000):
    make("finding6", f"f6_bayes_a{alpha}.py", [
        ("""def shortlist(games):
    steady_count = 0""",
         f"""def shortlist(games):
    # Bayesian prior: median favorites rate over the whole snapshot.
    _rates = sorted(g["favorites"] / g["visits"] for g in games if g["visits"])
    prior = _rates[len(_rates) // 2] if _rates else 0.05
    steady_count = 0"""),
        (FAV_OLD,
         f"""        fav_raw = game["favorites"] / visits if visits else 0
        favorites = (game["favorites"] + {alpha} * prior) / (visits + {alpha}) if visits else 0""")],
        f"F6 Bayesian smoothing alpha={alpha} — fav_smooth=(favorites+alpha*prior)/(visits+alpha), prior= snapshot median fav rate; replaces raw fav rate in multiplier AND launch gate/tier.")

# ---------------- Finding 7 ----------------
APPEND_OLD = """            if prediction >= 150_000:
                rollover = trend(daily[-4:])[0] < 0
                steady.append((rollover, -prediction, game_id))"""
# F7 momentum-3 ranking multiplier
make("finding7", "f7_momentum3.py", [(
    APPEND_OLD,
    """            if prediction >= 150_000:
                rollover = trend(daily[-4:])[0] < 0
                # momentum_3d = log1p(mean last3) - log1p(mean prev3), clipped [0,1]
                if len(daily) >= 6:
                    mom3 = math.log1p(sum(daily[-3:]) / 3) - math.log1p(sum(daily[-6:-3]) / 3)
                else:
                    mom3 = 0.0
                rank_score = prediction * (1 + 0.5 * min(1.0, max(0.0, mom3)))
                steady.append((rollover, -rank_score, game_id))""")],
    "F7 momentum-3 ranking — steady sort key becomes prediction*(1+0.5*clip(mom3,0,1)); gate still on raw prediction.")
# F7 required-growth ranking
make("finding7", "f7_reqgrowth.py", [(
    APPEND_OLD,
    """            if prediction >= 150_000:
                rollover = trend(daily[-4:])[0] < 0
                # required daily growth r s.t. visits + level*sum((1+r)^k, k=1..30) >= 100k
                need = max(0.0, 100_000 - visits)
                def _fut(r):
                    return level * sum((1 + r) ** k for k in range(1, 31))
                if _fut(0) >= need:
                    req = 0.0
                elif _fut(0.5) < need:
                    req = 0.5
                else:
                    lo, hi = 0.0, 0.5
                    for _ in range(40):
                        mid = (lo + hi) / 2
                        if _fut(mid) >= need:
                            hi = mid
                        else:
                            lo = mid
                    req = hi
                steady.append((rollover, req, game_id))""")],
    "F7 required-growth ranking — steady sorted by required daily growth ascending (easiest to reach 100k first); gate still on raw prediction.")
# F7 combo: log(pred) - 2*req + 0.5*clip(mom3,0,1)
make("finding7", "f7_combo_mom3_req.py", [(
    APPEND_OLD,
    """            if prediction >= 150_000:
                rollover = trend(daily[-4:])[0] < 0
                if len(daily) >= 6:
                    mom3 = math.log1p(sum(daily[-3:]) / 3) - math.log1p(sum(daily[-6:-3]) / 3)
                else:
                    mom3 = 0.0
                need = max(0.0, 100_000 - visits)
                def _fut(r):
                    return level * sum((1 + r) ** k for k in range(1, 31))
                if _fut(0) >= need:
                    req = 0.0
                elif _fut(0.5) < need:
                    req = 0.5
                else:
                    lo, hi = 0.0, 0.5
                    for _ in range(40):
                        mid = (lo + hi) / 2
                        if _fut(mid) >= need:
                            hi = mid
                        else:
                            lo = mid
                    req = hi
                # heuristic weights, NOT fitted: log-scale combo of two features
                combo = math.log(prediction) - 2 * req + 0.5 * min(1.0, max(0.0, mom3))
                steady.append((rollover, -combo, game_id))""")],
    "F7 combo — steady sort key log(prediction) - 2*required_growth + 0.5*clip(mom3,0,1) (heuristic weights, not fitted); gate unchanged.")
print("done")
