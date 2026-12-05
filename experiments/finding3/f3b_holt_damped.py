# F3b Holt damped trend (alpha=0.5, beta=0.3, phi=0.9) on log daily — only the forecast changes.
# Derived from baseline main.py; only the noted part differs. Stdlib only.
"""Rank eligible games by projected traffic and early launch engagement."""

import json
import math
import os
import sys
from pathlib import Path


def trend(values):
    center = (len(values) - 1) / 2
    mean = sum(values) / len(values)
    x_variance = sum((day - center) ** 2 for day in range(len(values)))
    y_variance = sum((value - mean) ** 2 for value in values)
    covariance = sum(
        (day - center) * (value - mean) for day, value in enumerate(values)
    )
    slope = covariance / x_variance
    r_squared = covariance**2 / (x_variance * y_variance) if y_variance else 0
    return slope, r_squared


def shortlist(games):
    steady_count = 0
    fast_count = 0
    steady = []
    launches = []
    for game in games:
        visits = game["visits"]
        if visits >= 25_000:
            continue
        daily = game["daily_visits"]
        active = sum(value > 0 for value in daily)
        favorites = game["favorites"] / visits if visits else 0
        session = game["avg_session_min"]
        game_id = game["id"]
        slope, r_squared = trend(daily)

        if active >= 7 and slope > 0.07 and r_squared > 0.6:
            steady_count += 1
            # Estimate relative daily growth using only days since release.
            released_days = daily[-game["days_since_release"]:]
            relative_slope, _ = trend([math.log1p(value) for value in released_days])
            fast_count += relative_slope > 0.09
            # Holt damped trend on log1p(released days): alpha=0.5, beta=0.3,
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
            prediction = visits + future * (1 + favorites) * (session / 10) ** 0.2
            if prediction >= 150_000:
                rollover = trend(daily[-4:])[0] < 0
                steady.append((rollover, -prediction, game_id))
        elif active <= 4 and favorites >= 0.06 and session >= 12:
            last3 = sum(daily[-3:])
            velocity = daily[-1] / max(1, last3 / 3)
            tier = 1 + 0.1 * (favorites >= 0.08) + 0.1 * (favorites >= 0.10)
            score = last3 * (1 + 8 * favorites) * session * velocity * tier
            if score >= 200_000:
                launches.append((-score, game_id))

    if len(games) >= 100 and (steady_count < 3 or fast_count < 3):
        return []
    cap = 10 if steady_count >= 30 else 7 if steady_count >= 18 else 4
    ranked = [game_id for _, _, game_id in sorted(steady)]
    ranked.extend(game_id for _, game_id in sorted(launches)[:2])
    return ranked[:cap]


def solve(source, destination):
    json.dump(shortlist(json.load(source)["games"]), destination)
    destination.write("\n")


def main():
    input_dir = Path(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))
    inputs = sorted(input_dir.glob("*.in"))
    if not inputs:
        solve(sys.stdin, sys.stdout)
        return

    snapshot = inputs[0]
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    output = output_dir / snapshot.with_suffix(".out").name
    with snapshot.open(encoding="utf-8") as source, output.open(
        "w", encoding="utf-8"
    ) as destination:
        solve(source, destination)


if __name__ == "__main__":
    main()
