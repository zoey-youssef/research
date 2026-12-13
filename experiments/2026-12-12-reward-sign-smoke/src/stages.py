"""The run's stages (plan.md, "What runs"): the baselines, training from scratch to 3M steps, the
final evaluation. Every stage writes its outputs as each item completes, and `run_pipeline`
picks up at the first unfinished item, so a kill or a reboot loses at most the steps since the
last checkpoint, or the 100 games being played.

The machinery is 2026-12-12-first-loop-continue's `pipeline` (the evaluator, the snapshots, the
trainer's construction, the logs' checks), imported, not copied (`shared`). Written here is what
differs: the stop at 3M of a 25M-step schedule, a start from scratch, the baselines, and a
recording of every evaluation game.

State lives under ``ctx["state"]``:

- ``pilot/``: first-loop's files (`PILOT_SHA256`), copied from ``--pilot-dir``;
- ``baselines/``: ``random.json`` and ``pilot.json`` (100 games each), ``recordings/``,
  ``checks.json``; ``probe.npy``, ``log.txt``;
- ``runs/impala-stack4-seed1/``: ``checkpoint.pt``, ``curve.jsonl``, ``episodes.jsonl``,
  ``snapshots/``, ``evals/``, ``recordings/``, ``clips/``, as in `pipeline`.
"""

from __future__ import annotations

import csv
import dataclasses
import functools
import hashlib
import io
import json
import math
import os
import shutil
import time

from gthrl.train_atari import truncate_jsonl
from gthrun import memguard

import games
import model
import pipeline
import progress
from pipeline import EVAL_EXIT, LOAD_CHECK_EXIT, RUN, START_EXIT, WALL_EXIT, NonFinite, StartCheckFailed, WallCapExceeded, run_name, valid_result

PILOT_STEPS = 3_000_000
PILOT_SHA256 = {
    "impala-stack4-seed1/curve.jsonl": "48ed6ff5237bc250345dff7ba6a4b611649cf9ea6778ea8e7b4a8630800987f5",
    "impala-stack4-seed1/episodes.jsonl": "43eb6c1051c8098d9133f1a2270d11b0e33cc0720393892af6e725dfbaa20ea4",
    "impala-stack4-seed1/evals/3000000-eval5.json": "e42c3aec4009f5c53a2f98567c8d43013835ebe2249c8db186aa89af97fc2a2a",
    "impala-stack4-seed1/snapshots/3000000.json": "7d2b705ae0d9b224cf69adeabf02f112134127db7aa0e2787650b9a4fa89a82f",
    "impala-stack4-seed1/snapshots/3000000.pt": "009d5af0f1e1005819d4708b789ecbb47b29e88f45d98d5babac2eb334ab3f41",
}
"""first-loop's files this run reads, by path under ``--pilot-dir``
(D:\\research\\checkpoints\\first-loop on TheaterPC), with their SHA-256."""


@dataclasses.dataclass(frozen=True)
class Scale(pipeline.Scale):
    """`pipeline.Scale`, whose ``total_steps`` is the learning rate's schedule."""

    stop_steps: int
    """Where this run ends: at the first whole rollout at or past it."""
    table_every: int
    """The width of the training table's rows (plan.md, "What is measured")."""

    @property
    def batch(self):
        return self.num_envs * self.num_steps

    @property
    def last_iteration(self):
        return math.ceil(self.stop_steps / self.batch)


def _scale(base, **changes):
    own = {f.name: getattr(base, f.name) for f in dataclasses.fields(pipeline.Scale)}
    return Scale(**{**own, "start_steps": 0, **changes})


SCALES = {
    "full": _scale(pipeline.FULL, stop_steps=PILOT_STEPS, table_every=500_000, full_seeds=tuple(range(1000, 1100))),
    "smoke": _scale(pipeline.SMOKE, stop_steps=180, total_steps=480, table_every=96, full_seeds=(1000, 1001, 1002)),
}
"""The continuation's scales (the pilot's settings), with this run's stop and seeds."""


def boundaries(scale):
    """The nominal steps at which the run takes a snapshot, each with its evaluation kinds."""
    out = {b: ["eval5", "clip"] for b in range(scale.snap_every, scale.stop_steps, scale.snap_every)}
    out[scale.stop_steps] = ["final", "clip"]
    return out


