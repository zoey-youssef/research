"""One training run in a process of its own (plan.md, "The kickstart", "Settings shared by all 12
runs"). It talks to the scheduler through files only (`context`): checkpoints, logs and snapshots
out, a ``stop`` file in. Started again, it goes on from its last checkpoint in either phase.

Exit codes: 0 the run is done; `settings.STOPPED_EXIT` it was asked to stop and saved;
`GPU_MEMORY_EXIT`; 5 a loss or weight isn't finite. Anything else is a death.
"""

from __future__ import annotations

import faulthandler
import functools
import gc
import json
import math
import os
import signal
import time
import uuid

import numpy as np
import psutil
import torch
from gthrl import demos, kickstart
from gthrl import device as devices
from gthrl.overlap import OverlapTrainer, make_groups
from gthrl.ppo import LinearDecay, Teacher
from gthrl.train_atari import truncate_jsonl
from gthrun import entry, memguard, resume

import context
import games
import jobs
import model
import progress
import settings
from settings import KICK


class Stopped(Exception):
    pass


class NonFinite(Exception):
    pass


class _Scale:
    """The run's lengths: a real run's, or a throwaway one's of the measure stage."""

    def __init__(self, scale, job):
        self.stop_steps = job["stop_steps"] or scale.stop_steps
        self.rollouts, self.pre_steps, self.updates = scale.pretraining(job["pretrain_steps"])
        self.last_iteration = -(-self.stop_steps // scale.batch)


class Run:
    """``job``: {"name", "cell", "seed", "throwaway" (no snapshots), "phase1_only" (leave after phase 1),
    "stop_steps" and
    "pretrain_steps" (None: the scale's), "gpu_cap_gb", "beside" (the throwaway runs, this one
    included, that start PPO together), "scheduler": [pid, create time]}."""

    def __init__(self, ctx, job, log):
        self.ctx, self.job, self.log = ctx, job, log
        self.name, self.seed = job["name"], job["seed"]
        cell = settings.CELLS[job["cell"]]
        self.network, self.kick = cell["network"], cell["kick"]
        self.rd, self.scale, self.length = ctx.run_dir(job["name"]), ctx.scale, _Scale(ctx.scale, job)
        self.device = devices.resolve(ctx.d["device"])
        self.ppo = settings.ppo_config(self.scale, self.network)
        self.frame_stack = self.ppo.frame_stack
        self.t0 = time.time()

    def file(self, *p):
        return os.path.join(self.rd, *p)

    def new_policy(self):
        return model.make_policy(self.network, self.ctx.obs_hwc, self.ctx.mask, self.ctx.spec.game).to(self.device)

    def go(self):
        teachers = []
        entry.seed_all(self.seed)
        policy = self.new_policy()
        if self.kick:
            if not os.path.exists(self.file("phase1.json")):
                self.imitate(policy)
            if self.job["phase1_only"]:
                return
            teacher = self.new_policy()
            teacher.load_state_dict(resume.load_ckpt(self.file("teacher.pt"))["policy"])
            policy.load_state_dict(teacher.state_dict())
            teachers = [Teacher(teacher, LinearDecay(KICK["weight"], self.scale.pretrain_steps if self.job["pretrain_steps"] is None else self.length.pre_steps, self.scale.fade_end), KICK["temperature"], {0: 0})]
        entry.seed_all(self.seed)  # so that PPO's first draws don't depend on whether phase 1 ran in this process
        self.reinforce(policy, teachers)

    def check_stop(self, save):
        """Saves and leaves when asked to, or when the scheduler is gone."""
        pid, created = self.job["scheduler"]
        why = "asked to stop" if os.path.exists(self.file("stop")) else None if alive(pid, created) else "the scheduler is gone"
        if why:
            save()
            raise Stopped(why)

    # Phase 1.

    def demo_steps(self):
        """(training steps, held-out steps, what the filter left) of the recordings."""
        d = self.ctx.d
        got = progress.sha256(os.path.join(d["demos"], demos.MANIFEST))
        if got != d["demos_sha256"]:
            raise ValueError("%s's manifest has SHA-256 %s, not the recorded %s" % (d["demos"], got, d["demos_sha256"]))
        demoset = demos.DemoSet(d["demos"])
        if tuple(np.flatnonzero(self.ctx.mask)) != tuple(demoset.manifest["actions"]["mask"]):
            raise ValueError("the demo set's actions aren't the policy's")
        reward = functools.partial(kickstart.score_rise_rewards, **games.WEIGHTS)
        chosen = kickstart.select(demoset, drop_before_loss=KICK["drop_before_loss"], reward=reward, gamma=self.ppo.gamma, unknown_weight=KICK["unknown_weight"])
        entries = demoset.recordings()
        held = [e for e in entries if e["id"].endswith(d["held_out"])]
        if len(held) != 1:
            raise ValueError("%d recordings end in %s, not one" % (len(held), d["held_out"]))
        make = lambda es: kickstart.Steps(demoset, es, chosen, frame_stack=self.frame_stack, device=self.device)  # noqa: E731
        valid = 0
        for e in entries:
            with demoset.open(e) as demo:
                valid += int(demo["valid"].sum())
        counts = {"valid": valid, "learned": int(sum(s["learn"].sum() for s in chosen.values())), "with_return": int(sum((s["learn"] & s["known"]).sum() for s in chosen.values()))}
        return make([e for e in entries if e is not held[0]]), make(held), counts

    def imitate(self, policy):
        """Phase 1: trains ``policy`` on the recordings, then writes the frozen copy
        ``teacher.pt``, its snapshot, and ``phase1.json``, whose presence says phase 1 is over."""
        train, held, counts = self.demo_steps()
        log_path, ckpt = self.file("imitation.jsonl"), self.file("imitation.pt")
        rows = []
        im = kickstart.Imitation(policy, train, settings.imitation_config(self.scale, self.ppo), updates=self.length.updates, learning_rate=functools.partial(settings.learning_rate, self.scale, self.ppo), seed=self.seed, log=rows.append)
        if os.path.exists(ckpt):
            im.load(ckpt)
        truncate_jsonl(log_path, "update", im.update)
        self.log("%s: phase 1 %s at update %d of %d on %d of %d recorded steps" % (self.name, "goes on" if im.update else "starts", im.update, im.updates, counts["learned"], counts["valid"]))
        look = functools.partial(held_out, policy, held, train, self.ctx)
        best_path, seen_path = self.file("best.pt"), self.file("held-out.jsonl")
        truncate_jsonl(seen_path, "update", im.update)
        best = resume.load_ckpt(best_path) if os.path.exists(best_path) else None
        t0 = time.time()
        if not progress.read_jsonl(seen_path):
            append(seen_path, {"update": 0, **look()})

        def save():
            append(log_path, *rows)
            rows.clear()
            im.save(ckpt)

        while not im.done:
            row = im.step()
            if not (math.isfinite(row["ce"]) and math.isfinite(row["v_loss"])):
                raise NonFinite("phase 1's losses are %r at update %d" % (row, im.update))
            self.hooks("phase1", im.update)
            if im.update % self.scale.imitation_save_every == 0 or im.done:
                if not finite(policy):
                    raise NonFinite("a weight in phase 1, at update %d" % im.update)
                now = {"update": im.update, **look()}
                append(seen_path, now)
                if best is None or now["ce"] < best["held_out"]["ce"]:
                    best = {"policy": model.cpu_state(policy), "held_out": now}
                    resume.save_ckpt(best_path, best)
                save()
                self.check_stop(lambda: None)
        last, after = progress.read_jsonl(seen_path)[-1], best["held_out"]
        policy.load_state_dict(best["policy"])
        limit = after["ce_frequencies"] + self.ctx.d["phase1_slack"]
        if self.ctx.fire("%s-broken" % self.name):
            limit = -1.0
        passed = after["ce"] < limit
        result = {"passed": passed, "held_out": after, "held_out_at_end": last, "steps": im.steps, "updates": im.updates, "recorded": counts, "seconds": time.time() - t0, "learned_share": float(train.learn_np.mean())}
        resume.save_ckpt(self.file("teacher.pt"), {"policy": model.cpu_state(policy)})
        if not self.job["throwaway"]:
            self.snapshot(policy, self.scale.pretrain_steps, im.steps)
        progress.write_json(self.file("phase1.json"), result)
        self.log("%s: phase 1 done in %.0f s; best at update %d, where the held-out cross-entropy is %.3f against %.3f by frequency (lower by %.3f, 95%% interval %.3f to %.3f): %s" % (
            self.name, result["seconds"], after["update"], after["ce"], after["ce_frequencies"], after["margin"], *after["margin_interval"], "passed" if passed else "a throwaway run isn't judged" if self.job["throwaway"] else "PHASE 1 FAILED"))
        del im, train, held
        gc.collect()
        if self.device.type == "cuda":
            torch.cuda.empty_cache()

    # Phase 2.

    def reinforce(self, policy, teachers):
        sc, ctx = self.scale, self.ctx
        envs = make_groups(games.factory(ctx.spec), sc.num_envs, sc.env_groups, 0.0)
        try:
            tr = self.tr = OverlapTrainer(envs, policy, self.ppo, device=self.device, game_of_env=[0] * sc.num_envs, teachers=teachers, total_steps=sc.schedule_steps, seed=self.seed, log=self.on_iteration)
            if self.kick:
                tr.count_pretraining(self.length.pre_steps)
            ckpt = self.file("checkpoint.pt")
            if os.path.exists(ckpt):
                tr.load(ckpt)
            dropped = truncate_jsonl(self.file("curve.jsonl"), "iteration", tr.iteration) + truncate_jsonl(self.file("episodes.jsonl"), "global_step", tr.global_step)
            rows = progress.read_jsonl(self.file("curve.jsonl"))
            self.wall0 = rows[-1]["wall_s"] if rows else 0.0
            self.log("%s: PPO %s at iteration %d, step %d (dropped %d log lines past it)" % (self.name, "resumes" if os.path.exists(ckpt) else "starts", tr.iteration, tr.global_step, dropped))
            # A snapshot at or before the checkpoint was taken before it was written; a later one,
            # lost to a kill, is taken again with a new id.
            kinds = {} if self.job["throwaway"] else settings.snapshots(sc, self.job["cell"])
            self.pending = [b for b, k in kinds.items() if b > tr.global_step and "imitation" not in k]
            self.shot = torch.as_tensor(games.shot_of_action(ctx.config, games.SHOT_SLOT), device=self.device)
            self.meet()
            self.t0 = time.time()
            self.recent = [(self.t0, tr.global_step)]
            tr.train(until_step=self.length.stop_steps, checkpoint_path=ckpt, checkpoint_every=sc.checkpoint_every)
        finally:
            envs.close()

    def meet(self):
        """Waits for the throwaway runs this one is measured beside, so that their PPO overlaps."""
        others = self.job["beside"]
        open(self.file("at-ppo"), "w").close()
        while not all(os.path.exists(os.path.join(self.ctx.run_dir(n), "at-ppo")) for n in others):
            self.check_stop(lambda: None)
            time.sleep(0.01)

    def on_iteration(self, row):
        tr, it = self.tr, row["iteration"]
        if self.ctx.fire("%s-nan-%d" % (self.name, it)):
            with torch.no_grad():
                next(iter(tr.policy.parameters())).view(-1)[0] = float("nan")
        losses = [k for k in row if k in ("pg_loss", "v_loss", "entropy") or k.startswith("distill_kl")]
        bad = [k for k in losses if not math.isfinite(row[k])] + ([] if finite(tr.policy) else ["a weight"])
        if bad:  # before anything is logged or saved: the last checkpoint is still finite
            raise NonFinite("%s at iteration %d, step %d" % (", ".join(bad), it, row["global_step"]))
        now = time.time()
        with open(self.file("episodes.jsonl"), "a", encoding="utf-8") as f:
            f.writelines(json.dumps({"global_step": row["global_step"], **ep}) + "\n" for ep in row.pop("episodes"))
        self.recent = (self.recent + [(now, row["global_step"])])[-20:]
        (t_a, s_a), (t_b, s_b) = self.recent[0], self.recent[-1]
        held = self.shot[tr.actions]
        row.update(
            t=now, wall_s=self.wall0 + now - self.t0, sps_recent=(s_b - s_a) / max(t_b - t_a, 1e-9),
            shot_steps=int(held.sum()), shot_held_steps=int((held[1:] & held[:-1]).sum()),
            gpu_peak_bytes=int(torch.cuda.max_memory_reserved()) if self.device.type == "cuda" else None,
        )
        with open(self.file("curve.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        for b in [b for b in self.pending if row["global_step"] >= b]:
            self.snapshot(tr.policy, b, row["global_step"])
            self.pending.remove(b)
        if it % 50 == 0 or self.scale.num_envs < 16:
            self.log("%s iter %d step %d sps %.0f ent %.3f ev %.3f" % (self.name, it, row["global_step"], row["sps_recent"], row["entropy"], row["explained_variance"]))
        self.hooks("ppo", it)
        self.check_stop(lambda: tr.save(self.file("checkpoint.pt")))

    def snapshot(self, policy, nominal, step):
        sid = uuid.uuid4().hex
        rel = "%d-%s.pt" % (nominal, sid[:8])
        gap = jobs.save_snapshot(self.file("snapshots", rel), policy, self.network, self.ctx, snapshot_id=sid, step=step, nominal=nominal, device=self.device)
        progress.write_json(self.file("snapshots", "%d.json" % nominal), {"file": rel, "snapshot_id": sid, "step": step, "nominal": nominal, "train_device_gap": gap})
        self.log("%s: snapshot at %d (step %d), the training device's logits within %.3g of the CPU's" % (self.name, nominal, step, gap))

    def hooks(self, phase, at):
        """The smoke's forced failures."""
        key = "%s-%%s-%s-%d" % (self.name, phase, at)
        if self.ctx.fire(key % "die"):
            self.log("smoke hook: this trainer dies")
            os.kill(os.getpid(), getattr(signal, "SIGKILL", signal.SIGTERM))
        if self.ctx.fire(key % "kill-all"):
            self.log("smoke hook: everything is killed")
            me = psutil.Process()
            boss = psutil.Process(self.job["scheduler"][0])
            for p in [boss] + [p for p in boss.children(recursive=True) if p.pid != me.pid] + [me]:
                try:
                    p.kill()
                except psutil.Error:
                    pass
        if self.ctx.fire(key % "gpu-memory"):
            raise torch.OutOfMemoryError("smoke hook")


def held_out(policy, held, train, ctx):
    return kickstart.held_out(policy, held, kickstart.action_frequencies(train, ctx.mask), chunk=256, block=KICK["block"], parts=games.action_parts(ctx.config))


def append(path, *rows):
    with open(path, "a", encoding="utf-8") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)


def finite(policy):
    with torch.no_grad():
        return bool(torch.stack([p.isfinite().all() for p in policy.parameters()]).all())


def alive(pid, created):
    """Whether the process that had ``pid`` and started at ``created`` still runs."""
    try:
        p = psutil.Process(pid)
        return abs(p.create_time() - created) < 1.0 and p.status() != psutil.STATUS_ZOMBIE
    except psutil.Error:
        return False


def main(path):
    """`main.py --trainer <file>`: {"ctx": `context.Context`'s dict, "job": `Run`'s}."""
    with open(path, encoding="utf-8") as f:
        spec = json.load(f)
    ctx, job = context.Context(spec["ctx"]), spec["job"]
    rd = ctx.run_dir(job["name"])
    crash = open(os.path.join(rd, "faults.log"), "a", encoding="utf-8")  # noqa: SIM115  open for the process's life
    faulthandler.enable(file=crash, all_threads=True)
    log = context.logger(ctx.path("log.txt"))
    if ctx.scale.trainer_threads:
        torch.set_num_threads(ctx.scale.trainer_threads)
    if job["gpu_cap_gb"] and ctx.d["device"] == "cuda":
        # Past this the allocator raises instead of spilling into shared memory, which on Windows
        # would only show as both runs crawling.
        total = torch.cuda.mem_get_info()[1]
        torch.cuda.set_per_process_memory_fraction(min(1.0, job["gpu_cap_gb"] * 1e9 / total))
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
    if job["phase1_only"]:
        return 0
    progress.write_json(os.path.join(rd, "done.json"), {"iteration": run.tr.iteration, "step": run.tr.global_step, "kernels": {"deterministic": torch.are_deterministic_algorithms_enabled(), "cudnn_benchmark": torch.backends.cudnn.benchmark}, "checkpoint_sha256": progress.sha256(os.path.join(rd, "checkpoint.pt"))})
    log("%s: done at step %d" % (job["name"], run.tr.global_step))
    return 0
