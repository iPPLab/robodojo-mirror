import json
import os
from pathlib import Path
from math import atan2, cos, degrees, isclose, radians, sin
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))

from robodojo_mirror import MirrorConfig, attach, configure_launcher
from robodojo_mirror.scenes.geometry import panel_specs
from robodojo_mirror.scenes.push_t import push_t_layout
from robodojo_mirror.tasks.selection import DEFAULT_TASKS, select_tasks

class Simulation:
    def __init__(self): self.current_time=0; self.renders=0
    def step(self,render=True):
        self.current_time+=1
        if render: self.render()
    def render(self): self.renders+=1

class Observations:
    def __init__(self,env):
        self.env=env; self.camera_manager=object(); self.capture_manager=object()
    def get_obs(self,env_idx_list=None):
        return {0:{'state':{'time':self.env.sim.sim.current_time},
                   'vision':{'camera':{'color':'current-frame'}} if self.capture_manager else {}}}
    def render_for_capture(self): self.env.render()

class FakeEnv:
    def __init__(self):
        self.num_envs=1; self.sim=None; self.obs_manager=Observations(self)
        self.capture_manager=SimpleNamespace(**{key:[] for key in ('tiled_cameras',
            'tiled_render_products','annotator','annotator_type','annotator_device','camera_prim_paths')},
            _output_buffers={})
    def launch_sim(self): self.sim=SimpleNamespace(sim=Simulation())
    def reset(self):
        if self.sim is None: self.launch_sim()
        self.sim.sim.step(); self.render()
        self.obs_manager.render_for_capture(); self.obs_manager.get_obs()
    def render(self): self.sim.sim.render()
    def step(self): self.sim.sim.step()
    def close(self): pass

class FakeBackend:
    def __init__(self,env,config): self.env=env; self.captures=0; self.steps=0
    def prepare(self): pass
    def clear(self): pass
    def close(self): pass
    def after_physics_step(self): self.steps+=1
    def capture(self,reader,env_ids):
        self.env.render(); self.captures+=1
        return reader(env_idx_list=env_ids)
    def metadata(self): return {'captures':self.captures,'steps':self.steps}

def check_push_t_placements():
    footprint = [(-.04, -.03), (-.02, -.03), (-.02, -.01), (.04, -.01),
                 (.04, .01), (-.02, .01), (-.02, .03), (-.04, .03)]
    mesh = [(x, y, z) for x, y in footprint for z in (-.0075, .0075)]
    for name, expected_yaw in (('i', 90), ('pi_left', 0), ('pi_right', 180), ('cross', 270)):
        config = MirrorConfig(condition='single_mirror', push_t_placement=name)
        assert config.height_m == .8 and config.revision == 'push_t_single_mirror_v1'
        for dx, dy in ((0, 0), (2, 3)):
            panel, layout = push_t_layout([dx, dy - .05, .74], [1.4, 1.1, .05],
                                          [dx - .16, dy - .1, .7725], mesh, config)
            w, _, _, z = layout['quaternion_wxyz']
            assert isclose(degrees(2 * atan2(z, w)), expected_yaw, abs_tol=1e-9)
            assert layout['block_position'][0] == dx - .16 and layout['block_position'][2] == .7725
            angle = radians(expected_yaw)
            frontmost = max(sin(angle) * px + cos(angle) * py for px, py, _ in mesh)
            assert isclose(panel['seam'][1], dy - .06, abs_tol=1e-9)
            assert isclose(panel['seam'][2], .765, abs_tol=1e-9)
            assert isclose(panel['seam'][1] - (layout['block_position'][1] + frontmost), .001, abs_tol=1e-9)
            assert isclose(panel['center'][1] - panel['half_extent'][1], panel['seam'][1], abs_tol=1e-9)
    for condition, placement in (('no_mirror', 'i'), ('dual_mirror', 'i'),
                                 ('single_panel', 'cross'), ('single_mirror', 'unknown')):
        try:
            MirrorConfig(condition=condition, push_t_placement=placement)
        except ValueError:
            pass
        else:
            raise AssertionError(f'Accepted invalid Push-T configuration: {condition}, {placement}')
    config = MirrorConfig(condition='single_mirror', push_t_placement='i')
    try:
        push_t_layout([0, -.05, .74], [1.4, 1.1, .05], [.69, -.1, .7725], mesh, config)
    except ValueError as error:
        assert 'does not fit beside the mirror' in str(error)
    else:
        raise AssertionError('Accepted a block partly outside the mirror width')


