# How much reaction delay can a G1 goalkeeper afford?

**Team:** g1-goalkeeper · **Members:** Ismoilova Oqila, Jumanov Kamronbek, Akbarov Temur,
Abdulazizova Nilufarbonu · **Catalogue entry:** P14 (our own) · **Date:** 2026-12-07

Every number in this report is printed by a script in this folder from a file the
experiment wrote: `results.csv` (the sweep, also printed in `sweep_output.txt`),
`why_falls.csv` (the fall test) and `analysis.py` (sums and comparisons over both). The
exceptions are the arm's reach time, measured by `test_keeper.py`, and the re-run on a
second computer (sections 5 and the appendix), whose printout was not saved; both are
said so where they are used.

## 1. The question and the prediction

Copied word for word from `proposal.md` (sections 1 and 2), dated 2026-12-06 and
committed in 713c7ef, before the sweep (committed in 268ea85, 2026-12-07). `yours` is the
keeper's name in `project.py`.

**The question**

> At each shot speed, what is the longest reaction delay between the shot and the start of
> the reach at which the G1 goalkeeper still saves at least 3 more of 36 shots than a
> keeper that stands still?

We measure the longest reaction delay (in seconds) at which the keeper still saves at least
3 more of 36 shots than the twin, separately for each shot speed (in m/s).
A cell (one speed and one delay) passes only if this holds in every seed **and the keeper
falls in none of its shots**: a save that ends with the keeper on the floor does not count
(decided by the team on 2026-12-06, before the first full sweep, the same as the check rule
in section 5).

**The prediction (written before the first real run)**

> We predict **0.15 s at 6 m/s**, because the ball starts 3.0 m from the robot and must reach
> the hand plane at x = 0.30 m, so it travels 2.7 m in 2.7 / 6 = 0.45 s, and the arm needs
> about 0.30 s to arrive. 0.45 − 0.30 = 0.15 s.
>
> The same rule at every speed, longest delay ≈ 2.7 / speed − 0.30 s:
>
> | Shot speed (m/s) | Flight to the hand plane (s) | Predicted longest delay (s) |
> | --- | --- | --- |
> | 3 | 0.90 | 0.60 |
> | 4 | 0.68 | 0.38 |
> | **6** | **0.45** | **0.15** |
> | 8 | 0.34 | 0.04 |
> | 10 | 0.27 | none: the ball arrives before the arm (0.27 < 0.30 s) |
>
> This assumes the arm's travel time is the only limit. Aim points the arm cannot reach
> should end the same way for both keepers at every delay (conceded, or blocked by the
> body), so we expect them not to move the predicted delay. If they leave fewer than 3 shots for the keeper to win, the margin
> cannot be met at any delay (see the risks).

Two rows can only be confirmed, not refuted from above: at 3 m/s the prediction equals the
top of the sweep (0.6 s), so the sweep can show "at least 0.6 s" but nothing longer; at
10 m/s "none" means `yours` should not beat the twin by 3 even at delay 0.

Written 2026-12-06, before the first real sweep.

**Dating.** The question and the prediction have not changed since 713c7ef. One sentence
was added later: "A cell ... passes only if ... falls in none of its shots" appears in
`proposal.md` only from 268ea85, the commit of the results. The decision itself came
before the sweep, and two records show it. The check rule in section 5 has contained the
no-fall clause since 713c7ef. The cell test in `project.py` (`passes()`) gained the
no-fall clause in 1f1afcf (2026-12-06 23:53), before the results were committed, and the
sweep ran with it: `sweep_output.txt` marks 6 m/s at 0.25 s "no" although its margins
are 7, 9 and 9, which fails only on the fall clause. Section 4 still gives the answer both
with and without the clause, so the reader can see what it changes.

## 2. The setup

- **Robot and scene.** The Unitree G1 with hands from the course package
  (`soc4180.actions.G1`, `src/soc4180/actions.py`), standing in its home stance at the
  origin and facing +x, with the package's balance layer on (gravity feedforward, CoM
  feedback, ankle reflex). Physics at 500 Hz, commands at 100 Hz.
