import argparse
import ast
import json
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

from .config import CONDITIONS
from .tasks.selection import DEFAULT_TASKS, PUSH_T_TASKS, discover_tasks, select_tasks, exclusion_reason, load_tasks

def inspect_source(root):
    root=Path(root)
    contracts={
        'env/environment/base_env.py': {'BaseEnv':('launch_sim','reset','render','sim_step')},
        'env/observation_manager/obs_manager.py': {'ObsManager':('get_obs','render_for_capture')},
        'env/camera_manager/capture/tiled_capture_manager.py': {'TiledCaptureManager':('step','reset')},
        'env/camera_manager/capture/camera_view.py': {'CameraView':('_clean_up_tiled_sensor',)},
    }
    checks=[]
    for relative,classes in contracts.items():
        file=root/relative
        if not file.is_file():
            checks.append(dict(file=relative,ok=False,reason='missing file')); continue
        tree=ast.parse(file.read_text())
        for name,methods in classes.items():
            cls=next((n for n in ast.walk(tree) if isinstance(n,ast.ClassDef) and n.name==name),None)
            found={} if cls is None else {n.name:n for n in cls.body if isinstance(n,ast.FunctionDef)}
            missing=sorted(set(methods)-found.keys())
            checks.append(dict(file=relative,class_name=name,ok=not missing,missing=missing,
                signatures={key:ast.unparse(found[key].args) for key in methods if key in found}))
    return dict(kind='read-only source interface inspection; not a simulator test',checks=checks,
                ok=all(check['ok'] for check in checks))


def run_evaluator(args):
    if args.evaluator is None:
        raise ValueError("Set MIRROR_EVAL or pass --evaluator. See Connect your evaluator in the README.")
    evaluator = args.evaluator.expanduser().resolve(strict=True)
    if not evaluator.is_file():
        raise ValueError(f"Evaluator must be a Python file: {evaluator}")

    task = args.task
    condition = args.condition or "no_mirror"
    env = os.environ.copy()
    env.pop("ROBODOJO_MIRROR_PUSH_T_PLACEMENT", None)
    if task in PUSH_T_TASKS:
        task, condition, placement = PUSH_T_TASKS[task]
        if args.condition is not None and args.condition != condition:
            raise ValueError(f"{args.task} requires --condition {condition}")
        env["ROBODOJO_MIRROR_PUSH_T_PLACEMENT"] = placement
    env["ROBODOJO_MIRROR_CONDITION"] = condition
    env["ROBODOJO_RUN_ID"] = f"{args.task}_{uuid4().hex}"
    env.setdefault("EVAL_NUM", "1")
    if root := env.get("ROBODOJO_ROOT"):
        pythonpath = env.get("PYTHONPATH")
        root = Path(root).expanduser().resolve()
        env["PYTHONPATH"] = os.pathsep.join(
            filter(None, (pythonpath, str(root), str(root / "XPolicyLab")))
        )

    result = subprocess.run(
        [sys.executable, str(evaluator),
         "--task_name", task, "--num_envs", "1", "--env_cfg_type", "arx_x5",
         "--device_id", str(args.device_id), "--policy_name", args.policy_name,
         "--host", args.host, "--port", str(args.port),
         "--additional_info", f"{args.task}_{condition}",
         "--seed", str(args.seed), "--headless", "--enable_cameras"],
        env=env, check=False,
    )
    return result.returncode if result.returncode >= 0 else 128 - result.returncode


def main(argv=None):
    parser=argparse.ArgumentParser(description="Discover mirror tasks and run a configured RoboDojo evaluator.")
    sub=parser.add_subparsers(dest='command',required=True)
    cmd=sub.add_parser('list-tasks')
    cmd.add_argument('--robodojo-root',type=Path,required=True)
    group=cmd.add_mutually_exclusive_group()
    group.add_argument('--task-set',choices=('default','extended','all'),default='default')
    group.add_argument('--tasks',nargs='+')
    group.add_argument('--tasks-file',type=Path)
    cmd.add_argument('--show-excluded',action='store_true')
    check=sub.add_parser('check-source')
    check.add_argument('--robodojo-root',type=Path,required=True)
    run = sub.add_parser("run", help="Launch the configured native evaluator for one task")
    run.add_argument("task", choices=(*DEFAULT_TASKS, *PUSH_T_TASKS))
    run.add_argument("--evaluator", type=Path, default=os.environ.get("MIRROR_EVAL"))
    run.add_argument("--policy-name", required=True)
    run.add_argument("--port", required=True, type=int)
    run.add_argument("--host", default="127.0.0.1")
    run.add_argument("--device-id", type=int, default=0)
    run.add_argument("--seed", type=int, default=0, help="RoboDojo layout library seed")
    run.add_argument("--condition", choices=CONDITIONS)
    args=parser.parse_args(argv)
    try:
        if args.command == "run":
            return run_evaluator(args)
        if args.command=='check-source':
            report=inspect_source(args.robodojo_root)
        else:
            available=discover_tasks(args.robodojo_root)
            chosen=load_tasks(args.tasks_file) if args.tasks_file else args.tasks
            selected=select_tasks(available,args.task_set,chosen)
            report=dict(tasks=selected,count=len(selected))
            if args.show_excluded:
                report['all_set_exclusions']={t:exclusion_reason(t) for t in available if exclusion_reason(t)}
        print(json.dumps(report,indent=2,allow_nan=False))
        return 1 if args.command=='check-source' and not report['ok'] else 0
    except (OSError,ValueError,KeyError,TypeError) as exc:
        parser.exit(2,f'{exc}\n')

if __name__=='__main__':
    raise SystemExit(main())
