"""One run, in a process of its own (`main.py --trainer`), from its first frame. It talks to the scheduler through files: checkpoints, logs
and snapshots out, a ``stop`` file in. Started again, it goes on from its last checkpoint. From 2026-12-24-long-run.

Exit codes: 0 done; `settings.STOPPED_EXIT` asked to stop, and saved; `GPU_MEMORY_EXIT`; 5 a loss or weight isn't
finite. Anything else is a death."""

from __future__ import annotations

import faulthandler
import json
import math
import os
import signal
import time
import uuid

import psutil
import torch
from gthrl import device as devices
from gthrl.turns import Turns, gpu_path
from gthrun import entry, memguard, resume

from . import begin, context, control, course, env, learner, model, progress, settings, shared, tail, teaching
from .alone import alive
from .tail import cut

LEFT = "left.json"
"""The iteration at which a trainer last saved and left."""


class Stopped(Exception):
    pass


class NonFinite(Exception):
    pass


class Run:
    """``job``: {"name", "until": the frames to stop at, "gpu_cap_gb", "scheduler": [pid, create time], "asked"}. Marks and schedules are in frames; ``global_step`` counts decisions."""

    def __init__(self, ctx, job, log):
        self.ctx, self.job, self.log = ctx, job, log
        self.name, self.scale, self.rd = job["name"], ctx.scale, ctx.run_dir(job["name"])
        arm, self.seed = ctx.runs[self.name]
        self.arm, self.device = settings.ARMS[arm], devices.resolve(ctx.d["device"])
        self.per = self.scale.frames(self.arm)

    def file(self, *p):
        return os.path.join(self.rd, *p)

    def go(self):
        sc, ctx, arm = self.scale, self.ctx, self.arm
        taught = ctx.d.get("teach")
        teach = taught and {"policies": teaching.load(taught["files"][settings.stored_name(self.name)], ctx.names, ctx.picture_hwc, ctx.mask, self.device), "weight": taught["weight"], "fade": sc.fade, "floor": taught["floor"], "ends": sc.ends if arm.lets_go else None}  # before the seed: loading draws random numbers
        entry.seed_all(self.seed)
        policy = model.make_policy(ctx.picture_hwc, ctx.mask, "+".join(ctx.names)).to(self.device)  # the same weights in both arms of a seed
        entry.seed_all(self.seed)
        # What was logged past the checkpoint is trained again.
        ckpt = self.file("checkpoint.pt")
        at = resume.load_ckpt(ckpt) if os.path.exists(ckpt) else {"iteration": 0, "global_step": 0}
        reached = (tail.last_rows(self.file("curve.jsonl"), 1) or [{"iteration": 0}])[0]["iteration"]
        for name, key in (("curve", "iteration"), ("feed", "iteration"), ("episodes", "global_step"), ("times", "iteration"), ("details", "iteration")):
            cut(self.file(name + ".jsonl"), key, at[key])
        rows = tail.last_rows(self.file("curve.jsonl"), sc.feed_every)
        if at["iteration"] and (not rows or rows[-1]["iteration"] != at["iteration"]):
            raise RuntimeError("the curve ends at iteration %s and the checkpoint is from %d" % (rows and rows[-1]["iteration"], at["iteration"]))
        self.wall0 = rows[-1]["wall_s"] if rows else 0.0
        self.summing = [x for x in rows if x["iteration"] > at["iteration"] - at["iteration"] % sc.feed_every]
        self.games = [e for e in tail.last_rows(self.file("episodes.jsonl"), 4096) if self.summing and e["global_step"] >= self.summing[0]["global_step"]] if rows else []
        side = progress.read_json(self.file("checkpoint.json")) if os.path.exists(self.file("checkpoint.json")) else {}
        self.changes = course.read(ctx.state)["changes"]
        missed = course.late(self.changes, side.get("changes", []), at["iteration"] * self.per)
        if missed:
            raise RuntimeError("the course has a change from before the frames that this run has trained: %s" % missed)
        line = (settings.RATE, settings.RATE_THEN, sc.check)
        rates = lambda f: (course.value(f, line, self.changes, "lr"), course.value(f, (settings.ENTROPY, settings.ENTROPY, sc.check), self.changes, "entropy"))  # noqa: E731
        envs = env.training_groups(ctx.specs, sc, arm.name)
        self.plays = env.plays(len(ctx.specs), sc)
        try:
            turns = Turns(gpu_path(self.device) if self.device.type != "cpu" else ctx.path("turns"), max_turn_s=settings.MAX_TURN_S, log=self.log)
            tr = self.tr = learner.Learner(
                envs, policy, settings.ppo_config(sc, arm), every=arm.every, rates=rates, bomb=ctx.bomb, at_once=sc.part, norms_every=sc.norms_every, device=self.device, game_of_env=[0] * sc.num_envs, plays=self.plays, teach=teach,
                total_steps=settings.CEILING, seed=self.seed, log=self.on_iteration, turns=turns, conv_tf32=False, encoder_kernels=settings.kernels(self.device.type),
                about={"experiment": "2026-12-29-three-games", "games": ctx.names, "run": self.name, "arm": arm.name, "every": arm.every, "reward": settings.REWARD, "rules": settings.RULES},
            )
            tr.save = self.noting(tr.save)
            cause = self.ended_by(at["iteration"], reached)
            if os.path.exists(ckpt):
                tr.load(ckpt)
                exact = side["state"] == self.state() if side.get("iteration") == tr.iteration else None  # None: killed between the two files
                progress.append(self.file("resumes.jsonl"), {"t": time.time(), "iteration": tr.iteration, "lost": reached - tr.iteration, "exact": exact, "cause": cause, "changes": self.changes})
                if exact is False:
                    raise RuntimeError("the checkpoint of iteration %d doesn't load as what was saved" % tr.iteration)
            # Anew at every start: after a kill between the two files it is older than the checkpoint, and the scheduler would start a finished run again and again.
            self.note()
            self.log("%s: %s at iteration %d, frame %d, on to %d (%d logged iterations past it are trained again)" % (self.name, "resumes" if tr.iteration else "starts", tr.iteration, tr.frames, self.job["until"], reached - tr.iteration))
            self.shot, self.bomb = torch.as_tensor(ctx.shot, device=self.device), torch.as_tensor(ctx.bomb, device=self.device)
            self.t0 = time.time()
            self.recent = [(self.t0, tr.global_step)]
            tr.train(until_step=-(-self.job["until"] // arm.every), checkpoint_path=ckpt, checkpoint_every=sc.checkpoint_every)
        finally:
            envs.close()

    def state(self):
        """One hash of the weights, the optimizer and the random state."""
        tr = self.tr
        return model.digest_all([tr.policy.state_dict(), tr.optimizer.state_dict(), resume.rng_state(), devices.rng_state(self.device)])

    def noting(self, save):
        """``save``, which then says beside the checkpoint what is in it: the scheduler reads how far it is, and the next start compares what it loaded."""
        ckpt = self.file("checkpoint.pt")

        def noted(path):
            save(path)
            if path == ckpt:
                if self.ctx.fire("%s-between-%d" % (self.name, self.tr.iteration)):  # the smoke's kill between the two files
                    os.kill(os.getpid(), getattr(signal, "SIGKILL", signal.SIGTERM))
                self.note()

        return noted

    def note(self, *file):
        progress.write_json(self.file(*(file or ("checkpoint.json",))), {"iteration": self.tr.iteration, "frames": self.tr.frames, "state": self.state(), "changes": self.changes, "t": time.time()})

    def mark(self, frames):
        """A snapshot at the first iteration that reaches each of the scale's marks, and at every multiple of `Scale.check` and at `Scale.keep` the whole checkpoint is kept, so that training can branch off there. The run
        itself is saved last: after a kill on the way here all of it is done again; the random numbers of the snapshot's spare network, made on the CPU, aren't taken from the training."""
        for at in self.scale.marks(frames - self.per, frames):
            state = torch.get_rng_state()
            self.snapshot(self.tr.policy, frames, settings.mark_name(at))
            torch.set_rng_state(state)
            if self.arm.like and at == self.scale.ends[0]:  # the last one where both pulls are equal
                self.compare(settings.mark_name(at))
            if at % self.scale.check == 0 or at in self.scale.keep:
                os.makedirs(self.file("kept"), exist_ok=True)
                self.tr.save(self.file("kept", settings.mark_name(at) + ".pt"))
                self.note("kept", settings.mark_name(at) + ".json")  # the two are a run's checkpoint: put in its place, the run goes on from there, with new games as after any start
            self.tr.save(self.file("checkpoint.pt"))

    def compare(self, mark):
        """Says whether the network is, number by number, that of the same seed on the side that this one is like, at ``mark``, up to which the pulls are equal. Either run that was paused or cut off since the stored state has had other games:
        "resumed_at" says at which frames. It changes nothing; the scheduler passes the word on."""
        other = settings.run_name(self.arm.like, self.seed)
        there = context.sidecar(self.ctx.run_dir(other), mark)
        if there:
            here = model.digest(self.tr.policy.state_dict())
            resumed = {n: [f for f in resumes(self.ctx.run_dir(n), self.per) if self.scale.start < f < there["frames"]] for n in (other, self.name)}
            progress.write_json(self.file(shared.SAME), {"resumed_at": resumed, "t": time.time(), "mark": mark, "with": other, "same": here == there["network"], "here": here, "there": there["network"]})

    def on_iteration(self, row):
        tr, it = self.tr, row["iteration"]
        if self.ctx.fire("%s-nan-%d" % (self.name, it)):
            with torch.no_grad():
                next(iter(tr.policy.parameters())).view(-1)[0] = float("nan")
        bad = [k for k in row if (k in ("pg_loss", "v_loss", "entropy")) and not math.isfinite(row[k])] + ([] if finite(tr.policy) else ["a weight"])
        if bad:  # before anything is logged or saved: the last checkpoint is still finite
            raise NonFinite("%s at iteration %d, step %d" % (", ".join(bad), it, row["global_step"]))
        now, episodes, frames = time.time(), row.pop("episodes"), tr.frames
        episodes = [{"global_step": row["global_step"], **e, "game_name": self.ctx.names[e["game"]]} for e in episodes]
        progress.append(self.file("episodes.jsonl"), *episodes)
        self.recent = (self.recent + [(now, row["global_step"])])[-20:]
        (t_a, s_a), (t_b, s_b) = self.recent[0], self.recent[-1]
        row.update(
            frames=frames, t=now, wall_s=self.wall0 + now - self.t0, sps_recent=(s_b - s_a) / max(t_b - t_a, 1e-9), **self.buttons(tr.actions),
            gpu_peak_bytes=int(torch.cuda.max_memory_reserved()) if self.device.type == "cuda" else None,
        )
        if "each" in row:
            row["by_game"] = {name: self.own_row(row, g, own) for g, (name, own) in enumerate(zip(self.ctx.names, row.pop("each")))}
        progress.append(self.file("curve.jsonl"), row)
        if self.ctx.d.get("teach") and frames - self.per < self.scale.judged <= frames:
            found = teaching.judge(progress.read_jsonl(self.file("curve.jsonl")), self.ctx.names, self.ctx.d["teach"]["under"])
            progress.write_json(self.file(teaching.FOUND), {"t": now, "frames": frames, **found})
            self.log("%s: %s" % (self.name, found["text"]))
        self.feed(row, episodes)
        if it % 50 == 0 or self.scale.num_envs < 16:
            self.log("%s iter %d frame %d decisions/s %.0f lr %.3g ent %.3f ev %.3f bomb %.3f" % (self.name, it, frames, row["sps_recent"], row["lr"], row["entropy"], row["explained_variance"], row["bomb_share"]))
        self.mark(frames)
        self.hooks(it)
        self.check_stop()

    def buttons(self, actions):
        """What was pressed on these decisions."""
        counts = torch.bincount(actions.reshape(-1).long(), minlength=len(self.shot))
        return {"shot_share": float(self.shot[actions].float().mean()), "bomb_share": float(self.bomb[actions].float().mean()), "commonest_action": float(counts.max() / counts.sum())}

    def own_row(self, row, g, own):
        """One game's numbers of an iteration, by the names that a run of that game alone has. ``frames``: that game's own."""
        on = torch.as_tensor([p == g for p in self.plays], device=self.device)
        return {**own, "frames": row["frames"] // len(self.ctx.names), "reward_terms": {k: v for k, v in row["reward_terms"].items() if int(k) == g}, **self.buttons(self.tr.actions[:, on])}

    def feed(self, row, episodes):
        """A line of ``feed.jsonl`` every `Scale.feed_every` iterations: small enough to be copied whole every ten minutes."""
        self.summing, self.games = self.summing + [row], self.games + episodes
        if row["iteration"] % self.scale.feed_every == 0:
            progress.append(self.file("feed.jsonl"), summed(self.summing, self.games, self.ctx.names))
            self.summing, self.games = [], []

    def snapshot(self, policy, frames, nominal):
        sid = uuid.uuid4().hex
        rel = "%s-%s.pt" % (nominal, sid[:8])
        gap = model.save_snapshot(self.file("snapshots", rel), policy, self.ctx, snapshot_id=sid, arm=self.arm.name, frames=frames, nominal=nominal, device=self.device)
        progress.write_json(self.file("snapshots", "%s.json" % nominal), {"file": rel, "sha256": progress.sha256(self.file("snapshots", rel)), "snapshot_id": sid, "arm": self.arm.name, "every": self.arm.every, "seed": self.seed, "frames": frames, "nominal": nominal, "train_device_gap": gap, "network": model.digest(policy.state_dict())})
        self.log("%s: snapshot %s at frame %d, the training device's logits within %.3g of the CPU's" % (self.name, nominal, frames, gap))

    def check_stop(self):
        """Saves and leaves when asked to, or when the scheduler is gone."""
        why = "asked to stop" if os.path.exists(self.file("stop")) else None if alive(*self.job["scheduler"]) else "the scheduler is gone"
        if why:
            self.tr.save(self.file("checkpoint.pt"))
            progress.write_json(self.file(LEFT), {"iteration": self.tr.iteration, "why": why})
            raise Stopped(why)

    def ended_by(self, saved, reached):
        """What ended the start before this one, as `resumes.jsonl` has it: "pause" when it was asked to leave, whether or not it managed to save; "left" when it saved and left by itself, as when
        its scheduler was gone; "stored" for the first start from a stored state; "kill" for every other end. The note of a clean leave is taken away here, so it never speaks for a later start."""
        path, left = self.file(LEFT), None
        if os.path.exists(path):
            left = progress.read_json(path)["iteration"]
            os.remove(path)
        if os.path.exists(self.file(begin.NOTE)) and not os.path.exists(self.file("resumes.jsonl")):
            return "stored"
        return "pause" if self.job["asked"] else "left" if left == saved == reached else "kill"

    def hooks(self, at):
        """The failures that the smoke and the shake-down force."""
        kill = getattr(signal, "SIGKILL", signal.SIGTERM)
        if self.ctx.fire("%s-die-%d" % (self.name, at)):
            os.kill(os.getpid(), kill)
        if "%s-always-die-%d" % (self.name, at) in self.ctx.hooks:
            os.kill(os.getpid(), kill)
        if self.ctx.fire("%s-pause-%d" % (self.name, at)):
            control.pause(self.ctx.state, control.USER, "the smoke's user")
        if self.ctx.fire("%s-kill-all-%d" % (self.name, at)):
            boss = psutil.Process(self.job["scheduler"][0])
            for p in [boss] + [p for p in boss.children(recursive=True) if p.pid != os.getpid()] + [psutil.Process()]:
                try:
                    p.kill()
                except psutil.Error:
                    pass
        if "%s-always-gpu-memory-%d" % (self.name, at) in self.ctx.hooks or self.ctx.fire("%s-gpu-memory-%d" % (self.name, at)):
            raise torch.OutOfMemoryError("smoke hook")


MEANS = (
    "lr", "ent_coef", "entropy", "entropy_bomb", "entropy_move_shot", "explained_variance", "v_loss", "pg_loss", "approx_kl", "clipfrac", "grad_norm", "grad_norm_max", "grad_clipped", "grad_both", "grad_policy", "grad_critic",
    "grad_pull", "pull_weight", "pull_distance", "pull_even", "teacher_distance", "teacher_even", "value_off", "value_off_clear", "adv_mean", "adv_std", "shot_share", "bomb_share", "commonest_action", "rollout_s", "update_s", "turn_wait_s",
)
SHARED = ("iteration", "t", "wall_s", "sps_recent", "gpu_peak_bytes", "lr")
"""What a run's games have in common."""


def summed(rows, episodes, names=()):
    """Some iterations as one line: the means of `MEANS` over those that have them, and the sums of the critic's score, of what was counted while they were played (``counted``, `boss.meters`' among
    it) and of the games that ended in them. Of a run of several games, ``names``, also "grad_cos", "angles" (`learner.Learner._angles`, the means of the iterations that have them) and "by_game": the same line of each (`progress.of_game` reads it)."""
    if len(names) > 1:
        each = {n: summed([{**{k: r[k] for k in SHARED}, **r["by_game"][n]} for r in rows], [e for e in episodes if e["game_name"] == n]) for n in names}
        return {**summed(rows, episodes), **{k: sum(r[k] for r in rows) / len(rows) for k in rows[0] if k.startswith("grad_cos")}, "angles": mean_of([r["angles"] for r in rows if "angles" in r]), "by_game": each}
    last, out, counted, terms = rows[-1], {}, {}, {}
    for k in MEANS:
        xs = [x[k] for x in rows if x.get(k) is not None]
        out[k] = sum(xs) / len(xs) if xs else None
    for into, each in ((counted, [t for x in rows for t in x["reward_terms"].values()]), (terms, [e["terms"] for e in episodes])):
        for t in each:
            for k, v in t.items():
                into[k] = into.get(k, 0) + v
    return {
        "iteration": last["iteration"], "of": len(rows), "frames": last["frames"], "t": last["t"], "wall_s": last["wall_s"], "sps": last["sps_recent"], "gpu_peak_bytes": last["gpu_peak_bytes"], **out, "counted": counted,
        "games": {"games": len(episodes), "return": sum(e["return"] for e in episodes), "length": sum(e["length"] for e in episodes), "score": sum(e["score"] or 0 for e in episodes), "terms": terms},
        **{k: [sum(x) for x in zip(*(r[k] for r in rows))] for k in ("truth", "truth_covered")},
    }


def mean_of(dicts):
    """The means of dicts with the same keys, or None without any."""
    return {k: sum(d[k] for d in dicts) / len(dicts) for k in dicts[0]} if dicts else None


def resumes(rd, per):
    """The frames at which the run in the folder ``rd`` has been started again."""
    return [r["iteration"] * per for r in progress.read_jsonl(os.path.join(rd, "resumes.jsonl"))]


def finite(policy):
    with torch.no_grad():
        return bool(torch.stack([p.isfinite().all() for p in policy.parameters()]).all())


def main(path):
    with open(path, encoding="utf-8") as f:
        spec = json.load(f)
    ctx, job = context.Context(spec["ctx"]), spec["job"]
    rd = ctx.run_dir(job["name"])
    crash = open(os.path.join(rd, "faults.log"), "a", encoding="utf-8")  # noqa: SIM115  open for the process's life
    faulthandler.enable(file=crash, all_threads=True)
    log = context.logger(ctx.path("log.txt"))
    if ctx.scale.trainer_threads:
        torch.set_num_threads(ctx.scale.trainer_threads)
    if ctx.d["device"] == "cuda":  # past this the allocator raises instead of spilling into shared memory
        torch.cuda.set_per_process_memory_fraction(min(1.0, job["gpu_cap_gb"] * 1e9 / torch.cuda.mem_get_info()[1]))
    run = Run(ctx, job, log)
    try:
        run.go()
    except Stopped as e:
        log("%s: %s; saved" % (job["name"], e))
        return settings.STOPPED_EXIT
    except NonFinite as e:
        log("%s: no longer finite: %s; the last checkpoint is from before it" % (job["name"], e))
        return memguard.NONFINITE_EXIT
    except torch.OutOfMemoryError as e:
        log("%s: out of GPU memory: %s" % (job["name"], str(e).splitlines()[0]))
        return settings.GPU_MEMORY_EXIT
    log("%s: at frame %d, where it was told to stop" % (job["name"], run.tr.frames))
    return 0