- **Our changes to the scene** (`KeeperG1` and `add_goal` in `project.py`, made with
  `MjSpec`). A ball (radius 0.06 m, 0.4 kg; copied from the package's own ball) and a
  goal whose mouth is 1.5 m wide (|y| < 0.75 m) and 1.5 m high, on the goal line
  x = −0.25 m. Its posts and crossbar are solid. Behind the thin net you see are
  invisible thick walls and a floor mat that stop the ball: a 5 mm net let a 12 m/s ball
  through, and a rigid wall threw the ball back out of the goal.
- **The shot** (`throw`). The ball starts at (3.0, 0, 0.5) m and is thrown so that,
  untouched, it crosses the **hand plane** x = 0.30 m at an aim point (y, z), with
  horizontal speed 3, 4, 6, 8 or 10 m/s. There are 36 aim points: y = −0.5 … 0.5 m in
  six steps, z = 0.3, 0.45, 0.6, 0.8, 1.0, 1.2 m. Each seed moves every aim by up to
  3 cm.
- **A goal** is scored when the ball's centre crosses the goal line inside the mouth
  within 2.5 s. Everything else is a save. Each shot is simulated for the full 2.5 s,
  even after a fall.
- **The keeper, `yours`** (`crossing`, `choose_hand`, `yours`). At the shot it reads the
  ball's position and velocity, predicts where the ball crosses the hand plane (a
  parabola), waits `DELAY`, then moves the palm of the hand on that side to the point
  in 0.30 s by damped-least-squares arm IK (the package's `reach`). It looks once and
  never corrects.
- **What it may sense.** The keeper reads the ball's **true** position and velocity from
  the simulator at the moment of the shot. That is a privilege: a real robot would
  estimate them from a camera, with noise and its own delay.
- **The `trained` keeper** in `project.py`/`train.py` (a small network imitating the IK
  keeper) is not part of this question; the sweep did not run it.

## 3. The twin

The twin is the same robot, facing the same 36 shots with the same seeds and speeds;
it holds its home stance and never moves its arm. That is the only difference.
Because it never moves, its result cannot depend on the delay: it was run once per
speed, aim and seed (540 shots) and compared with `yours` at every delay.

The twin answers "what would the body alone save?". It saves 6–15 of 36: shots aimed
at its body, which `yours` also stops. The question only credits the keeper for what
the arm adds.

## 4. The results

7,560 shots: 13 delays (0 to 0.6 s, step 0.05 s) × 5 speeds × 36 aims × 3 seeds for
`yours` (7,020), and 540 for the twin. Each cell is 36 shots per seed.

**The answer per speed** (`analysis.py`, part A/B):

| speed (m/s) | flight (s) | predicted | **measured** (team rule: no falls) | without the no-fall clause | twin saves (seeds 0, 1, 2) | `yours` saves at delay 0 |
| --- | --- | --- | --- | --- | --- | --- |
| 3 | 0.90 | 0.60 s | **0.6 s** (top of the sweep) | 0.6 s | 13, 15, 13 | 21, 23, 22 |
| 4 | 0.68 | 0.38 s | **0.45 s** | 0.45 s | 12, 13, 12 | 23, 23, 25 |
| 6 | 0.45 | 0.15 s | **0.2 s** | 0.35 s | 8, 8, 8 | 22, 22, 23 |
| 8 | 0.34 | 0.04 s | **0 s** | 0.2 s | 7, 6, 8 | 22, 22, 23 |
| 10 | 0.27 | none | **none** | 0.1 s | 6, 7, 8 | 14, 15, 15 |

**The full row at 6 m/s**, saves of 36 per seed (from `sweep_output.txt`; twin 8, 8, 8):

| delay (s) | 0 | 0.05 | 0.1 | 0.15 | 0.2 | 0.25 | 0.3 | 0.35 | 0.4 | 0.45 | 0.5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `yours` saves | 22, 22, 23 | 22, 23, 23 | 22, 21, 21 | 18, 20, 19 | 15, 15, 19 | 15, 17, 17 | 12, 13, 12 | 12, 12, 11 | 10, 10, 10 | 8, 9, 8 | 8, 8, 8 |
| more than the twin | 14, 14, 15 | 14, 15, 15 | 14, 13, 13 | 10, 12, 11 | 7, 7, 11 | 7, 9, 9 | 4, 5, 4 | 4, 4, 3 | 2, 2, 2 | 0, 1, 0 | 0, 0, 0 |
| falls | 0 | 0 | 0 | 0 | 0 | **2** | 0 | 0 | 0 | 0 | 0 |
| passes | yes | yes | yes | yes | yes | **no** | yes | yes | no | no | no |

![Saves against delay at 6 m/s](figures/saves_vs_delay_6mps.png)

*Figure 1 (`figures.py`). Shots saved of 36 at 6 m/s against the reaction delay; mean
and spread over the three seeds. The twin saves 8 in every seed. The figures for the
other speeds are in `figures/saves_vs_delay_*mps.png`.*

![Where the shots go at 6 m/s](figures/goal_map_6mps_delay-0s.png)

*Figure 2 (`figures.py`). Every shot at 6 m/s with no delay, by where it was aimed;
three seeds per aim point. The twin saves only the shots at its body: the two centre
columns (y ±0.1 m) at the legs (z 0.3–0.6 m) and the torso (z 1.0 m). `yours` adds
every column at z 0.8 and 1.0 m, the inner four columns at z 0.6 m, and some of the
highest shots (z 1.2 m); it does not save the low shots at the sides (z 0.3–0.45 m, and
y ±0.5 m at z 0.6 m).*

What the table shows, in margins:

- **The keeper's advantage is large while it has time.** With no delay, `yours` saves
  14–16 more than the twin at 6 and 8 m/s, in every seed (7–8 more at 10 m/s, 8–9 at
  3 m/s).
- **The advantage disappears when the delay reaches the flight time.** At 6 m/s
  (flight 0.45 s) `yours` saves exactly what the twin saves from 0.5 s on; at 8 m/s
  (0.34 s) from 0.4 s; at 10 m/s (0.27 s) from 0.3 s. At 3 and 4 m/s the sweep stops
  before that point: at 0.6 s `yours` still saves 7–8 and 3–4 more.
- **Falls decide three answers.** `yours` fell 10 times in 7,020 shots; the twin never
  fell. Two falls fail 6 m/s at 0.25 s; one fall each fails 8 m/s at 0.05 s and 0.1 s;
  six falls fail 10 m/s at 0 s. Without them, those cells would pass on saves alone.
- **4 m/s is not monotonic near the margin.** 0.5 and 0.55 s fail (2–4 more) and 0.6 s
  passes (3, 3, 4 more). The seeds differ by up to 3 shots, so cells within a shot or two
  of the margin can go either way. We read the answer at 4 m/s as 0.45 s and the cells
  after it as noise around the margin.

## 5. The check

The rule, committed in 713c7ef (2026-12-06) before the sweep:

> PASS if, at 6 m/s with `DELAY` = 0.15 s (our predicted longest delay), `yours` saves at
> least 3 more of 36 shots than the twin in every seed, and the keeper falls in none of
> them.

The line `project.py` printed (`sweep_output.txt`):

```
CHECK PASS  (rule: at 6 m/s with delay 0.15 s, yours saves >= twin + 3 of 36 in every seed and never falls)
```

At 6 m/s with 0.15 s, `yours` saved 18, 20, 19 against the twin's 8, 8, 8 (10, 12, 11
more), with no falls. We re-ran that cell on a second computer (a Mac) and got the same
counts and the same `CHECK PASS` (appendix). That run's printout was not saved to a
file, so it is a check we report, not a number this report relies on.

