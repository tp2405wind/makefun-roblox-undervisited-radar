"""Finding 5 synthetic: does the launch channel ever get displaced?
Take p08 (14 qualifying steady games, cap 10) and inject ONE qualifying launch
game with a large launch score. Check list membership under baseline / unified /
no-cap2. No outcomes exist for synthetic games, so this tests MECHANISM only
(structural displacement), not score.
Run: python3 experiments/finding5/synthetic.py
"""
import json, subprocess, sys
from pathlib import Path

PY = "/home/hatch/.local/share/uv/python/cpython-3.13.18-linux-x86_64-gnu/bin/python3.13"
REPO = Path(__file__).resolve().parent.parent.parent
KIT = REPO.parent / "kit"

def run_candidate(path, games):
    data = json.dumps({"snapshot_date": "2025-07-02", "games": games}).encode()
    p = subprocess.run([PY, str(path)], input=data, capture_output=True, timeout=30)
    return json.loads(p.stdout.decode().strip() or "[]")

games = json.loads((KIT / "examples" / "input" / "p08.in").read_text())["games"]
launch = {"id": "gSYNLAUNCH", "name": "Synthetic Launch", "creator": "syn",
          "visits": 2000, "favorites": 300, "avg_session_min": 20,
          "days_since_release": 3,
          "daily_visits": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 300, 900, 2000]}
# launch score check: last3=3200, vel=2000/1066.7=1.875, tier=1.2 (fav 0.15)
# score = 3200*(1+8*0.15)*20*1.875*1.2 = 316,800 >= 200,000 -> qualifies
games2 = games + [launch]
cands = {"baseline": REPO / "main.py",
         "f5_unified": REPO / "experiments" / "finding5" / "f5_unified.py",
         "f5b_nocap2": REPO / "experiments" / "finding5" / "f5b_nocap2.py"}
for name, path in cands.items():
    picks = run_candidate(path, games2)
    print(f"{name:12s} picks={len(picks)} synthetic launch included: {'gSYNLAUNCH' in picks} "
          f"(rank {picks.index('gSYNLAUNCH') + 1 if 'gSYNLAUNCH' in picks else '-'})")
print()
print("Reading: with 14 qualifying steady games and cap 10, the steady-first order")
print("fills the list before any launch is considered, so a qualifying launch is")
print("structurally excluded under baseline — the double penalty (after steady +")
print("cap 2 + common cap) is REAL as a mechanism. On dev it cost 0 breakouts")
print("(no qualifying launch BO was ever displaced; viral weeks had 0 qualifying")
print("launches at all), so the mechanism matters only if hidden viral weeks")
print("contain qualifying launches, which dev cannot show.")