class Ctx(pipeline.Ctx):
    """`pipeline.Ctx` with this run's scale."""

    def __init__(self, d, log, wall_fn, beat_fn):
        super().__init__(d, log, wall_fn, beat_fn)
        self.scale = SCALES[d["scale"]]
        if d.get("eval_pool") is not None:
            self.scale = dataclasses.replace(self.scale, pool=int(d["eval_pool"]))
        self.stage = "baselines"


def missing_results(ctx):
    """Every (step, kind) the run's boundaries call for without a valid result."""
    return [(b, k) for b, kinds in boundaries(ctx.scale).items() for k in kinds if valid_result(ctx, run_name(*RUN), b, k) is None]


def make_job(ctx, nominal, kind, snapshot_id):
    """`pipeline.make_job`, recording every game."""
    job = pipeline.make_job(ctx, *RUN, nominal, kind, snapshot_id)
    job["record_dir"] = os.path.join(ctx.run_dir(*RUN), "recordings", "%d-%s-%s" % (nominal, kind, snapshot_id[:8]))
    job["player"] = "reward-sign-smoke %s" % job["run"]
    return job


# --- the baselines ------------------------------------------------------------------------------

RANDOM_FIELDS = ("frames", "length", "score", "stage", "lives_lost")
"""What the continuation's games.csv keeps of a random game."""
PILOT_FIELDS = RANDOM_FIELDS + ("cleared", "terminated", "truncated")
"""What a game's record shares with the pilot's: the rest is the reward, which differs."""


def pilot_path(ctx, *rel):
    return ctx.path("pilot", run_name(*RUN), *rel)


def install_pilot(ctx):
    """Copies first-loop's files from ``ctx.d["pilot_dir"]``, which is only read, into this
    run's state, refusing a missing file or another hash. A file already there with the right
    hash stays."""
    for rel, sha in ctx.d["pilot_sha256"].items():
        src, dst = os.path.join(ctx.d["pilot_dir"], *rel.split("/")), ctx.path("pilot", *rel.split("/"))
        if os.path.exists(dst) and progress.sha256(dst) == sha:
            continue
        if not os.path.isfile(src):
            raise StartCheckFailed("--pilot-dir has no %s" % src)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst + ".tmp")
        got = progress.sha256(dst + ".tmp")
        if got != sha:
            raise StartCheckFailed("%s has SHA-256 %s, not first-loop's %s" % (src, got, sha))
        os.replace(dst + ".tmp", dst)


def recorded_random(path, sha):
    """Random play's recorded games from the continuation's games.csv, whose SHA-256 (with LF
    line ends, whatever the checkout gave it) must be ``sha``."""
    with open(path, "rb") as f:
        data = f.read().replace(b"\r\n", b"\n")
    got = hashlib.sha256(data).hexdigest()
    if got != sha:
        raise StartCheckFailed("%s has SHA-256 %s, not the recorded %s" % (path, got, sha))
    names = {"frames": "frames", "length": "agent_steps", "score": "score", "stage": "stages_cleared", "lives_lost": "lives_lost"}
    rows = [r for r in csv.DictReader(io.StringIO(data.decode("utf-8"))) if r["evaluation"] == "random"]
    return [{"seed": int(r["seed"]), **{k: int(r[c]) for k, c in names.items()}} for r in rows]


def differences(what, played, recorded, seeds, fields):
    """What differs between ``played`` and the ``recorded`` games, which must be exactly the
    ones of ``seeds``, as strings ([]: nothing). ``played`` may hold more games."""
    a, b = {g["seed"]: g for g in played}, {g["seed"]: g for g in recorded}
    out = []
    if sorted(b) != sorted(seeds) or len(recorded) != len(seeds):
        out.append("%s: the record has %d games, not the %d expected" % (what, len(recorded), len(seeds)))
    for s in sorted(b):
        if s not in a:
            out.append("%s: the game of seed %d wasn't played" % (what, s))
            continue
        bad = [k for k in fields if a[s][k] != b[s][k]]
        if bad:
            out.append("%s: the game of seed %d has %s" % (what, s, ", ".join("%s %r, recorded %r" % (k, a[s][k], b[s][k]) for k in bad)))
    return out


