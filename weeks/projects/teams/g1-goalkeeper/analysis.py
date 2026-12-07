"""The numbers behind report.md, computed from results.csv (and why_falls.csv if present).

    uv run python weeks/projects/teams/g1-goalkeeper/analysis.py

It reads only; it runs no simulation. Every number in the report's sections 4 and 6
is printed here, so each one can be traced back to a row of results.csv.

    A. the answer per speed, with the team's rule (no falls in the cell) and without it
    B. the prediction against the answer
    C. why the measured delays are longer than "flight time - reach time": for every shot
       that yours saves and the twin concedes (the same speed, seed and aim), was the arm
       still moving when the ball arrived?
    D. the falls: which shots, and (from why_falls.csv) whether the ball caused them
"""

from __future__ import annotations

import csv
import pathlib
import statistics
from collections import defaultdict

HERE = pathlib.Path(__file__).resolve().parent
MARGIN = 3
REACH_S = 0.28                 # measured: the palm arrives 0.27-0.30 s after the reach starts
PREDICTED = {3.0: 0.60, 4.0: 0.38, 6.0: 0.15, 8.0: 0.04, 10.0: None}


def load(name):
    with (HERE / name).open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


rows = load("results.csv")
for r in rows:
    r["speed"] = float(r["speed_mps"])
    r["seed"] = int(r["seed"])
    r["saved"] = int(r["saved"])
    r["fell"] = int(r["fell"])
    r["delay"] = float(r["delay_s"]) if r["delay_s"] else None
    r["key"] = (r["speed"], r["seed"], r["aim_y_m"], r["aim_z_m"])

speeds = sorted({r["speed"] for r in rows})
seeds = sorted({r["seed"] for r in rows})
delays = sorted({r["delay"] for r in rows if r["delay"] is not None})
twin = {r["key"]: r for r in rows if r["controller"] == "twin"}
cell = defaultdict(list)                       # (speed, delay, seed) -> yours' 36 rows
for r in rows:
    if r["controller"] == "yours":
        cell[(r["speed"], r["delay"], r["seed"])].append(r)
twin_saves = {(sp, s): sum(r["saved"] for k, r in twin.items() if k[0] == sp and k[1] == s)
              for sp in speeds for s in seeds}
print(f"results.csv: {len(rows)} shots = {len(twin)} twin + {sum(len(v) for v in cell.values())} yours; "
      f"{len(speeds)} speeds x {len(delays)} delays x {len(seeds)} seeds x "
      f"{len(cell[(speeds[0], delays[0], seeds[0])])} aims\n")


def passes(sp, d, falls_count):
    return all(sum(r["saved"] for r in cell[(sp, d, s)]) >= twin_saves[(sp, s)] + MARGIN
               and (not falls_count or sum(r["fell"] for r in cell[(sp, d, s)]) == 0)
               for s in seeds)


def longest(sp, falls_count):
    best = None
    for d in delays:
        if not passes(sp, d, falls_count):
            break
        best = d
    return best


def fmt(d):
    return "none" if d is None else f"{d:g} s"


# --------------------------------------------------------------------------- A, B
print("A/B. the answer per speed (longest delay passing at every delay up to it)")
print(f"   {'speed':>6}  {'flight':>7}  {'predicted':>9}  {'team rule (no falls)':>21}  "
      f"{'saves only':>10}  {'twin saves (seeds)':>18}  {'yours saves at delay 0':>22}")
for sp in speeds:
    print(f"   {sp:>4g}   {2.7 / sp:>6.2f}s  {fmt(PREDICTED[sp]):>9}  {fmt(longest(sp, True)):>21}  "
          f"{fmt(longest(sp, False)):>10}  "
          f"{str([twin_saves[(sp, s)] for s in seeds]):>18}  "
          f"{str([sum(r['saved'] for r in cell[(sp, 0.0, s)]) for s in seeds]):>22}")
print("   'saves only': the same test without the no-falls clause, for comparison\n")

# --------------------------------------------------------------------------- C
print("C. extra saves: yours saved, the twin conceded the same shot (same speed, seed, aim)")
print("   'arm late' = delay + 0.28 s (the measured reach) is after the ball's flight time")
print(f"   {'speed':>6}  {'extra saves':>11}  {'arm late':>9}  {'arm in time':>11}  "
      f"{'median palm-ball distance at the crossing (late / in time)':>58}")
late_dist, ontime_dist = [], []
for sp in speeds:
    extra = [r for (s_, d, sd), rs in cell.items() if s_ == sp for r in rs
             if r["saved"] and not twin[r["key"]]["saved"]]
    late = [r for r in extra if r["delay"] + REACH_S > float(r["flight_time_s"])]
    ontime = [r for r in extra if r not in late]
    ld = [float(r["palm_distance_at_crossing_m"]) for r in late]
    od = [float(r["palm_distance_at_crossing_m"]) for r in ontime]
    late_dist += ld
    ontime_dist += od
    med = lambda xs: f"{statistics.median(xs):.2f} m" if xs else "-"
    print(f"   {sp:>4g}    {len(extra):>9}  {len(late):>9}  {len(ontime):>11}  "
          f"{med(ld):>30} / {med(od)}")
total_extra = len(late_dist) + len(ontime_dist)
print(f"   all speeds: {total_extra} extra saves, {len(late_dist)} of them "
      f"({100 * len(late_dist) / total_extra:.0f} %) with the arm still on its way")
for lo, hi in ((0.0, 0.10), (0.10, 0.20), (0.20, 0.40), (0.40, 9.0)):
    print(f"      palm {lo:.2f}-{hi if hi < 9 else 'inf'} m from the ball at the crossing: "
          f"{sum(lo <= x < hi for x in late_dist)} late, {sum(lo <= x < hi for x in ontime_dist)} in time")
print()

# --------------------------------------------------------------------------- D
print("D. falls (yours; the twin never falls)")
falls = [r for rs in cell.values() for r in rs if r["fell"]]
print(f"   {len(falls)} falls in {sum(len(v) for v in cell.values())} shots of yours; "
      f"twin falls: {sum(r['fell'] for r in twin.values())}")
for r in sorted(falls, key=lambda r: (r["speed"], r["delay"], r["seed"])):
    print(f"   {r['speed']:>4g} m/s  delay {r['delay']:<4g}  seed {r['seed']}  aim y {float(r['aim_y_m']):+.2f} "
          f"z {float(r['aim_z_m']):.2f}  hand {r['hand_at_crossing']:<5}  "
          f"{'saved' if r['saved'] else 'conceded'} (twin: {'saved' if twin[r['key']]['saved'] else 'conceded'})")
try:
    why = load("why_falls.csv")
except FileNotFoundError:
    print("   (why_falls.csv not found: run why_falls.py to test what causes the falls)")
else:
    print("\n   why_falls.csv: the same shots again, with the ball and with the ball taken away")
    for cond in ("with ball", "ball removed"):
        sub = [w for w in why if w["condition"] == cond]
        print(f"      {cond:<12}: fell in {sum(int(w['fell']) for w in sub)} of {len(sub)}")