**How well did the prediction do?** Under the team's rule, the measured answer is within
one 0.05 s step of the prediction at 6 m/s (0.2 s against 0.15 s), at 8 m/s (0 s against
0.04 s) and at 10 m/s (none against none). At 4 m/s it is 0.07 s longer (0.45 s against
0.38 s). At 3 m/s it matches but cannot be refuted, because 0.6 s is the end of the sweep.
Section 6 shows that this agreement is partly a coincidence: the prediction's model
(the arm's travel time is the only limit) is wrong in two ways that pull in opposite
directions.

## 6. Why

### 6.1 A hand that has not arrived yet still saves shots (tested on the logged data)

Our prediction assumed that a save needs the palm in place before the ball arrives, so
nothing should be gained once delay + reach time exceeds the flight time. The "without
the no-fall clause" column says otherwise: at 8 m/s the keeper still beats the twin by
3 in every seed at 0.2 s, and at 10 m/s at 0.1 s, though in both cases the arm cannot
have arrived.

**Test.** For every shot that `yours` saves and the twin concedes (the same speed, seed
and aim: 1,130 "extra saves"), `analysis.py` (part C) asks whether the arm was still on
its way when the ball crossed the hand plane: delay + 0.28 s, the reach time
`test_keeper.py` measured (the palm arrives 0.27–0.30 s after the reach starts), later
than the flight time. It also reads the palm's distance from the ball at that moment,
logged by `run_once` for every shot.

| speed (m/s) | extra saves | arm still on its way | median palm–ball distance (on its way / arrived) |
| --- | --- | --- | --- |
| 3 | 357 | 0 | – / 0.10 m |
| 4 | 315 | 61 | 0.17 m / 0.10 m |
| 6 | 249 | 87 | 0.29 m / 0.10 m |
| 8 | 153 | 60 | 0.26 m / 0.10 m |
| 10 | 56 | 56 (all) | 0.23 m / – |

264 of the 1,130 extra saves (23 %) happened with the arm still moving. In 163 of those
264 the palm was more than 0.2 m from the ball (116 at 0.2–0.4 m, 47 further), against
41 of the 866 saves with the arm in place. In those shots the ball was stopped by
something other than the palm. This agrees with the advantage lasting until the delay
reaches the flight time, not the flight time minus the reach. An arm that has *started*
moving is already in the ball's path. **Which part of the robot the ball hits (forearm,
upper arm, shoulder) we did not log, so that part is a hypothesis.**

Taken alone, this effect makes the real answer longer than predicted (0.35 s at 6 m/s,
0.2 s at 8 m/s, 0.1 s at 10 m/s, counting saves only).

