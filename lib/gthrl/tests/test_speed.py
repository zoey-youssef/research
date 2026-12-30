"""gthrl.speed: the arithmetic on small hand-made traces, that being measured doesn't change a run,
and the whole command, small, on the test core."""

import functools
import json
import os
import subprocess
import sys

import numpy as np
import pytest
import rl_support
import torch

from gthrl import overlap
from gthrl.encoders import make_encoder
from gthrl.policy import ActorCritic, Head
from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig, Teacher
from gthrl.speed import analysis, envclock, probe, profile_run, share

PROFILE_RUN = os.path.abspath(profile_run.__file__)


def test_intervals():
    assert analysis.union([(5, 6), (0, 2), (1, 3), (4, 4)]) == [(0, 3), (5, 6)]
    assert analysis.intersect([(0, 3), (5, 9)], [(2, 6), (8, 10)]) == [(2, 3), (5, 6), (8, 9)]


def test_exclusive_counts_each_moment_once():
    spans = [(0, 10, "a"), (2, 5, "b"), (3, 4, "c"), (5, 6, "b"), (12, 13, "a")]
    got = analysis.exclusive(spans)
    assert got == [(0, 2, "a"), (2, 3, "b"), (3, 4, "c"), (4, 5, "b"), (5, 6, "b"), (6, 10, "a"), (12, 13, "a")]


def event(cat, name, ts, dur, tid=1, **args):
    return {"ph": "X", "cat": cat, "name": name, "ts": ts, "dur": dur, "tid": tid, "args": args}


def hand_made(base_ns=0):
    """One iteration of 100 us: a rollout whose forward launches a 30 us kernel, then a blocking copy
    of 20 us of which 15 wait for that kernel and 5 copy; an update that computes on the CPU."""
    mark = functools.partial(event, "user_annotation")
    return {"baseTimeNanoseconds": base_ns, "traceEvents": [
        mark("speed/iteration", 0, 100), mark("speed/rollout", 0, 60), mark("speed/policy forward", 5, 10), mark("speed/update", 60, 40), mark("Optimizer.step", 70, 5),
        event("cuda_runtime", "cudaLaunchKernel", 6, 4, correlation=1), event("kernel", "conv", 10, 30, tid=7, correlation=1),
        event("cuda_runtime", "cudaMemcpyAsync", 25, 20, correlation=2), event("gpu_memcpy", "Memcpy DtoH", 40, 5, tid=7, correlation=2, bytes=64),
        event("cuda_runtime", "cudaLaunchKernel", 62, 4, tid=2, correlation=3),  # another thread's
        mark("speed/" + analysis.BACKWARD, 80, 15), event("cuda_runtime", "cudaLaunchKernel", 82, 6, tid=2, correlation=4),  # autograd's
        {"ph": "M", "name": "process_name"},
    ]}


def test_copying_is_told_from_waiting():
    r = analysis.trace_report(analysis.Trace(hand_made()))
    us = lambda name, k: round(r["spans"][name][k] * 1e6, 6)  # noqa: E731
    assert (us("rollout", "copying_s"), us("rollout", "waiting_s")) == (5, 15)
    assert (us("policy forward", "launching_s"), us("policy forward", "own_s")) == (4, 6)
    assert us("rollout", "main_s") == 50 and us("update", "own_s") == 25
    assert (us(analysis.BACKWARD, "launching_s"), us(analysis.BACKWARD, "own_s")) == (6, 9)
    assert sum(v["main_s"] for v in r["spans"].values()) == pytest.approx(r["window_s"])
    assert r["gpu_busy_share"] == pytest.approx(0.35) and r["parts"]["update"]["gpu_busy_share"] == 0
    (copy,) = r["copies"]
    assert (copy["span"], copy["bytes"], copy["count"]) == ("rollout", 64, 1)
    assert (copy["copy_s"], copy["call_s"]) == (pytest.approx(5e-6), pytest.approx(20e-6))


def test_the_time_between_iterations_has_its_row():
    trace = hand_made()
    trace["traceEvents"].append(event("user_annotation", "speed/iteration", 130, 20))
    r = analysis.trace_report(analysis.Trace(trace))
    assert r["spans"]["between iterations"]["main_s"] == pytest.approx(30e-6)
    assert sum(v["main_s"] for v in r["spans"].values()) == pytest.approx(r["window_s"]) == pytest.approx(150e-6)


def test_together_takes_any_number_of_runs_on_one_clock():
    a, b, c = (analysis.Trace(hand_made(base_ns=ns)) for ns in (0, 20_000, 40_000))
    t = analysis.together([a, b, c])
    assert t["window_s"] == pytest.approx(60e-6)  # 40 to 100 us
    assert t["each_share"] == pytest.approx([5 / 60, 25 / 60, 35 / 60])  # busy 10-45, 30-65 and 50-85 us
    assert t["any_share"] == pytest.approx(45 / 60)
    assert analysis.together([a, analysis.Trace(hand_made(base_ns=200_000))]) is None


