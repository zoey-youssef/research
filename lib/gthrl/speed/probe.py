"""The measuring inside a trainer process (`profile_run`): `install` makes the experiment's trainer
build a `ProbedTrainer`, which is `gthrl.overlap.OverlapTrainer` with its methods wrapped and
nothing in them changed, so what is measured is the code that trains.

A job's ``probe`` is {"phases": [...], "seconds": {phase: s}}. The parent starts phase k by making
the file ``phase-<k>``, so that every run beside this one is in the same phase; the trainer takes it
up at its next iteration, and answers with ``phase-<k>.json`` when it has its result. The phases:

- ``plain``: nothing is slowed down. Records each iteration's times, each thread's CPU time, and how
  the environments and the main thread wait for each other (`envclock`).
- ``cprofile``: whole iterations under cProfile. Python calls look dearer than they are.
- ``trace``: whole iterations under torch.profiler, with the spans `analysis` reads.
- ``memory``: one minibatch with the CUDA allocator's history on, and what autograd saves in it.
- ``end``: nothing; it ends a ``plain`` before it.
"""

from __future__ import annotations

import cProfile
import io
import json
import os
import pstats
import sys
import threading
import time

import numpy as np
import psutil
import torch
from gthrl.overlap import OverlapTrainer
from gthrl.turns import Turns, gpu_path
from gthrun import memguard
from gthrun.jsonio import save_json

from . import analysis, envclock


def _mark_backward(device):
    """An allocation of its own in the history (`analysis.BACKWARD_MARK`)."""
    return torch.empty(1, device=device)


