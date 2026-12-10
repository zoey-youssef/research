"""The run's stages (plan.md, "Pipeline"): measure, pilot, gate, full, final evaluation. Every
stage writes its outputs as each item completes (a checkpoint, a snapshot, an evaluation
file), and `run_pipeline` picks up at the first unfinished item, so a kill or a reboot loses
at most the steps since a run's last checkpoint.

State lives under ``ctx["state"]``:

- ``measure.json``, ``random.json``, ``probe.npy``, ``gate.json``, ``log.txt``;
- ``runs/<arm>-seed<k>/``: ``checkpoint.pt``, ``curve.jsonl`` (one row per iteration),
  ``episodes.jsonl`` (each training game's readout), ``snapshots/<step>.pt`` with a
  ``.json`` sidecar naming its id, ``evals/<step>-<kind>.json``, ``recordings/``, ``clips/``.

An evaluation result counts only while its ``snapshot_id`` is the snapshot's current one: a
snapshot taken after the last checkpoint and taken again after a resume gets a new id, and
the old one's results are ignored, not deleted.
"""

from __future__ import annotations

import concurrent.futures as cf
import dataclasses
import functools
import json
import multiprocessing
import os
import platform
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

BUDGET_EXIT = 6
"""The measure stage's projection is past the cap (`main.CAP_MIN`): stop before the pilot."""
LOAD_CHECK_EXIT = 7
"""A snapshot's CPU logits differ from its training-device reference: the run stops."""
EVAL_EXIT = 8
"""Evaluations failed twice each; `--resume` retries them."""


@dataclasses.dataclass(frozen=True)
class Scale:
    num_envs: int
    num_steps: int
    num_minibatches: int
    total_steps: int
    pilot_steps: int
    snap_pilot: int
    snap_after: int
    measure_steps: int
    measure_skip: int
    seeds: tuple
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
    spin_waits: tuple
    env_groups: int
    """The environments' groups in the overlapped rollout (`overlap.OverlapTrainer`; plan.md,
    "Plan changes", 2026-12-10): 2, so one half steps while the policy acts for the other."""


FULL = Scale(
    num_envs=16, num_steps=128, num_minibatches=4,
    total_steps=25_000_000, pilot_steps=10_000_000, snap_pilot=1_000_000, snap_after=5_000_000,
    measure_steps=300_000, measure_skip=100_000,
    seeds=(1, 2, 3), eval5_seeds=tuple(range(1000, 1005)), full_seeds=tuple(range(1000, 1030)),
    random_seeds=tuple(range(5000, 5100)), clip_seed=7, probe_n=32,
    checkpoint_every=100, curve_every=100_000, status_every_s=600.0, pool=8, eval_threads=2,
    spin_waits=(0.0, 0.002), env_groups=2,
)
SMOKE = Scale(
    num_envs=4, num_steps=8, num_minibatches=2,
    total_steps=128, pilot_steps=64, snap_pilot=32, snap_after=64,
    measure_steps=64, measure_skip=32,
    seeds=(1,), eval5_seeds=(1000,), full_seeds=(1000, 1001),
    random_seeds=(5000, 5001, 5002, 5003), clip_seed=7, probe_n=4,
    checkpoint_every=1, curve_every=32, status_every_s=0.0, pool=2, eval_threads=1,
    spin_waits=(0.0, 0.002), env_groups=2,
)
SCALES = {"full": FULL, "smoke": SMOKE}
PILOT = ("impala-stack4", 1)
MEASURE_SEED = 99
FIXED_MIN = 30 + 20 + 30 + 60
"""The share's fixed minutes beside training (plan.md, "Budget"): the measure stage, the gate,
the final evaluation and setup. The evaluator's margin (5% of training) is the 1.05 factor in
`measure_stage`'s projection, so it isn't counted here again (review 1, M2)."""
POOL_FIXED_MIN = 20 + 30
"""FIXED_MIN's part that runs on the evaluator pool (the gate and the final evaluations), at
plan.md's 8 processes: `fixed_min` scales it by 8 / the pool's size (review 3, L2)."""
PROJECTION = "1.05 x (sum over the 9 runs of 25M steps / the arm's measured steps/s) + 90 min + 50 min x 8 / the evaluator pool's size (140 min at plan.md's 8)"
"""The budget projection the measure stage compares against the share and the cap, as results.md
names it."""