def random_fn(spec, mask, record_dir):
    """The random baseline's job on the torch-free pool: `games.random_games` over a chunk of
    seeds (check_spawn pickles the same function)."""
    return functools.partial(games.random_games, spec, mask, record_dir=record_dir)


def play_random(ctx, ev):
    """The random policy's games, recorded, in seed order."""
    chunks = [ctx.scale.random_seeds[i :: ctx.scale.pool] for i in range(ctx.scale.pool)]
    got = ev.run_now(random_fn(ctx.spec, ctx.mask, ctx.path("baselines", "recordings", "random")), [c for c in chunks if c], torch_free=True)
    return sorted((g for c in got for g in c), key=lambda g: g["seed"])


def play_pilot(ctx, ev):
    """The pilot's snapshot plays the final evaluation's games (load check included)."""
    nominal = ctx.scale.stop_steps
    side = pipeline._json(pilot_path(ctx, "snapshots", "%d.json" % nominal))
    job = make_job(ctx, nominal, "final", side["snapshot_id"])
    job.update(snapshot=pilot_path(ctx, "snapshots", "%d.pt" % nominal), record_dir=ctx.path("baselines", "recordings", "pilot"), player="first-loop %s" % run_name(*RUN))
    return pipeline.merge(ev.run_now(ev.run_fn, pipeline.split(job, ctx.scale.pool)))


def baselines_stage(ctx, ev):
    """plan.md, "What runs", 1. Any difference from the recorded games raises
    `StartCheckFailed`; a resume skips what was played."""
    install_pilot(ctx)
    done = ctx.path("baselines", "checks.json")
    if os.path.exists(done) and pipeline._json(done)["ok"]:
        return
    pipeline.make_probe(ctx)
    t0 = time.time()
    paths = {"random": ctx.path("baselines", "random.json"), "pilot": ctx.path("baselines", "pilot.json")}
    if not os.path.exists(paths["random"]):
        progress.write_json(paths["random"], {"games": play_random(ctx, ev)})
        ctx.beat_fn()
    if not os.path.exists(paths["pilot"]):
        progress.write_json(paths["pilot"], play_pilot(ctx, ev))
        ctx.beat_fn()
    rnd, pilot = pipeline._json(paths["random"]), pipeline._json(paths["pilot"])
    recorded = pipeline._json(pilot_path(ctx, "evals", "%d-eval5.json" % ctx.scale.stop_steps))["games"]
    diffs = differences("random play", rnd["games"], recorded_random(ctx.d["games_csv"], ctx.d["games_csv_sha256"]), ctx.scale.random_seeds, RANDOM_FIELDS)
    diffs += differences("the pilot", pilot["games"], recorded, ctx.scale.eval5_seeds, PILOT_FIELDS)
    progress.write_json(done, {"ok": not diffs, "differences": diffs, "random_games": len(rnd["games"]), "pilot_games": len(pilot["games"]), "pilot_games_compared": len(recorded), "load_gap": pilot["load_gap"], "machine": pipeline.machine()})
    if diffs:
        raise StartCheckFailed("%d difference(s) from the recorded games: %s" % (len(diffs), "; ".join(diffs[:5])))
    ctx.log("baselines: %d random games and %d of the pilot's, %d + %d recorded ones the same (load gap %.3g, %.0f s)" % (len(rnd["games"]), len(pilot["games"]), len(ctx.scale.random_seeds), len(recorded), pilot["load_gap"], time.time() - t0))


# --- the run ------------------------------------------------------------------------------------