def test_the_peak_and_its_owners():
    frame = lambda file, line, name="forward": {"filename": file, "line": line, "name": name}  # noqa: E731
    enc, conv = frame("/x/gthrl/encoders.py", 86), frame("/x/torch/nn/modules/conv.py", 5)
    alloc = lambda addr, size, *frames: {"action": "alloc", "addr": addr, "size": size, "frames": list(frames)}  # noqa: E731
    free = lambda addr, size: {"action": "free_completed", "addr": addr, "size": size, "frames": []}  # noqa: E731
    events = [
        alloc(10, 100, conv, enc), alloc(11, 400, enc), free(11, 400), alloc(12, 50, enc), {"action": "free_requested", "addr": 12, "size": 50, "frames": []},
        alloc(13, 1, frame("/x/gthrl/speed/probe.py", 1, analysis.BACKWARD_MARK)), free(13, 1),
        alloc(11, 900), alloc(14, 30), free(11, 900), alloc(15, 7),
    ]
    r = analysis.memory_report({1: 1000, 2: 8}, events, {1: "parameters"}, {14: "gradients"}, {10: ((2, 3), "float32")})
    assert r["peak_bytes"] == 1000 + 8 + 100 + 50 + 900 + 30 and r["peak_in"] == "backward"
    assert r["owners"] == {"parameters": 1000, "backward temporaries": 900, "saved for backward": 100, "forward, not saved": 50, "gradients": 30, "held from before, no owner found": 8}
    assert sum(r["owners"].values()) == r["peak_bytes"]
    assert {"owner": "saved for backward", "what": "float32 [2, 3] at conv.py < encoders.py:86", "bytes": 100, "tensors": 1} in r["detail"]


def test_who_waits_for_whom():
    # Two environments, two steps. Step 1: done at 4 and 6 ms, the main thread back at 9. Step 2: done
    # at 12 and 20 (a reset), the main thread back at 11.
    rows = np.array([[[1, 4, 0, 0], [10, 12, 0, 2]], [[1, 6, 0, 0], [10, 20, 5, 4]]], np.float64) / 1e3
    r = envclock.group_report(rows, np.array([0, 9.5]) / 1e3, np.array([9, 11]) / 1e3, np.array([9.5, 20.5]) / 1e3)
    assert r["step_ms"]["max"] == pytest.approx(10) and r["resets"] == 1 and r["reset_ms"]["mean"] == pytest.approx(5)
    assert r["for_slowest_ms"]["mean"] == pytest.approx((2 + 0 + 8 + 0) / 4)
    assert r["for_main_ms"]["mean"] == pytest.approx(3 / 2) and r["main_waits_ms"]["mean"] == pytest.approx(9 / 2)
    assert r["hand_over_ms"]["mean"] == pytest.approx(0.5) and r["wake_ms"]["mean"] == pytest.approx(0.75)
    assert r["cpu_ms_per_step"] == pytest.approx(3)


def test_cases():
    assert profile_run.parse_case("stack-kick*3+lstm") == ["stack-kick"] * 3 + ["lstm"]
    for bad in ("stack*0", "stack,lstm", ""):
        with pytest.raises(ValueError):
            profile_run.parse_case(bad)


def gunbird_needs(on_windows):
    """A stack-kick run's as measured on TheaterPC without a cap, 2026-12-16."""
    ram_outside = 11.29e9 - 5.31e9
    cell = {"gpu_live_bytes": 3.2e9, "gpu_reserved_bytes": 5.31e9, "gpu_outside_bytes": 0.45e9, "ram_outside_gpu_bytes": ram_outside}
    return {"machine": {"gpu_memory_counts_as_ram": on_windows}, "shared": {"ram_bytes": 1.25e9}, "cells": {"stack-kick": cell, "unmeasured": {"gpu_live_bytes": None}}}


def test_shares_are_what_was_measured_with_a_cap():
    caps, gpu, ram = share.shares(gunbird_needs(True), ["stack-kick"] * 2, gpu_free=2 * 3.85e9, ram_free=26e9, margin=0.0625)
    assert caps == [pytest.approx(3.4e9)] * 2  # nothing to spare
    assert gpu == pytest.approx(8.18e9 - 0.77e9, rel=0.05) and ram == pytest.approx(20.0e9, rel=0.02)  # two capped at 3.4 GB


def test_what_is_left_over_is_shared_out():
    needs = gunbird_needs(True)
    needs["cells"]["small"] = {**needs["cells"]["stack-kick"], "gpu_reserved_bytes": 3.5e9}
    get = lambda runs, gpu, ram=99, **kw: share.shares(kw.get("needs", needs), runs, gpu_free=gpu * 1e9, ram_free=ram * 1e9, margin=0.0625)  # noqa: E731
    caps, gpu, _ = get(["stack-kick"] * 2, 8.5)  # 0.2 GB stay free for others
    assert caps == [pytest.approx(3.7e9)] * 2 and gpu == pytest.approx(8.3e9)
    assert get(["stack-kick"] * 2, 23)[0] == [pytest.approx(5.31e9)] * 2  # never more than it takes by itself
    caps, gpu, _ = get(["small", "stack-kick"], 8.5)  # what one can't use goes to the other
    assert caps == [pytest.approx(3.5e9), pytest.approx(3.9e9)] and gpu == pytest.approx(8.3e9)
    assert get(["stack-kick", "small"], 8.5)[0] == [pytest.approx(3.9e9), pytest.approx(3.5e9)]
    assert get(["stack-kick"] * 2, 7.8)[0] == [pytest.approx(3.4e9)] * 2  # with under 0.2 to spare they still fit, with nothing over
    caps, gpu, ram = get(["stack-kick"] * 2, 23, ram=20.41)  # RAM has less to spare, and on Windows it counts
    assert caps == [pytest.approx(3.6e9)] * 2 and ram == pytest.approx(20.41e9)
    assert get(["stack-kick"] * 2, 23, ram=20.41, needs=gunbird_needs(False))[0] == [pytest.approx(5.31e9)] * 2