def fixed_min(pool):
    """FIXED_MIN with its pool part (POOL_FIXED_MIN) scaled to a pool of ``pool`` processes."""
    return FIXED_MIN - POOL_FIXED_MIN + POOL_FIXED_MIN * FULL.pool / pool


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


def order(scale):
    """The runs in plan.md's order: the pilot, then seed 1 of the other arms, then seed 2 of
    each arm, then seed 3."""
    out = [PILOT]
    for s in scale.seeds:
        for arm in ("impala-stack4", "nature-stack4", "impala-lstm") if s != 1 else ("nature-stack4", "impala-lstm"):
            out.append((arm, s))
    return out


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


def boundaries(scale, arm, seed):
    """The nominal steps at which a run takes a snapshot, each with its evaluation kinds."""
    out = {}
    if (arm, seed) == PILOT:
        for b in range(scale.snap_pilot, scale.pilot_steps + 1, scale.snap_pilot):
            out[b] = ["eval5", "clip"]
        out[scale.pilot_steps] = ["clip"]  # its 30-game evaluation is the gate
    for b in range(scale.snap_after, scale.total_steps, scale.snap_after):
        if b not in out and not ((arm, seed) == PILOT and b < scale.pilot_steps):
            out[b] = ["eval5", "clip"]
    out[scale.total_steps] = ["final", "clip"]
    return dict(sorted(out.items()))


class Ctx:
    """One invocation's settings and shared objects."""

    def __init__(self, d, log, wall_fn):
        self.d = d
        self.scale = SCALES[d["scale"]]
        if d.get("eval_pool") is not None:  # --eval-pool: the evaluator pool's size (plan.md: 8)
            if int(d["eval_pool"]) < 1:
                raise ValueError("eval_pool must be at least 1, not %r" % d["eval_pool"])
            self.scale = dataclasses.replace(self.scale, pool=int(d["eval_pool"]))
        self.spec = games.EnvSpec.of(**d["spec"])
        self.state = d["state"]
        self.progress = d["progress"]
        self.device = devices.resolve(d["device"])
        self.log = log
        self.wall_fn = wall_fn
        self.hooks = d.get("hooks") or {}
        self.config = games.game_config(self.spec)
        self.mask = tuple(bool(x) for x in games.action_mask(self.config))
        self.shot = games.shot_of_action(self.config, games.SHOT_SLOT)
        self.stage = "measure"
        self.live = {}  # run name -> its status entry while it trains
        self.last_status = 0.0
        self.gate = None
        self.pilot_eval = None  # pilot-eval.json once the pilot's evaluator rule has run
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
    """Every (run, step, kind) the run's boundaries call for without a valid result."""
    return [(run_name(a, s), b, k) for a, s in order(ctx.scale) for b, kinds in boundaries(ctx.scale, a, s).items() for k in kinds if valid_result(ctx, run_name(a, s), b, k) is None]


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
    return job


def queue_missing(ctx, ev, arm, seed, upto):
    """After a resume: the run's snapshots up to its checkpoint's step ``upto`` whose
    evaluations have no valid result (the gate is `run_gate`'s)."""
    sd = os.path.join(ctx.run_dir(arm, seed), "snapshots")
    if not os.path.isdir(sd):
        return
    for nominal, kinds in boundaries(ctx.scale, arm, seed).items():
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


