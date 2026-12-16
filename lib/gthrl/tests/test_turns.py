"""gthrl.turns: one at a time, whoever dies or hangs, and a training that learns the same bits in turns."""

import contextlib
import functools
import json
import os
import subprocess
import sys

import numpy as np
import pytest
import rl_support
import torch
from test_unroll import whole_training

from gthrl import overlap
from gthrl import turns as turns_module
from gthrl.encoders import NatureCNN
from gthrl.policy import ActorCritic, Head
from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig
from gthrl.turns import Turns, gpu_path

LIB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BEGIN = """
import json, sys, time
sys.path.insert(0, sys.argv[1])
from gthrl import turns as module
turns = module.Turns(sys.argv[2], max_turn_s=60, log=print)
"""
HOLD = BEGIN + """
while True:
    with turns.turn():
        print("held", flush=True)
        sys.stdin.readline()
    print("freed", flush=True)
    sys.stdin.readline()
"""
RUN = BEGIN + """
rollout, update, seconds = map(float, sys.argv[3:6])
print("ready", flush=True)
sys.stdin.readline()
spans, end = [], time.time() + seconds
while time.time() < end:
    time.sleep(rollout)
    with turns.turn():
        a = time.time()
        time.sleep(update)
        spans.append((a, time.time()))
    if len(spans) == 1:
        print("had a turn", flush=True)
print(json.dumps(spans))
"""
ONE_TURN = BEGIN + """
with turns.turn(), open(sys.argv[3], "a") as f:
    f.write(sys.argv[4])
"""
PLACES_TAKEN = BEGIN + """
taken = []
for place in range(module.PLACES):
    if module._try(turns.fd, place):
        module._free(turns.fd, place)
    else:
        taken.append(place)
print(json.dumps(taken))
"""
"""For another process to look: a process's own locks don't stop itself everywhere."""