def test_what_stops_one_more_run():
    most = lambda on_windows, gpu, ram: share.most(gunbird_needs(on_windows), "stack-kick", gpu_free=gpu * 1e9, ram_free=ram * 1e9, margin=0.0625)  # noqa: E731
    assert most(True, 8.2, 26) == (2, "GPU memory")
    assert most(True, 23, 26) == (2, "RAM") and most(False, 23, 26) == (4, "RAM")  # only Windows counts it twice
    assert most(True, 3, 26) == (0, "GPU memory")
    with pytest.raises(share.DoesntFit, match="GPU memory: the runs need 11.55 GB and 8.20 are free"):
        share.shares(gunbird_needs(True), ["stack-kick"] * 3, gpu_free=8.2e9, ram_free=99e9, margin=0.0625)
    for cell in ("unmeasured", "never-heard-of"):
        with pytest.raises(ValueError, match="never measured alone"):
            share.shares(gunbird_needs(True), [cell], gpu_free=9e9, ram_free=26e9, margin=0.0625)


def test_a_run_alone_gets_no_cap():
    get = lambda gpu: share.shares(gunbird_needs(True), ["stack-kick"], gpu_free=gpu * 1e9, ram_free=99e9, margin=0.0625)[0]  # noqa: E731
    assert get(23) == [None]
    (tight,) = get(4.5)  # without a cap it would take more than is free, which Windows lets it
    assert 3.4e9 <= tight < 4.5e9


def test_the_shares_command(tmp_path, capsys):
    (tmp_path / "needs.json").write_text(json.dumps(gunbird_needs(True)))
    args = ["--needs", str(tmp_path / "needs.json"), "--gpu-free-gb", "8.2", "--ram-free-gb", "26", "--margin", "0.0625", "--runs"]
    share.main([*args, "stack-kick*2"])
    two = json.loads(capsys.readouterr().out)
    share.main([*args, "stack-kick*3"])
    three = json.loads(capsys.readouterr().out)
    assert two["fits"] and len(two["caps_bytes"]) == 2 and two["most"] == {"stack-kick": {"runs": 2, "limit": "GPU memory"}}
    assert not three["fits"] and three["caps_bytes"] is None and three["why_not"].startswith("GPU memory")


def test_only_the_undisturbed_phase_says_whether_runs_fit():
    ok, over = {"ram_bytes": 5e9, "gpu_bytes": 8.9e9}, {"ram_bytes": 5e9, "gpu_bytes": 9.1e9}
    unread = {"ram_bytes": 5e9, "gpu_bytes": None}
    assert profile_run.fits(ok, None, None, 9e9, True) == (True, None)
    assert profile_run.fits(ok, "RAM: the tracing tripped the guard", True, 9e9, True) == (True, None)
    assert profile_run.fits(over, None, None, 9e9, True) == (False, "GPU memory: 9.10 GB in use, over the cap of 9")
    assert profile_run.fits(None, "RAM: too much", True, 9e9, True) == (False, "RAM: too much")
    assert profile_run.fits(None, "no teacher.pt", False, 9e9, True) == (None, "no teacher.pt")
    assert profile_run.fits(None, None, None, 9e9, True)[0] is None  # the phase wasn't asked for
    assert profile_run.fits(unread, None, None, 9e9, True) == (None, "nvidia-smi never said how much GPU memory is in use")
    assert profile_run.fits(unread, None, None, 9e9, False) == (True, None)


@pytest.fixture
def on_a_card(testcore, tmp_path, monkeypatch):
    """``on_a_card(gigabytes, *options)``: the report of a case of two runs on a card that always has so much in use.
    The card is made up and no run starts; everything else is `profile_run.Case`'s own."""
    monkeypatch.setattr(sys, "path", [profile_run._SRC, *sys.path])

    class Sampler(profile_run.Sampler):
        def __init__(self, every_s, gpu):
            super().__init__(every_s, False)

        def gpu_memory(self, since=0.0):
            return [self.used]

    def run(gigabytes, *options):
        Sampler.used = gigabytes * 1e9
        monkeypatch.setattr(profile_run, "Sampler", Sampler)
        monkeypatch.setattr(profile_run.Case, "prepare", lambda self: [])
        a = profile_run.parse(["--out", "-", "--scale", "smoke", "--device", "cuda", "--testcore", testcore, "--at", "start", "--cases", "stack-kick*2", "--phases", "plain", "--evaluator", "idle",
                               "--ram-cap-gb", "64", "--card-cap-gb", "9", "--plain-s", "1", "--warmup-iterations", "1", *options])
        return profile_run.Case(a, a.cases[0], str(tmp_path / "case")).run()

    before = set(sys.modules)
    yield run
    for name in set(sys.modules) - before:
        if (getattr(sys.modules[name], "__file__", None) or "").startswith(profile_run._SRC):
            del sys.modules[name]


