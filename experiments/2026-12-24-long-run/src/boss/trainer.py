"""One run, in a process of its own (`main.py --trainer`), from a starting agent. It talks to the scheduler through files: checkpoints, logs
and snapshots out, a ``stop`` file in. Started again, it goes on from its last checkpoint. From 2026-12-24-boss-longer's trainer.py.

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
from gthrl.ppo import LinearDecay, Teacher
from gthrl.turns import Turns, gpu_path
from gthrun import entry, memguard, resume

from . import context, control, env, jobs, learner, model, progress, settings, starts, tail
from .alone import alive
from .tail import cut

LEFT = "left.json"
"""The iteration at which a trainer last saved and left."""


class Stopped(Exception):
    pass


class NonFinite(Exception):
    pass


class Run:
    """``job``: {"name", "pair", "gpu_cap_gb", "scheduler": [pid, create time]}. A step here is one of the policy's training, unless it is called global."""

    def __init__(self, ctx, job, log):
        self.ctx, self.job, self.log = ctx, job, log
        self.name, self.scale, self.rd = job["name"], ctx.scale, ctx.run_dir(job["name"])
        self.device, self.points = devices.resolve(ctx.d["device"]), starts.Set(ctx.d["starts"])

    def file(self, *p):
        return os.path.join(self.rd, *p)

    def new_policy(self):
        return model.make_policy(self.ctx.obs_hwc, self.ctx.mask, self.ctx.spec.game).to(self.device)

    def started_from(self):
        """The starting agent's weights, checked against the hash in the plan's settings: (the agent's name, that hash, its weights)."""
        agent = settings.agent_of(self.job["pair"])
        path = os.path.join(self.ctx.d["agents"], agent, "checkpoint.pt")
        got = progress.sha256(path)
        if got != self.ctx.d["agent_sha256"][agent]:
            raise ValueError("%s has SHA-256 %s, not the recorded %s" % (path, got, self.ctx.d["agent_sha256"][agent]))
        return agent, got, resume.load_ckpt(path)["policy"]

    def go(self):
        seed, sc, ctx = self.job["pair"], self.scale, self.ctx
        entry.seed_all(seed)
        teacher, policy = self.new_policy(), self.new_policy()
        agent, sha, state = self.started_from()
        teacher.load_state_dict(state)
        policy.load_state_dict(state)
        self.policy_was = model.digest(learner.policy_state(policy.state_dict()))
        progress.write_json(self.file("start.json"), {"agent": agent, "sha256": sha, "policy": self.policy_was})
        entry.seed_all(seed)
        # What was logged past the checkpoint is trained again.
        ckpt = self.file("checkpoint.pt")
        at = resume.load_ckpt(ckpt) if os.path.exists(ckpt) else {"iteration": 0, "global_step": 0}
        reached = (tail.last_rows(self.file("curve.jsonl"), 1) or [{"iteration": 0}])[0]["iteration"]
        for name, key in (("curve", "iteration"), ("feed", "iteration"), ("episodes", "global_step"), ("times", "iteration"), ("details", "iteration")):
            cut(self.file(name + ".jsonl"), key, at[key])
        rows = tail.last_rows(self.file("curve.jsonl"), sc.feed_every)
        if at["iteration"] and (not rows or rows[-1]["iteration"] != at["iteration"]):
            raise RuntimeError("the curve ends at iteration %s and the checkpoint is from %d" % (rows and rows[-1]["iteration"], at["iteration"]))
        self.windows, self.levels = starts.Windows(self.points, sc.window_games, whole=True), None
        self.move([], at["global_step"])
        self.alarms, self.wall0 = (rows[-1]["alarms"], rows[-1]["wall_s"]) if rows else (0, 0.0)
        self.summing = [x for x in rows if x["iteration"] > at["iteration"] - at["iteration"] % sc.feed_every]
        self.games = [e for e in tail.last_rows(self.file("episodes.jsonl"), 4096) if self.summing and e["global_step"] >= self.summing[0]["global_step"]] if rows else []
        envs = env.training_groups(ctx.spec, sc, (ctx.d["starts"], self.file("level.json")))
        try:
            turns = Turns(gpu_path(self.device) if self.device.type != "cpu" else ctx.path("turns"), max_turn_s=settings.MAX_TURN_S, log=self.log)
            pull = LinearDecay(settings.PULL, sc.critic_steps, sc.critic_steps + sc.pull_end)
            tr = self.tr = learner.Learner(
                envs, policy, settings.ppo_config(sc), critic_steps=sc.critic_steps, rate=settings.RATE, entropy=settings.ENTROPY, length=sc.length, warm=settings.WARM, norms_every=sc.norms_every, bomb=ctx.bomb,
                late=[settings.late(i) for i in range(sc.num_envs)], device=self.device, game_of_env=[0] * sc.num_envs, teachers=[Teacher(teacher, pull, 1.0, {0: 0})],
                total_steps=settings.CEILING * sc.stop_steps, seed=seed, log=self.on_iteration, turns=turns, conv_tf32=False, encoder_kernels=settings.kernels(self.device.type),
                about={"experiment": "2026-12-24-long-run", "run": self.name, "agent": agent, "critic_steps": sc.critic_steps, "length": sc.length},
            )
            tr.save = self.noting(tr.save)
            cause = self.ended_by(at["iteration"], reached)
            if os.path.exists(ckpt):
                tr.load(ckpt)
                side = progress.read_json(self.file("checkpoint.json")) if os.path.exists(self.file("checkpoint.json")) else {}
                exact = side["state"] == self.state() if side.get("iteration") == tr.iteration else None  # None: killed between the two files
                progress.append(self.file("resumes.jsonl"), {"t": time.time(), "iteration": tr.iteration, "lost": reached - tr.iteration, "exact": exact, "cause": cause})
                if exact is False:
                    raise RuntimeError("the checkpoint of iteration %d doesn't load as what was saved" % tr.iteration)
            self.log("%s: %s at iteration %d, step %d (%d logged iterations past it are trained again)" % (self.name, "resumes" if tr.iteration else "starts", tr.iteration, tr.global_step - sc.critic_steps, reached - tr.iteration))
            self.shot, self.bomb = torch.as_tensor(ctx.shot, device=self.device), torch.as_tensor(ctx.bomb, device=self.device)
            self.t0 = time.time()
            self.recent = [(self.t0, tr.global_step)]
            tr.train(until_step=ctx.stop_steps, checkpoint_path=ckpt, checkpoint_every=sc.checkpoint_every)
        finally:
            envs.close()

    def state(self):
        """One hash of the weights, the optimizer and the random state."""
        tr = self.tr
        return model.digest_all([tr.policy.state_dict(), tr.optimizer.state_dict(), resume.rng_state(), devices.rng_state(self.device)])

    def noting(self, save):
        """``save``, which then says beside the checkpoint what is in it: the scheduler reads how far it is, and the next start compares what it loaded."""
        ckpt, side = self.file("checkpoint.pt"), self.file("checkpoint.json")

        def noted(path):
            save(path)
            if path == ckpt:
                progress.write_json(side, {"iteration": self.tr.iteration, "step": self.tr.global_step - self.scale.critic_steps, "state": self.state(), "t": time.time()})

        return noted

    def mark(self, step):
        """A snapshot at the first iteration past each of the scale's marks, and at a stage's last one the whole checkpoint is kept. The run is saved right after, so a resume never takes one twice; the
        random numbers of the snapshot's spare network, made on the CPU, aren't taken from the training."""
        for name, at in self.scale.marks:
            if step - self.scale.batch < at <= step:
                state = torch.get_rng_state()
                self.snapshot(self.tr.policy, step, name)
                torch.set_rng_state(state)
                self.tr.save(self.file("checkpoint.pt"))
                for stage, last in self.scale.stages:
                    if last == at:
                        os.makedirs(self.file("kept"), exist_ok=True)
                        self.tr.save(self.file("kept", stage + ".pt"))

    def move(self, episodes, step):
        """Counts the games that ended (no window moves: practice is over the whole fight), and says in the file that the environments read when a
        game starts whether the policy trains yet. ``step``: global."""
        for e in episodes:
            self.windows.add(e["terms"])
        released = step >= self.scale.critic_steps
        if self.windows.levels != self.levels or released != self.windows.released:
            if released:
                self.windows.release()
            self.levels = dict(self.windows.levels)
            progress.write_json(self.file("level.json"), self.windows.state())

    def on_iteration(self, row):
        tr, it = self.tr, row["iteration"]
        if self.ctx.fire("%s-nan-%d" % (self.name, it)):
            with torch.no_grad():
                next(iter(tr.policy.parameters())).view(-1)[0] = float("nan")
        bad = [k for k in row if (k in ("pg_loss", "v_loss", "entropy") or k.startswith("distill_kl")) and not math.isfinite(row[k])] + ([] if finite(tr.policy) else ["a weight"])
        if bad:  # before anything is logged or saved: the last checkpoint is still finite
            raise NonFinite("%s at iteration %d, step %d" % (", ".join(bad), it, row["global_step"]))
        if tr.critic_only and model.digest(learner.policy_state(tr.policy.state_dict())) != self.policy_was:
            raise RuntimeError("the policy moved while only the critic trains, at iteration %d" % it)
        now, episodes, step = time.time(), row.pop("episodes"), row["global_step"] - self.scale.critic_steps
        episodes = [{"global_step": row["global_step"], **e, "game_name": self.ctx.spec.game} for e in episodes]
        progress.append(self.file("episodes.jsonl"), *episodes)
        self.recent = (self.recent + [(now, row["global_step"])])[-20:]
        (t_a, s_a), (t_b, s_b) = self.recent[0], self.recent[-1]
        held, pressed, counts = self.shot[tr.actions], self.bomb[tr.actions], torch.bincount(tr.actions.reshape(-1).long(), minlength=len(self.shot))
        stray = [e for e in episodes if e["terms"].get("stray_kill")]
        self.alarms += len(stray)
        row.update(
            step=step, t=now, wall_s=self.wall0 + now - self.t0, sps_recent=(s_b - s_a) / max(t_b - t_a, 1e-9), critic_only=tr.critic_only, shot_share=float(held.float().mean()), bomb_share=float(pressed.float().mean()), commonest_action=float(counts.max() / counts.sum()),
            gpu_peak_bytes=int(torch.cuda.max_memory_reserved()) if self.device.type == "cuda" else None, alarms=self.alarms,
        )
        progress.append(self.file("curve.jsonl"), row)
        self.feed(row, episodes)
        self.move(episodes, row["global_step"])
        if stray:
            self.log("%s: ALARM: a kill's points with no boss up in %d games at iteration %d: stage %s, late %s" % (self.name, len(stray), it, [e["stage"] for e in stray], [e["terms"]["late"] for e in stray]))
        if it % 50 == 0 or self.scale.num_envs < 16:
            self.log("%s iter %d step %d sps %.0f lr %.3g ent %.3f ev %.3f bomb %.3f" % (self.name, it, step, row["sps_recent"], row["lr"], row["entropy"], row["explained_variance"], row["bomb_share"]))
        self.mark(step)
        self.hooks(it)
        self.check_stop()

    def feed(self, row, episodes):
        """A line of ``feed.jsonl`` every `Scale.feed_every` iterations: small enough to be copied whole every ten minutes."""
        self.summing, self.games = self.summing + [row], self.games + episodes
        if row["iteration"] % self.scale.feed_every == 0:
            progress.append(self.file("feed.jsonl"), summed(self.summing, self.games))
            self.summing, self.games = [], []

    def snapshot(self, policy, step, nominal):
        sid = uuid.uuid4().hex
        rel = "%s-%s.pt" % (nominal, sid[:8])
        gap = jobs.save_snapshot(self.file("snapshots", rel), policy, self.ctx, snapshot_id=sid, step=step, nominal=nominal, device=self.device)
        progress.write_json(self.file("snapshots", "%s.json" % nominal), {"file": rel, "snapshot_id": sid, "step": step, "nominal": nominal, "train_device_gap": gap, "windows": self.windows.state()})
        self.log("%s: snapshot %s at step %d, the training device's logits within %.3g of the CPU's" % (self.name, nominal, step, gap))

    def check_stop(self):
        """Saves and leaves when asked to, or when the scheduler is gone."""
        why = "asked to stop" if os.path.exists(self.file("stop")) else None if alive(*self.job["scheduler"]) else "the scheduler is gone"
        if why:
            self.tr.save(self.file("checkpoint.pt"))
            progress.write_json(self.file(LEFT), {"iteration": self.tr.iteration, "why": why})
            raise Stopped(why)

    def ended_by(self, saved, reached):
        """What ended the start before this one, for the trial's mark: "pause" when it was asked to leave, whether or not it managed to save; "left" when it saved and left by itself, as when
        its scheduler was gone; "kill" for every other end. The note of a clean leave is taken away here, so it never speaks for a later start."""
        path, left = self.file(LEFT), None
        if os.path.exists(path):
            left = progress.read_json(path)["iteration"]
            os.remove(path)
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
        if self.ctx.fire("%s-gpu-memory-%d" % (self.name, at)):
            raise torch.OutOfMemoryError("smoke hook")


