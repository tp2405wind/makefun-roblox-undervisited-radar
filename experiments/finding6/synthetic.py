"""Finding 6 synthetic: tiny-denominator favorites rate.
Game A: visits=60, favorites=12 (raw fav 0.20) — 12 people loved it.
Game B: visits=5000, favorites=250 (raw fav 0.05).
Both are launch-archetype (active<=4, session>=12) with identical daily shape
scaled to their visits. Check launch-gate pass under baseline vs alpha=1000.
This tests the MECHANISM (smoothing pulls tiny samples toward the prior);
it says nothing about hidden scores.
Run: python3 experiments/finding6/synthetic.py
"""
import json, subprocess, math
from pathlib import Path

PY = "/home/hatch/.local/share/uv/python/cpython-3.13.18-linux-x86_64-gnu/bin/python3.13"
REPO = Path(__file__).resolve().parent.parent.parent

def run_candidate(path, games):
    data = json.dumps({"snapshot_date": "2025-07-02", "games": games}).encode()
    p = subprocess.run([PY, str(path)], input=data, capture_output=True, timeout=30)
    return json.loads(p.stdout.decode().strip() or "[]")

def launch_game(gid, visits, favs):
    # daily shape scaled so last3 velocity is high; active days = 3
    last = max(1, visits // 10)
    daily = [0] * 11 + [last // 3, last // 2, last]
    return {"id": gid, "name": gid, "creator": "syn", "visits": visits,
            "favorites": favs, "avg_session_min": 15,
            "days_since_release": 3, "daily_visits": daily}

# filler steady games so the snapshot passes the gate (steady>=3, fast>=3):
# reuse a minimal filler: many copies of a steady grower from p01 would be easier;
# instead just report the launch-gate decision directly by running candidates on a
# snapshot of only the two synthetic games plus 120 flat games (gate -> [] for all,
# so instead compute the gate decision analytically below AND via candidate on a
# real snapshot with the games injected).
KIT = REPO.parent / "kit"
base_games = json.loads((KIT / "examples" / "input" / "p02.in").read_text())["games"]
a = launch_game("gTINY", 60, 12)
b = launch_game("gBIG", 5000, 250)
for label, g in [("A tiny  v=60 fav=12 (raw 0.20)", a), ("B large v=5000 fav=250 (raw 0.05)", b)]:
    raw = g["favorites"] / g["visits"]
    prior = 0.047  # approx snapshot median
    s1000 = (g["favorites"] + 1000 * prior) / (g["visits"] + 1000)
    s200 = (g["favorites"] + 200 * prior) / (g["visits"] + 200)
    print(f"{label}: raw={raw:.3f} smoothed a200={s200:.3f} a1000={s1000:.3f} "
          f"-> launch gate (>=0.06): raw={'PASS' if raw >= 0.06 else 'fail'}, "
          f"a200={'PASS' if s200 >= 0.06 else 'fail'}, a1000={'PASS' if s1000 >= 0.06 else 'fail'}")
print()
print("Note: the launch SCORE (>=200k) also needs last-3 volume, so a tiny-visits")
print("game almost never qualifies on score alone; the fav gate is rarely the")
print("binding constraint. Smoothing's practical effect is therefore small even")
print("in the synthetic case — it only flips games with visits of order ~100.")
games2 = base_games + [a, b]
for name, path in [("baseline", REPO / "main.py"),
                   ("f6_bayes_a1000", REPO / "experiments" / "finding6" / "f6_bayes_a1000.py")]:
    picks = run_candidate(path, games2)
    print(f"{name:16s} synthetic games picked: {[x for x in picks if x.startswith('gTINY') or x.startswith('gBIG')]}")
