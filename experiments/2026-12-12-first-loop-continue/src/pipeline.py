"""The run's stages (plan.md, "What runs"): the start checks, training from first-loop's 10M
checkpoint to 25M, the final evaluation. Every stage writes its outputs as each item completes
(a checkpoint, a snapshot, an evaluation file), and `run_pipeline` picks up at the first
unfinished item, so a kill or a reboot loses at most the steps since the last checkpoint.

Adapted from 2026-12-09-first-loop's pipeline.py: the evaluator, the snapshots, the trainer and
the logs are its code; the measure stage, the pilot's gate and rules and the other runs are
gone, and the start stage is new. `games`, `model`, `overlap` and `evaljob` are byte-for-byte
copies of first-loop's; `progress` differs only in `curve_rows`' ``finished``.

Where the copied code and checks cite plan.md's "Evaluation", "Eval clips", "Arms and training",
"Plan changes" or another section this experiment's plan.md lacks, they mean first-loop's.

State lives under ``ctx["state"]``:

- ``pilot/gate.json``, ``pilot/random.json``: first-loop's, copied from ``--pilot-dir``;
- ``probe.npy``, ``random.json`` (this run's replay, every game's row kept), ``gate-replay.json``,
  ``start-checks.json``, ``log.txt``;
- ``runs/impala-stack4-seed1/``: ``checkpoint.pt``, ``curve.jsonl`` (one row per iteration, the
  pilot's first), ``episodes.jsonl`` (each training game's readout, the pilot's first),
  ``snapshots/<step>.pt`` with a ``.json`` sidecar naming its id, ``evals/<step>-<kind>.json``,
  ``recordings/``, ``clips/``.

An evaluation result counts only while its ``snapshot_id`` is the snapshot's current one: a
snapshot taken after the last checkpoint and taken again after a resume gets a new id, and
the old one's results are ignored, not deleted.
"""

from __future__ import annotations

import concurrent.futures as cf
import dataclasses
import functools
import json
import math
import multiprocessing
import os
import platform
import shutil
import signal
import time
import uuid

import numpy as np
import psutil
import torch
from gthrl import device as devices
from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig
from gthrl.train_atari import truncate_jsonl
from gthrun import entry, memguard, resume

import criteria
import evaljob
import games
import model
import overlap
import progress

LOAD_CHECK_EXIT = 7
"""A snapshot's CPU logits differ from its training-device reference: the run stops."""
EVAL_EXIT = 8
"""Evaluations failed twice each; `--resume` retries them."""
WALL_EXIT = 9
"""The wall clock reached twice the budget (plan.md, "When it stops early")."""
START_EXIT = 10
"""A start check failed: the pilot's files or the replayed games aren't first-loop's."""


class StartCheckFailed(RuntimeError):
    pass


class NonFinite(RuntimeError):
    pass


class WallCapExceeded(RuntimeError):
    pass


@dataclasses.dataclass(frozen=True)
class Scale:
    num_envs: int
    num_steps: int
    num_minibatches: int
    total_steps: int
    start_steps: int
    """The pilot's nominal steps: its checkpoint is at the first whole rollout at or past them."""
    snap_every: int
    eval5_seeds: tuple
    full_seeds: tuple
    random_seeds: tuple
    clip_seed: int
    probe_n: int
    checkpoint_every: int
    curve_every: int
    status_every_s: float
    pool: int
    eval_threads: int
    spin_wait: float
    env_groups: int
    """The environments' groups in the overlapped rollout (`overlap.OverlapTrainer`): 2, as
    the pilot ran, so one half steps while the policy acts for the other."""


FULL = Scale(
    num_envs=16, num_steps=128, num_minibatches=4,
    total_steps=25_000_000, start_steps=10_000_000, snap_every=1_000_000,
    eval5_seeds=tuple(range(1000, 1005)), full_seeds=tuple(range(1000, 1030)),
    random_seeds=tuple(range(5000, 5100)), clip_seed=7, probe_n=32,
    checkpoint_every=100, curve_every=100_000, status_every_s=600.0, pool=8, eval_threads=2,
    spin_wait=0.0, env_groups=2,
)
SMOKE = Scale(
    num_envs=4, num_steps=8, num_minibatches=2,
    total_steps=230, start_steps=64, snap_every=64,  # 7 rollouts end at 224, short of the total, as 25M's do
    eval5_seeds=(1000,), full_seeds=(1000, 1001),
    random_seeds=(5000, 5001, 5002, 5003), clip_seed=7, probe_n=4,
    checkpoint_every=1, curve_every=48, status_every_s=0.0, pool=2, eval_threads=1,
    spin_wait=0.0, env_groups=2,
)
SCALES = {"full": FULL, "smoke": SMOKE}
RUN = ("impala-stack4", 1)
"""The one run: first-loop's pilot."""

