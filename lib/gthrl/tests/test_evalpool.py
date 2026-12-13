"""gthrl.evalpool: workers killed, crashed, hung and out of memory; nothing finished is lost."""

import json
import os
import signal
import time

import pool_tasks
import pytest

from gthrl.evalpool import OUT_OF_MEMORY_EXIT, EvalPool, TaskError, torch_out_of_memory


def pool(tmp_path, **kw):
    return EvalPool(**{"workers": 1, "initializer": None, "initargs": (), "tries": 3, "timeout_s": 60.0, "log_dir": tmp_path / "log", "memory": lambda: 123, "out_of_memory": None, **kw})


def drain(p, limit=60.0):
    out, end = {}, time.monotonic() + limit
    while p.pending():
        assert time.monotonic() < end, "still pending: %s" % p.pending()
        for key, kind, value in p.pump(wait_s=1.0):
            assert key not in out, "%s came twice" % key
            out[key] = (kind, value)
    return out


def test_a_worker_killed_mid_game_gives_the_same_games(testcore, tmp_path):
    def play(name, marked):
        with pool(tmp_path / name) as p:
            for seed in range(3):
                p.submit("seed-%d" % seed, pool_tasks.game, {"core": testcore, "seed": seed, "mark": str(tmp_path / "died") if seed in marked else None}, priority=0)
            return drain(p), p.deaths

    want, none = play("whole", ())
    got, deaths = play("killed", (1,))
    assert none == [] and [d["task"] for d in deaths] == ["seed-1"]
    assert all(kind == "done" for kind, _ in want.values()) and got == want
    assert len({json.dumps(v[1], sort_keys=True) for v in want.values()}) == 3


def test_a_game_that_always_kills_its_worker_fails_after_three_tries(tmp_path):
    with pool(tmp_path) as p:
        for i in range(4):
            p.submit(i, pool_tasks.die if i == 1 else pool_tasks.double, i, priority=0)
        out = drain(p)
    assert {k: v for k, v in out.items() if k != 1} == {0: ("done", 0), 2: ("done", 4), 3: ("done", 6)}
    assert out[1][0] == "failed" and [d["try"] for d in out[1][1]] == [1, 2, 3]
    lines = [json.loads(x) for x in (tmp_path / "log/deaths.jsonl").read_text().splitlines()]
    assert [(d["exit_code"], d["task"], d["memory"]) for d in lines] == [(5, 1, 123)] * 3


def test_a_crash_leaves_a_traceback(tmp_path):
    with pool(tmp_path, tries=1) as p:
        p.submit("crash", pool_tasks.crash, None, priority=0)
        kind, (death,) = drain(p)["crash"]
    assert kind == "failed" and death["exit_code"] != 0
    text = (tmp_path / "log" / death["log"]).read_text()
    assert "fatal" in text.lower() and "pool_tasks.py" in text


def test_a_kill_from_outside_a_hang_and_lost_memory_are_deaths(tmp_path):
    with pool(tmp_path, tries=2) as p:
        p.submit("killed", pool_tasks.slow, 1.5, priority=0)
        while not (p.worker_pids() and p._workers[0].task):
            p.pump(wait_s=0.1)
        first = p.worker_pids()[0]
        os.kill(first, getattr(signal, "SIGKILL", signal.SIGTERM))
        kind, pid = drain(p)["killed"]
        assert kind == "done" and pid != first and len(p.deaths) == 1
    with pool(tmp_path, tries=1) as p:
        p.submit("memory", pool_tasks.out_of_memory, None, priority=0)
        assert drain(p)["memory"][1][0]["exit_code"] == OUT_OF_MEMORY_EXIT
    with pool(tmp_path, tries=1) as p:
        p.submit("hung", pool_tasks.slow, 600, priority=0)
        while not (p._workers and p._workers[0].task):
            p.pump(wait_s=0.1)
        p.timeout_s = 1.0  # only now: a worker's start counts too, and may be slow
        kind, (death,) = drain(p)["hung"]
        assert kind == "failed" and "silent" in death["what"]
        p.timeout_s = 60.0
        p.submit("next", pool_tasks.double, 2, priority=1)
        assert drain(p) == {"next": ("done", 4)}


def test_torch_running_out_of_memory_is_a_death(tmp_path):
    with pool(tmp_path, tries=2, out_of_memory=torch_out_of_memory) as p:
        p.submit("memory", pool_tasks.torch_out_of_memory, None, priority=0)
        kind, deaths = drain(p)["memory"]
        assert kind == "failed" and [d["exit_code"] for d in deaths] == [OUT_OF_MEMORY_EXIT] * 2
        p.submit("wrong", pool_tasks.wrong_shape, None, priority=0)  # torch's other RuntimeErrors aren't
        assert drain(p)["wrong"][0] == "raised" and len(p.deaths) == 2
    assert torch_out_of_memory(RuntimeError("[enforce fail at alloc_cpu.cpp:116] data. DefaultCPUAllocator: not enough memory: you tried to allocate 8 bytes."))  # Windows's


def test_an_exception_is_not_retried(tmp_path):
    with pool(tmp_path) as p:
        p.submit("wrong", pool_tasks.wrong, None, priority=0)
        p.submit("next", pool_tasks.double, 2, priority=0)
        out = drain(p)
        kind, error = out["wrong"]
        assert kind == "raised" and isinstance(error, TaskError) and "a wrong checkpoint" in str(error)
        assert (error.key, error.kind) == ("wrong", "ValueError") and p.deaths == [] and out["next"] == ("done", 4)


def test_workers_that_cannot_start_stop_the_run(tmp_path):
    with pool(tmp_path, initializer=pool_tasks.bad_start) as p:
        p.submit("x", pool_tasks.double, 1, priority=0)
        with pytest.raises(RuntimeError, match="before they were ready"):
            drain(p)
        assert len(p.deaths) == 3


def test_priority_then_order(tmp_path):
    path = str(tmp_path / "order")
    with pool(tmp_path) as p:
        for text, priority in (("c", 2), ("a", 1), ("d", 2), ("b", 1)):
            p.submit(text, pool_tasks.note, (path, text), priority=priority)
        with pytest.raises(ValueError, match="already"):
            p.submit("a", pool_tasks.double, 1, priority=0)
        drain(p)
    assert open(path).read() == "abcd"


def test_an_idle_worker_s_death_costs_no_try_and_close_leaves_none(tmp_path):
    p = pool(tmp_path, tries=1, workers=2)
    p.submit("a", pool_tasks.double, 1, priority=0)
    drain(p)
    dead = p._workers[0].process
    dead.kill()
    dead.join(30)
    assert not dead.is_alive()
    p.submit("b", pool_tasks.double, 2, priority=0)
    assert drain(p) == {"b": ("done", 4)}
    p.submit("c", pool_tasks.slow, 600, priority=0)
    while not any(w.task for w in p._workers):
        p.pump(wait_s=0.1)
    processes = [w.process for w in p._workers]
    p.close()
    assert processes and not any(q.is_alive() for q in processes)
    with pytest.raises(RuntimeError, match="closed"):
        p.submit("d", pool_tasks.double, 1, priority=0)
