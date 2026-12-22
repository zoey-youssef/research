"""gthrl.timing, workclock, details and speed.times: the spans add up, the GPU's events are never read early or waited
for, and a training learns the same bits measured and not."""

import functools
import json
import os
import subprocess
import sys
import time
import types

import numpy as np
import pytest
import rl_support
import torch
from test_overlap import Stub, config, factory, lockstep
from test_unroll import whole_training

from gthrl import details, timing, workclock
from gthrl.encoders import make_encoder
from gthrl.overlap import OverlapTrainer, make_groups
from gthrl.policy import ActorCritic, Head
from gthrl.ppo import LinearDecay, Teacher, Trainer
from gthrl.speed import times as reader
from gthrl.turns import Turns


class Gpu:
    """A made-up card on a made-up clock. Its events are done when `now` has passed them."""

    def __init__(self):
        self.now, self.queue_end, self.made = 0.0, 0.0, 0

    def tick(self):
        return self.now

    def kernels(self, seconds):
        self.queue_end = max(self.queue_end, self.now) + seconds

    def event(self):
        gpu, self.made = self, self.made + 1

        class Event:
            def record(self):
                self.at = max(gpu.queue_end, gpu.now)

            def query(self):
                return gpu.now >= self.at

            def elapsed_time(self, other):
                assert self.query() and other.query(), "an event was read before the GPU got to it"
                return (other.at - self.at) * 1e3

            def synchronize(self):
                gpu.waited = True
                gpu.now = max(gpu.now, self.at)

        return Event()


@pytest.fixture
def gpu():
    return Gpu()


def made_up(gpu):
    times = timing.Times("cpu", new_event=gpu.event, clock=gpu.tick)
    times.rows = []
    times.write = times.rows.append
    return times


def iteration(times, gpu, i, update=3.0):
    times.begin(iteration=i)
    gpu.now += 0.5
    with times.span("act"), times.gpu("act"):
        gpu.kernels(1.0)
        gpu.now += 0.25
        with times.span("inner"):
            gpu.now += 0.125
    gpu.now += 2.0
    with times.span("update"), times.gpu("update"):
        for _ in range(2):
            gpu.kernels(update / 2)
            times.lap()
    gpu.now += 0.25


def test_spans_and_phases_add_up(gpu):
    times = made_up(gpu)
    for i in range(1, 4):
        iteration(times, gpu, i)
        gpu.now = max(gpu.now, gpu.queue_end)
    times.finish(cut=False)
    assert [r["iteration"] for r in times.rows] == [1, 2, 3]
    for r in times.rows:
        assert r["cpu"] == pytest.approx({"act": 0.25, "inner": 0.125, "update": 0.0, "timing": 0.0, "other": r["wall_s"] - 0.375})
        assert sum(r["cpu"].values()) == pytest.approx(r["wall_s"])
        g = r["gpu"]
        assert (g["act"], g["update"], g["epochs"]) == (pytest.approx(1.0), pytest.approx(3.0), pytest.approx([1.5, 1.5]))
        assert g["act"] + g["update"] + g["idle"] == pytest.approx(g["span"]) and g["idle"] == pytest.approx(0.5 + 1.375)


def test_events_are_read_late_and_never_waited_for(gpu):
    times = made_up(gpu)
    iteration(times, gpu, 1, update=100.0)
    gpu.waited = False
    for i in range(2, 6):  # the card is still at the first iteration: `Event.elapsed_time` would fail
        iteration(times, gpu, i, update=0.1)
        assert not times.rows
    gpu.now = gpu.queue_end + 1
    times.begin(iteration=6)
    assert [r["iteration"] for r in times.rows] == [1, 2, 3, 4]  # the one that has just ended stays, done or not
    assert not gpu.waited and times.rows[0]["gpu"]["update"] == pytest.approx(100.0)
    made = gpu.made
    for i in range(7, 20):
        gpu.now = max(gpu.now, gpu.queue_end)
        iteration(times, gpu, i)
    assert gpu.made <= made + 8  # they are used again
    times.finish(cut=False)
    assert [r["iteration"] for r in times.rows] == list(range(1, 20)) and all(r["gpu"] for r in times.rows)


