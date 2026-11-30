# RoboDojo-Mirror Agent Guide

Start with the [README usage instructions](README.md#usage). RoboDojo-Mirror is a scene adapter for an existing RoboDojo evaluation environment. Use the native RoboDojo evaluator, its task assets and layouts, and your policy's upstream adapter and checkpoint.

## Set up a first evaluation

1. Locate the user's RoboDojo checkout, simulator Python environment, evaluation assets, and policy adapter. Use the upstream setup instructions in [Get started](README.md#get-started) for any missing prerequisites. Use the user's existing model service or follow the [WallX quick start](README.md#wallx-quick-start).
2. Activate the RoboDojo simulator environment, set `ROBODOJO_ROOT` to the absolute checkout path, and install the mirror package from this repository with `python -m pip install --no-deps .`.
3. Run the CPU checks below from this repository. Review any missing interface or task before launching Isaac Sim.
4. Prepare the evaluator copy from [Connect your evaluator](README.md#connect-your-evaluator). Check that the copy reads both the mirror condition and the optional Push-T placement.
5. Confirm the policy service host and port. Show the user the exact command and use the run scope they approve. A first check can use `robodojo-mirror run push_t_mirror_pi_left --policy-name WallX --port 19006` with a WallX server started for native `push_T`.
6. Read the native `_result.json` under the run directory. Record the task, layout ID, number of scored episodes, task success, and native score. For a blocked setup, report the failing command and missing prerequisite.

## CPU checks

```bash
python -B tests/smoke_interfaces.py
robodojo-mirror check-source --robodojo-root "$ROBODOJO_ROOT"
robodojo-mirror list-tasks --robodojo-root "$ROBODOJO_ROOT" --task-set extended
```

These are CPU checks. The interface test uses a fake environment, and the source check inspects evaluator methods. A closed-loop check requires the simulator and a live policy service.

## Run a matched evaluation

- The scored conditions are `no_mirror`, `single_mirror`, `dual_mirror`, and `mirror_tabletop`. Use `single_panel` and `dual_panel` for optional diagnostic comparisons. The [scene configuration](src/robodojo_mirror/config.py) defines the condition identifiers.
- Start with the [policy adapter table](README.md#policy-adapters). Use the selected policy's upstream action space, checkpoint or service, and launch instructions. Record the adapter and model versions separately from the scene package.
- Follow the [matched-pair example](README.md#run-a-matched-pair) for a one-episode WALL-OSS check in `no_mirror` and `dual_mirror`. Run both conditions with the same task, layout, policy checkpoint, and policy seed. Use a fresh output directory for each condition.
- In the example evaluator, `--seed` selects the layout library. Confirm the actual `layout_id` and reset the policy seed separately through the policy service. Record both seeds and the layout ID.
- Check each native `_result.json` for the requested layout and one scored episode. Report completion, task success, and native score separately. A task failure with a native score is a completed evaluation. Record missing results as incomplete.

WALL-OSS was verified in a prepared RoboDojo environment. VPP2, Awomo-0.5, Rex-M1 Preview, and GPT-6-Astra need separate closed-loop verification with this package. A fresh public checkout has yet to be verified end to end. Record the RoboDojo revision and policy checkpoint or served model used in any new verification.