PILOT_SHA256 = {
    "gate.json": "81a703a81dc0f49a23d88c6771337842f246a22257b1fc8d82618d5266a3ab5b",
    "random.json": "3bf611b705f41dba777a6df9839b1630bce0dde5945be0aa842767eb20590252",
    "impala-stack4-seed1/curve.jsonl": "48ed6ff5237bc250345dff7ba6a4b611649cf9ea6778ea8e7b4a8630800987f5",
    "impala-stack4-seed1/episodes.jsonl": "43eb6c1051c8098d9133f1a2270d11b0e33cc0720393892af6e725dfbaa20ea4",
    "impala-stack4-seed1/snapshots/10000000.json": "5c7191595792b1ed5919aaee2c3ab80bf67678c4a75bb229935dca7cc436d635",
    "impala-stack4-seed1/snapshots/10000000.pt": "888c08829b559e94c8ae84a935cb2a54b92a0aebdb793d9ae25ed1f97655e02f",
    "impala-stack4-seed1/checkpoint.pt": "9883ced0db377485d6aaa95e34c486c2335820f328ea767ee940186c687a4571",
}
"""first-loop's files this run starts from, by path under ``--pilot-dir``
(D:\\research\\checkpoints\\first-loop on TheaterPC), with their SHA-256. `install_pilot` copies
them in this order, the checkpoint last."""


def note_pool(ctx):
    """Adds this invocation's pool size to state/eval_pool.json's sizes (a resume may differ):
    the results report every size used, and a full run's other than plan.md's 8 as a deviation."""
    path = ctx.path("eval_pool.json")
    used = _json(path)["used"] if os.path.exists(path) else []
    if ctx.scale.pool not in used:
        progress.write_json(path, {"used": used + [ctx.scale.pool]})


def pool_initializer(threads, torch_free, low_priority):
    """(initializer, initargs) of the evaluator's spawned pools: `evaljob.init_worker` (torch,
    no GPU, below normal priority when ``low_priority``) for evaluation jobs,
    `games.init_torch_free_worker` for work that needs no torch (the random baseline), so that
    pool's workers don't each commit torch's ~1.4 GB on Windows (review 3, L3). check_spawn
    runs the torch-free one in a spawned interpreter."""
    return (games.init_torch_free_worker, ()) if torch_free else (evaljob.init_worker, (int(threads), bool(low_priority)))


def random_fn(spec, mask):
    """The random baseline's job on the torch-free pool: `games.random_games` over a chunk of
    seeds (check_spawn pickles the same function)."""
    return functools.partial(games.random_games, spec, mask)


def run_name(arm, seed):
    return "%s-seed%d" % (arm, seed)


def ppo_config(scale, arm):
    """CleanRL's Atari PPO, except gamma 0.995, no life-loss episode ends and no reward
    clipping (plan.md, "Arms and training")."""
    return PPOConfig(**{
        **CLEANRL_ATARI_PPO,
        "num_steps": scale.num_steps,
        "num_minibatches": scale.num_minibatches,
        "gamma": 0.995,
        "life_loss_ends_episode": False,
        "reward_clip": None,
        "frame_stack": model.ARMS[arm]["frame_stack"],
    })


def boundaries(scale):
    """The nominal steps after the start at which the run takes a snapshot, each with its
    evaluation kinds: every ``snap_every``, a 5-game evaluation and a clip; at the end the
    final evaluation and a clip."""
    out = {b: ["eval5", "clip"] for b in range(scale.start_steps + scale.snap_every, scale.total_steps, scale.snap_every)}
    out[scale.total_steps] = ["final", "clip"]
    return out


class Ctx:
    """One invocation's settings and shared objects. ``wall_fn()`` gives the run's seconds over
    every invocation, and ``beat_fn()`` records this one's progress in that ledger (without it a
    killed invocation would count for nothing)."""

    def __init__(self, d, log, wall_fn, beat_fn):
        self.d = d
        self.scale = SCALES[d["scale"]]
        if d.get("eval_pool") is not None:  # --eval-pool: the evaluator pool's size (the pilot's: 8)
            if int(d["eval_pool"]) < 1:
                raise ValueError("eval_pool must be at least 1, not %r" % d["eval_pool"])
            self.scale = dataclasses.replace(self.scale, pool=int(d["eval_pool"]))
        self.spec = games.EnvSpec.of(**d["spec"])
        self.state = d["state"]
        self.progress = d["progress"]
        self.device = devices.resolve(d["device"])
        self.log = log
        self.wall_fn = wall_fn
        self.beat_fn = beat_fn
        self.hooks = d.get("hooks") or {}
        self.config = games.game_config(self.spec)
        self.mask = tuple(bool(x) for x in games.action_mask(self.config))
        self.shot = games.shot_of_action(self.config, games.SHOT_SLOT)
        self.stage = "start-checks"
        self.training = False
        self.last_status = 0.0
        os.makedirs(os.path.join(self.state, "runs"), exist_ok=True)

    def path(self, *p):
        return os.path.join(self.state, *p)

    def run_dir(self, arm, seed):
        return self.path("runs", run_name(arm, seed))


def _json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# --- the evaluator ------------------------------------------------------------------------------