@pytest.mark.parametrize("in_use, ram_gb, limit", [(1.6, 64, "GPU memory"), (0.8, 10, "RAM")])
def test_a_case_that_cant_fit_says_what_ran_out(on_a_card, tmp_path, in_use, ram_gb, limit):
    (tmp_path / "needs.json").write_text(json.dumps(gunbird_needs(False)))
    r = on_a_card(in_use, "--needs", str(tmp_path / "needs.json"), "--margin", "0.0625", "--ram-cap-gb", str(ram_gb))
    assert (r["fits"], r["limit"]) == (False, limit) and r["why_not"].startswith("not started: %s: the runs need" % limit)


@pytest.mark.parametrize("in_use, fits, limit", [(9.1, False, "GPU memory"), (8.9, True, None)])
def test_a_case_over_the_card_s_limit_says_so(on_a_card, in_use, fits, limit):
    r = on_a_card(in_use, "--gpu-cap-gb", "0")
    assert "stopped" not in r and (r["fits"], r.get("limit")) == (fits, limit), r


def test_trainers_past_the_ram_cap_are_killed_at_once():
    class Trainers:
        kill, stop = (lambda self: "killed"), (lambda self, wait_s: "asked")

    class Guard:
        tripped = None

    assert profile_run.end_trainers(Trainers(), Guard()) == "asked"
    Guard.tripped = "over the cap"
    assert profile_run.end_trainers(Trainers(), Guard()) == "killed"


def test_a_network_being_saved_is_copied_later(tmp_path, monkeypatch):
    (tmp_path / "a").write_bytes(b"network")
    copy = profile_run.shutil.copyfile

    def refused(source, to):
        raise PermissionError(13, "Permission denied", source)

    monkeypatch.setattr(profile_run.shutil, "copyfile", refused)
    assert not profile_run.copied(str(tmp_path / "a"), str(tmp_path / "b"))
    monkeypatch.setattr(profile_run.shutil, "copyfile", copy)
    assert profile_run.copied(str(tmp_path / "a"), str(tmp_path / "b")) and (tmp_path / "b").read_bytes() == b"network"


def test_what_nvidia_smi_says():
    got = profile_run.smi_line("50, 1000, [N/A], 1700\n")
    assert got == {"utilization.gpu": 0.5, "memory.used": 1000 * 2**20, "power.draw": None, "clocks.sm": 1700}
    assert set(profile_run.smi_line("50, 10").values()) == {0.5, 10 * 2**20, None}
    assert profile_run.smi_line("No devices were found") == dict.fromkeys(profile_run.SMI)


def test_the_card(monkeypatch):
    for visible, card in ((None, "0"), ("", "0"), ("1", "1"), ("2,0", "2"), ("GPU-ab", "GPU-ab")):
        monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)
        if visible is not None:
            monkeypatch.setenv("CUDA_VISIBLE_DEVICES", visible)
        assert profile_run.card() == card


def test_the_trainer_is_who_says_so():
    """As on Windows, where the process that was started only waits for the real Python."""
    assert [profile_run.role_of(pid, 20, 10) for pid in (10, 20, 30)] == ["other", "trainer", "environment"]
    assert profile_run.role_of(10, 10, 10) == "trainer"


ENVS, STEPS, FRAMES, ITERATIONS = 4, 8, 11, 8


def train(testcore, device, tmp_path, probed, update_share=1.0, recurrent=16, seen=None):
    """A short recurrent run with a teacher; ``probed``: through the probe, with every phase."""
    factory = functools.partial(rl_support.testcore_env, testcore, max_episode_frames=FRAMES, obs_size=(36, 36))
    phases = ["plain", "cprofile", "trace", "memory", "end"]
    cls = overlap.OverlapTrainer
    if probed:
        for k in range(len(phases)):
            (tmp_path / ("phase-%d" % k)).touch()
        (tmp_path / "phase-1").unlink()  # made after some plain iterations, below
        cls = probe.make_probed(probe.Probe(str(tmp_path), {"phases": phases, "update_share": update_share, "turns": str(tmp_path / "turn"), "conv_tf32": False, "encoder_kernels": "torch", "seconds": {"cprofile": 0.0, "trace": 0.0}}, {}))
        factory = envclock.Clocked(factory, str(tmp_path))
    envs = overlap.make_groups(factory, ENVS, 2, 0.0)
    try:
        torch.manual_seed(0)
        make = lambda: ActorCritic(make_encoder("impala", in_channels=2, obs_hw=(36, 36)), recurrent_hidden=recurrent, heads=[Head.of("x", np.ones(144, bool))]).to(device)  # noqa: E731
        policy, teacher = make(), make()
        cfg = PPOConfig(**{**CLEANRL_ATARI_PPO, "num_steps": STEPS, "num_minibatches": 2, "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": 2})
        rows = []

        def log(row):
            rows.append(row)
            if probed and len(rows) == 3:
                (tmp_path / "phase-1").touch()

        tr = cls(envs, policy, cfg, device=device, game_of_env=[0] * ENVS, teachers=[Teacher(teacher, 1.0, 1.0, {0: 0})], total_steps=ITERATIONS * ENVS * STEPS, seed=3, log=log)
        if seen is not None:
            minibatches = tr._minibatches
            tr._minibatches = lambda: (seen.append((mb.tolist(), None if e is None else e.tolist())) or (mb, e) for mb, e in minibatches())
        tr.train()
        return [p.detach().cpu() for p in policy.parameters()], rows
    finally:
        envs.close()