MEANS = (
    "lr", "ent_coef", "entropy", "entropy_bomb", "entropy_move_shot", "explained_variance", "v_loss", "pg_loss", "approx_kl", "clipfrac", "grad_norm", "grad_norm_max", "grad_clipped", "grad_both", "grad_policy", "grad_critic",
    "value_off", "value_off_clear", "adv_mean", "adv_std", "distill_weight_0", "pull_share", "shot_share", "bomb_share", "commonest_action", "rollout_s", "update_s", "turn_wait_s",
)


def summed(rows, episodes):
    """Some iterations as one line: the means of `MEANS` over those that have them, and the sums of the critic's score, of the games' ends and of what their steps counted, the late games' apart."""
    last, out = rows[-1], {}
    for k in MEANS:
        xs = [x[k] for x in rows if x.get(k) is not None]
        out[k] = sum(xs) / len(xs) if xs else None
    games = {}
    for kind in ("full", "late"):
        mine, terms = [e for e in episodes if bool(e["terms"].get("late")) == (kind == "late")], {}
        for e in mine:
            for k, v in e["terms"].items():
                terms[k] = terms.get(k, 0) + v
        games[kind] = {"games": len(mine), "return": sum(e["return"] for e in mine), "length": sum(e["length"] for e in mine), "score": sum(e["score"] or 0 for e in mine), "terms": {k: v for k, v in terms.items() if not k.startswith("late")}}
    return {
        "iteration": last["iteration"], "of": len(rows), "step": last["step"], "t": last["t"], "wall_s": last["wall_s"], "sps": last["sps_recent"], "critic_only": last["critic_only"], "gpu_peak_bytes": last["gpu_peak_bytes"], "alarms": last["alarms"], **out, "games": games,
        "truth": {k: [sum(x) for x in zip(*(r["truth"][k] for r in rows))] for k in ("full", "late")},
    }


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
    progress.write_json(os.path.join(rd, "done.json"), {"iteration": run.tr.iteration, "step": run.tr.global_step, "windows": run.windows.state(), "checkpoint_sha256": progress.sha256(os.path.join(rd, "checkpoint.pt"))})
    log("%s: done at step %d" % (job["name"], run.tr.global_step))
    return 0