class Evaluator:
    """The CPU evaluator (plan.md, "Evaluation", "Eval clips"). Background jobs run one at a
    time in one spawned process beside training. `run_now` spreads a burst over a pool of
    ``scale.pool`` processes made for it and shut down after it, while training waits (the
    random baseline, the gate, the final evaluations), so no idle pool sits beside training.

    Backlog rule (plan.md, "Evaluation"): a queued 5-game evaluation is skipped when a newer
    snapshot of the same run has one waiting; gate, final and clip jobs are never skipped. A
    job marked ``hold`` (the last run's final evaluation: no training follows it) waits for
    `drain`, which splits it over the pool, instead of running whole in the background process.

    A job that raises is retried once, then recorded as failed (``{"failed": ...}``, which
    `valid_result` doesn't count, so a resume retries it) and the run goes on; a failed load
    check (`model.LoadCheckFailed`) is never caught: it stops the run, as plan.md says.

    Priority (plan.md, "Plan changes", 2026-12-10): the evaluation processes start below
    normal priority (``low_priority``) until the pilot's evaluator rule (`pilot_eval`) says
    otherwise; `set_priority` changes it for the pools made after it and replaces the
    background process once its job is done.

    ``executor(n, torch_free=False)`` and ``run_fn`` are for src/checks/check_evaluator.py, which drives this
    class with threads and stub jobs."""

    def __init__(self, ctx, executor=None, run_fn=None, *, low_priority):
        self.ctx = ctx
        self.low_priority = bool(low_priority)
        self.renew_bg = False
        self.executor = executor or self._processes
        self.run_fn = run_fn or evaljob.run
        self.bg = self.executor(1)
        self.pending = []
        self.inflight = None
        self.busy = None  # the measure stage's job factory

    def _processes(self, n, torch_free=False):
        mp = multiprocessing.get_context("spawn")
        init, initargs = pool_initializer(self.ctx.scale.eval_threads, torch_free, self.low_priority)
        return cf.ProcessPoolExecutor(n, mp_context=mp, initializer=init, initargs=initargs)

    def submit(self, job):
        self.pending.append(job)
        self.pump()

    def set_priority(self, low):
        """Below normal (``low``) or normal priority for the evaluation processes from now on."""
        if bool(low) != self.low_priority:
            self.low_priority = bool(low)
            self.renew_bg = True
            self.pump()

    def backlog(self):
        """The evaluation jobs queued or running in the background (the measure stage's busy
        filler not counted)."""
        running = self.inflight is not None and self.inflight[1]["kind"] != "busy"
        return len(self.pending) + int(running)

    def pump(self):
        if self.inflight is not None:
            fut, job = self.inflight
            if not fut.done():
                return
            self.inflight = None
            self._collect(job, fut)
        if self.renew_bg:
            self.renew_bg = False
            self.bg.shutdown(wait=True)
            self.bg = self.executor(1)
            self.ctx.log("evaluator: background process restarted at %s priority" % ("below normal" if self.low_priority else "normal"))
        for job in list(self.pending):
            if job.get("hold"):
                continue  # for `drain`'s pool
            self.pending.remove(job)
            if self._stale(job):
                continue
            self._start(job)
            return
        if self.busy is not None:
            self._start(self.busy())

    def _start(self, job):
        try:
            self.inflight = (self.bg.submit(self.run_fn, job), job)
        except cf.process.BrokenProcessPool:
            self.ctx.log("evaluator: its process died; starting another")
            self.bg = self.executor(1)
            self.inflight = (self.bg.submit(self.run_fn, job), job)

    def _collect(self, job, fut):
        """The finished background job's result, or its error handled (class docstring)."""
        try:
            res = fut.result()
        except model.LoadCheckFailed:
            raise
        except Exception as e:  # noqa: BLE001 - one evaluation must not end training
            if isinstance(e, cf.process.BrokenProcessPool):
                self.bg.shutdown(wait=False, cancel_futures=True)
                self.bg = self.executor(1)
            self._failed(job, e)
            return
        self._finish(job, res)

    def _failed(self, job, e):
        tries = job.get("tries", 0) + 1
        if job["kind"] == "busy":
            return
        if tries < 2:
            self.ctx.log("evaluator: %s %s at %d failed (%r); retrying" % (job["run"], job["kind"], job["nominal_step"], e))
            self.pending.insert(0, dict(job, tries=tries))
            return
        self.ctx.log("evaluator: %s %s at %d failed twice (%r); recorded as failed, a resume retries it" % (job["run"], job["kind"], job["nominal_step"], e))
        write_result(self.ctx, job, {"failed": repr(e), "snapshot_id": job["snapshot_id"]})

    def _stale(self, job):
        if job["kind"] != "eval5":
            return False
        if any(j["kind"] == "eval5" and j["run"] == job["run"] and j["nominal_step"] > job["nominal_step"] for j in self.pending):
            write_result(self.ctx, job, {"skipped": True, "snapshot_id": job["snapshot_id"], "why": "a newer snapshot was waiting"})
            self.ctx.log("skipped the 5-game evaluation of %s at %d: a newer snapshot was waiting" % (job["run"], job["nominal_step"]))
            return True
        return False

    def _finish(self, job, res):
        if job["kind"] != "busy":
            write_result(self.ctx, job, res)

    def run_now(self, fn, items, torch_free=False):
        """``fn`` over ``items`` on a pool of its own, in order; the background job goes on.
        Errors propagate (the callers' stages can't go on without every item). With
        ``torch_free`` the pool's workers don't import torch (`pool_initializer`): ``fn`` and
        what it unpickles must not need it."""
        if not items:
            return []
        n = min(self.ctx.scale.pool, len(items))
        self.ctx.log("evaluator: %d items on a pool of %d%s" % (len(items), n, " (torch-free)" if torch_free else ""))
        with self.executor(n, torch_free=torch_free) as pool:
            out = list(pool.map(fn, items))
        self.pump()
        return out

    def drain(self):
        """Every waiting job, spread over a pool (the end of the run, or a stage's end): a
        multi-game job (final, gate) is split by seed across the pool and merged back. The pool
        starts while the background job finishes, one worker smaller so as many evaluations
        run at once as the pool's size."""
        while self.inflight is not None or self.pending:
            jobs = []
            while self.pending:
                job = self.pending.pop(0)
                if not self._stale(job):
                    jobs.append(job)
            parts = [(i, p) for i, job in enumerate(jobs) for p in split(job, self.ctx.scale.pool)]
            n = max(1, min(self.ctx.scale.pool - (self.inflight is not None), len(parts)))
            pool = self.executor(n) if parts else None
            try:
                futs = [(i, pool.submit(self.run_fn, p)) for i, p in parts]
                if self.inflight is not None:
                    fut, job = self.inflight
                    self.inflight = None
                    cf.wait([fut])
                    self._collect(job, fut)
                cf.wait([f for _, f in futs])
            finally:
                if pool is not None:
                    pool.shutdown(wait=True, cancel_futures=True)
            for i, job in enumerate(jobs):
                mine = [f for k, f in futs if k == i]
                try:
                    res = merge([f.result() for f in mine])
                except model.LoadCheckFailed:
                    raise
                except Exception as e:  # noqa: BLE001
                    self._failed(job, e)
                    continue
                self._finish(job, res)

    def close(self):
        self.busy = None
        self.bg.shutdown(wait=True, cancel_futures=True)