class Probe:
    def __init__(self, rd, conf, milestones):
        self.rd, self.phases, self.seconds, self.milestones = rd, conf["phases"], conf["seconds"], milestones
        self.update_share, self.turns, self.conv_tf32, self.encoder_kernels = conf["update_share"], conf["turns"], conf["conv_tf32"], conf["encoder_kernels"]
        self.k, self.phase, self.tracing, self.profile, self.trace = -1, None, False, None, None
        self.rows = open(os.path.join(rd, "iterations.jsonl"), "a", encoding="utf-8", newline="\n")  # noqa: SIM115  open for the process's life
        self.me = psutil.Process()
        self.groups = []
        """Per group of environments: {"envs": their clock files, "n": steps sent, "times": (step, sent,
        asked, got) of the plain phase}."""

    # Phases.

    def begin_iteration(self):
        while self.phase in (None, "plain") and self.k + 1 < len(self.phases) and os.path.exists(os.path.join(self.rd, "phase-%d" % (self.k + 1))):
            if self.phase == "plain":
                self.done(self.plain_end())
            self.k += 1
            self.phase, self.t0 = self.phases[self.k], time.time()
            getattr(self, "begin_" + self.phase)()

    def done(self, result):
        save_json(os.path.join(self.rd, "phase-%d.json" % self.k), {"phase": self.phase, "start": self.t0, "end": time.time(), **result})
        self.phase = None

    def over(self):
        return time.time() - self.t0 >= self.seconds[self.phase]

    def end_iteration(self, tr, row):
        if self.phase == "plain":
            row["threads_cpu_s"] = self.threads()
            self.rows.write(json.dumps(row) + "\n")
            self.rows.flush()
        elif self.phase == "cprofile" and self.over():
            self.profile.disable()
            self.done(self.cprofile_result())
        elif self.phase == "trace" and self.over():
            self.trace.stop()
            self.tracing = False
            self.trace.export_chrome_trace(os.path.join(self.rd, "trace.json"))
            averages, by = self.trace.key_averages(), "self_device_time_total" if tr.device.type == "cuda" else "self_cpu_time_total"
            with open(os.path.join(self.rd, "operators.txt"), "w", encoding="utf-8", newline="\n") as f:
                for key in dict.fromkeys((by, "self_cpu_time_total")):
                    f.write(averages.table(sort_by=key, row_limit=40, max_name_column_width=70) + "\n")
            self.trace = None
            self.done({})

    def begin_plain(self):
        self.threads0, self.cpu0 = self.threads(), time.perf_counter()
        for g in self.groups:
            g["times"].clear()

    def threads(self):
        """{thread id: CPU seconds}."""
        try:
            return {t.id: t.user_time + t.system_time for t in self.me.threads()}
        except psutil.Error:
            return {}

    def plain_end(self):
        now, wall = self.threads(), time.perf_counter() - self.cpu0
        names = {t.native_id: t.name for t in threading.enumerate()}
        # psutil numbers macOS's threads itself, so only elsewhere do the ids match Python's.
        used = [{"thread": names.get(i, "native %d" % i) if sys.platform != "darwin" else "thread %d" % i, "cpu_share": (s - self.threads0.get(i, 0.0)) / wall} for i, s in now.items()]
        gpu = None
        if torch.cuda.is_initialized():
            stats = torch.cuda.memory_stats()
            gpu = {"allocated_peak": stats["allocated_bytes.all.peak"], "reserved_peak": stats["reserved_bytes.all.peak"]}
        return {"gpu": gpu, "threads": sorted(used, key=lambda t: -t["cpu_share"]), "n_threads": len(now), "private_bytes": memguard.private_bytes(self.me), "private_milestones": self.milestones, "groups": [self.group_result(g) for g in self.groups]}

    def group_result(self, g):
        t = np.array(g["times"][-envclock.ROWS // 2:])
        first, last = int(t[0, 0]), int(t[-1, 0]) + 1
        if len(t) != last - first:
            raise RuntimeError("a group's steps aren't consecutive: %d to %d in %d rows" % (first, last, len(t)))
        return envclock.group_report(envclock.read(self.rd, g["envs"], first, last), *t[:, 1:].T)

    def watch_group(self, group, first_env):
        """Notes when the main thread sends this group's actions, comes back for the results and has
        them."""
        g = {"envs": range(first_env, first_env + group.num_envs), "n": 0, "times": []}
        self.groups.append(g)
        send, wait = group.step_async, group.step_wait

        def step_async(actions):
            send(actions)
            g["sent"] = time.perf_counter()
            g["n"] += 1

        def step_wait(*a, **kw):
            asked = time.perf_counter()
            out = wait(*a, **kw)
            if self.phase == "plain":
                g["times"].append((g["n"] - 1, g["sent"], asked, time.perf_counter()))
            return out

        group.step_async, group.step_wait = step_async, step_wait

    def begin_cprofile(self):
        self.profile = cProfile.Profile()
        self.profile.enable()

    def cprofile_result(self):
        buf = io.StringIO()
        for order in ("tottime", "cumulative"):
            pstats.Stats(self.profile, stream=buf).sort_stats(order).print_stats(45)
        with open(os.path.join(self.rd, "cprofile.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write(buf.getvalue())
        return {}

    def begin_trace(self):
        acts = [torch.profiler.ProfilerActivity.CPU] + ([torch.profiler.ProfilerActivity.CUDA] if torch.cuda.is_available() else [])
        self.trace = torch.profiler.profile(activities=acts, record_shapes=False, with_stack=False, profile_memory=False)
        self.trace.start()
        self.tracing = True
        self.t0 = time.time()  # the first start sets the GPU's tracing up, which takes seconds

    def begin_memory(self):
        pass

    def begin_end(self):
        self.done({})

    # Spans.

    def wrap(self, owner, name, span):
        """Puts ``owner.name`` in a span while tracing; otherwise the call costs one test."""
        inner = getattr(owner, name)

        def call(*a, **kw):
            if not self.tracing:
                return inner(*a, **kw)
            with torch.profiler.record_function(analysis.PREFIX + (span() if callable(span) else span)):
                return inner(*a, **kw)

        setattr(owner, name, call)

    # The memory of one minibatch.

    def watch_memory(self, tr, minibatches):
        """`Trainer._minibatches`, its second minibatch measured: Adam's state exists and the
        one before has left what it leaves."""
        for i, mb in enumerate(minibatches):
            if i != 1:
                yield mb
                continue
            cuda = tr.device.type == "cuda"
            owners, saved = tensors(tr), {}
            own = {p.untyped_storage().data_ptr() for p in tr.policy.parameters()}

            def pack(t):
                storage = t.untyped_storage()
                if storage.data_ptr() not in own:  # noqa: B023  used before the next minibatch
                    saved[storage.data_ptr()] = (tuple(t.shape), str(t.dtype).replace("torch.", ""), storage.nbytes())  # noqa: B023
                return t

            if cuda:
                before = torch.cuda.memory._snapshot()
                initial = {b["address"]: b["size"] for s in before["segments"] for b in s["blocks"] if b["state"] == "active_allocated"}
                torch.cuda.memory._record_memory_history(enabled="all", context="all", stacks="python", max_entries=1_000_000)
            # Before any use: backward() is where the forward pass ends.
            backward = torch.Tensor.backward

            def marked(t, *a, **kw):
                if cuda:
                    _mark_backward(tr.device)
                return backward(t, *a, **kw)  # noqa: B023

            torch.Tensor.backward = marked
            try:
                with torch.autograd.graph.saved_tensors_hooks(pack, lambda t: t):
                    yield mb
            finally:
                torch.Tensor.backward = backward
                if cuda:
                    events = torch.cuda.memory._snapshot()["device_traces"][tr.device.index or 0]
                    torch.cuda.memory._record_memory_history(enabled=None)
            by_kind = {}
            for shape, dtype, size in saved.values():
                k = "%s %s" % (dtype, list(shape))
                by_kind[k] = by_kind.get(k, 0) + size
            self.memory = {"saved_bytes": sum(s for _, _, s in saved.values()), "saved": dict(sorted(by_kind.items(), key=lambda kv: -kv[1])), "held": held(tr)}
            if cuda:
                end = {a: n for a, n in tensors(tr).items() if n == "gradients"}
                events = [{"action": e["action"], "addr": e["addr"], "size": e["size"], "frames": e.get("frames", [])} for e in events]
                self.memory["peak"] = analysis.memory_report(initial, events, owners, end, {a: v[:2] for a, v in saved.items()})

    def memory_done(self, tr):
        out = self.memory
        if tr.device.type == "cuda":
            stats = torch.cuda.memory_stats()
            free, total = torch.cuda.mem_get_info()
            out["iteration"] = {
                "allocated_peak": stats["allocated_bytes.all.peak"], "reserved_peak": stats["reserved_bytes.all.peak"], "reserved": stats["reserved_bytes.all.current"],
                "device_used_by_all": total - free, "device_total": total,
            }
        self.done(out)


ROLLOUT = ("actions", "logprobs", "rewards", "dones", "values")


def named_tensors(tr):
    """(owner, tensor) of everything that lives from one minibatch to the next."""
    for p in tr.policy.parameters():
        yield "parameters", p
        if p.grad is not None:
            yield "gradients", p.grad
    for b in tr.policy.buffers():
        yield "parameters", b
    for s in tr.optimizer.state.values():
        for v in s.values():
            if torch.is_tensor(v):
                yield "optimizer", v
    for t in tr.teachers:
        for v in (*t.policy.parameters(), *t.policy.buffers()):
            yield "teacher network", v
    yield "rollout: frames", tr.obs
    for n in ROLLOUT:
        yield "rollout: the rest", getattr(tr, n)
    for v in (*tr.teacher_logits, *tr.teacher_valid, *tr.teacher_game, tr.game):
        yield "rollout: the rest", v
    for state in (tr.state, getattr(tr, "initial_state", None), *tr.teacher_state):
        for v in state or ():
            yield "acting: frame stacks and LSTM states", v
    for v in (*(s.buf for s in tr.g_stack), *tr.g_obs, *tr.g_done):
        yield "acting: frame stacks and LSTM states", v


def tensors(tr):
    """{storage address: owner} on the training device."""
    return {t.untyped_storage().data_ptr(): n for n, t in named_tensors(tr) if t.device.type == tr.device.type}


def held(tr):
    """{owner: bytes} of the tensors that live from one minibatch to the next."""
    out, seen = {}, set()
    for n, t in named_tensors(tr):
        s = t.untyped_storage()
        if t.device.type == tr.device.type and s.data_ptr() not in seen:
            seen.add(s.data_ptr())
            out[n] = out.get(n, 0) + s.nbytes()
    return out


def part_of(minibatches, k):
    """Each minibatch's first ``k``-th part; a recurrent policy's is whole environments, in time-major order.
    A minibatch too small to have such a part is refused."""
    for mb, envs in minibatches:
        if len(mb if envs is None else envs) < k:
            raise ValueError("no 1/%d of a minibatch of %d %s: --update-share needs larger ones" % (k, len(mb if envs is None else envs), "steps" if envs is None else "environments"))
        if k == 1:
            yield mb, envs
        elif envs is None:
            yield mb[: len(mb) // k], None
        else:
            yield mb.reshape(-1, len(envs))[:, : len(envs) // k].reshape(-1), envs[: len(envs) // k]


TURN_LIMIT_S = 60.0


def make_probed(probe):
    class ProbedTrainer(OverlapTrainer):
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            self.as_asked()
            self.part = "rollout"
            if probe.turns:
                self.turns = Turns(gpu_path(self.device) if probe.turns is True else probe.turns, max_turn_s=TURN_LIMIT_S, log=print)
            # On CUDA a group's step is replayed as recordings (gthrl.overlap): these two spans and "frame stack" are
            # then only in the recordings' first pass, and the replays' time is "act: the rest" and "finish: the rest".
            probe.wrap(self.acting, "draw", "policy forward")
            probe.wrap(self.policy, "act", "update: forward")
            for t in self.teaching:
                probe.wrap(t, "forward", "teacher forward")
            for name, span in (("_to_device", "frames to the GPU"), ("_upload", "frames to the GPU"), ("_send", "frames to the GPU"), ("_act", "act: the rest"), ("_finish", "finish: the rest")):
                probe.wrap(self, name, span)
            probe.wrap(self.optimizer, "step", "update: Adam")
            probe.wrap(self.optimizer, "zero_grad", "update: zero_grad")
            self.waited = 0.0

        def load(self, path):
            super().load(path)
            self.as_asked()  # a copied checkpoint is measured as asked, not as it was trained

        def as_asked(self):
            self.conv_tf32 = probe.conv_tf32
            if self.encoder_kernels != probe.encoder_kernels:
                self._use_kernels(probe.encoder_kernels)

        def _reset_envs(self):
            out = super()._reset_envs()
            for g, sl in zip(self.envs.groups, self.envs.slices):
                probe.watch_group(g, sl.start)
            for g, stack, readouts in zip(self.envs.groups, self.g_stack, self.readouts.parts):
                probe.wrap(g, "step_async", "send the actions")
                probe.wrap(g, "step_wait", "wait for the environments")
                probe.wrap(stack, "push", "frame stack")
                probe.wrap(readouts, "step", "readouts")
            return out

        def span(self, name):
            return torch.profiler.record_function(analysis.PREFIX + name)

        def _rollout(self):
            probe.begin_iteration()
            if probe.phase == "memory" and self.device.type == "cuda":
                torch.cuda.reset_peak_memory_stats()
            self.part, self.began = "rollout", time.perf_counter()
            if not probe.tracing:
                out = super()._rollout()
            else:
                self.whole = self.span("iteration")
                self.whole.__enter__()
                with self.span("rollout"):
                    out = super()._rollout()
            self.rolled = time.perf_counter()
            return out

        def _update(self, *a):
            self.part = "update"
            if not probe.tracing:
                out = super()._update(*a)
            else:
                backward, clip = torch.Tensor.backward, torch.nn.utils.clip_grad_norm_
                probe.wrap(torch.Tensor, "backward", analysis.BACKWARD)
                probe.wrap(torch.nn.utils, "clip_grad_norm_", "update: clip the gradients")
                try:
                    with self.span("update"):
                        out = super()._update(*a)
                finally:
                    torch.Tensor.backward, torch.nn.utils.clip_grad_norm_ = backward, clip
                self.whole.__exit__(None, None, None)
            end = time.perf_counter()
            row = {"t": time.time(), "iteration": self.iteration, "global_step": self.global_step, "rollout_s": self.rolled - self.began, "update_s": end - self.rolled - self.turn_wait_s, "turn_wait_s": self.turn_wait_s, "env_wait_s": self.wait_s - self.waited}
            self.waited = self.wait_s
            probe.end_iteration(self, row)
            if probe.phase == "memory":
                probe.memory_done(self)
            return out

        def _minibatches(self):
            inner = part_of(super()._minibatches(), round(1 / probe.update_share))
            if probe.phase == "memory" and not hasattr(probe, "memory"):
                return probe.watch_memory(self, inner)
            return inner

    return ProbedTrainer


def install(trainer, rd, conf, milestones):
    """Makes ``trainer`` (the experiment's module) train through the probe."""
    trainer.OverlapTrainer = make_probed(Probe(rd, conf, milestones))
    make_groups = trainer.make_groups
    trainer.make_groups = lambda factory, *a, **kw: make_groups(envclock.Clocked(factory, rd), *a, **kw)


UNTRAINED = "untrained.pt"


def measure_phase1(trainer, device, conf):
    """Lets a kickstarted run train its phase 1 in full kind (`trainer.Run.imitate`, the blind control and
    the judging included, which a throwaway run leaves out) and writes the most GPU memory it took,
    then counts PPO's from nothing. Its imitation trains with ``conf``'s ``conv_tf32`` and
    ``encoder_kernels``, as PPO does (`make_probed`), whatever the experiment passes."""
    imitate, made = trainer.Run.imitate, trainer.kickstart.Imitation

    class AsAsked(made):
        def __init__(self, *a, **kw):
            super().__init__(*a, **{**kw, "conv_tf32": conf["conv_tf32"], "encoder_kernels": conf["encoder_kernels"]})

        def load(self, path):
            super().load(path)
            self.conv_tf32 = conf["conv_tf32"]
            if self.encoder_kernels != conf["encoder_kernels"]:
                self._use_kernels(conf["encoder_kernels"])

    trainer.kickstart.Imitation = AsAsked  # the experiment's process is the probe's alone

    def measured(run, policy):
        job, t0 = run.job, time.time()
        run.job, run.snapshot = {**job, "throwaway": False}, lambda *_: None  # a snapshot is for the scheduler's evaluation
        try:
            imitate(run, policy)
        finally:
            run.job = job
        out = {"seconds": time.time() - t0, "private_bytes": memguard.private_bytes(psutil.Process())}
        if device == "cuda":
            stats = torch.cuda.memory_stats()
            out.update(gpu_live_bytes=stats["allocated_bytes.all.peak"], gpu_reserved_bytes=stats["reserved_bytes.all.peak"])
            torch.cuda.reset_peak_memory_stats()
        save_json(run.file(PHASE1), out)

    trainer.Run.imitate = measured


PHASE1 = "phase1-took.json"


def prepare_start(trainer, spec, kick):
    """Writes the sign that a kickstarted run's phase 1 is over, so that it starts at PPO, from the
    teacher it was given or else from an untrained one. A run with no network at all writes an untrained
    one for the evaluator, which would be idle without."""
    import context
    import progress
    from gthrun import resume

    run = trainer.Run(context.Context(spec["ctx"]), spec["job"], lambda *_: None)
    given = [f for f in ("teacher.pt", "checkpoint.pt") if os.path.exists(run.file(f))]
    if (kick and "teacher.pt" not in given) or not given:
        torch.manual_seed(run.seed)
        resume.save_ckpt(run.file("teacher.pt" if kick else UNTRAINED), {"policy": {k: v.cpu() for k, v in run.new_policy().state_dict().items()}})
    if kick:
        progress.write_json(run.file("phase1.json"), {"passed": True, "untrained": "teacher.pt" not in given})