def test_the_cards_time_leaves_out_what_the_cpu_does_before_a_launch(gpu, testcore, monkeypatch):
    """A real rollout as recordings, on the made-up card: copying the frames takes 0.5 s and making the recordings 5 s
    of the CPU, a launch 0.1 s of the card."""
    class Tr(OverlapTrainer):
        def _recorded(self):
            return True

        def _recording(self, key, fn, warm):
            gpu.now += 5.0
            return fn

        def _replay(self, fn):
            gpu.kernels(0.1)
            return fn()

        def _upload(self, g, *arrays):
            gpu.now += 0.5
            return super()._upload(g, *arrays)

    monkeypatch.setattr(torch.cuda, "graph_pool_handle", lambda: None)
    envs = make_groups(factory(testcore), 4, 2, 0.0)
    try:
        tr = Tr(envs, Stub(False), config(), device="cpu", game_of_env=[0] * 4, teachers=[], total_steps=64, seed=3, log=None)
        tr.times = made_up(gpu)
        tr.game_np = tr.game.numpy()
        tr._reset_envs()
        tr.times.begin(iteration=1)
        tr._rollout()
        tr.times.finish(cut=False)
    finally:
        envs.close()
    g = tr.times.rows[0]["gpu"]
    assert (g["act"], g["store"], g["returns"]) == (pytest.approx(3.2), pytest.approx(3.2), pytest.approx(0.1))
    assert g["idle"] == pytest.approx(g["span"] - 6.5) and g["idle"] > 100


def test_many_launches_are_sampled(gpu):
    """256 launches an iteration, by two groups in turn, of which one takes three times as long: few are timed, of both
    groups, others in each iteration, and the sum is right. A trace times them all."""
    times, made = made_up(gpu), []
    event = times._event
    times._event = lambda: (made.append(gpu.now), event())[1]
    for i in range(1, 5):
        if i == 4:
            times.trace(None, 1)
            times._write_trace = lambda: None
        times.begin(iteration=i)
        for k in range(256):
            with times.span("act"), times.gpu("act", 256):
                gpu.kernels(0.03 if k % 2 else 0.01)
    times.finish(cut=False)
    acts = [r["gpu"]["act"] for r in times.rows]
    assert acts[:3] == [pytest.approx(256 * 0.02, rel=0.13)] * 3 and acts[3] == pytest.approx(256 * 0.02)
    assert all(r["gpu_timed"]["act"][1] == 256 and r["gpu_timed"]["act"][0] in (7, 8) for r in times.rows[:3]) and "gpu_timed" not in times.rows[3]
    s = reader.summary(times.rows)
    assert s["gpu_estimated"] == ["act"] and reader.summary(times.rows[3:])["gpu_estimated"] == []
    assert len(made) < 3 * (2 * timing.SAMPLES + 3) + 2 * 256 + 3


def test_a_failure_isnt_replaced_by_one_of_the_measuring(gpu):
    times = made_up(gpu)
    times.begin(iteration=1)
    with pytest.raises(KeyError):
        with times.span("act"), times.gpu("act"):
            def broken():
                raise RuntimeError("the card is gone")

            times._event = broken
            raise KeyError
    times.finish(cut=True)
    assert times.rows[0]["cut"] and times.rows[0]["gpu"] is None


def test_a_full_disk_is_said_once_and_ends_the_file_only(tmp_path):
    lines = timing.Lines(str(tmp_path / "x"))

    class Full:
        name = "x"

        def write(self, _):
            raise OSError(28, "No space left on device")

        def close(self):
            self.write(b"")

    lines.f.close()
    lines.f = Full()
    with pytest.warns(UserWarning, match="No space left"):
        lines.write({"a": 1})
    lines.write({"a": 2})
    lines.close()


def test_a_cut_iteration_says_so_and_waits_for_nothing(gpu):
    times = made_up(gpu)
    iteration(times, gpu, 1)
    gpu.now = gpu.queue_end
    gpu.waited = False
    with pytest.raises(KeyError):
        times.begin(iteration=2)
        with times.span("act"), times.gpu("act"):
            gpu.kernels(50.0)
            raise KeyError
    times.finish(cut=True)
    assert not gpu.waited
    assert times.rows[0]["gpu"] and "cut" not in times.rows[0]
    assert times.rows[1]["cut"] and times.rows[1]["gpu"] is None


def test_off_and_outside_an_iteration_nothing_is_measured(gpu):
    times = timing.Times("cpu", on=False, new_event=gpu.event)
    iteration(times, gpu, 1)
    times.finish(cut=False)
    on = made_up(gpu)
    with on.span("act"), on.gpu("act"):
        pass
    on.finish(cut=False)
    assert not gpu.made and times.last is None and on.last is None
    with pytest.raises(ValueError, match="nothing is measured"):
        times.trace("x", 1)