def split(job, n):
    """A job as up to ``n`` jobs over its seeds (a clip or one-game job stays whole)."""
    seeds = list(job["seeds"])
    if job.get("clip_out") or len(seeds) < 2:
        return [job]
    return [dict(job, seeds=seeds[i::n]) for i in range(n) if seeds[i::n]]


def merge(parts):
    """`split`'s parts' results as one: the games in seed order, summarized again."""
    if len(parts) == 1:
        return parts[0]
    from gthrl.evaluate import summarize

    played = sorted((g for p in parts for g in p["games"]), key=lambda g: g["seed"])
    out = dict(parts[0], games=played, summary=summarize(played))
    out["load_gap"] = max(p["load_gap"] for p in parts)
    out["seconds"] = max(p["seconds"] for p in parts)
    return out


def result_path(ctx, run, nominal, kind):
    return os.path.join(ctx.path("runs", run), "evals", "%d-%s.json" % (nominal, kind))


def write_result(ctx, job, res):
    res = dict(res, run=job["run"], nominal_step=job["nominal_step"], kind=job["kind"])
    if job["kind"] == "clip" and res.get("clip"):
        res["clip_index"] = progress.add_clip(ctx.progress, job["run"], res, ctx.log)
    progress.write_json(result_path(ctx, job["run"], job["nominal_step"], job["kind"]), res)


def valid_result(ctx, run, nominal, kind):
    """The result of ``kind`` at the run's snapshot ``nominal``, or None when it is missing or
    belongs to an older snapshot of that step."""
    p, side = result_path(ctx, run, nominal, kind), os.path.join(ctx.path("runs", run), "snapshots", "%d.json" % nominal)
    if not (os.path.exists(p) and os.path.exists(side)):
        return None
    res = _json(p)
    if res.get("failed"):
        return None
    return res if res.get("snapshot_id") == _json(side)["snapshot_id"] else None


def missing_results(ctx):
    """Every (step, kind) the run's boundaries call for without a valid result."""
    return [(b, k) for b, kinds in boundaries(ctx.scale).items() for k in kinds if valid_result(ctx, run_name(*RUN), b, k) is None]


def make_job(ctx, arm, seed, nominal, kind, snapshot_id):
    rd = ctx.run_dir(arm, seed)
    name = run_name(arm, seed)
    sc = ctx.scale
    job = {
        "kind": kind,
        "run": name,
        "arm": arm,
        "nominal_step": nominal,
        "snapshot": os.path.join(rd, "snapshots", "%d.pt" % nominal),
        "snapshot_id": snapshot_id,
        "obs_hwc": list(ctx.d["obs_hwc"]),
        "mask": list(ctx.mask),
        "spec": ctx.spec,
        "probe": ctx.path("probe.npy"),
        "seeds": {"eval5": sc.eval5_seeds, "final": sc.full_seeds, "gate": sc.full_seeds, "clip": (sc.clip_seed,), "busy": sc.eval5_seeds}[kind],
    }
    if kind == "clip":
        job["record_dir"] = os.path.join(rd, "recordings", "%d-%s" % (nominal, snapshot_id[:8]))
        job["clip_out"] = os.path.join(rd, "clips", "%s-%d.mp4" % (name, nominal))
    if kind == "final":
        job["hold"] = True  # no training follows it: `Evaluator.drain` splits it over the pool
    return job


def queue_missing(ctx, ev, arm, seed, upto):
    """After a resume: the run's snapshots up to its checkpoint's step ``upto`` whose
    evaluations have no valid result."""
    sd = os.path.join(ctx.run_dir(arm, seed), "snapshots")
    if not os.path.isdir(sd):
        return
    for nominal, kinds in boundaries(ctx.scale).items():
        side = os.path.join(sd, "%d.json" % nominal)
        if not os.path.exists(side) or _json(side)["step"] > upto:
            continue
        sid = _json(side)["snapshot_id"]
        for kind in kinds:
            if valid_result(ctx, run_name(arm, seed), nominal, kind) is None:
                ev.pending.append(make_job(ctx, arm, seed, nominal, kind, sid))
    ev.pump()


# --- snapshots ----------------------------------------------------------------------------------