class RunTrainer(pipeline.RunTrainer):
    """The run: its trainer, logs, snapshots and evaluation jobs. `pipeline.RunTrainer` with a
    start from scratch, or from its own checkpoint, and the end at ``stop_steps``, on a
    learning-rate schedule of ``total_steps``."""

    def __init__(self, ctx, envs, ev, guard):
        arm, seed = RUN
        self.ctx, self.envs, self.ev, self.arm, self.seed, self.guard = ctx, envs, ev, arm, seed, guard
        self.name, self.rd = run_name(arm, seed), ctx.run_dir(arm, seed)
        os.makedirs(self.rd, exist_ok=True)
        self.ckpt = os.path.join(self.rd, "checkpoint.pt")
        self.curve_path, self.episodes_path = os.path.join(self.rd, "curve.jsonl"), os.path.join(self.rd, "episodes.jsonl")
        self.trainer = pipeline.make_trainer(ctx, envs, pipeline.build_policy(ctx, arm, seed), pipeline.ppo_config(ctx.scale, arm), total_steps=ctx.scale.total_steps, seed=seed, log=self.on_iteration)
        if os.path.exists(self.ckpt):
            self.trainer.load(self.ckpt)
        # Also without a checkpoint: a run killed before its first one left rows to drop.
        dropped = truncate_jsonl(self.curve_path, "iteration", self.trainer.iteration) + truncate_jsonl(self.episodes_path, "global_step", self.trainer.global_step)
        rows = progress.read_jsonl(self.curve_path)
        self.wall0 = rows[-1]["wall_s"] if rows else 0.0
        ctx.log("%s: %s at iteration %d, step %d (dropped %d log lines past it)" % (self.name, "resumed" if self.trainer.iteration else "starting", self.trainer.iteration, self.trainer.global_step, dropped))
        self.bounds = boundaries(ctx.scale)
        # A snapshot at or before the checkpoint was taken before it was written; one past it
        # (taken, then lost to a kill) is taken again, with a new id.
        self.pending = [b for b in self.bounds if b > self.trainer.global_step]
        self.queue_missing()
        self.t0, self.recent = None, []

    def queue_missing(self):
        """After a resume: the evaluations without a valid result of the snapshots up to the
        checkpoint."""
        for nominal, kinds in self.bounds.items():
            side = os.path.join(self.rd, "snapshots", "%d.json" % nominal)
            if nominal in self.pending or not os.path.exists(side):
                continue
            for kind in kinds:
                if valid_result(self.ctx, self.name, nominal, kind) is None:
                    self.ev.pending.append(make_job(self.ctx, nominal, kind, pipeline._json(side)["snapshot_id"]))
        self.ev.pump()

    @property
    def done(self):
        return self.trainer.iteration >= self.ctx.scale.last_iteration

    def train(self):
        super().train(until_step=self.ctx.scale.stop_steps)

    def on_iteration(self, row):
        """One iteration's checks, log rows, snapshots and stops, as in `pipeline`."""
        ctx, tr = self.ctx, self.trainer
        if ctx.hooks.get("nan_at") == row["iteration"]:
            self._plant_nan(row["iteration"])
        bad = pipeline.nonfinite(row, tr.policy)
        if bad:  # before anything is logged or saved: the last checkpoint is still finite
            raise NonFinite("%s no longer finite at iteration %d, step %d" % (", ".join(bad), row["iteration"], row["global_step"]))
        now = time.time()
        for ep in row.pop("episodes"):
            self.episodes.write(json.dumps({"global_step": row["global_step"], **ep}) + "\n")
        self.episodes.flush()
        self.recent = (self.recent + [(now, row["global_step"])])[-20:]
        (t_a, s_a), (t_b, s_b) = self.recent[0], self.recent[-1]
        shot, held = pipeline.shot_stats(ctx, tr)
        row.update(t=now, wall_s=self.wall0 + now - self.t0, sps_recent=(s_b - s_a) / (t_b - t_a) if t_b > t_a else row["sps"], shot_steps=shot, shot_held_steps=held)
        self.curve.write(json.dumps(row) + "\n")
        self.curve.flush()
        snapped = False
        for b in [b for b in self.pending if row["global_step"] >= b]:
            sid = pipeline.take_snapshot(ctx, tr, self.arm, self.seed, b, self.ev.backlog())
            for kind in self.bounds[b]:
                self.ev.submit(make_job(ctx, b, kind, sid))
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

    def _plant_nan(self, iteration):
        import torch

        self.ctx.log("smoke hook: a weight set to NaN at iteration %d" % iteration)
        with torch.no_grad():
            next(iter(self.trainer.policy.parameters())).view(-1)[0] = float("nan")