@pytest.mark.parametrize("recurrent", [None, 16])
def test_a_lighter_update_has_as_many_smaller_minibatches(testcore, tmp_path, recurrent):
    whole, half = [], []
    for seen, share_ in ((whole, 1.0), (half, 0.5)):
        (tmp_path / str(share_)).mkdir()
        train(testcore, "cpu", tmp_path / str(share_), True, share_, recurrent, seen)
    assert len(whole) == len(half) == ITERATIONS * 4 * 2
    assert {len(mb) for mb, _ in whole} == {ENVS * STEPS // 2} and {len(mb) for mb, _ in half} == {ENVS * STEPS // 4}
    if recurrent:  # still whole environments over every step
        assert all(mb == [t * ENVS + e for t in range(STEPS) for e in envs] and len(envs) == 1 for mb, envs in half)


def test_a_part_of_a_minibatch_is_never_empty():
    steps = torch.arange(8)
    for envs, k in ((torch.arange(2), 4), (None, 16)):
        with pytest.raises(ValueError, match="--update-share needs larger ones"):
            list(probe.part_of([(steps, envs)], k))
    assert [len(mb) for mb, _ in probe.part_of([(steps, torch.arange(2)), (steps, None)], 2)] == [4, 4]


def test_cpu_costs():
    r = {"runs": [{"sps": 300.0, "plain": {"threads": [{"thread": "MainThread", "cpu_share": 0.8}, {"thread": "native 1", "cpu_share": 0.1}]}}] * 2,
         "usable_cpus": 16.0, "plain": {"cpu": {"logical_cores": 64}, "processes": {"environment": {"busy_cores": 4.8}, "trainer": {"busy_cores": 1.8}, "evaluator": {"busy_cores": 1.8}, "parent": {"busy_cores": 9.0}}}}
    c = profile_run.cpu_costs(r)
    assert [c[k] for k in ("games", "main threads", "trainers' other threads", "evaluator", "all")] == pytest.approx([8.0, 8 / 3, 1 / 3, 3.0, 14.0])
    assert c["feeds"] == pytest.approx(16e3 / 14)
    assert profile_run.cpu_costs({"runs": [{}]}) is None and profile_run.cpu_costs({**r, "plain": {"processes": {}}}) is None


def test_being_measured_changes_nothing(testcore, tmp_path):
    want, rows = train(testcore, "cpu", None, False)
    got, probed_rows = train(testcore, "cpu", tmp_path, True)
    assert all(torch.equal(a, b) for a, b in zip(want, got))
    assert [r["episodes"] for r in rows] == [r["episodes"] for r in probed_rows] and any(r["episodes"] for r in rows)
    plain = json.loads((tmp_path / "phase-0.json").read_text())
    assert [g["steps"] for g in plain["groups"]] == [3 * STEPS] * 2 and all(g["resets"] > 0 for g in plain["groups"])
    for k, name in enumerate(("plain", "cprofile", "trace", "memory", "end")):
        assert json.loads((tmp_path / ("phase-%d.json" % k)).read_text())["phase"] == name
    report = analysis.trace_report(analysis.Trace(json.loads((tmp_path / "trace.json").read_text())))
    assert report["iterations"] == 1
    assert {k: v["count"] for k, v in report["spans"].items() if k in ("policy forward", "teacher forward", "wait for the environments", "update: backward")} == {
        "policy forward": 2 * STEPS, "teacher forward": 2 * STEPS, "wait for the environments": 2 * STEPS, "update: backward": 8}
    saved = json.loads((tmp_path / "phase-3.json").read_text())
    assert saved["saved_bytes"] == sum(saved["saved"].values()) > 0


@pytest.mark.parametrize("device", [d for d in ("cpu", "cuda") if d == "cpu" or torch.cuda.is_available()])
def test_the_command(testcore, tmp_path, device):
    """Three runs of two kinds beside one alone, small: each gets its numbers, and needs.json what another tool reads."""
    out = tmp_path / "out"
    done = subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", PROFILE_RUN, "--out", str(out), "--scale", "smoke", "--device", device, "--testcore", testcore, "--at", "start", "--cases", "lstm-kick", "stack*2+lstm-kick",
         "--ram-cap-gb", "26" if device == "cuda" else "8", "--card-cap-gb", "9", "--gpu-cap-gb", "0", "--plain-s", "2", "--profile-s", "0.2", "--trace-s", "0.2", "--warmup-iterations", "3"],
        capture_output=True, text=True, timeout=600,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    r = json.loads((out / "stackx2+lstm-kick" / "report.json").read_text())
    assert r["fits"], r
    assert [x["cell"] for x in r["runs"]] == ["stack", "stack", "lstm-kick"] and all(x["sps"] > 0 for x in r["runs"])
    assert r["cpu_costs"]["games"] > 0 and r["cpu_costs"]["feeds"] > 0
    assert r["plain"]["processes"]["trainer"]["processes"] == 3 and r["evaluator_games"]
    trainer, env = (r["plain"]["processes"][k] for k in ("trainer", "environment"))
    assert trainer["private_bytes"] / 3 > env["private_bytes"] / env["processes"]  # torch is in the trainer
    for x in r["runs"]:
        assert {"plain", "cprofile", "trace", "memory"} <= set(x)
        if device == "cuda":
            peak, iteration = x["memory"]["peak"], x["memory"]["iteration"]
            assert sum(peak["owners"].values()) == peak["peak_bytes"] <= iteration["allocated_peak"]
            assert {"parameters", "optimizer", "saved for backward", "rollout: frames"} <= set(peak["owners"])
            assert x["trace"]["gpu_busy_share"] > 0 and x["trace"]["copies"]
    needs = json.loads((out / "needs.json").read_text())
    # The tracing's own records take memory, and none of it is counted as the runs'.
    assert list(r["peaks"]) == ["undisturbed", "cprofile", "trace", "memory", "end"]
    assert needs["cases"][1]["ram_bytes"] == r["peaks"]["undisturbed"]["ram_bytes"] < r["peaks"]["trace"]["ram_bytes"] <= r["guard"]["peak_private_bytes"]
    if device == "cuda":
        assert needs["cases"][1]["gpu_bytes_with_everything"] == r["peaks"]["undisturbed"]["gpu_bytes"] > 0
        # Given those needs, a trainer gets its cap, and a case that can't fit isn't started.
        capped = tmp_path / "capped"
        again = [str(capped) if x == str(out) else x for x in done.args]
        i = again.index("--gpu-cap-gb")
        again[i:i + 2] = ["--needs", str(out / "needs.json"), "--margin", "0.5"]
        i = again.index("--cases")
        again[i + 1:i + 3] = ["lstm-kick", "lstm-kick*2", "lstm-kick*99"]
        done = subprocess.run([*again, "--phases", "plain"], capture_output=True, text=True, timeout=600)
        assert done.returncode == 0, done.stdout + done.stderr
        one, two, many = (json.loads((capped / n / "report.json").read_text()) for n in ("lstm-kick", "lstm-kickx2", "lstm-kickx99"))
        cell = needs["cells"]["lstm-kick"]
        assert one["fits"] and one["gpu_caps_bytes"] == [None]
        assert two["fits"] and two["gpu_caps_bytes"] == [pytest.approx(max(1.5 * cell["gpu_live_bytes"], cell["gpu_reserved_bytes"]))] * 2
        assert all(x["plain"]["gpu"]["reserved_peak"] <= c for x, c in zip(two["runs"], two["gpu_caps_bytes"]))
        assert many["fits"] is False and many["why_not"].startswith("not started") and not many["runs"]
    assert set(needs["cells"]) == {"lstm-kick"} and needs["cells"]["lstm-kick"]["ram_bytes"] > 0 and needs["shared"]["busy_cores"] > 0
    assert [len(c["cells"]) for c in needs["cases"]] == [1, 3]
    assert needs["cells"]["lstm-kick"]["sps_alone_each"] == [needs["cells"]["lstm-kick"]["sps_alone"]]
    assert "Busy CPU threads" in (out / "report.md").read_text(encoding="utf-8")