def take_snapshot(ctx, trainer, arm, seed, nominal, backlog):
    """The policy's weights on the CPU, the CPU reference logits on the fixed probe batch, and
    a new snapshot id; logs the training device's largest difference from the reference. The
    sidecar records ``backlog``, the evaluator's jobs waiting before this snapshot's own."""
    rd = ctx.run_dir(arm, seed)
    os.makedirs(os.path.join(rd, "snapshots"), exist_ok=True)
    fs = model.ARMS[arm]["frame_stack"]
    batch = model.probe_batch(np.load(ctx.path("probe.npy")), fs, ctx.scale.probe_n)
    make_cpu = functools.partial(model.make_policy, arm, tuple(ctx.d["obs_hwc"]), ctx.mask, ctx.spec.game)
    state, ref, gap = model.reference(trainer.policy, make_cpu, batch, ctx.device)
    sid = uuid.uuid4().hex
    resume.save_ckpt(os.path.join(rd, "snapshots", "%d.pt" % nominal), {"policy": state, "ref_logits": ref, "snapshot_id": sid, "step": trainer.global_step, "nominal": nominal, "arm": arm})
    side = {"snapshot_id": sid, "step": trainer.global_step, "nominal": nominal, "train_device_gap": gap, "device": str(ctx.device), "eval_backlog": int(backlog), **model.tf32_flags()}
    progress.write_json(os.path.join(rd, "snapshots", "%d.json" % nominal), side)
    ctx.log("snapshot %s at %d (step %d): training device's logits within %.3g of the CPU reference" % (run_name(arm, seed), nominal, trainer.global_step, gap))
    return sid


# --- one run ------------------------------------------------------------------------------------


def build_policy(ctx, arm, seed):
    entry.seed_all(seed)
    return model.make_policy(arm, tuple(ctx.d["obs_hwc"]), ctx.mask, ctx.spec.game).to(ctx.device)


def shot_stats(ctx, trainer):
    """Over the rollout just done: steps holding the shot, and of those, the ones whose
    previous step also held it (held, not tapped)."""
    shot = torch.as_tensor(ctx.shot, device=trainer.actions.device)[trainer.actions]  # [T, N]
    held = shot[1:] & shot[:-1]
    return int(shot.sum()), int(held.sum())


LOSSES = ("pg_loss", "v_loss", "entropy")
"""The update's losses in an iteration's log row (each a mean over its minibatches, so one bad
minibatch shows). ``explained_variance`` isn't one: it is NaN whenever the returns are constant."""


def nonfinite(row, policy):
    """The losses in ``row`` that aren't finite, and "a weight" when the policy has one."""
    bad = [k for k in LOSSES if not math.isfinite(row[k])]
    with torch.no_grad():
        if not bool(torch.stack([p.isfinite().all() for p in policy.parameters()]).all()):
            bad.append("a weight")
    return bad