class RunTrainer:
    """One (arm, seed) run: its trainer, logs, snapshots and evaluation jobs."""

    def __init__(self, ctx, envs, ev, arm, seed, guard):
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
        else:
            for p in (self.curve_path, self.episodes_path):
                if os.path.exists(p):
                    os.remove(p)
        self.bounds = boundaries(ctx.scale, arm, seed)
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
        self.ctx.live[self.name] = {}
        with open(self.curve_path, "a", encoding="utf-8") as self.curve, open(self.episodes_path, "a", encoding="utf-8") as self.episodes:
            self.trainer.train(until_step=until_step, checkpoint_path=self.ckpt, checkpoint_every=self.ctx.scale.checkpoint_every, guard=self.guard)

    def on_iteration(self, row):
        ctx, tr = self.ctx, self.trainer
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
                last = b == ctx.scale.total_steps and (self.arm, self.seed) == tuple(order(ctx.scale)[-1])
                for kind in self.bounds[b]:
                    self.ev.submit(dict(make_job(ctx, self.arm, self.seed, b, kind, sid), hold=last and kind == "final"))
                self.pending.remove(b)
                snapped = True
        self.ev.pump()
        ctx.live[self.name] = {"step": row["global_step"], "sps": row["sps_recent"]}
        if snapped or now - ctx.last_status >= ctx.scale.status_every_s:
            write_status(ctx)
        if row["iteration"] % 10 == 0 or row["iteration"] == 1:
            ctx.log("%s iter %d step %d sps %.0f ent %.3f ev %.3f" % (self.name, row["iteration"], row["global_step"], row["sps_recent"], row["entropy"], row["explained_variance"]))
        self._hooks(row)

    def _hooks(self, row):
        """The smoke's kill and memory-guard trip (plan.md, "Smoke")."""
        h = self.ctx.hooks
        at = [self.name, row["iteration"]]
        if h.get("kill_at") == at:
            self.ctx.log("smoke hook: killing the process tree at %s iteration %d" % tuple(at))
            for p in psutil.Process().children(recursive=True):
                try:
                    p.kill()
                except psutil.Error:
                    pass
            os.kill(os.getpid(), getattr(signal, "SIGKILL", signal.SIGTERM))
        if h.get("trip_at") == at:
            self.ctx.log("smoke hook: tripping the memory guard at %s iteration %d" % tuple(at))
            with self.guard.test_cap(1):
                self.guard.sample()


# --- status -------------------------------------------------------------------------------------