### 6.2 The falls are caused by the ball hitting a raised arm (tested with a third condition)

All 10 falls were high shots (z ≈ 1.2 m, the arm stretched above the shoulder), at 6, 8
or 10 m/s; 7 of the 10 were saves. Two explanations fit: the fast overhead reach tips
the robot by itself, or the ball's hit on the raised arm does.

**Test** (`why_falls.py`, `why_falls.csv`). Each of the 10 shots was run again in two
conditions that differ in one thing: as in the sweep, and with the ball taken out of the
scene right after the throw. The keeper sees the same shot and makes the same reach.

| condition | falls |
| --- | --- |
| with the ball (as in the sweep) | 10 of 10 |
| ball removed, the same reach | **0 of 10** |

The reach alone never tips the robot; the impact does. (`why_falls.csv` was made on a
different computer from `results.csv`, as the note in `why_falls.py` says, and all 10
falls happened again there, so they are not a quirk of one machine.) Our reading, not measured: a
0.4 kg ball at 6–10 m/s hitting an arm stretched 1.2 m up gives the body a push high
above its feet, more than the balance layer (ankle reflex, CoM feedback) recovers from.

Under the team's no-fall rule, this effect makes the answer *shorter*: it fails 6 m/s at
0.25 s, 8 m/s at 0.05 s and 10 m/s at 0 s.

### 6.3 Putting it together

The prediction's simple rule, flight time − reach time, landed close to the measured
answers because two effects it ignored roughly cancel. A late arm still blocks (6.1),
which makes the answer longer. A blocked ball can knock the keeper over (6.2), which
makes it shorter under our rule. At 6 m/s the first effect alone would give 0.35 s; the
falls cut it to 0.2 s.

## 7. What we would run next

1. **Which body part saves the late shots.** Log the first robot geom the ball touches in
   every shot. *Prediction:* among extra saves with the arm still moving, most first
   contacts are the forearm or upper arm, not the palm; among saves with the arm in
   place, most are the palm.
2. **A softer catch for high shots.** For aims above 1.1 m, lower the arm's servo
   stiffness while it waits (or bend the knees first), so the hit is absorbed rather than
   passed to the body. *Prediction:* the 10 falls drop to at most 2, and the answer under
   the team rule rises to the saves-only values: about 0.35 s at 6 m/s and 0.2 s at
   8 m/s.

## Appendix: reproduce

```bash
uv sync --extra rl
uv run weeks/projects/teams/g1-goalkeeper/project.py --no-viewer              # the sweep -> results.csv
uv run python weeks/projects/teams/g1-goalkeeper/figures.py                   # figures/ from results.csv
uv run python weeks/projects/teams/g1-goalkeeper/analysis.py                  # section 4 and 6 numbers
uv run python weeks/projects/teams/g1-goalkeeper/why_falls.py                 # why_falls.csv
uv run python weeks/projects/teams/g1-goalkeeper/record_demo.py               # demo.mp4
```

- **The sweep:** 7,560 shots in 3,022 s (50 min) on an Ubuntu 24.04 laptop with an Intel
  Core i5-11400H (`sweep_output.txt`).
- **Re-run on a second machine** (a MacBook Pro, 2026-12-07): the check cell (6 m/s,
  0.15 s delay, 3 seeds, 216 shots, 55 s) gave the identical counts and `CHECK PASS`:
  `project.py --speeds 6 --delays 0.15 --no-viewer`. Its printout was not saved, so
  these figures are as reported by the team member who ran it.
- **The demo:** `figures.py --demo --speed 6 --delay 0.15` replays the shot in the
  viewer (on a Mac with `mjpython`); `demo.mp4` is the recording of the same shot, the
  keeper on the left, the twin on the right, 4× slow motion.

**Sources.** The robot, its balance layer and the arm IK are the course package
`soc4180` (`src/soc4180/actions.py`); the experiment's shape (twin, sweep, results file,
`CHECK` line) follows `weeks/projects/templates/project_template.py`. The G1 model is
from MuJoCo Menagerie (BSD-3-Clause). No other outside code.

**AI assistance.** We used Claude (Anthropic) through Claude Code. It set up the team
folder and the experiment's frame (the sweep, results file and `CHECK` skeleton), and
wrote `test_keeper.py`, `watch.py`, `play.py`, the goal (`add_goal`), `analysis.py`,
`why_falls.py`, `record_demo.py` and the first draft of this report. It also suggested
the reasoning our prediction uses (flight time − reach time) and a range for each speed;
the team chose the numbers. The team wrote the keeper (`crossing`, `choose_hand`, `yours`), the shot
and goal rule (`throw`, `run_once`), the sweep and the check, `train.py` and `figures.py`,
chose the question, wrote the prediction, ran the experiment, and reviewed every section
of this report.
