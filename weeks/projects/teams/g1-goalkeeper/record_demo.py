"""Record the demo as a video: the same shot, yours (left) and the twin (right). Writes demo.mp4.

    uv run python weeks/projects/teams/g1-goalkeeper/record_demo.py                  # 6 m/s, delay 0.15 s
    uv run python weeks/projects/teams/g1-goalkeeper/record_demo.py --speed 8 --delay 0

The fallback for the live demo (checklist item 9): if the viewer will not open on the
presenting laptop, play demo.mp4 and say that it is a recording.

The shot is the one `figures.py --demo` picks from results.csv (a shot that yours saves
without falling and the twin concedes); both are simulated again here, and the frames
are rendered off screen. Default: the check cell, 6 m/s with a 0.15 s delay.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

import mujoco
import numpy as np

import soc4180  # noqa: F401  (sets the GL backend and mediapy's ffmpeg before rendering)

import figures as F
import project as P

HERE = pathlib.Path(__file__).resolve().parent
W, H = 640, 480


def label(frame, text, colour):
    """Write a caption in the top-left corner of one frame."""
    from PIL import Image, ImageDraw

    img = Image.fromarray(frame)
    draw = ImageDraw.Draw(img)
    draw.rectangle([8, 8, 8 + 7 * len(text) + 12, 32], fill=(0, 0, 0))
    draw.text((14, 13), text, fill=colour)
    return np.asarray(img)


def film(g1, renderer, camera, controller, row, delay):
    """Simulate one recorded shot again and return its rendered frames and result."""
    aim = F.base_aim_for(P, row)
    P.DELAY = delay
    frames: list = []
    try:
        result = P.run_once(g1, controller, float(row["speed_mps"]), aim, int(row["seed"]), frames=frames)
    finally:
        P.DELAY = 0.0
    pictures = []
    for q in frames:
        g1.data.qpos[:] = q
        mujoco.mj_forward(g1.model, g1.data)
        renderer.update_scene(g1.data, camera)
        pictures.append(renderer.render().copy())
    return pictures, result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--speed", type=float, default=6.0)
    ap.add_argument("--delay", type=float, default=0.15)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--slow", type=float, default=4.0, help="slow-motion factor (1 = real time)")
    ap.add_argument("--out", default=str(HERE / "demo.mp4"))
    args = ap.parse_args(argv)

    import mediapy

    keeper_row, twin_row = F.choose_demo(F.read_results(HERE / "results.csv"), args.speed, args.delay, args.seed)
    print(f"shot: {args.speed:g} m/s, aim ({keeper_row['aim_y_m']}, {keeper_row['aim_z_m']}) m, "
          f"seed {keeper_row['seed']}, yours with delay {args.delay:g} s")

    g1 = P.KeeperG1()
    renderer = mujoco.Renderer(g1.model, H, W)
    camera = mujoco.MjvCamera()
    camera.lookat[:] = [0.6, 0.0, 0.8]          # between the robot and the incoming ball
    camera.distance, camera.azimuth, camera.elevation = 4.2, 145.0, -12.0

    left, yours_result = film(g1, renderer, camera, P.yours, keeper_row, args.delay)
    right, twin_result = film(g1, renderer, camera, P.twin, twin_row, 0.0)
    n = max(len(left), len(right))
    left += [left[-1]] * (n - len(left))
    right += [right[-1]] * (n - len(right))
    words = lambda r: ("SAVED" if r["saved"] else "GOAL") + (", fell" if r["fell"] else "")
    video = [np.hstack([label(a, f"yours, delay {args.delay:g} s: {words(yours_result)}", (90, 200, 255)),
                        label(b, f"twin (stands still): {words(twin_result)}", (255, 170, 80))])
             for a, b in zip(left, right)]
    fps = g1.CONTROL_HZ / args.slow
    mediapy.write_video(args.out, video, fps=fps)
    print(f"yours {words(yours_result)}, twin {words(twin_result)}; "
          f"{len(video)} frames at {fps:g} fps ({args.slow:g}x slow motion) -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