def write_status(ctx):
    sc = ctx.scale
    runs, done_steps = [], 0
    for arm, seed in order(sc):
        name = run_name(arm, seed)
        rows = progress.read_jsonl(os.path.join(ctx.run_dir(arm, seed), "curve.jsonl"))
        step = rows[-1]["global_step"] if rows else 0
        sd = os.path.join(ctx.run_dir(arm, seed), "snapshots")
        snaps = sorted(int(f[:-5]) for f in os.listdir(sd) if f.endswith(".json")) if os.path.isdir(sd) else []
        last = (rows[-1]["iteration"] >= sc.total_steps // (sc.num_envs * sc.num_steps)) if rows else False
        state = "done" if last else "training" if name in ctx.live else "started" if rows else "waiting"
        sps = rows[-1]["sps_recent"] if rows else None
        runs.append({"run": name, "arm": arm, "seed": seed, "state": state, "steps": step, "total": sc.total_steps, "percent": round(100 * step / sc.total_steps, 2), "sps": sps, "frames_per_s": sps * ctx.spec.frameskip if sps else None, "last_snapshot": snaps[-1] if snaps else None})
        done_steps += step
    total = sc.total_steps * len(runs)
    rates = [r["sps"] for r in runs if r["state"] == "training" and r["sps"]]
    wall_min = ctx.wall_fn() / 60
    status = {
        "id": ctx.d["id"], "commit": ctx.d["commit"], "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "stage": ctx.stage, "percent": round(100 * done_steps / total, 2),
        "time_left_min": round((total - done_steps) / rates[0] / 60, 1) if rates else None,
        "wall_min": round(wall_min, 1), "share_min": ctx.d["share_min"], "wall_vs_share": round(wall_min / ctx.d["share_min"], 3),
        "eval_pool": ctx.scale.pool, "gate": ctx.gate, "runs": runs,
    }
    progress.publish_json(os.path.join(ctx.progress, "status.json"), status, ctx.log)
    weights = games.GUNBIRD_WEIGHTS
    for arm, seed in order(sc):
        rd = ctx.run_dir(arm, seed)
        it = progress.read_jsonl(os.path.join(rd, "curve.jsonl"))
        if not it:
            continue
        evals = {}
        for b in boundaries(sc, arm, seed):
            for kind in ("eval5", "final"):
                r = valid_result(ctx, run_name(arm, seed), b, kind)
                if r is not None:
                    evals[b] = r
        if (arm, seed) == PILOT and ctx.gate:
            evals[sc.pilot_steps] = {"summary": ctx.gate["summary"]}
        rows = progress.curve_rows(it, progress.read_jsonl(os.path.join(rd, "episodes.jsonl")), evals, every=sc.curve_every, frameskip=ctx.spec.frameskip, weights=weights)
        progress.write_curve(os.path.join(ctx.progress, "curves", "%s.csv" % run_name(arm, seed)), rows, ctx.log)
    ctx.last_status = time.time()


# --- stages -------------------------------------------------------------------------------------


def make_envs(ctx, spin_wait, groups):
    """The training environments: ``groups`` `ProcessVecEnv`s (`overlap.EnvGroups`;
    ``scale.env_groups`` unless the pilot's evaluator rule chose 1, `pilot_eval`)."""
    return overlap.make_groups(games.factory(ctx.spec), ctx.scale.num_envs, groups, spin_wait)


def make_trainer(ctx, envs, policy, cfg, *, total_steps, seed, log):
    """The trainer every stage uses: `overlap.OverlapTrainer` on `make_envs`' groups."""
    return overlap.OverlapTrainer(envs, policy, cfg, device=ctx.device, game_of_env=[0] * ctx.scale.num_envs, teachers=[], total_steps=total_steps, seed=seed, log=log)


def machine():
    vm = psutil.virtual_memory()
    return {"cpu": platform.processor() or platform.machine(), "cores": psutil.cpu_count(logical=False), "threads": psutil.cpu_count(logical=True), "ram_bytes": int(vm.total), "platform": platform.platform(), "device": devices.describe(devices.resolve("auto")) if torch.cuda.is_available() else None}


def measure_stage(ctx, ev, guard):
    """Steps per second per arm with the evaluator busy, the random baseline, the probe and
    the projection (plan.md, "Measure stage"). Writes measure.json; returns it."""
    path = ctx.path("measure.json")
    if os.path.exists(path):
        out = _json(path)  # a resume: the measured rates stand; the projection is for this pool, the decision against this share
        out["eval_pool"] = ctx.scale.pool
        out["projected_min"] = round(1.05 * out["projected_train_min"] + fixed_min(ctx.scale.pool), 1)
        out["share_min"], out["cap_min"], out["decision"] = ctx.d["share_min"], ctx.d["cap_min"], criteria.budget_decision(out["projected_min"], ctx.d["share_min"], ctx.d["cap_min"])
        return out
    sc = ctx.scale
    if not os.path.exists(ctx.path("probe.npy")):
        frames = games.probe_frames(ctx.spec, ctx.mask, n=sc.probe_n, frame_stack_max=4, seed=12345)
        np.save(ctx.path("probe.npy.tmp.npy"), frames)
        os.replace(ctx.path("probe.npy.tmp.npy"), ctx.path("probe.npy"))
    if not os.path.exists(ctx.path("random.json")):
        chunks = [sc.random_seeds[i :: sc.pool] for i in range(sc.pool)]
        got = ev.run_now(random_fn(ctx.spec, ctx.mask), [c for c in chunks if c], torch_free=True)
        rnd = [g for c in got for g in c]
        progress.write_json(ctx.path("random.json"), {"games": sorted(rnd, key=lambda g: g["seed"]), **criteria.random_stats(rnd)})
    rates = {}
    plan = [("impala-stack4", w) for w in sc.spin_waits]
    for arm, spin in plan + [(a, None) for a in ("nature-stack4", "impala-lstm")]:
        if spin is None:
            spin = max((r for r in rates.values() if r["arm"] == "impala-stack4"), key=lambda r: r["sps"])["spin_wait"]
        rates["%s@%g" % (arm, spin)] = measure_arm(ctx, ev, guard, arm, spin)
    best_spin = max((r for r in rates.values() if r["arm"] == "impala-stack4"), key=lambda r: r["sps"])["spin_wait"]
    per_arm = {arm: rates["%s@%g" % (arm, best_spin)]["sps"] for arm in criteria.ARMS}
    train_min = sum(sc.total_steps / per_arm[arm] / 60 for arm, _ in order(FULL))
    projected = 1.05 * train_min + fixed_min(sc.pool)
    out = {
        "rates": rates, "spin_wait": best_spin, "sps": per_arm, "machine": machine(), "eval_pool": sc.pool,
        "projected_train_min": round(train_min, 3), "projected_min": round(projected, 1),
        "share_min": ctx.d["share_min"], "cap_min": ctx.d["cap_min"], "decision": criteria.budget_decision(projected, ctx.d["share_min"], ctx.d["cap_min"]),
    }
    progress.write_json(path, out)
    ctx.log("measure: %s; projected %.0f min (evaluator pool %d) against the share %d and the cap %d: %s" % (json.dumps(per_arm), projected, sc.pool, ctx.d["share_min"], ctx.d["cap_min"], out["decision"]))
    return out


def measure_arm(ctx, ev, guard, arm, spin):
    sc = ctx.scale
    envs = make_envs(ctx, spin, sc.env_groups)
    rows = []
    try:
        policy = build_policy(ctx, arm, MEASURE_SEED)
        tr = make_trainer(ctx, envs, policy, ppo_config(sc, arm), total_steps=sc.measure_steps, seed=MEASURE_SEED, log=lambda r: (rows.append(dict(r, t=time.time(), episodes=len(r["episodes"]))), ev.pump()))
        # The evaluator plays from the arm's step-0 snapshot the whole time (busy).
        d = os.path.join(ctx.state, "measure", "%s@%g" % (arm, spin))
        os.makedirs(d, exist_ok=True)
        snap = os.path.join(d, "step0.pt")
        make_cpu = functools.partial(model.make_policy, arm, tuple(ctx.d["obs_hwc"]), ctx.mask, ctx.spec.game)
        batch = model.probe_batch(np.load(ctx.path("probe.npy")), model.ARMS[arm]["frame_stack"], sc.probe_n)
        state, ref, _ = model.reference(policy, make_cpu, batch, ctx.device)
        resume.save_ckpt(snap, {"policy": state, "ref_logits": ref, "snapshot_id": "measure", "step": 0, "nominal": 0, "arm": arm})
        busy = dict(kind="busy", run="measure", arm=arm, nominal_step=0, snapshot=snap, snapshot_id="measure", obs_hwc=list(ctx.d["obs_hwc"]), mask=list(ctx.mask), spec=ctx.spec, probe=ctx.path("probe.npy"), seeds=sc.eval5_seeds)
        ev.busy = lambda: busy
        ev.pump()
        with guard.stage("measure"):
            tr.train(guard=guard)
    finally:
        ev.busy = None
        envs.close()
    late = [r for r in rows if r["global_step"] > sc.measure_skip]
    first = max((r for r in rows if r["global_step"] <= sc.measure_skip), key=lambda r: r["global_step"])
    steps, secs = late[-1]["global_step"] - first["global_step"], late[-1]["t"] - first["t"]
    out = {"arm": arm, "spin_wait": spin, "sps": steps / secs, "steps": steps, "seconds": secs, "rollout_s": sum(r["rollout_s"] for r in late), "update_s": sum(r["update_s"] for r in late)}
    ctx.log("measure %s spin_wait %g: %.0f steps/s (rollout %.0f s, update %.0f s over %d steps)" % (arm, spin, out["sps"], out["rollout_s"], out["update_s"], steps))
    return out


def run_gate(ctx, ev, rt):
    """The pilot's 30-game gate evaluation while training waits; writes gate.json."""
    path = ctx.path("gate.json")
    if os.path.exists(path):
        g = _json(path)
        side = os.path.join(rt.rd, "snapshots", "%d.json" % ctx.scale.pilot_steps)
        if g["snapshot_id"] == _json(side)["snapshot_id"]:
            return g
    sc = ctx.scale
    sid = _json(os.path.join(rt.rd, "snapshots", "%d.json" % sc.pilot_steps))["snapshot_id"]
    job = make_job(ctx, rt.arm, rt.seed, sc.pilot_steps, "gate", sid)
    t0 = time.time()
    res = merge(ev.run_now(ev.run_fn, split(job, sc.pool)))
    played, summary = res["games"], res["summary"]
    rnd = _json(ctx.path("random.json"))
    learned = bool(criteria.gate(summary, rnd))
    override = ctx.d.get("gate_override")
    go = learned if override is None else override == "go"
    g = {"snapshot_id": sid, "games": played, "summary": summary, "random": {k: rnd[k] for k in ("random_frames_mean", "random_score_mean", "random_score_sd")}, "learned": learned, "go": go, "override": override, "seconds": time.time() - t0, "load_gap": res["load_gap"]}
    progress.write_json(path, g)
    ctx.log("gate: %s (learned %s%s): score_mean %.1f, frames_mean %.0f against random %.1f / %.0f" % ("go" if go else "stop", learned, ", smoke override %s" % override if override else "", summary["score_mean"], summary["frames_mean"], rnd["random_score_mean"], rnd["random_frames_mean"]))
    return g


def pilot_eval(ctx, rt, gate):
    """The pilot's evaluator log and its two rules (plan.md, "Plan changes", 2026-12-10):
    whether the evaluator goes back to normal priority (`criteria.eval_priority`) and the
    rollout's groups after the pilot run (`criteria.env_groups_for_full`). Computed once, at the
    gate, from the pilot's results and snapshot sidecars before the gate's step; writes
    pilot-eval.json (a resume reads it back). The smoke's ``pilot_eval`` hook forces both
    decisions, recorded as an override."""
    path = ctx.path("pilot-eval.json")
    if os.path.exists(path):
        pe = _json(path)
        if pe["gate_snapshot_id"] == gate["snapshot_id"]:
            return pe
    sc = ctx.scale
    eval5, clips, backlog = [], [], []
    for b, kinds in boundaries(sc, rt.arm, rt.seed).items():
        if b > sc.pilot_steps:
            continue
        side = os.path.join(rt.rd, "snapshots", "%d.json" % b)
        backlog.append(_json(side).get("eval_backlog", 0) if os.path.exists(side) else 0)
        if b == sc.pilot_steps:
            continue  # its clip runs beside the gate
        got = {k: valid_result(ctx, rt.name, b, k) for k in kinds}
        if "eval5" in kinds:
            r = got["eval5"]
            eval5.append(None if r is None else {"skipped": True} if r.get("skipped") else {"seconds": r["seconds"], "games": len(r["games"])})
        if got.get("clip") is not None:
            clips.append({"seconds": got["clip"]["seconds"], "games": len(got["clip"]["games"])})
    rows = progress.read_jsonl(rt.curve_path)
    wall_s = max((r["wall_s"] for r in rows), default=0.0)
    stats = criteria.pilot_eval_stats(eval5, clips, backlog, wall_s, rt.trainer.global_step, sc.snap_after, sc.total_steps, len(sc.full_seeds) / len(sc.eval5_seeds))
    priority, groups = criteria.eval_priority(stats), criteria.env_groups_for_full(stats)
    override = ctx.hooks.get("pilot_eval")
    pe = {"gate_snapshot_id": gate["snapshot_id"], **stats, "priority": priority, "env_groups": groups, "override": override}
    if override:
        pe["priority"], pe["env_groups"] = override["priority"], override["env_groups"]
    progress.write_json(path, pe)
    ctx.log("pilot evaluator: 5-game evaluations %d done, %d skipped, %d unfinished of %d (skip fraction %.2f); clips %d; busy %.0f s of %.0f s (%.2f), %.1f games per busy minute; backlog at the snapshots %s; projected busy fraction after the pilot %.3f -> priority %s, %d environment group(s) after the pilot run%s" % (
        stats["eval5_done"], stats["eval5_skipped"], stats["eval5_pending"], stats["eval5_snapshots"], stats["skip_fraction"], stats["clips_done"], stats["busy_s"], stats["wall_s"], stats["busy_fraction"], stats["games_per_busy_min"], stats["backlog"], stats["busy_fraction_full"], pe["priority"], pe["env_groups"], " (smoke override)" if override else ""))
    return pe


def run_pipeline(ctx, guard):
    """Every stage to the end, or to the first stop. Returns (outcome, code): ("done", 0),
    ("stopped", 0) at a gate stop, ("through-gate", 0) when told to stop after the gate (the
    reproduction, route b), ("blocked", BUDGET_EXIT) past the budget, ("guard", 3),
    ("load-check-failed", LOAD_CHECK_EXIT) or ("evaluations-failed", EVAL_EXIT)."""
    sc = ctx.scale
    note_pool(ctx)
    pe_path = ctx.path("pilot-eval.json")
    ctx.pilot_eval = _json(pe_path) if os.path.exists(pe_path) else None  # a resume past the gate
    ev = Evaluator(ctx, low_priority=ctx.pilot_eval is None or ctx.pilot_eval["priority"] == "low")
    envs = None
    try:
        with guard.stage("setup"):
            probe_env = games.make_env(ctx.spec)
            ctx.d["obs_hwc"] = list(probe_env.observation_space.shape)
            probe_env.close()
        ctx.stage = "measure"
        m = measure_stage(ctx, ev, guard)
        if m["decision"] == "blocked":
            write_status(ctx)
            return "blocked", BUDGET_EXIT
        for arm, seed in order(sc):
            groups = sc.env_groups if (arm, seed) == PILOT or ctx.pilot_eval is None else ctx.pilot_eval["env_groups"]
            if envs is None or len(envs.groups) != groups:
                if envs is not None:
                    envs.close()
                    envs = None
                envs = make_envs(ctx, m["spin_wait"], groups)
                ctx.log("environments: %d group(s) for %s" % (groups, run_name(arm, seed)))
            rt = RunTrainer(ctx, envs, ev, arm, seed, guard)
            if (arm, seed) == PILOT:
                ctx.stage = "pilot"
                with guard.stage("train"):
                    rt.train(until_step=sc.pilot_steps)
                ctx.stage = "gate"
                write_status(ctx)
                with guard.stage("gate"):
                    ctx.gate = run_gate(ctx, ev, rt)
                ctx.pilot_eval = pilot_eval(ctx, rt, ctx.gate)
                ev.set_priority(ctx.pilot_eval["priority"] == "low")
                if not ctx.gate["go"] or ctx.d.get("through_gate"):
                    ev.drain()
                    ctx.stage = "stopped" if not ctx.gate["go"] else "through-gate"
                    write_status(ctx)
                    return ("stopped" if not ctx.gate["go"] else "through-gate"), 0
                ctx.stage = "full"
            with guard.stage("train"):
                rt.train()
            ctx.live.pop(rt.name, None)
            write_status(ctx)
        ctx.stage = "final-eval"
        write_status(ctx)
        with guard.stage("final-eval"):
            ev.drain()
        missing = missing_results(ctx)
        if missing:
            ctx.log("stopped: %d evaluations failed (%s); rerun with --resume to retry them" % (len(missing), ", ".join("%s %s at %d" % (r, k, b) for r, b, k in missing[:5])))
            return "evaluations-failed", EVAL_EXIT
        ctx.stage = "done"
        write_status(ctx)
        return "done", 0
    except memguard.MemoryCapExceeded as e:
        ctx.log("stopped: %s (checkpoint written; rerun with --resume)" % e)
        return "guard", memguard.GUARD_EXIT
    except model.LoadCheckFailed as e:
        ctx.log("stopped: a snapshot failed its load check (plan.md, \"Evaluation\"): %s" % e)
        return "load-check-failed", LOAD_CHECK_EXIT
    finally:
        if envs is not None:
            envs.close()
        ev.close()