def test_a_trace_puts_everything_on_one_time_line(gpu, tmp_path):
    times, path = made_up(gpu), str(tmp_path / "trace.json")
    iteration(times, gpu, 1)
    gpu.now = gpu.queue_end
    times.trace(path, 2)
    for i in range(2, 6):
        iteration(times, gpu, i)
        gpu.now = gpu.queue_end
    assert os.path.exists(path)
    with open(path) as f:
        events = [e for e in json.load(f)["traceEvents"] if e["ph"] == "X"]
    whole = [e for e in events if e["name"].startswith("iteration")]
    assert [e["name"] for e in whole] == ["iteration 2", "iteration 3"]
    main = [e for e in events if e["tid"] == 0 and e not in whole]
    assert sum(e["dur"] for e in main) == pytest.approx(sum(e["dur"] for e in whole))
    act = [e for e in events if e["tid"] == 1 and e["name"] == "act"]
    assert [e["ts"] for e in act] == pytest.approx([w["ts"] + 0.5e6 for w in whole]) and act[0]["dur"] == pytest.approx(1e6)


# The environments' processes.


def test_workers_summary():
    #                        start end  reset cpu
    a = np.array([[[0.0, 1.0, 0.0, 1.0], [2.0, 3.0, 0.0, 1.5]], [[0.0, 2.0, 0.5, 4.0], [2.0, 2.5, 0.0, 4.5]]])
    s = workclock.summary([a, a + [3.0, 3.0, 0.0, 0.0]], 0.0, 7.0)
    assert (s["count"], s["busy_s"], s["idle_s"]) == (4, 9.0, 4 * 7.0 - 9.0)
    assert (s["slowest_s"], s["for_slowest_s"], s["resets"], s["reset_s"], s["cpu_s"]) == (6.0, 3.0, 2, 1.0, 4.0)


def test_the_clock_reads_each_environments_steps(testcore):
    groups = make_groups(factory(testcore), 4, 2, 0.0)
    try:
        for g in groups.groups:
            g.reset(seed=0)
        for k in range(15):
            for g in groups.groups:
                g.step(np.zeros(2, dtype=np.int64))
        rows = groups.clock.read(groups.slices[1], 5, 15)
        assert rows.shape == (2, 10, 4)
        start, end, reset = rows[..., workclock.START], rows[..., workclock.END], rows[..., workclock.RESET]
        assert (end > start).all() and (start[:, 1:] >= end[:, :-1]).all()
        assert ((reset > 0).sum(1) == 1).all()  # games of 11 frames
        assert not groups.clock.read(groups.slices[1], 15, 16).any()
        with pytest.raises(ValueError, match="at most"):
            groups.clock.read(groups.slices[0], 0, workclock.ROWS + 1)
    finally:
        groups.close()
    assert groups.clock.block is None


# Whole trainings.


def test_training_learns_the_same_bits_measured_or_not(testcore, device, tmp_path, monkeypatch):
    monkeypatch.setattr(torch.backends.cudnn, "deterministic", True)  # else no two trainings on CUDA are the same
    for kind in ("stack", "lstm-norm"):
        out = {on: whole_training(testcore, device, str(tmp_path / ("%s-%s.pt" % (kind, on))), kind, True, measure=on) for on in (True, False)}
        (with_, rows), (without, plain) = out[True], out[False]
        assert all(torch.equal(a, b) for a, b in zip(with_, without, strict=True)), kind
        added = {"grad_norm", "grad_norm_max", "grad_clipped", "adv_mean", "adv_std"}
        assert [{k: v for k, v in r.items() if k not in added} for r in rows] == plain and added <= rows[0].keys()
        assert not added & plain[0].keys()