def write_status(ctx):
    """The pilot's status.json and curve CSV, for this run."""
    sc = ctx.scale
    name, rd = run_name(*RUN), ctx.run_dir(*RUN)
    rows = progress.read_jsonl(os.path.join(rd, "curve.jsonl"))
    step = rows[-1]["global_step"] if rows else 0
    last = bool(rows) and rows[-1]["iteration"] >= sc.last_iteration
    state = "done" if last else "training" if ctx.training else "started" if rows else "waiting"
    sps = rows[-1]["sps_recent"] if rows else None
    total = sc.last_iteration * sc.batch
    percent = round(100 * step / total, 2)
    sd = os.path.join(rd, "snapshots")
    snaps = sorted(int(f[:-5]) for f in os.listdir(sd) if f.endswith(".json")) if os.path.isdir(sd) else []
    wall_min = ctx.wall_fn() / 60
    status = {
        "id": ctx.d["id"], "commit": ctx.d["commit"], "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "stage": ctx.stage, "percent": percent,
        "time_left_min": round((total - step) / sps / 60, 1) if state == "training" and sps else None,
        "wall_min": round(wall_min, 1), "share_min": ctx.d["share_min"], "wall_vs_share": round(wall_min / ctx.d["share_min"], 3),
        "eval_pool": sc.pool, "gate": None,
        "runs": [{"run": name, "arm": RUN[0], "seed": RUN[1], "state": state, "steps": step, "total": total, "percent": percent, "sps": sps, "frames_per_s": sps * ctx.spec.frameskip if sps else None, "last_snapshot": snaps[-1] if snaps else None}],
    }
    progress.publish_json(os.path.join(ctx.progress, "status.json"), status, ctx.log)
    if rows:
        evals = {b: r for b, kinds in boundaries(sc).items() for r in [valid_result(ctx, name, b, kinds[0])] if r is not None}
        out = progress.curve_rows(rows, progress.read_jsonl(os.path.join(rd, "episodes.jsonl")), evals, every=sc.curve_every, frameskip=ctx.spec.frameskip, weights=games.GUNBIRD_WEIGHTS, finished=last)
        progress.write_curve(os.path.join(ctx.progress, "curves", "%s.csv" % name), out, ctx.log)
    ctx.last_status = time.time()


def set_obs_shape(ctx):
    env = games.make_env(ctx.spec)
    ctx.d["obs_hwc"] = list(env.observation_space.shape)
    env.close()


def run_pipeline(ctx, guard):
    """Every stage to the end, or to the first stop. Returns (outcome, code): ("done", 0),
    ("baseline-failed", START_EXIT), ("guard", 3), ("non-finite", 5), ("wall-clock",
    WALL_EXIT), ("load-check-failed", LOAD_CHECK_EXIT) or ("evaluations-failed", EVAL_EXIT)."""
    pipeline.note_pool(ctx)
    error = ctx.hooks.get("eval_error")
    ev = pipeline.Evaluator(ctx, run_fn=functools.partial(pipeline.failing_job, error) if error else None, low_priority=True)
    envs = None

    def stopped(outcome, code, why):
        ctx.log("stopped: %s" % why)
        ctx.training, ctx.stage = False, "stopped (%s)" % outcome
        write_status(ctx)
        return outcome, code

    try:
        with guard.stage("setup"):
            set_obs_shape(ctx)
        with guard.stage("baselines"):
            write_status(ctx)
            baselines_stage(ctx, ev)
        envs = pipeline.make_envs(ctx)
        rt = RunTrainer(ctx, envs, ev, guard)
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
        return stopped("load-check-failed", LOAD_CHECK_EXIT, "a snapshot failed its load check: %s" % e)
    except StartCheckFailed as e:
        return stopped("baseline-failed", START_EXIT, "a baseline check failed: %s" % e)
    except NonFinite as e:
        return stopped("non-finite", memguard.NONFINITE_EXIT, "%s; the last checkpoint is from before it" % e)
    except WallCapExceeded as e:
        return stopped("wall-clock", WALL_EXIT, "%s (checkpoint written)" % e)
    finally:
        if envs is not None:
            envs.close()
        ev.close()
