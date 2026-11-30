<p align="center">
  <img src="docs/assets/robot-mirror.png" width="128" alt="RoboDojo-Mirror mascot">
</p>

<h1 align="center">Embodied AI Fails the Mirror Test<br>How a Simple Mirror Breaks Robot Policies</h1>

<p align="center">
  <a href="https://ipplab.github.io/robodojo-mirror/"><img src="https://img.shields.io/badge/Project-Website-366C91" alt="RoboDojo-Mirror project page"></a>
  <a href="https://arxiv.org/abs/2611.33010"><img src="https://img.shields.io/badge/arXiv-2611.33010-B31B1B" alt="arXiv:2611.33010"></a>
  <a href="#video"><img src="https://img.shields.io/badge/Video-Watch-A44949" alt="Watch the project video"></a>
  <a href="#usage"><img src="https://img.shields.io/badge/Benchmark-RoboDojo--Mirror-437358" alt="RoboDojo-Mirror benchmark"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-626C76" alt="MIT License"></a>
</p>

<p align="center">
  Xuanchen Liu<sup>*</sup>, Hejun Zhang<sup>*</sup>, Boxuan Dong, Ying Wu,<br>
  Heshuai Li, Wen Gao, Yonghong Tian, Weihao Yu<sup>†</sup>
</p>

<p align="center">
  Peking University<br>
  <sup>*</sup>Equal contribution · <sup>†</sup>Corresponding author
</p>

## Overview

RoboDojo-Mirror measures how reflections affect robot manipulation. It adds mirror conditions to RoboDojo while keeping the tasks, initial layouts, policy checkpoints, and native scoring fixed. The benchmark also includes geometry-matched nonreflective panels for comparing reflections with physical obstacles.

![Paper overview comparing the animal mirror test with four RoboDojo-Mirror scenes, benchmark results, and observed failure cases](docs/assets/paper-overview.webp)

## News

- **2026-11-24** — Prepared the RoboDojo-Mirror scene package and the project page preview.

## Video

https://github.com/user-attachments/assets/09052d10-bfef-4ddf-8a4c-e47cd4101c8c

## Todo List