def test_the_lockstep_trainer_and_turns_too(testcore, device, tmp_path, monkeypatch):
    """A teacher that fades out, one update at a time; measured or not, the same bits. The wait for a turn has its name."""
    monkeypatch.setattr(torch.backends.cudnn, "deterministic", True)  # else no two trainings on CUDA are the same
    def train(cls, on):
        turns = Turns(str(tmp_path / "turn"), max_turn_s=60, log=print)
        envs, rows = lockstep(testcore) if cls is Trainer else make_groups(factory(testcore), 4, 2, 0.0), []

        def make(seed):
            torch.manual_seed(seed)
            return ActorCritic(make_encoder("nature", in_channels=2, obs_hw=(36, 36)), recurrent_hidden=16, heads=[Head.of("x", np.ones(144, bool))]).to(device)

        try:
            policy = make(0)
            tr = cls(envs, policy, config(), device=device, game_of_env=[0] * 4, teachers=[Teacher(make(1), LinearDecay(1.0, 0, 100), 1.0, {0: 0})], total_steps=4 * 64, seed=3, log=rows.append, turns=turns, measure=on)
            seen, line_up = [], turns._line_up

            def slow():
                time.sleep(0.02)
                return line_up()

            turns._line_up = slow
            tr.times.write = None
            done = tr.times._done
            tr.times._done = lambda *a, **kw: (done(*a, **kw), seen.append(tr.times.last))
            tr.train()
        finally:
            envs.close()
            turns.close()
        return [*policy.state_dict().values(), torch.rand(4, device=device), torch.rand(4)], seen, rows

    for cls in (Trainer, OverlapTrainer):
        (a, seen, rows), (b, nothing, _) = train(cls, True), train(cls, False)
        assert all(torch.equal(x, y) for x, y in zip(a, b, strict=True)) and not nothing
        assert [r["teachers"] for r in seen] == [1, 1, 0, 0]
        for r, logged in zip(seen, rows, strict=True):
            assert r["cpu"]["turn"] == pytest.approx(logged["turn_wait_s"], abs=0.005) and r["cpu"]["turn"] >= 0.02
            assert sum(r["cpu"].values()) == pytest.approx(r["wall_s"])


@pytest.mark.parametrize("cls", [Trainer, OverlapTrainer])
def test_a_trainings_files(testcore, device, tmp_path, cls):
    envs = lockstep(testcore) if cls is Trainer else make_groups(factory(testcore), 4, 2, 0.0)
    rows, trace = [], str(tmp_path / "trace.json")
    try:
        torch.manual_seed(0)
        policy = ActorCritic(make_encoder("impala", in_channels=2, obs_hw=(36, 36)), recurrent_hidden=None, heads=[Head.of("x", np.ones(144, bool))]).to(device)
        cfg = config()
        tr = cls(envs, policy, cfg, device=device, game_of_env=[0] * 4, teachers=[], total_steps=18 * 64, seed=3, log=rows.append, about={"arm": "a"})
        tr.times.trace(trace, 2)
        tr.train(until_step=2 * 64, checkpoint_path=str(tmp_path / "checkpoint.pt"), checkpoint_every=2)
        tr.train(until_step=16 * 64, checkpoint_path=str(tmp_path / "checkpoint.pt"), checkpoint_every=8)
    finally:
        envs.close()
    header, lines = reader.read(str(tmp_path))
    assert 0 <= time.time() - header["t"] < 600 and all(header["t"] - 1 <= r["t"] <= time.time() for r in lines[2:])
    assert (header["schema"], header["about"], header["seed"], header["start_iteration"]) == (timing.SCHEMA, {"arm": "a"}, 3, 2)
    assert header["settings"]["ppo"]["num_steps"] == 16 and header["harness"]["commit"]
    assert [(r["iteration"], r["step"]) for r in lines] == [(i, 64 * i) for i in range(1, 17)]
    for r in lines:
        assert sum(r["cpu"].values()) == pytest.approx(r["wall_s"], rel=1e-4)
        assert {"games", "act", "act_wait", "store", "returns", "update", "update_wait", "details", "log", "timing", "other"} <= r["cpu"].keys()
        assert ("save" in r["cpu"]) == (r["iteration"] in (2, 8, 16))
        if torch.device(device).type == "cuda":
            g = r["gpu"]
            assert len(g["epochs"]) == cfg.update_epochs and sum(g["epochs"]) <= g["update"] * 1.001
            assert g["act"] > 0 and g["store"] > 0 and g["update"] > 0 and g["idle"] >= 0 and g["span"] == pytest.approx(r["wall_s"], rel=0.2, abs=0.02)
        else:
            assert r["gpu"] is None
        if cls is Trainer:
            assert "workers" not in r
        else:
            w = r["workers"]
            assert w["count"] == 4 and w["busy_s"] > 0 and w["idle_s"] > 0 and w["resets"] > 0
    assert os.path.exists(trace)

    with open(tmp_path / "details.jsonl") as f:
        lines = [json.loads(x) for x in f]
    lines = [r for r in lines if r["kind"] == "iteration"]
    assert [r["iteration"] for r in lines] == list(range(1, 17))
    for r, logged in zip(lines, rows):
        assert np.mean(r["epochs"]["approx_kl"]) == pytest.approx(logged["approx_kl"], rel=1e-3, abs=1e-6)
        assert np.mean(r["epochs"]["clipfrac"]) == pytest.approx(logged["clipfrac"], rel=1e-3, abs=1e-6)
        assert sum(r["actions"]["0"].values()) == 64
        assert sum(p["steps"] for p in r["value_error"]["0"]) == 64
        assert r["weight_norm"].keys() == r["update_norm"].keys() == dict(policy.named_parameters()).keys()
        assert all(v > 0 for v in r["update_norm"].values())
        assert ("dead_units" in r) == (r["iteration"] == 16)
    assert lines[-1]["dead_units"]["trunk.0.res0.conv0"]["of"] == 16
    now = {k: float(p.detach().norm()) for k, p in policy.named_parameters()}
    assert lines[-1]["weight_norm"] == pytest.approx(now, rel=1e-4)