class RunTrainer:
    """The run: its trainer, logs, snapshots and evaluation jobs. It starts from the checkpoint
    in its folder, the pilot's (`install_pilot`) or a later one of its own, and refuses to start
    without one; only `testpilot`, which makes the smoke's and the checks' small pilot, passes
    ``fresh=True``."""

    def __init__(self, ctx, envs, ev, arm, seed, guard, fresh=False):
        self.ctx, self.envs, self.ev, self.arm, self.seed, self.guard = ctx, envs, ev, arm, seed, guard
        self.name = run_name(arm, seed)
        self.rd = ctx.run_dir(arm, seed)
        os.makedirs(self.rd, exist_ok=True)
        self.ckpt = os.path.join(self.rd, "checkpoint.pt")
        self.cfg = ppo_config(ctx.scale, arm)
        self.trainer = make_trainer(ctx, envs, build_policy(ctx, arm, seed), self.cfg, total_steps=ctx.scale.total_steps, seed=seed, log=self.on_iteration)
        self.curve_path = os.path.join(self.rd, "curve.jsonl")
        self.episodes_path = os.path.join(self.rd, "episodes.jsonl")
        self.wall0 = 0.0
        if os.path.exists(self.ckpt):
            self.trainer.load(self.ckpt)
            dropped = truncate_jsonl(self.curve_path, "iteration", self.trainer.iteration) + truncate_jsonl(self.episodes_path, "global_step", self.trainer.global_step)
            rows = progress.read_jsonl(self.curve_path)
            self.wall0 = rows[-1]["wall_s"] if rows else 0.0
            ctx.log("%s: resumed at iteration %d, step %d (dropped %d log lines past the checkpoint)" % (self.name, self.trainer.iteration, self.trainer.global_step, dropped))
        elif not fresh:
            raise StartCheckFailed("%s has no checkpoint: this run only continues the pilot's" % self.rd)
        self.bounds = boundaries(ctx.scale)
        # A snapshot at or before the checkpoint was taken before it was written; one past it
        # (taken, then lost to a kill) is taken again, with a new id.
        self.pending = [b for b in self.bounds if b > self.trainer.global_step]
        queue_missing(ctx, ev, arm, seed, self.trainer.global_step)
        self.t0 = None
        self.recent = []

    @property
    def done(self):
        return self.trainer.iteration >= self.trainer.num_iterations

    def train(self, until_step=None):
        if self.done or (until_step is not None and self.trainer.global_step >= until_step):
            return
        self.t0 = time.time()
        self.recent = [(self.t0, self.trainer.global_step)]
        self.ctx.training = True
        with open(self.curve_path, "a", encoding="utf-8") as self.curve, open(self.episodes_path, "a", encoding="utf-8") as self.episodes:
            self.trainer.train(until_step=until_step, checkpoint_path=self.ckpt, checkpoint_every=self.ctx.scale.checkpoint_every, guard=self.guard)

    def on_iteration(self, row):
        ctx, tr = self.ctx, self.trainer
        if ctx.hooks.get("nan_at") == row["iteration"]:
            ctx.log("smoke hook: a weight set to NaN at iteration %d" % row["iteration"])
            with torch.no_grad():
                next(iter(tr.policy.parameters())).view(-1)[0] = float("nan")
        bad = nonfinite(row, tr.policy)
        if bad:  # before anything is logged or saved: the last checkpoint is still finite
            raise NonFinite("%s no longer finite at iteration %d, step %d" % (", ".join(bad), row["iteration"], row["global_step"]))
        now = time.time()
        for ep in row.pop("episodes"):
            self.episodes.write(json.dumps({"global_step": row["global_step"], **ep}) + "\n")
        self.episodes.flush()
        self.recent = (self.recent + [(now, row["global_step"])])[-20:]
        (t_a, s_a), (t_b, s_b) = self.recent[0], self.recent[-1]
        shot, held = shot_stats(ctx, tr)
        row.update(t=now, wall_s=self.wall0 + now - self.t0, sps_recent=(s_b - s_a) / (t_b - t_a) if t_b > t_a else row["sps"], shot_steps=shot, shot_held_steps=held)
        self.curve.write(json.dumps(row) + "\n")
        self.curve.flush()
        snapped = False
        for b in list(self.pending):
            if row["global_step"] >= b or (b == ctx.scale.total_steps and tr.iteration == tr.num_iterations):
                sid = take_snapshot(ctx, tr, self.arm, self.seed, b, self.ev.backlog())
                for kind in self.bounds[b]:
                    self.ev.submit(make_job(ctx, self.arm, self.seed, b, kind, sid))
                self.pending.remove(b)
                snapped = True
        self.ev.pump()
        if snapped or now - ctx.last_status >= ctx.scale.status_every_s:
            write_status(ctx)
        if row["iteration"] % 10 == 0 or row["iteration"] == 1:
            ctx.log("%s iter %d step %d sps %.0f ent %.3f ev %.3f" % (self.name, row["iteration"], row["global_step"], row["sps_recent"], row["entropy"], row["explained_variance"]))
        self._hooks(row)
        if row["iteration"] % ctx.scale.checkpoint_every == 0:
            ctx.beat_fn()
        if not self.done and ctx.wall_fn() >= ctx.d["wall_cap_min"] * 60:
            tr.save(self.ckpt)
            raise WallCapExceeded("the run has taken %.0f min, the most it may (twice the budget: %g min), at step %d" % (ctx.wall_fn() / 60, ctx.d["wall_cap_min"], row["global_step"]))

    def _hooks(self, row):
        """The smoke's kill and memory-guard trip (plan.md, "Smoke")."""
        h = self.ctx.hooks
        at = row["iteration"]
        if h.get("kill_at") == at:
            self.ctx.log("smoke hook: killing the process tree at iteration %d" % at)
            for p in psutil.Process().children(recursive=True):
                try:
                    p.kill()
                except psutil.Error:
                    pass
            os.kill(os.getpid(), getattr(signal, "SIGKILL", signal.SIGTERM))
        if h.get("trip_at") == at:
            self.ctx.log("smoke hook: tripping the memory guard at iteration %d" % at)
            with self.guard.test_cap(1):
                self.guard.sample()


# --- status -------------------------------------------------------------------------------------


