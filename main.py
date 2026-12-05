"""Rank eligible Roblox games by evidence of sustained growth."""

import json
import os
from math import expm1, log1p
from pathlib import Path
import sys


def fit(points):
    """Return the least-squares slope and coefficient of determination."""
    count = len(points)
    if count < 2:
        return 0.0, 0.0
    mean_day = sum(day for day, _ in points) / count
    mean_value = sum(value for _, value in points) / count
    day_variation = sum((day - mean_day) ** 2 for day, _ in points)
    value_variation = sum((value - mean_value) ** 2 for _, value in points)
    covariance = sum(
        (day - mean_day) * (value - mean_value) for day, value in points
    )
    if not day_variation or not value_variation:
        return 0.0, 0.0
    return covariance / day_variation, covariance**2 / (day_variation * value_variation)


def rank(snapshot):
    games = snapshot["games"] if isinstance(snapshot, dict) else snapshot
    steady = []
    launches = []
    steady_count = fast_count = 0

    for game in games:
        visits = game["visits"]
        if visits >= 25_000:
            continue
        daily = game["daily_visits"]
        active = [(day, log1p(max(0, value))) for day, value in enumerate(daily) if value]
        slope, fit_quality = fit(list(enumerate(daily)))
        growth, _ = fit(active)
        favorite_rate = game["favorites"] / visits if visits else 0.0
        session = game["avg_session_min"]
        game_id = game["id"]
        last_three = sum(daily[-3:])
        recent_slope, _ = fit(list(enumerate(daily[-4:])))
        rollover = slope > 0 and recent_slope < 0

        if len(active) >= 5 and slope > 0.07 and fit_quality > 0.6:
            steady_count += 1
            fast_count += growth > 0.09
            gain = visits * expm1(30 * min(growth, 0.12) * fit_quality)
            # A large lifetime total can obscure a weak current run rate.
            recent_share = min(1.0, 8 * max(0, last_three) / visits) if visits else 0.0
            forecast = visits + gain * recent_share * (1 + 8 * favorite_rate) * (session / 10)
            if forecast >= 150_000:
                steady.append((forecast * (0.6 if rollover else 1), game_id))
        elif len(active) <= 4 and favorite_rate >= 0.06 and session >= 12:
            velocity_bonus = 1 + min(0.25, max(0, growth))
            favorites_bonus = 1.15 if favorite_rate >= 0.10 else 1
            score = last_three * (1 + 8 * favorite_rate) * session
            score *= velocity_bonus * favorites_bonus
            if score >= 200_000:
                launches.append((score * (0.6 if rollover else 1), game_id))

    if len(games) >= 100 and min(steady_count, fast_count) < 3:
        return []
    limit = 10 if steady_count >= 30 else 7 if steady_count >= 18 else 4
    candidates = sorted(steady, reverse=True) + sorted(launches, reverse=True)[:2]
    return [game_id for _, game_id in candidates[:limit]]


def write_answer(source, destination):
    json.dump(rank(json.load(source)), destination, separators=(",", ":"))
    destination.write("\n")


def main():
    input_dir = Path(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    inputs = sorted(input_dir.glob("*.in"))
    if not inputs:
        write_answer(sys.stdin, sys.stdout)
        return
    output_dir.mkdir(parents=True, exist_ok=True)
    for path in inputs:
        with path.open(encoding="utf-8") as source:
            with (output_dir / path.with_suffix(".out").name).open(
                "w", encoding="utf-8"
            ) as destination:
                write_answer(source, destination)


if __name__ == "__main__":
    main()
