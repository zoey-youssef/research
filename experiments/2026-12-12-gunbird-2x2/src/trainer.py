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
        nominal = settings.phase1_steps(scale, job["cell"])
        self.rollouts, self.pre_steps, self.updates = scale.pretraining(nominal if job["pretrain_steps"] is None else job["pretrain_steps"])
        self.phase1_end = nominal if job["pretrain_steps"] is None else self.pre_steps
        """Where the pull starts to fade, and the nominal step of phase 1's snapshot."""
        self.last_iteration = -(-self.stop_steps // scale.batch)


class Run:
    """``job``: {"name", "cell", "seed", "throwaway" (no snapshots), "phase1_only" (leave after phase 1),
    "stop_steps" and
    "pretrain_steps" (None: the cell's), "gpu_cap_gb", "beside" (the throwaway runs, this one
    included, that start PPO together), "scheduler": [pid, create time]}."""

    def __init__(self, ctx, job, log):
        self.ctx, self.job, self.log = ctx, job, log
        self.name, self.seed = job["name"], job["seed"]
        cell = settings.CELLS[job["cell"]]
        self.network, self.kick = settings.network(job["cell"], ctx.d["lstm_norm"]), cell["kick"]
        self.rd, self.scale, self.length = ctx.run_dir(job["name"]), ctx.scale, _Scale(ctx.scale, job)
        self.device = devices.resolve(ctx.d["device"])
        self.ppo = settings.ppo_config(self.scale, self.network)
        self.phase1_rate = settings.phase1_rate(self.ppo, job["cell"])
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
            teachers = [Teacher(teacher, LinearDecay(KICK["weight"], self.length.phase1_end, self.scale.fade_end), KICK["temperature"], {0: 0})]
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
        """(training steps, the steps that pick, the steps that judge, what the filter left) of the
        recordings."""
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
        held = {k: [e for e in entries if e["id"].endswith(end)] for k, end in d["held_out"].items()}
        if sorted(len(v) for v in held.values()) != [1, 1] or held["pick"] == held["judge"]:
            raise ValueError("the recordings ending in %s aren't two" % (d["held_out"],))
        make = lambda es: kickstart.Steps(demoset, es, chosen, frame_stack=self.frame_stack, device=self.device)  # noqa: E731
        valid = 0
        for e in entries:
            with demoset.open(e) as demo:
                valid += int(demo["valid"].sum())
        counts = {"valid": valid, "learned": int(sum(s["learn"].sum() for s in chosen.values())), "with_return": int(sum((s["learn"] & s["known"]).sum() for s in chosen.values()))}
        return make([e for e in entries if e not in held["pick"] + held["judge"]]), make(held["pick"]), make(held["judge"]), counts

    def imitate(self, policy):
        """Phase 1: trains ``policy`` on the recordings and a blind control beside it, judges them,
        then writes the frozen copy ``teacher.pt``, its snapshot, and ``phase1.json``, whose presence
        says phase 1 is over."""
        train, pick, judge, counts = self.demo_steps()
        self.log("%s: phase 1 on %d of %d recorded steps" % (self.name, counts["learned"], counts["valid"]))
        t0 = time.time()
        result = {"length": {"steps": self.length.pre_steps, "learning_rate": self.phase1_rate}, "recorded": counts, "learned_share": float(train.learn_np.mean()), "picked": self.learn(policy, train, pick)}
        if not self.job["throwaway"]:
            entry.seed_all(self.seed)  # the control starts from the same weights
            blind = self.new_policy()
            frame = train.obs[0].clone()
            result["blind_picked"] = self.learn(blind, train.blind(frame), pick.blind(frame), "blind")
            result.update(judged(policy, blind, train, judge, judge.blind(frame), self.ctx))
            if self.ctx.fire("%s-broken" % self.name):
                result["passed"] = False
            h, b = result["held_out"], result["against_blind"]
            self.log("%s: phase 1 done in %.0f s; the network of update %d beats the best constant guess by %.3f (cross-entropy %.3f), the blind control does by %.3f; the network's lead over it is %.3f (95%% interval %.3f to %.3f); the critic's squared error is %s, a constant's %s: %s" % (
                self.name, time.time() - t0, result["picked"]["update"], h["ce_constant"] - h["ce"], h["ce"], h["ce_constant"] - result["blind"]["ce"], b["margin"], *b["interval"], h["value_error"], h["value_error_constant"], "passed" if result["passed"] else "PHASE 1 FAILED"))
        resume.save_ckpt(self.file("teacher.pt"), {"policy": model.cpu_state(policy)})
        if not self.job["throwaway"]:
            self.snapshot(policy, self.length.phase1_end, self.length.pre_steps)
        progress.write_json(self.file("phase1.json"), dict(result, seconds=time.time() - t0))
        del train, pick, judge
        gc.collect()
        if self.device.type == "cuda":
            torch.cuda.empty_cache()

    def learn(self, policy, train, pick, kind="phase1"):
        """Trains ``policy`` on ``train`` and leaves it at the update that predicts ``pick`` best,
        whose `held_out` it returns. Goes on from its files when there are any; the blind
        control's (``kind`` "blind") have names of their own."""
        mark = "" if kind == "phase1" else kind + "-"
        log_path, ckpt, best_path, seen_path = (self.file(mark + f) for f in ("imitation.jsonl", "imitation.pt", "best.pt", "held-out.jsonl"))
        rows = []
        im = kickstart.Imitation(policy, train, settings.imitation_config(self.scale, self.ppo), updates=self.length.updates, learning_rate=functools.partial(settings.learning_rate, self.scale, self.phase1_rate), seed=self.seed, log=rows.append)
        if os.path.exists(ckpt):
            im.load(ckpt)
        truncate_jsonl(log_path, "update", im.update)
        self.log("%s: %s %s at update %d of %d" % (self.name, "phase 1" if kind == "phase1" else "its blind control", "goes on" if im.update else "starts", im.update, im.updates))
        truncate_jsonl(seen_path, "update", im.update)
        look = functools.partial(held_out, policy, pick, train, self.ctx)
        best = resume.load_ckpt(best_path) if os.path.exists(best_path) else None
        if not progress.read_jsonl(seen_path):
            append(seen_path, {"update": 0, **look()})
        while not im.done:
            row = im.step()
            if not (math.isfinite(row["ce"]) and math.isfinite(row["v_loss"])):
                raise NonFinite("phase 1's losses are %r at update %d" % (row, im.update))
            self.hooks(kind, im.update)
            if im.update % self.scale.imitation_save_every == 0 or im.done:
                if not finite(policy):
                    raise NonFinite("a weight in phase 1, at update %d" % im.update)
                now = {"update": im.update, **look()}
                append(seen_path, now)
                if best is None or now["ce"] < best["held_out"]["ce"]:
                    best = {"policy": model.cpu_state(policy), "held_out": now}
                    resume.save_ckpt(best_path, best)
                append(log_path, *rows)
                rows.clear()
                im.save(ckpt)
                self.check_stop(lambda: None)
        policy.load_state_dict(best["policy"])
        return best["held_out"]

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
    mean_return = float(train.returns[train.learn & train.known].cpu().double().mean())
    return kickstart.held_out(policy, held, kickstart.action_frequencies(train, ctx.mask), chunk=256, block=KICK["block"], parts=games.action_parts(ctx.config), mean_return=mean_return)


def judged(policy, blind, train, judge, blind_judge, ctx):
    """Phase 1's check (plan.md, "Plan changes"), on the recording nothing was picked on: the
    network must beat the best constant guess there, by more than the blind control does, and its
    lead over the control must be clear (the 95% interval's lower end above 0)."""
    ours, theirs = held_out(policy, judge, train, ctx), held_out(blind, blind_judge, train, ctx)
    lead = kickstart.against_blind(policy, judge, blind, blind_judge, chunk=256, block=KICK["block"])
    slack = ctx.d["phase1_slack"]
    passed = ours["ce_constant"] - ours["ce"] + slack > 0 and lead["margin"] + slack > 0 and lead["interval"][0] + slack > 0
    return {"passed": passed, "held_out": ours, "blind": theirs, "against_blind": lead}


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