- [x] Implement the mirror scenes and nonreflective controls.
- [x] Add an [existing-policy integration example](examples/existing_policy.py) and task-selection CLI.
- [x] Prepare the [project page](https://ipplab.github.io/robodojo-mirror/) and project video.
- [x] Add four Push-T placements beside a single mirror.
- [ ] Expand the benchmark with more mirror-based manipulation tasks.

## Usage

The runtime uses your RoboDojo installation and its robot, object, and layout assets. Obtain policy adapters and checkpoints from their upstream releases. See the [source and asset notices](THIRD_PARTY_NOTICES.md).

### Set up with an AI coding agent (recommended)

Open this repository in your coding agent and paste:

```text
Read AGENTS.md and the Usage section of README.md. Set up RoboDojo-Mirror for one
local evaluation. Check for an existing RoboDojo simulator environment, assets,
and a compatible policy adapter and checkpoint. Use my existing policy if
available, or follow the WallX quick start. Install the mirror package, run the
CPU checks, prepare the evaluator copy, and show me the exact run command.
After I approve the GPU run, run one episode and report the native _result.json.
If setup is blocked, show me the failing step and what it needs.
```

### Get started

```bash
git clone https://github.com/iPPLab/robodojo-mirror.git
cd robodojo-mirror
```

1. Set up RoboDojo with Isaac Sim, Isaac Lab, its XPolicyLab checkout, and the evaluation assets using the [upstream setup instructions](https://github.com/RoboDojo-Benchmark/RoboDojo#-quick-start). Activate the **RoboDojo simulator environment**, which needs NumPy and SciPy.
2. Install RoboDojo-Mirror from this checkout and check the evaluator interfaces.

   ```bash
   export ROBODOJO_ROOT="/absolute/path/to/RoboDojo"
   python -m pip install --no-deps .
   robodojo-mirror check-source --robodojo-root "$ROBODOJO_ROOT"
   robodojo-mirror list-tasks --robodojo-root "$ROBODOJO_ROOT" --task-set extended
   ```

   For local development, use `python -m pip install --no-deps -e .`. These checks inspect the source and list tasks on CPU.

### Connect your evaluator

Keep your existing policy service and native evaluation loop. From the RoboDojo-Mirror checkout, make a writable copy of the RoboDojo evaluator:

```bash
export MIRROR_EVAL="$PWD/robodojo_mirror_eval.py"
if [ ! -e "$MIRROR_EVAL" ]; then
  cp "$ROBODOJO_ROOT/src/eval_client/main.py" "$MIRROR_EVAL"
fi
```

In that copy, add the import and insert `configure_launcher(args_cli)` immediately before the existing `AppLauncher` call, as shown below.

```python
from robodojo_mirror import MirrorConfig, attach, configure_launcher

configure_launcher(args_cli)
app_launcher = AppLauncher(args_cli)
```

Ensure `os` is imported at the top of the file. In `main()`, add this at the same indentation as `env = create_eval_env(...)`, immediately after that line and before the first reset. Update this hook if you already have an evaluator copy.

```python
condition = os.environ.get("ROBODOJO_MIRROR_CONDITION", "no_mirror")
push_t_placement = os.environ.get("ROBODOJO_MIRROR_PUSH_T_PLACEMENT")
attach(env, MirrorConfig(condition=condition, push_t_placement=push_t_placement))
```

RGB is rendered on demand. For state-only policies, add `capture_rgb=False` to `MirrorConfig`. The adapter disables automatic rollout video recording.

### Policy adapters

Use the upstream RoboDojo adapter for the policy you want to evaluate. Keep each adapter's own action space, dependencies, and server setup. The mirror hooks above attach to the evaluator environment. The example below uses WALL-OSS.

| Paper policy | Upstream adapter | Checkpoint or service |
| --- | --- | --- |
| WALL-OSS | [WallX](https://github.com/XPolicyLab/XPolicyLab/tree/main/policy/WallX) | [WALL-OSS 1.0 Lite RoboDojo](https://huggingface.co/x-square-robot/wall-oss-1.0-lite-robodojo) |
| VPP2 | [VPP2](https://github.com/XPolicyLab/XPolicyLab/tree/main/policy/VPP2) | Released `joint2b_s100000` bundle |
| Awomo-0.5 | [Awomo05](https://github.com/XPolicyLab/XPolicyLab/tree/main/policy/Awomo05) | [Original RoboDojo checkpoint](https://huggingface.co/Auwomo/Awomo-0.5-Robodojo) used in the paper |
| Rex-M1 Preview | [Rex_M1_preview](https://github.com/XPolicyLab/XPolicyLab/tree/main/policy/Rex_M1_preview) | Released RoboDojo checkpoint described in the adapter guide |
| GPT-6-Astra | [GPT_6_Astra_Direct_EEF](https://github.com/XPolicyLab/XPolicyLab/tree/main/policy/GPT_6_Astra_Direct_EEF) | Upstream API-backed adapter with provider access |

For each policy, use its own launch instructions and keep the checkpoint or served model, task, and layout fixed across mirror conditions. The paper scores appear in [Benchmark Results](#benchmark-results).

### WallX quick start

Use the [WallX instructions](https://github.com/XPolicyLab/XPolicyLab/blob/main/policy/WallX/README.md#installation) to set up the policy environment and the [RoboDojo checkpoint](https://huggingface.co/x-square-robot/wall-oss-1.0-lite-robodojo). Start the **policy server** using the upstream split server/client workflow. On a single machine, run it in a separate terminal and use its listening port in `robodojo-mirror run`. Keep the evaluator terminal in the RoboDojo simulator environment. [RoboDojo split evaluation guide](https://github.com/RoboDojo-Benchmark/RoboDojo/blob/main/docs/SPLIT_EVAL.md)

For a first check on one machine, run the server below in its own terminal. Use the RoboDojo checkout from setup, the downloaded WallX bundle's `checkpoint/` directory, the WallX Conda environment, and a GPU available for the server.

```bash
export ROBODOJO_ROOT="/absolute/path/to/RoboDojo"
export WALLX_CHECKPOINT="/absolute/path/to/wall-oss-1.0-lite-robodojo/checkpoint"
WALLX_POLICY_ENV="your-wallx-conda-environment"
WALLX_GPU=0

bash "$ROBODOJO_ROOT/scripts/robodojo.sh" server \
  --policy-dir "$ROBODOJO_ROOT/XPolicyLab/policy/WallX" \
  --task push_T --ckpt wall-oss-1.0-lite-robodojo \
  --policy-env "$WALLX_POLICY_ENV" --policy-gpu "$WALLX_GPU" \
  --bind-host 127.0.0.1 --policy-port 19006
```

If you installed the adapter in a separate checkout, point `--policy-dir` to its `XPolicyLab/policy/WallX` directory. In the simulator terminal, set the import paths in this order so RoboDojo uses its own simulator utilities:

```bash
WALLX_CHECKOUT="/absolute/path/to/checkout-containing-XPolicyLab"
export PYTHONPATH="$WALLX_CHECKOUT:$ROBODOJO_ROOT:$WALLX_CHECKOUT/XPolicyLab${PYTHONPATH:+:$PYTHONPATH}"
```

Once the service is listening, run this from the simulator terminal:

```bash
robodojo-mirror run push_t_mirror_pi_left --policy-name WallX --port 19006
find eval_result -name _result.json -print
```

Use [Policy adapters](#policy-adapters) to select a different paper model, or supply your own RoboDojo adapter and service.

### Run a matched pair

For this example, start WallX for the native task `press_by_number`. Set up the policy adapter on `PYTHONPATH` if its instructions require a separate checkout. The `run` command adds RoboDojo and its bundled XPolicyLab checkout to the evaluator's import path.

The smoke test requests one scored `press_by_number` episode per condition with `EVAL_NUM=1`. Here, `--seed 0` selects the RoboDojo layout library. Set the policy seed separately in the service and reset it to the same value before each rollout for a seed-matched comparison. Use the same checkpoint for both runs.

```bash
export ROBODOJO_POLICY_PORT=19006

RUN_DIR="$(mktemp -d)" && cd "$RUN_DIR" || exit 1
for condition in no_mirror dual_mirror; do
  mkdir "$condition" || exit 1
  (
    cd "$condition" || exit 1
    EVAL_NUM=1 robodojo-mirror run press_by_number \
      --policy-name WallX --port "$ROBODOJO_POLICY_PORT" --condition "$condition" --seed 0
  ) || exit 1
done

find . -name _result.json -print
```

Check each condition's native `_result.json` for exactly one scored episode and `layout_id: 0`. A scored task failure still completes the smoke test. The matched run was verified in a prepared local RoboDojo environment. Compatibility with a fresh public checkout remains unverified.

### Tasks and Scenes

| No mirror | Single mirror | Dual mirrors | Mirrored tabletop |
| --- | --- | --- | --- |
| ![Cover Blocks without mirrors](docs/assets/scenes/cover_blocks--no_mirror.webp) | ![Cover Blocks with a single vertical mirror](docs/assets/scenes/cover_blocks--single_mirror.webp) | ![Cover Blocks with two vertical mirrors](docs/assets/scenes/cover_blocks--dual_mirror.webp) | ![Cover Blocks on a mirrored tabletop](docs/assets/scenes/cover_blocks--mirror_tabletop.webp) |

| Condition | Scene change |
| --- | --- |
| `no_mirror` | Original RoboDojo scene |
| `single_mirror` | One vertical mirror with a 5 cm requested clearance and a tabletop-edge clamp |
| `dual_mirror` | Two perpendicular vertical mirrors with 5 cm offsets from their respective support planes |
| `mirror_tabletop` | Reflective material on the original tabletop surface |

The paper's benchmark results cover the four scene conditions above. `single_panel` and `dual_panel` provide geometry-matched, nonreflective controls for diagnostic comparisons.

The paper task set is Cover Blocks, Fold Clothes, General Pickup, Press by Number, Insert Tubes, Swap T, Stack Blocks, and Stack Bowls. List the eligible tasks in your checkout or supply your own selection:

```bash
robodojo-mirror list-tasks --robodojo-root "$ROBODOJO_ROOT" --task-set all --show-excluded
robodojo-mirror list-tasks --robodojo-root "$ROBODOJO_ROOT" --tasks cover_blocks insert_key
```

Pass the selected tasks to your evaluator. General selection excludes the conveyor tasks, `make_kong`, `play_tic_tac_toe`, `organize_table`, and random variants. The mirrored tabletop is unavailable for `match_and_pick_from_conveyor`. Dual mirrors and dual panels are unavailable for `put_bottles_into_dustbin`.

### Push-T beside a single mirror

Use the `attach` snippet from [Connect your evaluator](#connect-your-evaluator), including the optional placement setting. Start your model's policy service and set up its adapter as usual. Use [Policy adapters](#policy-adapters) for the models in the paper. For example, with WALL-OSS running on port 19006:

```bash
robodojo-mirror run push_t_mirror_pi_left --policy-name WallX --port 19006
```

Choose a task below. For your own model, pass its RoboDojo adapter name and service port. Use `--host`, `--device-id`, or `--seed` to override the evaluator arguments. Select the simulator GPU through your Isaac launch environment. `--seed` selects the layout library. Set the policy seed in the policy service.

| Task | T-block yaw | Apparent contour |
| --- | ---: | --- |
| `push_t_mirror_i` | 90° | I-like |
| `push_t_mirror_pi_left` | 0° | Sideways Π-like (paper orientation) |
| `push_t_mirror_pi_right` | 180° | Sideways Π-like (opposite orientation) |
| `push_t_mirror_cross` | 270° | Cross-like |

`list-tasks --task-set extended` lists the eight default tasks plus these four. Each Push-T variant uses the native target-alignment score. By default, `run` requests one scored episode and writes the evaluator's results under `eval_result/` in the current directory. Set `EVAL_NUM=native` to use the evaluator's configured episode count.

## Benchmark Results

Success rate (%) across the paper task set. Mean drop is the no-mirror success rate minus the average across the three mirror conditions, in percentage points.

| Policy | No mirror | Single mirror | Dual mirrors | Mirrored tabletop | Mean drop (pp) |
| --- | ---: | ---: | ---: | ---: | ---: |
| WALL-OSS | 67.5 | 21.7 | 15.0 | 25.0 | 46.9 |
| VPP2 | 72.5 | 33.3 | 35.0 | 27.5 | 40.6 |
| Awomo-0.5 | 60.8 | 15.8 | 6.7 | 10.0 | 50.0 |
| Rex-M1 Preview | 66.7 | 15.8 | 10.0 | 4.2 | 56.7 |
| GPT-6-Astra | 65.0 | 62.5 | 52.5 | 47.5 | 10.8 |

## Citation

```bibtex
@article{liu-zhang-mirror-test,
  title  = {{Embodied AI Fails the Mirror Test: How a Simple Mirror Breaks Robot Policies}},
  author = {Liu, Xuanchen and Zhang, Hejun and Dong, Boxuan and Wu, Ying
            and Li, Heshuai and Gao, Wen and Tian, Yonghong and Yu, Weihao},
  journal = {arXiv preprint arXiv:2611.33010},
  year = {2026}
}
```

## Acknowledgments

This research was supported in part with Cloud TPUs from Google's TPU Research Cloud (TRC).
