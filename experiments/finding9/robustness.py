"""Finding 9 — Execution Robustness battery for the Roblox Radar entry.

Runs the SUBMITTED baseline main.py (commit 6a3c772, read-only) via
stdin/stdout on synthetic snapshots and checks: no crash, output contract
(JSON array, <=10 ids, unique strings, only eligible games), runtime
(<2 s/case incl. interpreter start), determinism (2 runs byte-identical).

Synthetic inputs check plausibility/stability ONLY. They are NOT evidence
about the hidden score. In-spec inputs are the pass/fail basis; the one
out-of-spec probe (negative daily) is reported separately and not counted.

Usage: python3 robustness.py [--main PATH]  (default: ../main.py)
Exit 0 if every in-spec case passes, 1 otherwise.
"""
import json, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent  # experiments/finding9 -> replay-codex/
PY = "/home/hatch/.local/share/uv/python/cpython-3.13.18-linux-x86_64-gnu/bin/python3.13"
MAIN = Path(sys.argv[sys.argv.index("--main") + 1]).resolve() if "--main" in sys.argv else (REPO / "main.py")

def game(gid, daily, visits=None, fav=0, sess=10.0, days=14):
    if visits is None:
        visits = sum(daily)
    return {"id": gid, "name": f"Game {gid}", "creator": "c",
            "visits": visits, "favorites": fav, "avg_session_min": sess,
            "days_since_release": days, "daily_visits": list(daily)}

def snap(games):
    return {"snapshot_date": "2026-12-01", "games": games}

def run_candidate(payload, timeout=30):
    t0 = time.monotonic()
    proc = subprocess.run([PY, str(MAIN)], input=json.dumps(payload).encode(),
                          capture_output=True, timeout=timeout)
    dt = time.monotonic() - t0
    return proc, dt

def check_contract(payload, raw_out):
    """Return (ok, problems, picks). Contract per RULES.txt 'The task'."""
    problems = []
    try:
        ans = json.loads(raw_out.decode("utf-8"))
    except Exception as e:
        return False, [f"output not JSON: {e}"], None
    picks = ans if isinstance(ans, list) else (ans.get("ranked") if isinstance(ans, dict) else None)
    if picks is None:
        return False, ["output is neither a JSON array nor {\"ranked\": [...]}"], None
    if len(picks) > 10:
        problems.append(f"{len(picks)} picks > 10")
    if len(set(picks)) != len(picks):
        problems.append("duplicate picks")
    by_id = {g["id"]: g for g in payload["games"]}
    for p in picks:
        if not isinstance(p, str):
            problems.append(f"non-string pick {p!r}")
        elif p not in by_id:
            problems.append(f"pick {p} not in snapshot")
        elif not (by_id[p]["visits"] < 25000):
            problems.append(f"pick {p} ineligible (visits={by_id[p]['visits']})")
    return (not problems), problems, picks

CASES = []
def case(cid, payload, expect=None, note=""):
    CASES.append((cid, payload, expect, note))

# 1. empty snapshot
case("empty-snapshot", snap([]), [], "games=[] must not crash; [] expected (no candidates)")
# 2. short-history games (1-4 days): leading zeros per RULES, launch-shaped
short = []
for i, days in enumerate([1, 2, 3, 4]):
    d = [0] * (14 - days) + [100 * (2 ** k) for k in range(days)]
    short.append(game(f"gS{days}", d, fav=int(sum(d) * 0.08), sess=15.0, days=days))