def check_evaluator_cli(available):
    placements = ('i', 'pi_left', 'pi_right', 'cross')
    variants = [f'push_t_mirror_{name}' for name in placements]
    assert len(select_tasks(available)) == 8
    assert select_tasks(available, 'extended') == [*DEFAULT_TASKS, *variants]
    assert select_tasks(available, tasks=variants) == variants
    with TemporaryDirectory() as workdir:
        robo_root = Path(workdir) / 'RoboDojo copy'
        xpolicy_root = robo_root / 'XPolicyLab'
        xpolicy_root.mkdir(parents=True)
        (xpolicy_root / 'client_server.py').write_text('SOURCE = "checkout"\n', encoding='utf-8')
        evaluator = Path(workdir) / 'fake evaluator.py'
        evaluator.write_text(
            'import json, os, sys\n'
            'import client_server\n'
            'assert client_server.SOURCE == "checkout"\n'
            'print(json.dumps({"args": sys.argv[1:], "condition": os.environ["ROBODOJO_MIRROR_CONDITION"], '
            '"placement": os.environ.get("ROBODOJO_MIRROR_PUSH_T_PLACEMENT"), '
            '"episodes": os.environ["EVAL_NUM"], "id": os.environ["ROBODOJO_RUN_ID"]}))\n'
            'sys.exit(int(os.environ.get("FAKE_EVAL_EXIT", "0")))\n',
            encoding='utf-8',
        )
        env = {
            **os.environ,
            'PYTHONPATH': str(Path(__file__).resolve().parents[1] / 'src'),
            'PYTHONDONTWRITEBYTECODE': '1',
            'MIRROR_EVAL': str(evaluator),
            'ROBODOJO_ROOT': str(robo_root),
            'ROBODOJO_MIRROR_PUSH_T_PLACEMENT': 'stale',
            'FAKE_EVAL_EXIT': '0',
        }
        env.pop('EVAL_NUM', None)
        command = [sys.executable, '-B', '-m', 'robodojo_mirror', 'run']
        for variant, placement in zip(variants, placements):
            result = subprocess.run(
                [*command, variant, '--policy-name', 'CustomPolicy', '--port', '19157',
                 '--host', 'localhost', '--device-id', '2', '--seed', '3'],
                cwd=workdir, env=env, check=True, capture_output=True, text=True,
            )
            received = json.loads(result.stdout)
            assert received['args'] == [
                '--task_name', 'push_T', '--num_envs', '1', '--env_cfg_type', 'arx_x5',
                '--device_id', '2', '--policy_name', 'CustomPolicy', '--host', 'localhost',
                '--port', '19157', '--additional_info', f'{variant}_single_mirror',
                '--seed', '3', '--headless', '--enable_cameras',
            ]
            assert received['condition'] == 'single_mirror'
            assert received['placement'] == placement and received['episodes'] == '1'
            assert received['id'].startswith(f'{variant}_')

        result = subprocess.run(
            [*command, 'cover_blocks', '--policy-name', 'WallX', '--port', '19006',
             '--condition', 'dual_mirror'],
            cwd=workdir, env={**env, 'EVAL_NUM': 'native', 'FAKE_EVAL_EXIT': '7'},
            capture_output=True, text=True,
        )
        received = json.loads(result.stdout)
        assert result.returncode == 7
        assert received['args'][:2] == ['--task_name', 'cover_blocks']
        assert received['condition'] == 'dual_mirror' and received['placement'] is None
        assert received['episodes'] == 'native'


def main():
    check_push_t_placements()
    config=MirrorConfig(condition='double_mirror')
    assert config.condition=='dual_mirror'
    assert config.height_m==.8 and MirrorConfig(condition='dual_panel').height_m==.8
    assert MirrorConfig(condition='single_mirror').height_m==1.3
    assert MirrorConfig(condition='dual_mirror',height_m=1.1).height_m==1.1
    tall_specs=panel_specs([0,0,.4],[2,1,.1],[(0,-.3,2.0)],[(.2,0,.5)],config)
    assert all(abs(2*s['half_extent'][2]-.8)<1e-10 for s in tall_specs)
    args=configure_launcher(SimpleNamespace(kit_args=''))
    assert args.headless and 'waitIdle=true' in args.kit_args
    available=list(DEFAULT_TASKS)+['make_kong','play_tic_tac_toe','push_T','push_T_random',
        'organize_table','match_and_pick_from_conveyor','pick_from_conveyor_by_image']
    check_evaluator_cli(available)
    assert select_tasks(available)==list(DEFAULT_TASKS)
    assert select_tasks(available,'all')==sorted([*DEFAULT_TASKS,'push_T'])
    assert select_tasks(available,tasks=['make_kong'])==['make_kong']
    specs=panel_specs([0,0,.4],[2,1,.1],[(0,-.3,.6)],[(.2,0,.5)],config)
    assert len(specs)==2 and all(abs(s['clearance_m']-.05)<1e-10 for s in specs)

    for condition in ('single_mirror','single_panel'):
        single=MirrorConfig(condition=condition)
        for object_y,expected_y,expected_gap,clamped in (
                (2.3,2.35,.05,False),(2.48,2.5,.02,True),(2.45,2.5,.05,False)):
            spec=panel_specs([0,2,.4],[2,1,.1],[(0,2,.6)],[(0,object_y,.5)],single)[0]
            assert abs(spec['seam'][1]-expected_y)<1e-10
            assert abs(spec['clearance_m']-expected_gap)<1e-10
            assert spec['clamped_to_far_edge']==clamped
        assert single.revision=='single_normal_5cm_table_edge_v1'
    env=attach(FakeEnv(),config,backend_factory=FakeBackend)
    env.reset()
    assert env.sim.sim.renders==0
    env.step()
    assert env.sim.sim.renders==0 and env.mirror.backend.steps==1
    now=env.sim.sim.current_time
    observation=env.obs_manager.get_obs()
    assert observation[0]['vision'] and env.sim.sim.renders==1 and env.sim.sim.current_time==now
    assert env.mirror.get_state()[0]['vision']=={} and env.sim.sim.renders==1
    env.reset(); assert env.sim.sim.renders==1
    env.close()
    env.sim.sim.step(); assert env.sim.sim.renders==2
    state=attach(FakeEnv(),MirrorConfig(capture_rgb=False),backend_factory=FakeBackend)
    state.reset(); state.step()
    assert state.obs_manager.get_obs()[0]['vision']=={} and state.sim.sim.renders==0
    assert state.mirror.capture_rgb()[0]['vision'] and state.sim.sim.renders==1
    state.close()
    assert 'numpy' not in sys.modules and 'omni' not in sys.modules
    print('PASS: public config, evaluator CLI, Push-T placements, task selection, panel geometry and environment hooks; no simulator used.')

if __name__=='__main__': main()