def test_the_undisturbed_phase_lasts_until_every_run_has_a_speed(testcore, tmp_path):
    out = tmp_path / "out"
    done = subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", PROFILE_RUN, "--out", str(out), "--scale", "smoke", "--device", "cpu", "--testcore", testcore, "--at", "start",
         "--cases", "stack*2", "--phases", "plain", "--evaluator", "idle", "--ram-cap-gb", "8", "--card-cap-gb", "9", "--gpu-cap-gb", "0", "--plain-s", "0", "--warmup-iterations", "2"],
        capture_output=True, text=True, timeout=600,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    r = json.loads((out / "stackx2" / "report.json").read_text())
    assert r["fits"] and all(x["sps"] > 0 for x in r["runs"])


def test_a_missing_network_ends_its_case_only(testcore, tmp_path):
    out, networks = tmp_path / "out", tmp_path / "networks"
    (networks / "lstm-seed1").mkdir(parents=True)  # needs no files at the start
    done = subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", PROFILE_RUN, "--out", str(out), "--scale", "smoke", "--device", "cpu", "--testcore", testcore, "--at", "start", "--networks", str(networks),
         "--cases", "stack-kick", "lstm", "lstm", "--phases", "plain", "--ram-cap-gb", "8", "--card-cap-gb", "9", "--gpu-cap-gb", "0", "--plain-s", "1", "--warmup-iterations", "2"],
        capture_output=True, text=True, timeout=600,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    bad, good = (json.loads((out / n / "report.json").read_text()) for n in ("stack-kick", "lstm"))
    assert bad["fits"] is None and "has no stack-kick-seed" in bad["why_not"] and good["fits"]
    assert good["evaluator_games"]  # from an untrained network: this cell has none of its own yet
    cell = json.loads((out / "needs.json").read_text())["cells"]["lstm"]
    assert len(cell["sps_alone_each"]) == 2 and cell["sps_alone"] == pytest.approx(sum(cell["sps_alone_each"]) / 2)


def test_a_case_past_the_ram_cap_ends_its_case_only(testcore, tmp_path):
    out = tmp_path / "out"
    done = subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", PROFILE_RUN, "--out", str(out), "--scale", "smoke", "--device", "cpu", "--testcore", testcore, "--at", "start",
         "--cases", "stack*2", "stack", "--phases", "plain", "--ram-cap-gb", "0.2", "--card-cap-gb", "9", "--gpu-cap-gb", "0", "--plain-s", "1", "--warmup-iterations", "2"],
        capture_output=True, text=True, timeout=600,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    for name in ("stackx2", "stack"):
        r = json.loads((out / name / "report.json").read_text())
        assert r["fits"] is False and r["why_not"].startswith("RAM") and r["peaks"]["until it stopped"]["ram_bytes"] > 0.2e9