case("short-history-1-4d", snap(short), None, "days_since_release 1..4; must not crash (trend() on len-1 list is a known hazard)")
# 3. zero visits everywhere
case("zero-visits", snap([game("gZ", [0]*14, visits=0, fav=0, sess=10.0, days=14)]), [], "visits=0: favorites/visits guard must hold")
# 3b. zero visits but favorites>0 (malformed, out-of-spec fav<=visits) — informational only
case("zero-visits-fav-gt-0", snap([game("gZ2", [0]*14, visits=0, fav=5, sess=10.0, days=14)]), [], "OUT-OF-SPEC probe: fav>visits; must not crash")
# 4. constant daily (flat)
case("constant-daily", snap([game("gC", [100]*14, fav=500, sess=12.0, days=30)]), [], "flat 100/day: slope 0, R2 0 -> no pick expected")
# 5. one-day spike then 0
spike = [0]*12 + [5000, 0]
case("one-day-spike", snap([game("gK", spike, fav=100, sess=10.0, days=14)]), [], "spike day 13 then 0: must not be picked as steady")
# 6. rise then fall (rollover shape)
rise_fall = [100,150,220,320,470,680,990,1400,1800,1500,1100,800,550,380]
case("rise-then-fall", snap([game("gR", rise_fall, fav=int(sum(rise_fall)*0.05), sess=12.0, days=14)]), None, "ramp then decline; rollover veto should demote, not crash")
# 7. eligibility boundary: identical strong grower at visits 24999 vs 25000
grow = [50,65,85,110,145,190,250,330,430,560,730,950,1235,1600]
case("visits-24999", snap([game("gB1", grow, visits=24999, fav=2000, sess=14.0, days=30)]), ["gB1"], "visits=24999 eligible AND strong grower -> should be picked (len<100, gate off)")
case("visits-25000", snap([game("gB2", grow, visits=25000, fav=2000, sess=14.0, days=30)]), [], "visits=25000 ineligible -> must NOT be picked")
# 8. 340 junk games: flat / fading / spike only
junk = []
for i in range(120):
    junk.append(game(f"gF{i}", [80]*14, fav=40, sess=8.0, days=30))
for i in range(110):
    junk.append(game(f"gD{i}", [2000,1800,1600,1400,1200,1000,900,800,700,600,500,400,300,200], fav=100, sess=9.0, days=30))
for i in range(110):
    junk.append(game(f"gP{i}", [0]*13+[9000], fav=50, sess=7.0, days=14))
case("340-junk", snap(junk), [], "340 flat/fading/spike games: gate should empty; must be valid + fast")
# 9. 340 mixed games incl. 20 steady growers (runtime + determinism target)
mixed = list(junk[:300])
for i in range(20):
    d = [int(100 * (1.15 ** k)) for k in range(14)]
    mixed.append(game(f"gG{i}", d, fav=int(sum(d)*0.07), sess=13.0, days=14))
case("340-mixed", snap(mixed), None, "340 games, 20 steady growers: valid output + runtime check")
# 10. ex1-style 7-day histories (brief example format)
case("seven-day-history", snap([
    game("g114", [100,150,220,320,470,680,990], fav=500, sess=14.0, days=7),
    game("g115", [50]*7, fav=10, sess=8.0, days=7)]), None, "7 daily counts (ex1 format): trend() on len-7 must work")
