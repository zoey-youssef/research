"""One run, in a process of its own (`main.py --trainer`), that goes on from the checkpoint and the logs which the scheduler brought. It talks to the scheduler through files: checkpoints, logs
and snapshots out, a ``stop`` file in. Started again, it goes on from its last checkpoint. From 2026-12-22-boss-practice's trainer.py.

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
from gthrl.train_atari import truncate_jsonl
from gthrl.turns import Turns, gpu_path
from gthrun import entry, memguard, resume

from . import context, env, jobs, learner, model, progress, rules, settings, starts


class Stopped(Exception):
    pass


class NonFinite(Exception):
    pass


class Early(Exception):
    """The check at 4M ended the run (plan.md, "The check at 4M"). It is saved, and its snapshot is graded all the same."""


class Run:
    """``job``: {"name", "arm", "pair", "gpu_cap_gb", "scheduler": [pid, create time]}."""

    def __init__(self, ctx, job, log):
        self.ctx, self.job, self.log = ctx, job, log
        self.name, self.scale, self.rd = job["name"], ctx.scale, ctx.run_dir(job["name"])
        self.device = devices.resolve(ctx.d["device"])
        self.points, self.arm = starts.Set(ctx.d["starts"]), settings.ARMS[job["arm"]]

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
        bomb = torch.as_tensor(ctx.bomb, device=self.device)
        if self.arm.bomb:
            press_less(policy, bomb, ctx.d["bomb_shift"][agent])
        self.policy_was = model.digest(learner.policy_state(policy.state_dict()))
        progress.write_json(self.file("start.json"), {"agent": agent, "sha256": sha, "policy": self.policy_was, "bomb_shift": ctx.d["bomb_shift"][agent] if self.arm.bomb else 0.0})
        entry.seed_all(seed)
        # What was logged past the checkpoint is trained again, so the windows are taken from before it.
        ckpt = self.file("checkpoint.pt")
        at = resume.load_ckpt(ckpt) if os.path.exists(ckpt) else {"iteration": 0, "global_step": 0}
        dropped = truncate_jsonl(self.file("curve.jsonl"), "iteration", at["iteration"]) + truncate_jsonl(self.file("episodes.jsonl"), "global_step", at["global_step"])
        self.windows, self.levels = starts.Windows(self.points, sc.window_games, whole=self.arm.whole), None
        before = progress.read_jsonl(self.file("episodes.jsonl"))
        self.alarms = sum(bool(e["terms"].get("stray_kill")) for e in before)
        self.move(before, at["global_step"])
        envs = env.training_groups(ctx.spec, sc, (ctx.d["starts"], self.file("level.json")))
        try:
            turns = Turns(gpu_path(self.device) if self.device.type != "cpu" else ctx.path("turns"), max_turn_s=settings.MAX_TURN_S, log=self.log)
            pull = LinearDecay(settings.PULL, sc.critic_steps, sc.pull_end)
            tr = self.tr = learner.Learner(
                envs, policy, settings.ppo_config(sc), critic_steps=sc.critic_steps, hold_from=sc.hold_from, bomb=ctx.bomb if self.arm.bomb else None, device=self.device, game_of_env=[0] * sc.num_envs, teachers=[Teacher(teacher, pull, 1.0, {0: 0})],
                total_steps=sc.schedule_steps, seed=seed, log=self.on_iteration, turns=turns, conv_tf32=False, encoder_kernels=settings.kernels(self.device.type),
                about={"experiment": "2026-12-24-boss-longer", "run": self.name, "arm": self.job["arm"], "agent": settings.agent_of(self.job["pair"]), "stops_at": sc.stop_steps},
            )
            if os.path.exists(ckpt):
                tr.load(ckpt)
                progress.append(self.file("resumes.jsonl"), {"iteration": tr.iteration, "levels": self.levels})
            rows = progress.read_jsonl(self.file("curve.jsonl"))
            self.wall0 = rows[-1]["wall_s"] if rows else 0.0
            self.log("%s: %s at iteration %d, step %d, windows at %s (dropped %d log lines past it)" % (self.name, "resumes" if tr.iteration else "starts", tr.iteration, tr.global_step, list(self.levels.values()), dropped))
            self.shot, self.bomb = torch.as_tensor(ctx.shot, device=self.device), bomb
            self.t0 = time.time()
            self.recent = [(self.t0, tr.global_step)]
            if self.stopped_early() is None:
                try:
                    tr.train(until_step=sc.stop_steps, checkpoint_path=ckpt, checkpoint_every=sc.checkpoint_every)
                except Early as e:
                    self.log("%s: stopped by the check, at %d steps: %s" % (self.name, tr.global_step, e))
            self.snapshot(tr.policy, tr.global_step, settings.END)
        finally:
            envs.close()

    def stopped_early(self):
        path = self.file("early.json")
        found = progress.read_json(path) if os.path.exists(path) else {}
        return found.get("why") if found.get("stops") else None

    def mark(self, step):
        """A snapshot at the first iteration past each of the scale's marks. The run is saved right after it, so a resume never takes one twice; the
        random numbers of its spare network, made on the CPU, aren't taken from the training."""
        for name, at in self.scale.marks:
            if step - self.scale.batch < at <= step:
                state = torch.get_rng_state()
                self.snapshot(self.tr.policy, step, name)
                torch.set_rng_state(state)
                self.tr.save(self.file("checkpoint.pt"))

    def answer(self):
        """The Mac's answer to the check: how many of its games the snapshot `settings.LOOK_AT` brought to the last form, or None while there is none."""
        path, side = self.file("look.json"), context.sidecar(self.rd, settings.LOOK_AT)
        if side is None or not os.path.exists(path):
            return None
        try:
            found = progress.read_json(path)
        except (OSError, ValueError):  # still being copied
            return None
        if found["snapshot_id"] != side["snapshot_id"] or found["games"] != len(settings.REACH_PARTS) * self.scale.reach_each:
            if self.tr.iteration % 50 == 0 or self.scale.num_envs < 16:
                self.log("%s: ALARM: look.json isn't about the snapshot %s, or not all its games" % (self.name, settings.LOOK_AT))
            return None
        return found["reached"]

    def look(self, step):
        """plan.md, "The check at 4M": once, for the second pair's run, whenever the Mac's answer comes. What it says is kept in ``early.json``, also where it doesn't stop the run."""
        path = self.file("early.json")
        if self.job["pair"] == 1 or os.path.exists(path):
            return
        if self.ctx.hooks.get(self.name + "-look") and context.sidecar(self.rd, settings.LOOK_AT) is not None:  # the smoke's Mac
            progress.write_json(self.file("look.json"), {"snapshot_id": context.sidecar(self.rd, settings.LOOK_AT)["snapshot_id"], "reached": 0, "games": len(settings.REACH_PARTS) * self.scale.reach_each})
        reached = self.answer()
        if reached is None:
            return
        why = rules.look(reached)
        if why:  # saved first: a run that is killed in between looks again
            self.tr.save(self.file("checkpoint.pt"))
        progress.write_json(path, {"step": step, "reached": reached, "why": why, "stops": bool(why)})
        self.log("%s: the check: %d games reached the last form: %s" % (self.name, reached, why or "goes on"))
        if why:
            raise Early(why)

    def move(self, episodes, step):
        """Moves the windows by the games that ended, and releases them once ``step`` is past the critic's first steps; the
        environments read both when a game starts."""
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
        now, episodes = time.time(), row.pop("episodes")
        progress.append(self.file("episodes.jsonl"), *({"global_step": row["global_step"], **e, "game_name": self.ctx.spec.game} for e in episodes))
        self.recent = (self.recent + [(now, row["global_step"])])[-20:]
        (t_a, s_a), (t_b, s_b) = self.recent[0], self.recent[-1]
        held, pressed = self.shot[tr.actions], self.bomb[tr.actions]
        row.update(
            t=now, wall_s=self.wall0 + now - self.t0, sps_recent=(s_b - s_a) / max(t_b - t_a, 1e-9), critic_only=tr.critic_only, levels=list(self.levels.values()), shot_share=float(held.float().mean()), bomb_share=float(pressed.float().mean()),
            gpu_peak_bytes=int(torch.cuda.max_memory_reserved()) if self.device.type == "cuda" else None,
        )
        stray = [e for e in episodes if e["terms"].get("stray_kill")]
        self.alarms += len(stray)
        row["alarms"] = self.alarms
        progress.append(self.file("curve.jsonl"), row)
        self.move(episodes, row["global_step"])
        if stray:
            self.log("%s: ALARM: a kill's points with no boss up in %d games at iteration %d: stage %s, late %s" % (self.name, len(stray), it, [e["stage"] for e in stray], [e["terms"]["late"] for e in stray]))
        if it % 50 == 0 or self.scale.num_envs < 16:
            self.log("%s iter %d step %d sps %.0f ent %.3f ev %.3f bomb %.3f windows %s" % (self.name, it, row["global_step"], row["sps_recent"], row["entropy"], row["explained_variance"], row["bomb_share"], list(self.levels.values())))
        self.mark(row["global_step"])
        self.look(row["global_step"])
        self.hooks(it)
        self.check_stop()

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
            raise Stopped(why)

    def hooks(self, at):
        """The shake-down's kill, and the smoke's forced failures."""
        kill = getattr(signal, "SIGKILL", signal.SIGTERM)
        if at == self.scale.kill_at and [self.job["arm"], self.job["pair"]] == list(self.ctx.runs[0]) and not os.path.exists(self.file("killed")):
            open(self.file("killed"), "w").close()
            self.log("%s: killed at iteration %d, to be resumed" % (self.name, at))
            os.kill(os.getpid(), kill)
        if self.ctx.fire("%s-die-%d" % (self.name, at)):
            os.kill(os.getpid(), kill)
        if self.ctx.fire("%s-kill-all-%d" % (self.name, at)):
            boss = psutil.Process(self.job["scheduler"][0])
            for p in [boss] + [p for p in boss.children(recursive=True) if p.pid != os.getpid()] + [psutil.Process()]:
                try:
                    p.kill()
                except psutil.Error:
                    pass
        if self.ctx.fire("%s-gpu-memory-%d" % (self.name, at)):
            raise torch.OutOfMemoryError("smoke hook")


def press_less(policy, bomb, by):
    """Adds ``by`` to the score of every action with the bomb, in every state. What is chosen beside the bomb stays as it was."""
    with torch.no_grad():
        policy.actors[0].bias += by * bomb.to(policy.actors[0].bias.dtype)


def finite(policy):
    with torch.no_grad():
        return bool(torch.stack([p.isfinite().all() for p in policy.parameters()]).all())


def alive(pid, created):
    try:
        p = psutil.Process(pid)
        return abs(p.create_time() - created) < 1.0 and p.status() != psutil.STATUS_ZOMBIE
    except psutil.Error:
        return False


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
    progress.write_json(os.path.join(rd, "done.json"), {"iteration": run.tr.iteration, "step": run.tr.global_step, "windows": run.windows.state(), "stopped_early": run.stopped_early(), "checkpoint_sha256": progress.sha256(os.path.join(rd, "checkpoint.pt"))})
    log("%s: done at step %d" % (job["name"], run.tr.global_step))
    return 0