MAKE_DEMOS = """
import os, sys
sys.path[:0] = sys.argv[1:3]
import games, smoke
smoke.make_demos(dict(game=games.TESTCORE, protocol=games.SMOKE_PROTOCOL, core_path=os.path.abspath(sys.argv[3])), sys.argv[4], jobs=1)
"""


@pytest.mark.parametrize("device", [d for d in ("cpu", "cuda") if d == "cpu" or torch.cuda.is_available()])
def test_phase_1_is_measured_too(testcore, tmp_path, device):
    kernels = "fused" if device == "cuda" else "torch"
    made = subprocess.run([sys.executable, "-B", "-X", "utf8", "-c", MAKE_DEMOS, profile_run._SRC, profile_run._LIB, testcore, str(tmp_path / "demos")], capture_output=True, text=True, timeout=300)
    assert made.returncode == 0, made.stdout + made.stderr
    out = tmp_path / "out"
    done = subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", PROFILE_RUN, "--out", str(out), "--scale", "smoke", "--device", device, "--testcore", testcore, "--at", "start", "--demos", str(tmp_path / "demos" / "set"),
         "--cases", "lstm-kick", "stack", "--phases", "plain", "--ram-cap-gb", "8", "--card-cap-gb", "9", "--gpu-cap-gb", "0", "--plain-s", "0", "--warmup-iterations", "2",
         "--conv-tf32", "on", "--encoder-kernels", kernels],
        capture_output=True, text=True, timeout=600,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    for log in ("imitation.jsonl", "blind-imitation.jsonl"):  # phase 1 is measured with the settings PPO is
        rows = [json.loads(line) for line in (next((out / "lstm-kick" / "state" / "runs").iterdir()) / log).read_text().splitlines()]
        assert rows and all(r["conv_tf32"] is True and r["encoder_kernels"] == kernels for r in rows), log
    kick, stack = (json.loads((out / n / "report.json").read_text()) for n in ("lstm-kick", "stack"))
    assert kick["fits"] and stack["fits"] and "phase1" not in stack["runs"][0]
    phase1 = kick["runs"][0]["phase1"]
    assert phase1["private_bytes"] > 0
    run = next((out / "lstm-kick" / "state" / "runs").iterdir())
    assert "passed" in json.loads((run / "phase1.json").read_text()) and (run / "blind-imitation.jsonl").exists()  # the whole of phase 1, its control too
    cells = json.loads((out / "needs.json").read_text())["cells"]
    if device == "cuda":
        assert cells["lstm-kick"]["phase1_gpu_live_bytes"] == phase1["gpu_live_bytes"] <= cells["lstm-kick"]["gpu_live_bytes"]
    assert cells["stack"]["phase1_gpu_live_bytes"] is None


def test_attention_launches_and_idle_share():
    """speed/attention.py's reading of a trace: two passes of 100 us, three launches (one a graph's) and a copy from
    the processor, four kernels and a copy on the card, which is busy 85 of the 200 us (two kernels overlap)."""
    from gthrl.speed import attention as measured

    mark = functools.partial(event, "user_annotation")
    trace = {"traceEvents": [
        mark("speed/passes", 100, 200), mark("other", 0, 400),
        event("cuda_runtime", "cudaLaunchKernel", 101, 2), event("cuda_driver", "cuLaunchKernel", 110, 2), event("cuda_runtime", "cudaGraphLaunch", 200, 2),
        event("cuda_runtime", "cudaMemcpyAsync", 120, 2), event("cuda_runtime", "cudaStreamSynchronize", 290, 5), event("cuda_runtime", "cudaLaunchKernel", 50, 2),
        event("kernel", "a", 105, 20, tid=7), event("kernel", "b", 115, 20, tid=7), event("gpu_memcpy", "Memcpy DtoD", 140, 10, tid=7),
        event("kernel", "c", 210, 30, tid=7), event("kernel", "d", 250, 15, tid=7), event("kernel", "before", 60, 10, tid=7),
        {"ph": "M", "name": "process_name"},
    ]}
    r = measured.launch_report(trace)
    assert (r["launches"], r["kernels"], r["copies"]) == (4, 4, 1)
    assert r["busy_s"] == pytest.approx(85e-6) and r["window_s"] == pytest.approx(200e-6) and r["idle_share"] == pytest.approx(0.575)
    assert measured.launch_report({"traceEvents": [mark("speed/passes", 0, 10)]}) is None


