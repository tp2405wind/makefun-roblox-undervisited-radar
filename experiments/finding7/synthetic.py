"""Finding 7 synthetic: ranking sensitivity to momentum-3.
Two steady games identical except the last-3-days shape: one flat, one surging.
Check whether f7_momentum3.py re-ranks the surging game above the flat one
while baseline (prediction order) does not. Mechanism check only.
Run: python3 experiments/finding7/synthetic.py
"""
import json, subprocess
from pathlib import Path

PY = "/home/hatch/.local/share/uv/python/cpython-3.13.18-linux-x86_64-gnu/bin/python3.13"
REPO = Path(__file__).resolve().parent.parent.parent
KIT = REPO.parent / "kit"

def run_candidate(path, games):
    data = json.dumps({"snapshot_date": "2025-07-02", "games": games}).encode()
    p = subprocess.run([PY, str(path)], input=data, capture_output=True, timeout=30)
    return json.loads(p.stdout.decode().strip() or "[]")

# base snapshot p03 (has steady games + passes gate); inject two synthetic steady games
games = json.loads((KIT / "examples" / "input" / "p03.in").read_text())["games"]
flat = {"id": "gSYNFLAT", "name": "flat", "creator": "syn", "visits": 10000,
        "favorites": 700, "avg_session_min": 15, "days_since_release": 14,
        "daily_visits": [1000, 1080, 1160, 1240, 1320, 1400, 1480, 1560, 1640, 1720, 1800, 1880, 1960, 2040]}
surge = {"id": "gSYNSURGE", "name": "surge", "creator": "syn", "visits": 10000,
         "favorites": 700, "avg_session_min": 15, "days_since_release": 14,
         "daily_visits": [1000, 1080, 1160, 1240, 1320, 1400, 1480, 1560, 1640, 1720, 1800, 1880, 2400, 3000]}
games2 = games + [flat, surge]
for name, path in [("baseline", REPO / "main.py"),
                   ("f7_momentum3", REPO / "experiments" / "finding7" / "f7_momentum3.py"),
                   ("f7_reqgrowth", REPO / "experiments" / "finding7" / "f7_reqgrowth.py")]:
    picks = run_candidate(path, games2)
    rf = picks.index("gSYNFLAT") + 1 if "gSYNFLAT" in picks else "-"
    rs = picks.index("gSYNSURGE") + 1 if "gSYNSURGE" in picks else "-"
    print(f"{name:14s} flat rank={rf} surge rank={rs} picks={len(picks)}")
print()
print("Reading: the surge game has a higher last-day level, so even the baseline")
print("prediction already ranks it above the flat game (level uses last day +")
print("mean last3). Momentum-3 therefore mostly duplicates information the")
print("baseline already uses — consistent with its ~zero dev effect (+0.001 mean).")