# 11. all-zero daily but visits>0 (older game, pre-window visits)
case("zero-daily-old-game", snap([game("gO", [0]*14, visits=20000, fav=1500, sess=14.0, days=200)]), [], "active=0, fav high -> launch score 0, must not be picked")
# 12. session 0 (sess/10)**0.2 == 0, no crash
case("session-zero", snap([game("gS0", [100,150,220,320,470,680,990,1400,1800,2300,2900,3600,4400,5300], fav=800, sess=0.0, days=14)]), [], "avg_session_min=0: no crash, prediction collapses to visits")
# 13. huge daily values
case("huge-values", snap([game("gH", [10**9]*14, fav=10**6, sess=20.0, days=30)]), [], "1e9/day flat: no overflow/crash")
# 14. gate boundary: same 1 steady grower, snapshot of 99 vs 100 games
grower = game("gG", [int(100*(1.15**k)) for k in range(14)], fav=700, sess=13.0, days=14)
fillers99 = [game(f"gN{i}", [50]*14, fav=5, sess=8.0, days=30) for i in range(98)]
case("gate-99-games", snap([grower] + fillers99), ["gG"], "99 games: gate off (len<100) -> grower picked")
fillers100 = [game(f"gN{i}", [50]*14, fav=5, sess=8.0, days=30) for i in range(99)]
case("gate-100-games", snap([grower] + fillers100), [], "100 games, steady=1<3: gate on -> []")
# 15. out-of-spec probe: negative daily (RULES guarantees >=0)
case("negative-daily-OOS", snap([game("gNeg", [100,150,220,320,470,680,990,1400,1800,2300,2900,3600,4400,-1], fav=800, sess=13.0, days=14)]), None, "OUT-OF-SPEC probe: daily=-1 last day (R2<0.6, not steady, no crash expected)")
# 16. out-of-spec probe: negative daily INSIDE a steady-classified game (raw slope 390, R2 0.90)
neg_early = [100,-1,220,320,470,680,990,1400,1800,2300,2900,3600,4400,5300]
case("negative-daily-steady-OOS", snap([game("gNegS", neg_early, fav=800, sess=13.0, days=14)]), None, "OUT-OF-SPEC probe: daily=-1 day 2 of a steady grower -> log1p(-1) ValueError, whole run dies (see FINDINGS.md)")

def main():
    print(f"baseline: {MAIN}")
    rows = []
    n_fail = 0
    for cid, payload, expect, note in CASES:
        oos = "OUT-OF-SPEC" in note
        try:
            proc, dt = run_candidate(payload)
        except subprocess.TimeoutExpired:
            print(f"{cid:22s} TIMEOUT  >30s   {note}")
            if not oos: n_fail += 1
            rows.append((cid, "TIMEOUT", None, dt if 'dt' in dir() else None, note)); continue
        crashed = proc.returncode != 0
        raw = proc.stdout
        ok, problems, picks = (False, [f"exit {proc.returncode}: {proc.stderr.decode()[:200]}"], None) if crashed else check_contract(payload, raw)
        exact = (picks == expect) if (expect is not None and picks is not None) else None
        status = "PASS"
        if oos:
            status = "INFO (OOS)"
        elif crashed or not ok or dt >= 2.0 or (exact is False):
            status = "FAIL"; n_fail += 1
        rows.append((cid, status, picks, dt, note, problems, proc.stderr.decode()[:160] if crashed else ""))
        extra = f" picks={picks}" if picks is not None else ""
        exp_s = f" expect={expect}" if expect is not None else ""
        prob_s = f" problems={problems}" if problems else ""
        print(f"{cid:22s} {status:10s} {dt:5.2f}s{extra}{exp_s}{prob_s}")
    # determinism: real dev case p08 (285 games) + synthetic 340-mixed, 2 runs each
    print("\n--- determinism + runtime on real-size inputs ---")
    kit = Path("/home/hatch/workspace/make-fun/technical/roblox-radar/kit/examples/input")
    for label, payload in [("dev-p08 (285 games)", json.loads((kit/"p08.in").read_text())),
                           ("synthetic-340-mixed", dict(CASES[10][1]))]:  # CASES[10] = 340-mixed
        outs = []
        dts = []
        for _ in range(2):
            proc, dt = run_candidate(payload)
            outs.append(proc.stdout); dts.append(dt)
        same = outs[0] == outs[1]
        ok, problems, picks = check_contract(payload, outs[0])
        st = "PASS" if (same and ok and max(dts) < 2.0 and proc.returncode == 0) else "FAIL"
        if st == "FAIL": n_fail += 1
        print(f"{label:24s} {st:4s} byte-identical={same} runtimes={dts[0]:.2f}s/{dts[1]:.2f}s picks={len(picks) if picks is not None else '?'} {problems}")
    print(f"\n{'ALL IN-SPEC CASES PASS' if n_fail==0 else f'{n_fail} FAILURES'} (out-of-spec probes excluded from verdict)")
    return 0 if n_fail == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