def test_attention_command_where_there_is_no_card(tmp_path, capsys):
    """The whole command on the CPU, small: PyTorch's variants are measured and compared, and ours say why they can't."""
    from gthrl.speed import attention as measured

    out = str(tmp_path / "out")
    assert measured.main(["--out", out, "--scope", "encoder", "--device", "cpu", "--samples", "2", "--frames", "4", "36", "28", "--width", "16", "--heads", "2", "--mlp", "24", "--rounds", "2", "--passes", "2"]) == 0
    with open(os.path.join(out, "attention.json"), encoding="utf-8") as f:
        got = json.load(f)
    rows = got["variants"]
    assert list(rows) == list(measured.VARIANTS) and len(rows["torch"]["wall_ms"]) == 2 and rows["torch"]["off_first"] == 0
    assert 0 < rows["torch-math"]["off_first"] < 1e-5 and isinstance(rows["torch-math"]["off_first_at"], str)
    assert rows["torch"]["same_bits_twice"] is True and rows["torch"]["off_first_output"] == 0 and rows["torch"]["off_exact"] is None
    assert measured.main(["--out", out, "--scope", "encoder", "--mode", "act", "--exact", "--device", "cpu", "--samples", "3", "--frames", "4", "36", "28", "--width", "16", "--heads", "2", "--mlp", "24", "--rounds", "1", "--passes", "2", "--variants", "torch", "torch-math"]) == 0
    with open(os.path.join(out, "attention.json"), encoding="utf-8") as f:
        act = json.load(f)["variants"]
    assert 0 < act["torch"]["off_exact"] < 1e-5 and act["torch"]["off_exact_at"] == "output" and len(act["torch-math"]["wall_ms"]) == 1
    assert measured.main(["--out", out, "--scope", "encoder", "--blocks", "0", "--device", "cpu", "--samples", "2", "--frames", "4", "36", "28", "--rounds", "1", "--passes", "1", "--variants", "torch"]) == 0
    with open(os.path.join(out, "attention.json"), encoding="utf-8") as f:
        assert json.load(f)["variants"]["torch"]["attention"] is None  # the convolution stages alone
    for scope in ("encoder", "blocks"):  # every gradient against fp64's
        assert measured.main(["--out", out, "--scope", scope, "--exact", "--device", "cpu", "--samples", "2", "--frames", "4", "36", "28", "--width", "16", "--heads", "2", "--mlp", "24", "--rounds", "1", "--passes", "1", "--variants", "torch"]) == 0
        with open(os.path.join(out, "attention.json"), encoding="utf-8") as f:
            assert 0 < json.load(f)["variants"]["torch"]["off_exact"] < 1e-4
    assert "CUDA" in rows["ours-recorded"]["cant"] and "CUDA" in rows["torch-recorded"]["cant"]
    assert rows["torch"]["attention"] in ("math", "flash_attention") and rows["torch-math"]["attention"] == "math"  # PyTorch's own choice
    assert "| torch |" in capsys.readouterr().out
    assert measured.main(["--out", out, "--scope", "blocks", "--device", "cpu", "--samples", "2", "--frames", "4", "36", "28", "--width", "16", "--heads", "2", "--mlp", "24", "--rounds", "1", "--passes", "1", "--seconds", "0"]) == 0
    with open(os.path.join(out, "attention.json"), encoding="utf-8") as f:
        got = json.load(f)
    assert "cnn" not in got["variants"] and got["stopped_after_rounds"] == 0 and got["variants"]["torch"]["wall_ms"] == []


SMALL = ["--scope", "encoder", "--device", "cpu", "--samples", "2", "--frames", "4", "36", "28", "--width", "16", "--heads", "2", "--mlp", "24", "--passes", "2"]


def test_attention_passes_all_without_tf32(tmp_path, monkeypatch):
    """Every pass, the ones before the timed rounds too (a recording keeps the kernels of its recording), runs
    with TF32 off for convolutions, and the process's switch is put back."""
    from gthrl.speed import attention as measured

    seen, real = [], measured.gradients
    monkeypatch.setattr(measured, "gradients", lambda *a: seen.append(torch.backends.cudnn.allow_tf32) or real(*a))
    monkeypatch.setattr(torch.backends.cudnn, "allow_tf32", True)
    measured.measure(measured.parse(["--out", str(tmp_path), *SMALL, "--rounds", "1", "--variants", "torch", "torch-math"]), log=lambda line: None)
    assert seen == [False] * 10 and torch.backends.cudnn.allow_tf32 is True


def test_attention_variant_out_of_memory_in_a_round(tmp_path, monkeypatch):
    """A variant that fails in a timed round is a result ("cant"), the others go on, and the file is there after
    every round. The table shows an idle share of 0 as 0%."""
    from gthrl.speed import attention as measured

    real, rounds, path = measured.timed, [], os.path.join(str(tmp_path), "attention.json")

    def timed(run, *a):
        rounds.append(os.path.exists(path))
        if isinstance(run, measured.Math) and len(rounds) > 2:
            raise torch.OutOfMemoryError("out of memory\nthe allocator's table")
        return real(run, *a)

    monkeypatch.setattr(measured, "timed", timed)
    out = measured.measure(measured.parse(["--out", str(tmp_path), *SMALL, "--rounds", "3", "--variants", "torch", "torch-math"]), log=lambda line: None)
    rows = out["variants"]
    assert rows["torch-math"]["cant"] == "OutOfMemoryError: out of memory" and len(rows["torch-math"]["wall_ms"]) == 1
    assert len(rows["torch"]["wall_ms"]) == 3 and all(rounds) and len(rounds) == 5
    with open(path, encoding="utf-8") as f:
        assert json.load(f)["variants"].keys() == rows.keys()
    rows["torch"].update(idle_share=0.0, profile={"busy_ms": 1.0, "profiled_idle_share": 0.25, "launches": 3, "kernels": 2})
    line = next(x for x in measured.table(out).splitlines() if x.startswith("| torch |"))
    assert "| 0% | 25% | 3 | 2 |" in line and "can't: OutOfMemoryError" in measured.table(out)