class Asked(Exception):
    pass


def test_stopping_in_the_log_callback_leaves_whole_files_and_a_resume_goes_on(testcore, tmp_path):
    path, envs = str(tmp_path / "checkpoint.pt"), make_groups(factory(testcore), 4, 2, 0.0)

    def make(log):
        torch.manual_seed(0)
        policy = ActorCritic(make_encoder("nature", in_channels=2, obs_hw=(36, 36)), recurrent_hidden=None, heads=[Head.of("x", np.ones(144, bool))])
        return OverlapTrainer(envs, policy, config(), device="cpu", game_of_env=[0] * 4, teachers=[], total_steps=6 * 64, seed=3, log=log)

    def stop(row):
        if row["iteration"] == 3:
            raise Asked

    try:
        with pytest.raises(ValueError, match="go together"):
            make(stop).train(checkpoint_path=path)
        assert not os.path.exists(tmp_path / "times.jsonl")  # refused before anything is written
        with pytest.raises(Asked):
            make(stop).train(checkpoint_path=path, checkpoint_every=2)
        assert [bool(r.get("cut")) for r in reader.read(str(tmp_path))[1]] == [False, False, True]
        with open(tmp_path / "times.jsonl", "ab") as f:
            f.write(b'{"kind": "iterat')  # a kill in the middle of a line
        tr = make(lambda row: None)  # on the same environments, whose clock goes on
        tr.load(path)
        tr.train(checkpoint_path=path, checkpoint_every=2)
    finally:
        envs.close()
    lines = reader.read(str(tmp_path))[1]
    assert [r["iteration"] for r in lines] == [1, 2, 3, 4, 5, 6] and not any(r.get("cut") for r in lines)
    assert all(0 < r["workers"]["busy_s"] and r["workers"]["idle_s"] > 0 for r in lines)


# What the update did.


def test_dead_units(device):
    torch.manual_seed(0)
    for kind in ("impala", "nature"):
        enc = make_encoder(kind, in_channels=2, obs_hw=(36, 36)).to(device)
        obs = torch.randint(0, 256, (100, 2, 36, 36), dtype=torch.uint8, device=device)
        before = [p.clone() for p in enc.parameters()]
        units, dead = details.dead_units(enc, obs)
        first, conv, of = ("trunk.0.res0.conv0", enc.trunk[0].res0.conv0, 16) if kind == "impala" else ("trunk.1", enc.trunk[0], 32)
        assert units[first] == of and units["head.1"] == enc.out_dim
        with torch.no_grad():
            conv.weight[:], conv.bias[:] = 0, 1  # every channel fires
            conv.bias[3:6] = -1  # but three
        _, dead = details.dead_units(enc, obs)
        assert dict(zip(units, dead.tolist()))[first] == 3
        assert not any(m._forward_hooks or m._forward_pre_hooks for m in enc.modules())
        assert sum(torch.equal(a, b) for a, b in zip(before, enc.parameters())) == len(before) - 2


