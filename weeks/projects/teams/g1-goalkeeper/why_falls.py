"""Why does the keeper fall? The ball's hit, or the reach itself? Writes why_falls.csv.

    uv run python weeks/projects/teams/g1-goalkeeper/why_falls.py        # about 15 s

Every shot of `yours` that fell in results.csv is run again in two conditions that differ
in one thing:

    with ball      the shot exactly as in the sweep (same speed, seed, aim, delay)
    ball removed   the keeper sees the same shot and makes the same reach, but the ball is
                   taken out of the scene right after the throw, so nothing hits the arm

If the falls are the ball's doing, "ball removed" never falls. Falls are chaotic, and
results.csv was made on another computer, so "with ball" may not fall in every case here:
compare counts, not single shots.
"""

from __future__ import annotations

import csv
import pathlib
import sys

import mujoco
import numpy as np

import project as P

HERE = pathlib.Path(__file__).resolve().parent


def base_aim(y, z):
    """The grid aim (before the seed's jitter) that a recorded aim came from."""
    return min(P.AIMS, key=lambda a: (a[0] - y) ** 2 + (a[1] - z) ** 2)


def park_ball(g1):
    q = g1._ball_q
    v = g1.model.jnt_dofadr[g1.model.body_jntadr[g1._ball]]
    g1.data.qpos[q:q + 7] = [3.0, 3.0, 0.06, 1, 0, 0, 0]
    g1.data.qvel[v:v + 6] = 0
    mujoco.mj_forward(g1.model, g1.data)


def ball_removed(g1, speed, aim, seed):
    """run_once's shot (same jitter, same throw), with the ball parked before the keeper moves."""
    rng = np.random.default_rng([seed, int(speed * 100), int(aim[0] * 100) + 100, int(aim[1] * 100)])
    aim = (aim[0] + rng.uniform(-P.JITTER, P.JITTER), aim[1] + rng.uniform(-P.JITTER, P.JITTER))
    g1.reset()
    pos, vel = P.throw(g1, aim, speed)
    park_ball(g1)
    started = g1.data.time
    P.yours(g1, pos, vel)
    while g1.data.time - started < P.SECONDS:      # as run_once: watch the full 2.5 s
        for _ in range(g1.decimation):
            mujoco.mj_step(g1.model, g1.data)
    return int(g1.fallen)


def main() -> int:
    with (HERE / "results.csv").open(newline="", encoding="utf-8") as fh:
        falls = [r for r in csv.DictReader(fh) if r["controller"] == "yours" and r["fell"] == "1"]
    print(f"{len(falls)} shots of yours fell in results.csv; running each again, with and without the ball")
    g1 = P.KeeperG1()
    out = []
    for r in falls:
        speed, seed, delay = float(r["speed_mps"]), int(r["seed"]), float(r["delay_s"])
        aim = base_aim(float(r["aim_y_m"]), float(r["aim_z_m"]))
        P.DELAY = delay
        with_ball = P.run_once(g1, P.yours, speed, aim, seed)["fell"]
        without = ball_removed(g1, speed, aim, seed)
        P.DELAY = 0.0
        for cond, fell in (("with ball", with_ball), ("ball removed", without)):
            out.append({"condition": cond, "speed_mps": speed, "delay_s": delay, "seed": seed,
                        "aim_y_m": r["aim_y_m"], "aim_z_m": r["aim_z_m"], "fell": fell})
        print(f"  {speed:>4g} m/s  delay {delay:<4g}  seed {seed}  aim ({r['aim_y_m']}, {r['aim_z_m']}):  "
              f"with ball {'FELL' if with_ball else 'stood'},  ball removed {'FELL' if without else 'stood'}")
    with (HERE / "why_falls.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader(); w.writerows(out)
    for cond in ("with ball", "ball removed"):
        sub = [o for o in out if o["condition"] == cond]
        print(f"{cond:<12}: fell in {sum(o['fell'] for o in sub)} of {len(sub)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