def write_status(ctx):
    """first-loop's status.json and curve CSV, for one run. The percentage counts from 0 to
    ``total_steps``, so it starts at 40%. ``gate`` is null: this run has none."""
    sc = ctx.scale
    arm, seed = RUN
    name, rd = run_name(arm, seed), ctx.run_dir(arm, seed)
    rows = progress.read_jsonl(os.path.join(rd, "curve.jsonl"))
    step = rows[-1]["global_step"] if rows else 0
    sd = os.path.join(rd, "snapshots")
    snaps = sorted(int(f[:-5]) for f in os.listdir(sd) if f.endswith(".json")) if os.path.isdir(sd) else []
    last = (rows[-1]["iteration"] >= sc.total_steps // (sc.num_envs * sc.num_steps)) if rows else False
    state = "done" if last else "training" if ctx.training else "started" if rows else "waiting"
    sps = rows[-1]["sps_recent"] if rows else None
    wall_min = ctx.wall_fn() / 60
    status = {
        "id": ctx.d["id"], "commit": ctx.d["commit"], "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "stage": ctx.stage, "percent": round(100 * step / sc.total_steps, 2),
        "time_left_min": round((sc.total_steps - step) / sps / 60, 1) if state == "training" and sps else None,
        "wall_min": round(wall_min, 1), "share_min": ctx.d["share_min"], "wall_vs_share": round(wall_min / ctx.d["share_min"], 3),
        "eval_pool": sc.pool, "gate": None,
        "runs": [{"run": name, "arm": arm, "seed": seed, "state": state, "steps": step, "total": sc.total_steps, "percent": round(100 * step / sc.total_steps, 2), "sps": sps, "frames_per_s": sps * ctx.spec.frameskip if sps else None, "last_snapshot": snaps[-1] if snaps else None}],
    }
    progress.publish_json(os.path.join(ctx.progress, "status.json"), status, ctx.log)
    if rows:
        evals = {}
        if os.path.exists(ctx.path("pilot", "gate.json")):
            evals[sc.start_steps] = {"summary": _json(ctx.path("pilot", "gate.json"))["summary"]}
        for b in boundaries(sc):
            for kind in ("eval5", "final"):
                r = valid_result(ctx, name, b, kind)
                if r is not None:
                    evals[b] = r
        out = progress.curve_rows(rows, progress.read_jsonl(os.path.join(rd, "episodes.jsonl")), evals, every=sc.curve_every, frameskip=ctx.spec.frameskip, weights=games.GUNBIRD_WEIGHTS, finished=last)
        progress.write_curve(os.path.join(ctx.progress, "curves", "%s.csv" % name), out, ctx.log)
    ctx.last_status = time.time()


# --- stages -------------------------------------------------------------------------------------


def make_envs(ctx):
    """The training environments: ``scale.env_groups`` `ProcessVecEnv`s (`overlap.EnvGroups`)."""
    return overlap.make_groups(games.factory(ctx.spec), ctx.scale.num_envs, ctx.scale.env_groups, ctx.scale.spin_wait)


def make_trainer(ctx, envs, policy, cfg, *, total_steps, seed, log):
    """`overlap.OverlapTrainer` on `make_envs`' groups."""
    return overlap.OverlapTrainer(envs, policy, cfg, device=ctx.device, game_of_env=[0] * ctx.scale.num_envs, teachers=[], total_steps=total_steps, seed=seed, log=log)


def machine():
    vm = psutil.virtual_memory()
    return {"cpu": platform.processor() or platform.machine(), "cores": psutil.cpu_count(logical=False), "threads": psutil.cpu_count(logical=True), "ram_bytes": int(vm.total), "platform": platform.platform(), "device": devices.describe(devices.resolve("auto")) if torch.cuda.is_available() else None}


def installed_path(ctx, rel):
    """Where `install_pilot` puts first-loop's ``rel``: the run's own files in its folder,
    gate.json and random.json under ``pilot/`` (this run writes a random.json of its own)."""
    return ctx.path("runs", *rel.split("/")) if "/" in rel else ctx.path("pilot", rel)


def install_pilot(ctx):
    """Copies first-loop's files (``ctx.d["pilot_sha256"]``) from ``ctx.d["pilot_dir"]``, which
    is only read, into this run's state, refusing a missing file or another hash before copying
    any. The checkpoint comes last, so its presence says the copy finished: a resume, whose
    checkpoint may be well past the pilot's, copies nothing."""
    want, src = ctx.d["pilot_sha256"], ctx.d["pilot_dir"]
    if os.path.exists(os.path.join(ctx.run_dir(*RUN), "checkpoint.pt")):
        return False
    for rel, sha in want.items():
        p = os.path.join(src, *rel.split("/"))
        if not os.path.isfile(p):
            raise StartCheckFailed("--pilot-dir %s has no %s" % (src, rel))
        got = progress.sha256(p)
        if got != sha:
            raise StartCheckFailed("%s has SHA-256 %s, not first-loop's %s" % (p, got, sha))
    for rel in sorted(want, key=lambda r: r.endswith("/checkpoint.pt")):
        dst = installed_path(ctx, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(os.path.join(src, *rel.split("/")), dst + ".tmp")
        if progress.sha256(dst + ".tmp") != want[rel]:
            raise StartCheckFailed("the copy of %s doesn't have its source's SHA-256" % rel)
        os.replace(dst + ".tmp", dst)
    ctx.log("start: copied first-loop's %d files from %s, every SHA-256 as recorded" % (len(want), src))
    return True


def start_differences(rnd, pilot_rnd, played, pilot_games):
    """What differs between the replays and first-loop's records, as strings ([]: nothing):
    random play's means, and the 30 games at the pilot's end, game by game, every field."""
    out = ["random play's %s is %r, first-loop's %r" % (k, rnd[k], pilot_rnd[k]) for k in ("games", "random_frames_mean", "random_score_mean", "random_score_sd") if rnd[k] != pilot_rnd[k]]
    a, b = {g["seed"]: g for g in played}, {g["seed"]: g for g in pilot_games}
    if sorted(a) != sorted(b):
        out.append("the replay played seeds %s, first-loop %s" % (sorted(a), sorted(b)))
    for s in sorted(set(a) & set(b)):
        bad = [k for k in sorted(set(a[s]) | set(b[s])) if a[s].get(k) != b[s].get(k)]
        if bad:
            out.append("the game of seed %d: %s" % (s, ", ".join("%s %r, first-loop's %r" % (k, a[s].get(k), b[s].get(k)) for k in bad)))
    return out


def make_probe(ctx):
    if not os.path.exists(ctx.path("probe.npy")):
        frames = games.probe_frames(ctx.spec, ctx.mask, n=ctx.scale.probe_n, frame_stack_max=4, seed=12345)
        np.save(ctx.path("probe.npy.tmp.npy"), frames)
        os.replace(ctx.path("probe.npy.tmp.npy"), ctx.path("probe.npy"))


def play_random(ctx, ev):
    """The random policy's games, one row each, in seed order."""
    chunks = [ctx.scale.random_seeds[i :: ctx.scale.pool] for i in range(ctx.scale.pool)]
    got = ev.run_now(random_fn(ctx.spec, ctx.mask), [c for c in chunks if c], torch_free=True)
    return sorted((g for c in got for g in c), key=lambda g: g["seed"])


def play_gate(ctx, ev):
    """The pilot's last snapshot plays the gate's games (`evaljob.run`, load check included:
    the snapshot's reference logits were made on first-loop's probe frames, so a probe that
    differs here fails it)."""
    nominal = ctx.scale.start_steps
    sid = _json(os.path.join(ctx.run_dir(*RUN), "snapshots", "%d.json" % nominal))["snapshot_id"]
    return merge(ev.run_now(ev.run_fn, split(make_job(ctx, *RUN, nominal, "gate", sid), ctx.scale.pool)))


def start_stage(ctx, ev):
    """plan.md, "Start checks": first-loop's files by hash, its random games and its 30 games at
    10M replayed. Any difference raises `StartCheckFailed`; a resume skips checks that passed."""
    install_pilot(ctx)
    path = ctx.path("start-checks.json")
    if os.path.exists(path) and _json(path)["ok"]:
        return
    make_probe(ctx)
    t0 = time.time()
    rows = play_random(ctx, ev)
    rnd = {"rows": rows, **criteria.random_stats(rows)}
    progress.write_json(ctx.path("random.json"), rnd)
    ctx.beat_fn()
    res = play_gate(ctx, ev)
    progress.write_json(ctx.path("gate-replay.json"), res)
    diffs = start_differences(rnd, _json(ctx.path("pilot", "random.json")), res["games"], _json(ctx.path("pilot", "gate.json"))["games"])
    # The weights that just played are the ones training goes on from.
    snap = resume.load_ckpt(os.path.join(ctx.run_dir(*RUN), "snapshots", "%d.pt" % ctx.scale.start_steps))["policy"]
    ck = resume.load_ckpt(os.path.join(ctx.run_dir(*RUN), "checkpoint.pt"))["policy"]
    if set(snap) != set(ck) or any(not torch.equal(snap[k], ck[k]) for k in snap):
        diffs.append("the checkpoint's weights aren't the snapshot's")
    progress.write_json(path, {"ok": not diffs, "differences": diffs, "random_games": len(rows), "gate_games": len(res["games"]), "load_gap": res["load_gap"], "seconds": time.time() - t0, "machine": machine()})
    if diffs:
        raise StartCheckFailed("%d difference(s) from first-loop: %s" % (len(diffs), "; ".join(diffs[:5])))
    ctx.log("start: %d random games and %d games at %d steps replayed, all as in first-loop (load gap %.3g, %.0f s)" % (len(rows), len(res["games"]), ctx.scale.start_steps, res["load_gap"], time.time() - t0))


def failing_job(error, job):
    """The smoke's ``eval_error`` hook, run by the evaluator in place of `evaljob.run`."""
    raise {"load-check": model.LoadCheckFailed, "error": RuntimeError}[error]("smoke hook: %s %s" % (error, job["kind"]))


def run_pipeline(ctx, guard):
    """Every stage to the end, or to the first stop. Returns (outcome, code): ("done", 0),
    ("start-check-failed", START_EXIT), ("guard", 3), ("non-finite", 5), ("wall-clock",
    WALL_EXIT), ("load-check-failed", LOAD_CHECK_EXIT) or ("evaluations-failed", EVAL_EXIT)."""
    note_pool(ctx)
    error = ctx.hooks.get("eval_error")
    # Below normal priority: the pilot's setting (first-loop's plan, "Plan changes").
    ev = Evaluator(ctx, run_fn=functools.partial(failing_job, error) if error else None, low_priority=True)
    envs = None

    def stopped(outcome, code, why):
        ctx.log("stopped: %s" % why)
        ctx.training, ctx.stage = False, "stopped (%s)" % outcome
        write_status(ctx)
        return outcome, code

    try:
        with guard.stage("setup"):
            probe_env = games.make_env(ctx.spec)
            ctx.d["obs_hwc"] = list(probe_env.observation_space.shape)
            probe_env.close()
        with guard.stage("start-checks"):
            start_stage(ctx, ev)
        envs = make_envs(ctx)
        rt = RunTrainer(ctx, envs, ev, *RUN, guard)
        ctx.stage = "training"
        write_status(ctx)
        with guard.stage("train"):
            rt.train()
        # Training is over: the final evaluation's pool gets the environments' memory.
        envs.close()
        envs = None
        ctx.training, ctx.stage = False, "final-eval"
        write_status(ctx)
        ctx.beat_fn()
        with guard.stage("final-eval"):
            ev.drain()
        missing = missing_results(ctx)
        if missing:
            return stopped("evaluations-failed", EVAL_EXIT, "%d evaluations failed (%s); rerun with --resume to retry them" % (len(missing), ", ".join("%s at %d" % (k, b) for b, k in missing[:5])))
        ctx.stage = "done"
        write_status(ctx)
        return "done", 0
    except memguard.MemoryCapExceeded as e:
        return stopped("guard", memguard.GUARD_EXIT, "%s (rerun with --resume)" % e)
    except model.LoadCheckFailed as e:
        return stopped("load-check-failed", LOAD_CHECK_EXIT, "a snapshot failed its load check (plan.md, \"When it stops early\"): %s" % e)
    except StartCheckFailed as e:
        return stopped("start-check-failed", START_EXIT, "a start check failed: %s" % e)
    except NonFinite as e:
        return stopped("non-finite", memguard.NONFINITE_EXIT, "%s; the last checkpoint is from before it" % e)
    except WallCapExceeded as e:
        return stopped("wall-clock", WALL_EXIT, "%s (checkpoint written)" % e)
    finally:
        if envs is not None:
            envs.close()
        ev.close()