def test_actions_and_value_errors_by_head_and_part_of_the_game():
    games = np.array([0, 1, 1])
    taken = np.array([[5, 7, 7], [5, 0, 7]])
    assert details.action_counts(taken, games) == {0: {5: 2}, 1: {0: 1, 7: 3}}
    steps = np.array([[249, 0, 9000], [250, 1, 9001]])
    values, returns = np.array([[1.0, 0, 0], [2.0, 0, 0]]), np.array([[0.0, 1, 3], [0.0, 1, 5]])
    assert details.value_errors(steps, games, values, returns) == {
        0: [{"from": 0, "steps": 1, "mse": 1.0, "return_var": 0.0}, {"from": 250, "steps": 1, "mse": 4.0, "return_var": 0.0}],
        1: [{"from": 0, "steps": 2, "mse": 1.0, "return_var": 0.0}, {"from": 4000, "steps": 2, "mse": 17.0, "return_var": 1.0}],
    }


def test_the_gradients_norm_and_how_often_it_is_clipped():
    tr = types.SimpleNamespace(policy=torch.nn.Linear(1, 1, bias=False), device="cpu", iteration=1, batch_size=2, n=1, values=torch.zeros(2, 1), taken=np.zeros((2, 1), int), game_np=np.zeros(1, int), game_steps=np.zeros((2, 1), int), cfg=types.SimpleNamespace(max_grad_norm=0.5))
    d = details.Details(tr, [torch.empty(1, 1)])
    for norm, kl in ((0.4, 1.0), (0.6, 3.0), (0.8, 5.0)):
        d.minibatch(torch.tensor(norm), {"approx_kl": torch.tensor(kl), "clipfrac": torch.tensor(0.5)})
        if norm != 0.4:
            d.epoch()  # two minibatches, then one
    with torch.no_grad():
        tr.policy.weight += 2.0
    logged, line = d.rows(torch.cat(d.tensors(torch.tensor([1.0, 3.0]), torch.zeros(2))).numpy())
    assert logged == pytest.approx({"grad_norm": 0.6, "grad_norm_max": 0.8, "grad_clipped": 2 / 3, "adv_mean": 2.0, "adv_std": 1.0})
    assert line["epochs"]["approx_kl"] == pytest.approx([2.0, 5.0]) and line["epochs"]["grad_norm"] == pytest.approx([0.5, 0.8])
    assert line["update_norm"]["weight"] == pytest.approx(2.0)


def test_not_a_number_is_null_in_the_files(tmp_path):
    lines = timing.Lines(str(tmp_path / "x"))
    lines.write({"a": float("nan"), "b": [float("inf"), 1 / 3], 3: None})
    lines.close()
    assert (tmp_path / "x").read_text() == '{"a":null,"b":[null,0.333333],"3":null}\n'


# The reader.


def line(i, games, update, turn, gpu=None, **kw):
    return {"kind": "iteration", "iteration": i, "wall_s": games + update + turn + 0.5, "cpu": {"games": games, "update": update, "turn": turn, "other": 0.5}, "gpu": gpu, **kw}


def test_the_reader_names_the_limit(tmp_path):
    gpu = {"update": 1.0, "act": 0.5, "idle": 0.5, "span": 2.0, "epochs": [0.5, 0.5]}
    head = {"kind": "header", "start_iteration": 0, "seed": 1, "machine": "m", "device": "cuda", "torch": "t", "settings": {"num_envs": 4, "encoder_kernels": "fused"}}
    with open(tmp_path / "times.jsonl", "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in [head, line(1, 1.0, 1.5, 1.0, gpu), line(2, 1.0, 1.5, 1.0, gpu), line(3, 99.0, 1.0, 0.0, cut=True)])
    s = reader.summary(reader.read(str(tmp_path))[1])
    assert (s["limit"], s["ahead_of"], s["iterations"], s["wall_s"]) == ("update", "games", [1, 2], 4.0)
    assert s["by"] == pytest.approx(0.625 - 0.25) and s["gpu_shares"] == {"update": 0.5, "act": 0.25, "idle": 0.25} and s["gpu_s"]["epochs"] == [0.5, 0.5]
    got = reader.status(str(tmp_path))
    assert (got["limit"], got["turn_wait_share"], got["gpu_idle_share"], got["workers_busy_share"]) == ("update", 0.25, 0.25, None)
    assert reader.status(str(tmp_path / "none")) == {}
    # As a command, without anything installed.
    out = subprocess.run([sys.executable, "-I", "-S", reader.__file__, str(tmp_path)], capture_output=True, text=True, check=True).stdout
    assert "Most of an iteration goes to the update, with the wait for its turn: 62%. Next: waiting for the games, 25%." in out and "| 2-2 | 4.000 |" in out