def start(code, *args):
    return subprocess.Popen([sys.executable, "-c", code, LIB, *map(str, args)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)


def say(p):
    p.stdin.write("\n")
    p.stdin.flush()


def hears(p, line):
    assert p.stdout.readline().strip() == line


@contextlib.contextmanager
def running(*ps):
    try:
        yield ps
    finally:
        for p in ps:
            p.kill()
            p.communicate()


def taken(path):
    """The places that other processes than the asked one hold."""
    with running(start(PLACES_TAKEN, path)) as (p,):
        return json.loads(p.stdout.readline())


@contextlib.contextmanager
def without_waiting():
    """Inside, `Turns` may not sleep: that it doesn't wait is shown without a clock."""
    def sleep(_):
        raise AssertionError("it waited")

    with pytest.MonkeyPatch.context() as m:
        m.setattr(turns_module.time, "sleep", sleep)
        yield


@pytest.fixture
def holder(tmp_path):
    with running(start(HOLD, tmp_path / "turn")) as (p,):
        hears(p, "held")
        yield p


@pytest.fixture
def turns(tmp_path):
    lines = []
    t = Turns(str(tmp_path / "turn"), max_turn_s=0.4, log=lines.append)
    t.lines = lines
    yield t
    t.close()


def test_alone_there_is_no_wait(turns):
    with without_waiting():
        for _ in range(100):
            with turns.turn():
                pass
    assert not turns.lines


def test_a_holder_that_hangs_costs_one_wait(turns, holder):
    with turns.turn() as waited:
        assert waited >= 0.4
    assert len(turns.lines) == 1 and "updating without one" in turns.lines[0]
    with without_waiting():
        for _ in range(50):
            with turns.turn():
                pass
    assert len(turns.lines) == 1
    say(holder)  # it goes on
    hears(holder, "freed")
    with without_waiting(), turns.turn():
        assert len(turns.lines) == 2 and "taking turns again" in turns.lines[1]
        assert turns.gave_up_at is None


def test_a_second_hang_is_logged_too(turns, holder):
    with turns.turn():
        assert len(turns.lines) == 1
    say(holder)
    hears(holder, "freed")
    say(holder)  # it takes another turn before anybody else has had one, and hangs again
    hears(holder, "held")
    with turns.turn() as waited:
        assert waited >= 0.4
    assert len(turns.lines) == 2 and "updating without one" in turns.lines[1]


def test_a_holder_that_dies_holds_nobody_up(tmp_path, holder):
    t = Turns(str(tmp_path / "turn"), max_turn_s=60, log=print)
    holder.kill()
    holder.wait()
    with t.turn() as waited:
        assert waited < 60
    assert t.gave_up_at is None
    t.close()


def test_an_update_that_fails_frees_the_turn(turns, tmp_path):
    with pytest.raises(ZeroDivisionError), turns.turn():
        assert taken(tmp_path / "turn") == [0]
        1 / 0
    assert taken(tmp_path / "turn") == []


def test_an_error_in_the_line_frees_its_places(turns, holder, tmp_path, monkeypatch):
    def fail(*_):
        raise KeyboardInterrupt

    with monkeypatch.context() as m, pytest.raises(KeyboardInterrupt):  # while it waits at place 1
        m.setattr(turns_module.time, "sleep", fail)
        with turns.turn():
            pass
    assert taken(tmp_path / "turn") == [0]  # the holder's
    with turns.turn():
        assert len(turns.lines) == 1  # it has given up
    say(holder)
    hears(holder, "freed")
    for where, what in ((turns, "log"), (turns_module.os, "write")):  # at place 0, on the way into its turn
        with monkeypatch.context() as m, pytest.raises(KeyboardInterrupt):
            turns.gave_up_at = b""
            m.setattr(where, what, fail)
            with turns.turn():
                pass
        assert taken(tmp_path / "turn") == [], what


def test_first_come_first_served(tmp_path, holder):
    order, ps = tmp_path / "order", []
    try:
        for k in range(6):  # each only once the one before is in the line
            ps.append(start(ONE_TURN, tmp_path / "turn", order, k))
            while taken(tmp_path / "turn") != list(range(k + 2)):
                assert ps[-1].poll() is None
        say(holder)
        assert [p.wait(120) for p in ps] == [0] * 6
    finally:
        for p in ps:
            p.kill()
            p.communicate()
    assert order.read_text() == "012345"


@pytest.mark.parametrize("runs", [2, 4, 6])
def test_runs_update_one_at_a_time_and_all_go_on(tmp_path, runs):
    with running(*(start(RUN, tmp_path / "turn", 0.005, 0.03, 5) for _ in range(runs))) as ps:
        for p in ps:
            hears(p, "ready")
        for p in ps:
            say(p)
        for p in ps:
            hears(p, "had a turn")
        spans = [json.loads(p.stdout.readline()) for p in ps]
    every = sorted(tuple(x) for s in spans for x in s)
    assert all(a[1] <= b[0] + 1e-3 for a, b in zip(every, every[1:]))
    counts = [len(x) for x in spans]
    assert min(counts) >= 0.7 * max(counts), counts


def test_a_long_line_isnt_a_stuck_run(tmp_path):
    lines, waits = [], []
    t = Turns(str(tmp_path / "turn"), max_turn_s=1.0, log=lines.append)
    with running(*(start(RUN, tmp_path / "turn", 0.0, 0.3, 3600) for _ in range(5))) as ps:
        for p in ps:
            hears(p, "ready")
            say(p)
        for p in ps:
            hears(p, "had a turn")
        for _ in range(3):
            with t.turn() as waited:
                waits.append(waited)
    t.close()
    assert max(waits) > 1.0 and not lines


def test_the_lines_of_two_gpus_are_two(tmp_path, holder):
    t = Turns(str(tmp_path / "another"), max_turn_s=60, log=print)
    with without_waiting(), t.turn():
        pass
    t.close()


def test_a_gpu_has_one_path_for_each_user(device, monkeypatch):
    mine = gpu_path(device)
    assert mine == gpu_path(torch.device(device)) != gpu_path("cpu" if torch.device(device).type != "cpu" else "mps")
    others = []
    for user in (0, 1000):
        monkeypatch.setattr(os, "getuid", lambda: user, raising=False)  # noqa: B023
        others.append(gpu_path(device))
    assert others[0] != others[1]


def test_a_limit_is_needed(tmp_path):
    with pytest.raises(ValueError):
        Turns(str(tmp_path / "turn"), max_turn_s=0, log=print)


@pytest.mark.parametrize("kind", ["stack", "lstm-norm"])
def test_a_training_in_turns_is_the_same_to_the_bit(kind, device, testcore, tmp_path, monkeypatch):
    monkeypatch.setattr(torch.backends.cudnn, "deterministic", True)
    want, rows = whole_training(testcore, device, str(tmp_path / "a.pt"), kind, True)
    other = start(RUN, tmp_path / "turn", 0.0, 0.05, 3600)  # beside a run that is nearly always in its turn
    lines = []
    turns = Turns(str(tmp_path / "turn"), max_turn_s=60, log=lines.append)
    with running(other):
        hears(other, "ready")
        say(other)
        hears(other, "had a turn")
        got, got_rows = whole_training(testcore, device, str(tmp_path / "b.pt"), kind, True, turns=turns)
    turns.close()
    waits = [r.pop("turn_wait_s") for r in got_rows]
    assert max(waits) > 0.01 and not lines and "turn_wait_s" not in rows[0]
    assert all(torch.equal(a, b) for a, b in zip(want, got)) and rows == got_rows


def test_only_the_update_is_in_the_turn(device, testcore, tmp_path, monkeypatch):
    """The bits don't show it: in or out of its turn an update computes the same."""
    events, envs, steps = [], 4, 12

    class Watched:
        @contextlib.contextmanager
        def turn(self):
            events.append("turn")
            yield 0.0
            events.append("over")

    def watch(owner, name, only_after=None):
        real = getattr(owner, name)

        def wrapped(*a, **kw):
            heard = only_after is None or events[-1:] == [only_after]
            if heard:
                events.append(name)
            out = real(*a, **kw)
            if heard:
                events.append(name + " done")
            return out

        monkeypatch.setattr(owner, name, wrapped)

    for name in ("_rollout", "_update", "save"):
        watch(overlap.OverlapTrainer, name)
    watch(torch.cuda, "synchronize", only_after="_update done")  # others happen, where a recording is made
    groups = overlap.make_groups(functools.partial(rl_support.testcore_env, testcore, max_episode_frames=23, obs_size=(36, 36)), envs, 2, 0.0)
    try:
        policy = ActorCritic(NatureCNN(4, (36, 36), out_dim=32), recurrent_hidden=None, heads=[Head.of("x", np.ones(144, bool))]).to(device)
        cfg = PPOConfig(**{**CLEANRL_ATARI_PPO, "num_steps": steps, "num_minibatches": 4, "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": 4})
        tr = overlap.OverlapTrainer(groups, policy, cfg, device=device, game_of_env=[0] * envs, teachers=[], total_steps=2 * envs * steps, seed=3, log=lambda row: events.append("log"), turns=Watched())
        tr.train(checkpoint_path=str(tmp_path / "c.pt"), checkpoint_every=1)
    finally:
        groups.close()
    gpu_free = ["synchronize", "synchronize done"] if torch.device(device).type == "cuda" else []
    assert events == ["_rollout", "_rollout done", "turn", "_update", "_update done", *gpu_free, "over", "log", "save", "save done"] * 2
