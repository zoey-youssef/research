"""What must stay free of torch does: on Windows each torch import commits about 1.4 GB, and a CUDA
one several."""

import os
import pickle
import subprocess
import sys
import tempfile

import games

KIND = "assertion"
WHAT = "in fresh interpreters: main.py as a spawned process imports it, the environment factory, random play's worker and the scheduler load no torch, and numpy first loads with OPENBLAS_NUM_THREADS=1; a planted torch import and an early numpy are seen"

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PROBE = r"""
import os, pickle, runpy, sys
src, path, plant = sys.argv[1:4]


class NumpyFirst:
    # OPENBLAS_NUM_THREADS when numpy is first imported: OpenBLAS reads it then
    seen = "never"

    def find_spec(self, name, path=None, target=None):
        if name == "numpy" and NumpyFirst.seen == "never":
            NumpyFirst.seen = repr(os.environ.get("OPENBLAS_NUM_THREADS"))
        return None


sys.meta_path.insert(0, NumpyFirst())
if plant == "numpy":
    import numpy
runpy.run_path(os.path.join(src, "main.py"), run_name="__mp_main__")
if plant == "torch":
    import torch
with open(path, "rb") as f:
    work = pickle.load(f)
env = work["factory"]()
env.reset(seed=0)
env.close()
import tasks
tasks.init_random_worker()
assert work["fn"](work["job"])["seed"] == 7 and os.environ["CUDA_VISIBLE_DEVICES"] == ""
import gtharness.vecenv, scheduler, baselines, deliver, trainers
print("torch" in sys.modules)
print(NumpyFirst.seen)
"""


def probe(path, plant=""):
    env = {k: v for k, v in os.environ.items() if k != "OPENBLAS_NUM_THREADS"}  # main.py's own default must set it
    out = subprocess.run([sys.executable, "-I", "-B", "-c", PROBE, SRC, path, plant], capture_output=True, text=True, env=env, timeout=300)
    assert out.returncode == 0, "the probe failed (exit %d): %s" % (out.returncode, out.stderr[-2000:])
    return out.stdout.split()[-2:]


def run(smoke):
    import tasks

    core = os.environ.get("GUNBIRD_GAMMA_TESTCORE")
    assert core, "GUNBIRD_GAMMA_TESTCORE is unset (run.sh sets it)"
    spec = games.EnvSpec.of(games.TESTCORE, games.SMOKE_PROTOCOL, core_path=core)
    work = {"factory": games.factory(spec), "fn": tasks.random_game, "job": {"spec": spec, "mask": games.action_mask(games.game_config(spec)), "seed": 7}}
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "work.pkl")
        with open(path, "wb") as f:
            pickle.dump(work, f)
        got = probe(path)
        assert got == ["False", "'1'"], "torch loaded: %s; numpy loaded with OPENBLAS_NUM_THREADS=%s" % tuple(got)
        assert probe(path, "torch")[0] == "True" and probe(path, "numpy")[1] != "'1'", "a planted mistake wasn't seen"
    return "environments, random play and the scheduler are torch-free; both planted mistakes seen"
