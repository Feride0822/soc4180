"""Draw report figures and optionally replay a keeper-versus-twin demo.

Examples (from the repository root):
    uv run python weeks/projects/teams/g1-goalkeeper/figures.py
    uv run python weeks/projects/teams/g1-goalkeeper/figures.py --speed 6 --delay 0.15
    uv run python weeks/projects/teams/g1-goalkeeper/figures.py --demo

The script only reads results.csv. It never runs or changes the experiment.
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import math
import os
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
REQUIRED_COLUMNS = {
    "controller",
    "delay_s",
    "speed_mps",
    "aim_y_m",
    "aim_z_m",
    "seed",
    "saved",
    "fell",
}


def read_results(path: pathlib.Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{path} is missing required columns: {', '.join(sorted(missing))}")
        rows = list(reader)
    if not rows:
        raise ValueError(f"{path} has a header but no results")
    return rows


def number(row: dict[str, str], column: str) -> float:
    try:
        return float(row[column])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"invalid {column!r} value in results row: {row}") from error


def same_number(left: float, right: float) -> bool:
    return math.isclose(left, right, rel_tol=0.0, abs_tol=1e-6)


def speed_rows(rows: list[dict[str, str]], speed: float) -> list[dict[str, str]]:
    return [row for row in rows if same_number(number(row, "speed_mps"), speed)]


def draw_save_curves(rows: list[dict[str, str]], speed: float, out_dir: pathlib.Path) -> pathlib.Path:
    import matplotlib.pyplot as plt
    import numpy as np

    sample = speed_rows(rows, speed)
    delays = sorted(
        {number(row, "delay_s") for row in sample
         if row["controller"] == "yours" and row["delay_s"]}
    )
    if not delays:
        raise ValueError(f"no 'yours' results with a reaction delay at {speed:g} m/s")

    yours_by_delay: list[float] = []
    yours_spread: list[float] = []
    for delay in delays:
        counts = [
            sum(int(row["saved"]) for row in sample
                if row["controller"] == "yours"
                and same_number(number(row, "delay_s"), delay)
                and int(row["seed"]) == seed)
            for seed in sorted({int(row["seed"]) for row in sample
                                if row["controller"] == "yours"
                                and same_number(number(row, "delay_s"), delay)})
        ]
        if not counts:
            continue
        yours_by_delay.append(float(np.mean(counts)))
        yours_spread.append(float(np.std(counts)))

    twin_counts = [
        sum(int(row["saved"]) for row in sample
            if row["controller"] == "twin" and int(row["seed"]) == seed)
        for seed in sorted({int(row["seed"]) for row in sample if row["controller"] == "twin"})
    ]
    if not twin_counts:
        raise ValueError(f"no twin baseline results at {speed:g} m/s")

    fig, ax = plt.subplots(figsize=(7.5, 4.5), constrained_layout=True)
    ax.errorbar(delays, yours_by_delay, yerr=yours_spread, marker="o", capsize=3,
                label="yours (mean +/- SD across seeds)")
    ax.axhline(float(np.mean(twin_counts)), color="tab:orange", linestyle="--",
               label="twin (mean across seeds)")
    ax.fill_between(
        [min(delays), max(delays)],
        float(np.mean(twin_counts) - np.std(twin_counts)),
        float(np.mean(twin_counts) + np.std(twin_counts)),
        color="tab:orange", alpha=0.12, label="twin +/- SD",
    )
    ax.set(
        xlabel="Reaction delay (s)",
        ylabel="Shots saved out of 36",
        title=f"Goalkeeper saves at {speed:g} m/s",
        ylim=(0, 36),
    )
    ax.grid(True, alpha=0.25)
    ax.legend()
    out_path = out_dir / f"saves_vs_delay_{speed:g}mps.png"
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def draw_goal_map(
    rows: list[dict[str, str]], speed: float, delay: float, out_dir: pathlib.Path
) -> pathlib.Path:
    import matplotlib.pyplot as plt

    sample = speed_rows(rows, speed)
    controllers = (
        ("yours", [row for row in sample if row["controller"] == "yours"
                   and row["delay_s"]
                   and same_number(number(row, "delay_s"), delay)]),
        ("twin", [row for row in sample if row["controller"] == "twin"]),
    )
    if not controllers[0][1] or not controllers[1][1]:
        raise ValueError(f"need both yours and twin results at {speed:g} m/s to draw the goal map")

    fig, axes = plt.subplots(1, 2, figsize=(9, 5), sharex=True, sharey=True,
                             constrained_layout=True)
    for ax, (controller, selected) in zip(axes, controllers):
        for saved, marker, label, color in (
            (1, "o", "Saved", "tab:blue"),
            (0, "x", "Conceded", "tab:red"),
        ):
            points = [row for row in selected if int(row["saved"]) == saved]
            if points:
                ax.scatter(
                    [number(row, "aim_y_m") for row in points],
                    [number(row, "aim_z_m") for row in points],
                    marker=marker, label=label, color=color, alpha=0.75,
                )
        falls = [row for row in selected if int(row["fell"])]
        if falls:
            ax.scatter(
                [number(row, "aim_y_m") for row in falls],
                [number(row, "aim_z_m") for row in falls],
                marker="s", facecolors="none", edgecolors="black", label="Keeper fell",
            )
        ax.set_title(controller)
        ax.set_xlabel("Aim position y (m)")
        ax.grid(True, alpha=0.25)
        ax.legend()

    axes[0].set_ylabel("Aim position z (m)")
    for ax in axes:
        ax.set_xlim(-0.75, 0.75)
        ax.set_ylim(0, 1.5)
    fig.suptitle(f"Saved and conceded shots at {speed:g} m/s"
                 + (f", delay {delay:g} s" if delay is not None else ""))
    out_path = out_dir / f"goal_map_{speed:g}mps_delay-{delay:g}s.png"
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def choose_demo(
    rows: list[dict[str, str]], speed: float | None, delay: float | None, seed: int | None
) -> tuple[dict[str, str], dict[str, str]]:
    """Return matched saved/conceded rows for the same shot and seed."""
    twins: dict[tuple[float, int, float, float], dict[str, str]] = {}
    yours: list[dict[str, str]] = []
    for row in rows:
        if speed is not None and not same_number(number(row, "speed_mps"), speed):
            continue
        if seed is not None and int(row["seed"]) != seed:
            continue
        if row["controller"] == "twin":
            key = (number(row, "speed_mps"), int(row["seed"]),
                   number(row, "aim_y_m"), number(row, "aim_z_m"))
            twins[key] = row
        elif row["controller"] == "yours" and row["delay_s"]:
            if delay is not None and not same_number(number(row, "delay_s"), delay):
                continue
            yours.append(row)

    candidates = []
    for keeper in yours:
        if int(keeper["saved"]) != 1 or int(keeper["fell"]) != 0:
            continue
        key = (number(keeper, "speed_mps"), int(keeper["seed"]),
               number(keeper, "aim_y_m"), number(keeper, "aim_z_m"))
        twin = twins.get(key)
        if twin is None or int(twin["saved"]) != 0:
            continue
        palm_gain = 0.0
        if keeper.get("palm_distance_at_crossing_m") and twin.get("palm_distance_at_crossing_m"):
            palm_gain = (number(twin, "palm_distance_at_crossing_m")
                         - number(keeper, "palm_distance_at_crossing_m"))
        candidates.append((palm_gain, keeper, twin))

    if not candidates:
        criteria = []
        if speed is not None:
            criteria.append(f"speed={speed:g} m/s")
        if delay is not None:
            criteria.append(f"delay={delay:g} s")
        if seed is not None:
            criteria.append(f"seed={seed}")
        detail = " for " + ", ".join(criteria) if criteria else ""
        raise ValueError(f"no matched shot where yours saves without falling and the twin concedes{detail}")

    _, keeper, twin = max(
        candidates,
        key=lambda item: (
            item[0],
            -abs(number(item[1], "aim_y_m")),
            -abs(number(item[1], "aim_z_m") - 0.75),
            -int(item[1]["seed"]),
        ),
    )
    return keeper, twin


def base_aim_for(project: object, row: dict[str, str]) -> tuple[float, float]:
    """Recover the unjittered aim so replay uses the same deterministic shot."""
    speed = number(row, "speed_mps")
    seed = int(row["seed"])
    observed = (number(row, "aim_y_m"), number(row, "aim_z_m"))
    for aim in project.AIMS:
        rng = project.np.random.default_rng([
            seed,
            int(speed * 100),
            int(aim[0] * 100) + 100,
            int(aim[1] * 100),
        ])
        jittered = (
            round(aim[0] + rng.uniform(-project.JITTER, project.JITTER), 3),
            round(aim[1] + rng.uniform(-project.JITTER, project.JITTER), 3),
        )
        if all(same_number(actual, expected) for actual, expected in zip(jittered, observed)):
            return float(aim[0]), float(aim[1])
    raise ValueError(
        "could not match the CSV aim to a project aim; the CSV may come from a different "
        "AIMS/JITTER configuration"
    )


def replay_pair(keeper: dict[str, str], twin: dict[str, str]) -> None:
    project = HERE / "project.py"
    if not project.is_file():
        raise FileNotFoundError(f"cannot start the replay; experiment script not found: {project}")
    spec = importlib.util.spec_from_file_location("_g1_goalkeeper_project", project)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load experiment module from {project}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    except OSError as error:
        mujoco_dll = pathlib.Path(sys.prefix) / "Lib" / "site-packages" / "mujoco" / "mujoco.dll"
        if mujoco_dll.is_file():
            raise RuntimeError(
                "MuJoCo's mujoco.dll is present, but Windows could not load one of its "
                "native dependencies. Install the Microsoft Visual C++ 2015-2022 "
                "Redistributable (x64), restart the terminal, then verify with "
                "`uv run python -c \"import mujoco; print(mujoco.__version__)\"."
            ) from error
        raise RuntimeError(
            f"MuJoCo's native library is missing. Re-sync the project environment with "
            f"`uv sync`; expected to find {mujoco_dll}."
        ) from error

    g1 = module.KeeperG1()
    base_delay = module.DELAY
    try:
        for controller, result in (("yours", keeper), ("twin", twin)):
            speed = number(result, "speed_mps")
            seed = int(result["seed"])
            aim = base_aim_for(module, result)
            if controller == "yours":
                module.DELAY = number(result, "delay_s")
            frames: list = []
            measured = module.run_once(
                g1, module.CONTROLLERS[controller], speed, aim, seed, frames=frames
            )
            outcome = "SAVED" if measured["saved"] else "GOAL"
            print(
                f"\nReplay {controller}: {speed:g} m/s, aim=({result['aim_y_m']}, "
                f"{result['aim_z_m']}) m, seed {seed} -> {outcome}"
            )
            deadline = time.time() + float(os.environ.get("SOC4180_AUTOCLOSE") or 1e12)
            with module.soc4180.launch_viewer(g1.model, g1.data, passive=True) as viewer:
                while viewer.is_running() and time.time() < deadline:
                    for qpos in frames:
                        if not viewer.is_running() or time.time() > deadline:
                            break
                        g1.data.qpos[:] = qpos
                        module.mujoco.mj_forward(g1.model, g1.data)
                        viewer.sync()
                        time.sleep(1.0 / g1.CONTROL_HZ)
                    time.sleep(0.5)
    finally:
        module.DELAY = base_delay


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--csv", type=pathlib.Path, default=HERE / "results.csv")
    parser.add_argument("--out-dir", type=pathlib.Path, default=HERE / "figures")
    parser.add_argument("--speed", type=float, help="only draw/replay this speed")
    parser.add_argument("--delay", type=float, help="delay shown on the goal map and used for demo selection")
    parser.add_argument("--seed", type=int, help="seed to use when selecting the demo")
    parser.add_argument("--demo", action="store_true", help="choose a contrasting shot and replay yours, then twin")
    args = parser.parse_args(argv)

    # The figures are only saved, never shown: draw off screen. Without this, `mjpython`
    # (needed on a Mac for --demo) fails, because it runs this script off the main thread
    # and matplotlib's macOS backend can only open figures on the main thread.
    import matplotlib
    matplotlib.use("Agg")

    rows = read_results(args.csv)
    speeds = [args.speed] if args.speed is not None else sorted(
        {number(row, "speed_mps") for row in rows}
    )
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for speed in speeds:
        curve = draw_save_curves(rows, speed, args.out_dir)
        delays = sorted(
            {number(row, "delay_s") for row in speed_rows(rows, speed)
             if row["controller"] == "yours" and row["delay_s"]}
        )
        map_delay = args.delay if args.delay is not None else delays[0]
        goal_map = draw_goal_map(rows, speed, map_delay, args.out_dir)
        print(f"wrote {curve}")
        print(f"wrote {goal_map}")

    if args.demo:
        keeper, twin = choose_demo(rows, args.speed, args.delay, args.seed)
        print(
            "Selected matched demo: "
            f"{number(keeper, 'speed_mps'):g} m/s, delay {number(keeper, 'delay_s'):g} s, "
            f"aim=({number(keeper, 'aim_y_m'):g}, {number(keeper, 'aim_z_m'):g}) m, "
            f"seed {int(keeper['seed'])}"
        )
        replay_pair(keeper, twin)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())