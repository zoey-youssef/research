"""Copied from 2026-12-12-first-loop-continue, to check this experiment's main.py and its
recorded random games.

The spawned processes stay free of torch and use one BLAS thread (lib/gthrl's README,
"Memory"). Spawn imports main.py in each as ``__mp_main__`` and then unpickles its work there:
the env factory in ProcessVecEnv's 16 environment processes, and the random baseline's
function in the evaluator's torch-free pool, after that pool's initializer. Neither may load
torch: on Windows each torch import commits about 1.4 GB. numpy must load with
OPENBLAS_NUM_THREADS=1 already set (main.py's default; run.sh exports it too): OpenBLAS sizes
its buffers by the core count when it loads, 0.56 GB per process on TheaterPC."""

import os
import pickle
import subprocess
import sys

import games
import stages
import pipeline  # noqa: F401  the parent may load torch: only the spawned processes are checked

KIND = "assertion"
WHAT = "a fresh interpreter that runs main.py as __mp_main__, then builds an environment from the pickled env factory (test core), imports gtharness.vecenv and gthrl.envs, and runs the torch-free pool's initializer and random-baseline function as pipeline pickles them, then a worker of the Evaluator's own torch-free pool (spawned): no torch or policy module is loaded, and numpy first loads with OPENBLAS_NUM_THREADS=1; planted mutations (a torch import, numpy before the default) are seen, so the check can fail"

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEAVY = ("torch", "gthrl.ppo", "gthrl.policy", "gthrl.encoders", "evaljob", "model", "pipeline", "stages")

PROBE = r"""
import os, pickle, runpy, sys
src, path, plant = sys.argv[1:4]


class NumpyFirst:
    # records OPENBLAS_NUM_THREADS when numpy is first imported: OpenBLAS reads it then
    seen = "never"

    def find_spec(self, name, path=None, target=None):
        if name == "numpy" and NumpyFirst.seen == "never":
            NumpyFirst.seen = repr(os.environ.get("OPENBLAS_NUM_THREADS"))
        return None


sys.meta_path.insert(0, NumpyFirst())
if plant == "numpy":
    import numpy  # the mutation: numpy before main.py's default
runpy.run_path(os.path.join(src, "main.py"), run_name="__mp_main__")
if plant == "torch":
    import torch  # the mutation: the probe must see it
with open(path, "rb") as f:
    work = pickle.load(f)
env = work["env_factory"]()
env.reset(seed=0)
env.close()
init, initargs = work["pool_init"]
init(*initargs)
got = work["pool_fn"](work["pool_item"])
assert len(got) == len(work["pool_item"]), got
import gtharness.vecenv  # ProcessVecEnv's worker function
from gthrl import envs  # Gunbird's path in games.game_config
import numpy
print(",".join(sorted(m for m in %r if m in sys.modules)))
print(NumpyFirst.seen)
""" % (HEAVY,)


def probe(work, tmp, plant=""):
    """(heavy modules loaded, OPENBLAS_NUM_THREADS's repr when numpy first loaded) in a fresh
    interpreter, without run.sh's OPENBLAS_NUM_THREADS (main.py's own default must set it)."""
    path = os.path.join(tmp, "work.pkl")
    with open(path, "wb") as f:
        pickle.dump(work, f)
    env = {k: v for k, v in os.environ.items() if k != "OPENBLAS_NUM_THREADS"}
    out = subprocess.run([sys.executable, "-I", "-c", PROBE, SRC, path, plant], capture_output=True, text=True, env=env, timeout=300)
    if out.returncode:
        raise AssertionError("the spawn probe failed (exit %d): %s" % (out.returncode, out.stderr[-2000:]))
    mods, blas = out.stdout.rstrip("\n").split("\n")[-2:]
    return [m for m in mods.split(",") if m], blas


def run(smoke):
    import tempfile

    core = os.environ.get("FIRST_LOOP_TESTCORE")
    assert core, "FIRST_LOOP_TESTCORE is unset (run.sh sets it)"
    spec = games.EnvSpec.of(games.TESTCORE, games.SMOKE_PROTOCOL, core_path=core)
    mask = tuple(bool(x) for x in games.action_mask(games.game_config(spec)))
    work = {
        "env_factory": games.factory(spec),
        "pool_init": pipeline.pool_initializer(2, torch_free=True, low_priority=True),
        "pool_item": [7],
    }
    with tempfile.TemporaryDirectory() as tmp:
        work["pool_fn"] = stages.random_fn(spec, mask, os.path.join(tmp, "recordings"))
        got, blas = probe(work, tmp)
        assert got == [], "the spawned processes load %s" % got
        assert blas == "'1'", "numpy first loaded with OPENBLAS_NUM_THREADS=%s in a spawned process, not '1'" % blas
        planted, _ = probe(work, tmp, plant="torch")
        assert "torch" in planted, "the probe missed a planted torch import: %s" % planted
        _, early = probe(work, tmp, plant="numpy")
        assert early != "'1'", "the probe missed numpy imported before main.py's default: %s" % early
    # The pool the measure stage runs the random baseline on, built as the Evaluator builds it.
    import types

    from checks import _spawnprobe

    me = types.SimpleNamespace(ctx=types.SimpleNamespace(scale=pipeline.SMOKE), low_priority=True)
    with pipeline.Evaluator._processes(me, 1, torch_free=True) as pool:
        mods, blas, cuda = pool.submit(_spawnprobe.loaded, HEAVY).result(timeout=300)
    assert mods == [] and blas == "1" and cuda == "", "the evaluator's torch-free pool worker: modules %s, OPENBLAS_NUM_THREADS %r, CUDA_VISIBLE_DEVICES %r" % (mods, blas, cuda)
    return "env processes and the torch-free pool (probe and a real pool worker) load none of %s, and numpy loads with one BLAS thread; planted torch and early-numpy imports are seen" % ", ".join(HEAVY)
