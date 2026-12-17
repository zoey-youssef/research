"""gthrl.speed.count_runs: the number of runs a machine is fastest with."""

import gc
import json
import os
import subprocess
import sys
import time

import pytest
import torch

from gthrl.speed import count_runs, profile_run, share


def cell(busy=5.3):
    return {"gpu_live_bytes": 3.2e9, "gpu_reserved_bytes": 5.31e9, "gpu_outside_bytes": 0.45e9, "ram_outside_gpu_bytes": 6e9, "busy_cores": busy}


def needs(cpus=16.0, **cells):
    return {"machine": {"gpu_memory_counts_as_ram": False, "usable_cpus": cpus}, "shared": {"ram_bytes": 1.25e9, "busy_cores": 2.5}, "cells": cells or {"stack": cell()}}


@pytest.mark.parametrize("speeds, guess, top, best, tried", [
    ([600, 880, 920], 2, 2, 2, {1, 2}),  # the memory ends it
    ([600, 880, 890, 2000], 2, 4, 2, {1, 2, 3}),  # 1% isn't worth a run, and nothing past it is tried
    ([600, 1250, 1410, 1420], 1, 6, 3, {1, 2, 3, 4}),
    ([600, 590, 580], 3, 3, 1, {1, 2, 3}),
    ([600, 880, None], 2, 3, 2, {1, 2, 3}),
    ([600, None, None], 3, 3, 1, {1, 2, 3}),
    ([600, None, 900, 1200], 2, 4, 1, {1, 2}),  # two didn't fit, so no more are tried
    ([None], 1, 1, 0, {1}),
])
def test_the_search(speeds, guess, top, best, tried):
    seen = set()

    def speed(n):
        seen.add(n)
        return speeds[n - 1]

    assert count_runs.search(guess, top, speed) == best and seen == tried


def test_what_the_cpu_feeds():
    assert [share.cpu_feeds(needs(), ["stack"], c) for c in (4, 8, 13.1, 16, 64)] == [0, 1, 2, 2, 11]
    assert share.cpu_feeds(needs(a=cell(5), b=cell(1)), ["a", "b"], 13.6) == 3  # 2.5 + 5 + 1 + 5
    assert share.most(needs(a=cell(), b={**cell(), "gpu_live_bytes": 1e9}), "a", "b", gpu_free=10e9, ram_free=99e9, margin=0.1) == (3, "GPU memory")


def test_a_container_s_cpus(tmp_path):
    assert share.cpu_quota(str(tmp_path)) == float("inf")
    (tmp_path / "cpu.max").write_text("750000 100000\n")
    assert share.cpu_quota(str(tmp_path)) == 7.5
    (tmp_path / "cpu.max").write_text("max 100000\n")
    assert share.cpu_quota(str(tmp_path)) == float("inf")
    v1 = tmp_path / "v1" / "cpu"
    v1.mkdir(parents=True)
    (v1 / "cpu.cfs_period_us").write_text("100000\n")
    for quota, cpus in (("-1", float("inf")), ("400000", 4.0)):
        (v1 / "cpu.cfs_quota_us").write_text(quota + "\n")
        assert share.cpu_quota(str(tmp_path / "v1")) == cpus
    assert 1 <= share.usable_cpus() <= os.cpu_count()


HAS = {"cpu": "a CPU", "usable_cpus": 16.0, "physical_cores": 8, "logical_cores": 16, "ram_bytes": 128e9, "gpu_memory_counts_as_ram": False, "gpu": "a card", "gpu_bytes": 25e9, "gpu_driver": "1.0"}
QUIET = {"gpu_bytes": 0.8e9, "gpu_busy_share": 0.05, "cpu_threads": 0.5, "ram_free_bytes": 120e9}
ONE = {1: (600, 0.57, 7.9), 2: (880, 0.96, 10.5), 3: (890, 0.98, 12.0)}
"""{runs: (steps/s in all, GPU busy, CPU threads busy)}."""


def report(cells, sps, gpu, threads, others=0.3, caps=0.0):
    runs = [{"sps": x, "iterations": [{"rollout_s": 2.0, "env_wait_s": 1.0, "turn_wait_s": 0.5, "update_s": 1.5}]} for x in (sps if isinstance(sps, list) else [sps / len(cells)] * len(cells))]
    return {"cells": cells, "fits": True, "why_not": None, "usable_cpus": 16.0, "runs": runs, "gpu_caps_bytes": [caps] * len(cells),
            "plain": {"gpu": {"busy_share": gpu}, "cpu": {"logical_cores": 16, "busy_cores_mean": threads + others}, "processes": {"trainer": {"busy_cores": threads}}}}


def stopped(cells, why, limit):
    return {"cells": cells, "fits": False if limit else None, "why_not": why, "stopped": why, "limit": limit, "usable_cpus": 16.0, "gpu_caps_bytes": [3.6e9] * len(cells), "runs": [{} for _ in cells]}


class Machine:
    """Stands in for the trials and the look at what others use. ``speeds`` as `ONE`, or a report; ``used``: what
    each look finds, the last one from then on."""

    def __init__(self, speeds, used=(QUIET,), alone=None):
        self.speeds, self.used, self.alone, self.asked, self.looks = speeds, list(used), alone or {"stack": 600}, [], 0

    def look(self):
        self.looks += 1
        return self.used[min(self.looks, len(self.used)) - 1]

    def profile(self, name, cases, *more):
        self.asked.append((name, cases, more))
        out = {}
        for case in cases:
            cells = share.parse_case(case)
            x = self.speeds[len(cells)]
            x = x.pop(0) if isinstance(x, list) else x
            if isinstance(x, Exception):
                raise x
            out[case] = x if isinstance(x, dict) else report(cells, *((self.alone[cells[0]], *x[1:]) if name.startswith("alone") else x), caps=0.0 if name.startswith("alone") else 3.6e9)
        return out, needs(**{c: {**cell(), "sps_alone": v} for c, v in self.alone.items()}), "needs.json"


def ask(machine, *options, cells=("stack",), card="9", has=HAS):
    a, _ = count_runs.parse(["--cells", *cells, "--cache", "-", "--margin", "0.12", "--scale", "smoke", "--testcore", "-", "--at", "start", "--ram-cap-gb", "99", "--card-cap-gb", card, *options])
    return count_runs.count(a, {"game": "x"}, has, machine.profile, machine.look)


@pytest.mark.parametrize("card, speeds, runs, limit", [
    ("9", ONE, 2, "GPU memory"),
    ("24", ONE, 2, "GPU"),
    ("24", {1: (970, 0.3, 8.0), 2: (1250, 0.48, 13.3), 3: (1410, 0.5, 14.9), 4: (1420, 0.5, 15.3)}, 3, "CPU"),
    ("24", {**ONE, 2: stopped(["stack"] * 2, "RAM: 99.1 GB", "RAM")}, 1, "RAM"),
])
def test_the_answer_says_why(card, speeds, runs, limit):
    machine = Machine(speeds)
    found = ask(machine, card=card)
    assert (found["runs"], found["limit"], found["doubts"]) == (runs, limit, [])
    assert found["guess"]["runs"] == 2 and found["guess"]["cpu_feeds"] == 2
    assert found["measured"][0]["waiting_for_games_share"] == 0.25 and "steps/s in all" in found["why"] and found["in_use"] == QUIET
    assert machine.asked[0] == ("alone", ["stack"], ("--gpu-cap-gb", "0")) and machine.asked[1] == ("2", ["stack+stack"], ("--needs", "needs.json", "--margin", "0.12"))


def test_the_answer_is_what_a_trainer_s_job_takes():
    found = ask(Machine(ONE))
    assert found["start"] == [{"cell": "stack", "gpu_cap_gb": 3.6}] * 2 and (found["margin"], found["needs"]) == (0.12, "needs.json")
    assert ask(Machine({1: (600, 0.5, 8.0), 2: (590, 0.9, 9.0)}))["start"] == [{"cell": "stack", "gpu_cap_gb": 0.0}]


CRASH = stopped(["stack"] * 2, "0-stack-seed1 ended with exit code 3221225477 (its trainer.log says why)", None)


def test_a_trial_that_fails_for_another_reason_isnt_too_many_runs():
    machine = Machine({**ONE, 2: [CRASH, (880, 0.96, 10.5)]})
    assert ask(machine)["runs"] == 2 and [x[0] for x in machine.asked] == ["alone", "2", "2-again"]
    with pytest.raises(SystemExit, match="failed twice without reporting that memory ran out.*3221225477"):
        ask(Machine({**ONE, 2: CRASH}))
    with pytest.raises(SystemExit, match="failed twice"):
        ask(Machine({**ONE, 1: stopped(["stack"], "warming up took over 900 s", None)}))


def test_a_profile_that_dies_is_a_failed_trial(tmp_path):
    died = subprocess.CalledProcessError(3, "profile_run")
    machine = Machine({**ONE, 2: [died, (880, 0.96, 10.5)]})
    assert ask(machine)["runs"] == 2 and [x[0] for x in machine.asked] == ["alone", "2", "2-again"]
    with pytest.raises(SystemExit, match="failed twice.*profile_run ended with exit code 3"):
        ask(Machine({**ONE, 2: died}))
    with pytest.raises(subprocess.CalledProcessError):  # what a real one raises
        count_runs.run_profile(["--no-such-option"], str(tmp_path / "out"), ["stack"])


def test_what_others_have_on_the_card_is_left_to_them():
    """Two need 8.07 GB with their caps: under a limit of 8.5 they fit beside nothing, and not beside 0.8 GB."""
    assert [ask(Machine(ONE, [{**QUIET, "gpu_bytes": x}]), card="8.5")["runs"] for x in (0.0, 0.8e9)] == [2, 1]


@pytest.mark.parametrize("used, why", [
    ({"gpu_bytes": 5e9}, "5.0 GB of GPU memory are in use by others"), ({"gpu_busy_share": 0.9}, "GPU 90% busy"), ({"cpu_threads": 6.0}, "6.0 of 16 CPU threads busy"),
    ({"ram_free_bytes": 50e9}, "50.0 GB of RAM are free"), ({"gpu_bytes": None}, "doesn't say"),
])
def test_a_busy_machine_isnt_measured_or_not_relied_on(used, why):
    machine = Machine(ONE, [{**QUIET, **used}])
    with pytest.raises(SystemExit, match="the machine is busy.*" + why):
        ask(machine)
    assert not machine.asked
    (doubt,) = ask(Machine(ONE, [QUIET, QUIET, {**QUIET, **used}]))["doubts"]  # somebody came while it measured
    assert doubt.startswith("after 2: ") and why in doubt


def test_others_on_the_cpu_during_a_trial():
    busy = Machine({**ONE, 2: report(["stack"] * 2, 880, 0.96, 10.5, others=4.0)})
    assert ask(busy)["doubts"] == ["others kept 4.0 CPU threads busy during stack+stack"]
    assert ask(Machine({**ONE, 2: report(["stack"] * 2, 880, 0.96, 6.5, others=4.0)}), has={**HAS, "usable_cpus": 8.0})["doubts"] == []  # a container: the rest are other people's


def test_one_run_that_needs_a_cap():
    over = {**report(["stack"], 600, 0.57, 7.9), "fits": False, "why_not": "GPU memory: 6.56 GB in use, over the cap of 6", "limit": "GPU memory"}
    machine = Machine({1: [over, (590, 0.57, 7.9)]})
    found = ask(machine, card="6")
    assert found["runs"] == 1 and found["start"] == [{"cell": "stack", "gpu_cap_gb": 3.6}] and [x[0] for x in machine.asked] == ["alone", "1"]


def test_a_slow_cell_counts_as_much_as_a_fast_one():
    """b runs at 100 steps/s alone. Beside a it adds 80: 8% of the total, and 0.8 of a run."""
    machine = Machine({1: (0, 0.5, 8.0), 2: report(["a", "b"], [990, 80], 0.9, 10.0)}, alone={"a": 1000, "b": 100})
    found = ask(machine, cells=("a", "b"))
    assert found["runs"] == 2 and found["measured"][1]["worth"] == pytest.approx(0.99 + 0.8)
    assert [x["cell"] for x in found["start"]] == ["a", "b"]
    assert ask(Machine({1: (0, 0.5, 8.0), 2: report(["a", "b"], [400, 62], 0.9, 10.0)}, alone={"a": 1000, "b": 10}), cells=("a", "b"))["runs"] == 2  # fewer steps/s in all than a alone


def test_the_time_limit(monkeypatch):
    monkeypatch.setattr(count_runs.time, "monotonic", lambda: 1000.0)  # Windows' clock may not move for 16 ms
    machine = Machine(ONE)
    found = ask(machine, "--max-minutes", "0")
    assert found["runs"] == 1 and found["doubts"][0].startswith("unfinished") and len(machine.asked) == 1
    over = {**report(["stack"], 600, 0.57, 7.9), "fits": False, "why_not": "GPU memory: 6.56 GB in use, over the cap of 6", "limit": "GPU memory"}
    with pytest.raises(SystemExit, match="--max-minutes 0 had passed before any"):
        ask(Machine({1: over}), "--max-minutes", "0", card="6")


def test_a_limit_over_what_there_is():
    a, _ = count_runs.parse(["--cells", "stack", "--cache", "-", "--margin", "0.12", "--scale", "smoke", "--testcore", "-", "--at", "start", "--ram-cap-gb", "99", "--card-cap-gb", "9"])
    count_runs.check_caps(a, HAS)
    for k, v in (("gpu_bytes", 8e9), ("ram_bytes", 64e9)):
        with pytest.raises(SystemExit, match="more than"):
            count_runs.check_caps(a, {**HAS, k: v})


@pytest.fixture
def command(tmp_path, monkeypatch, capsys):
    """``command(*options, machine=, has=)``: (exit code, the answer, all it printed) of the whole command, its
    trials and its machine made up."""
    core, networks = tmp_path / "core.so", tmp_path / "networks"
    core.write_bytes(b"a core")
    (networks / "stack-seed1").mkdir(parents=True)
    (networks / "stack-seed1" / "checkpoint.pt").write_bytes(b"weights")
    code = tmp_path / "code.py"
    code.write_text("1")
    monkeypatch.setattr(count_runs, "code_files", lambda: [str(code)])
    monkeypatch.setattr(sys, "path", list(sys.path))
    before = set(sys.modules)

    def run(*options, machine=None, has=HAS, plain=("--plain-s", "90")):
        machine = machine or Machine(ONE)
        monkeypatch.setattr(profile_run, "machine", lambda gpu: dict(has))
        monkeypatch.setattr(count_runs, "in_use", machine.look)

        def run_profile(rest, out, cases, *more):
            reports, its, _ = machine.profile(os.path.basename(out), cases, *more)
            os.makedirs(out)
            with open(os.path.join(out, "needs.json"), "w", encoding="utf-8") as f:
                json.dump(its, f)
            return reports, its, f.name

        monkeypatch.setattr(count_runs, "run_profile", run_profile)
        code = count_runs.main(["--cells", "stack", "--cache", str(tmp_path / "counts"), "--margin", "0.12", "--scale", "smoke", "--testcore", str(core), "--at", "start",
                                "--networks", str(networks), "--ram-cap-gb", "99", "--card-cap-gb", "9", *plain, *options])
        said = capsys.readouterr().out
        return code, json.loads(said.splitlines()[-1]), said, machine

    run.tmp = tmp_path
    yield run
    for name in set(sys.modules) - before:
        if getattr(sys.modules[name], "__file__", None) and sys.modules[name].__file__.startswith(profile_run._SRC):
            del sys.modules[name]  # its names (games, settings) are too common to leave behind


def test_a_known_answer_isnt_measured_again(command):
    code, first, _, machine = command()
    assert code == 0 and first["runs"] == 2 and len(machine.asked) == 2
    code, known, said, machine = command()
    assert (code, known) == (0, first) and not machine.asked
    assert all("  %s: " % k in said for k in first["key"]) and '"margin": 0.12' in said
    code, again, _, machine = command("--again", machine=Machine({**ONE, 2: (500, 0.96, 10.5)}))
    assert again["runs"] == 1 and len(machine.asked) == 2
    assert command()[1]["runs"] == 1  # the new one took its place


def test_everything_that_changes_the_answer_is_in_the_key(command):
    def measured(*options, **kw):
        return bool(command(*options, **kw)[3].asked)

    assert measured() and not measured()
    for options in (["--take-turns"], ["--evaluator", "idle"], ["--warmup-iterations", "1"], ["--margin", "0.2"], ["--card-cap-gb", "10"], ["--ram-cap-gb", "98"], ["--cells", "stack", "stack"]):
        assert measured(*options), options
    assert measured(plain=("--plain-s", "2"))
    for k, v in (("gpu", "another"), ("gpu_driver", "2.0"), ("cpu", "another"), ("usable_cpus", 15.0), ("ram_bytes", 127e9)):
        assert measured(has={**HAS, k: v}), k
    for path in ("core.so", "networks/stack-seed1/checkpoint.pt", "code.py"):
        (command.tmp / path).write_bytes(b"changed")
        assert measured(), path
    assert not measured() and not measured("--max-minutes", "60")
    with pytest.MonkeyPatch.context() as m:
        m.setattr(count_runs.importlib.metadata, "version", lambda name: "9.9")
        assert measured()


def test_an_option_is_in_the_key_unless_it_is_named():
    a, _ = count_runs.parse(["--cells", "stack", "--cache", "-", "--margin", "0.12", "--scale", "smoke", "--testcore", "-", "--at", "start", "--ram-cap-gb", "99", "--card-cap-gb", "9"])
    assert count_runs.NOT_IN_KEY <= set(vars(a))
    assert set(vars(a)) - count_runs.NOT_IN_KEY == {
        "cells", "margin", "scale", "at", "ram_cap_gb", "card_cap_gb", "evaluator", "update_share", "take_turns", "conv_tf32", "encoder_kernels", "warmup_iterations", "plain_s", "profile_s", "trace_s"}


def test_an_answer_in_doubt_isnt_kept(command):
    code, found, _, _ = command(machine=Machine(ONE, [QUIET, {**QUIET, "gpu_busy_share": 0.5}]))
    assert code == count_runs.DOUBTFUL and found["doubts"]
    with pytest.raises(SystemExit, match="failed twice"):
        command(machine=Machine({**ONE, 2: CRASH}))
    assert command()[3].asked  # nothing was known
    code, found, _, machine = command(machine=Machine(ONE, [{**QUIET, "gpu_bytes": 5e9}]))  # known, and the machine is busy now
    assert code == count_runs.DOUBTFUL and not machine.asked and "now: 5.0 GB" in found["doubts"][0]


def test_a_known_answer_whose_runs_dont_fit_now(command):
    """Two need 8.07 GB with the smallest caps and take 8.1 with theirs, under a limit of 9."""
    def known(gpu_bytes):
        code, found, _, machine = command(machine=Machine(ONE, [{**QUIET, "gpu_bytes": gpu_bytes}]))
        assert not machine.asked and found["runs"] == 2 and code == (count_runs.DOUBTFUL if found["doubts"] else 0)
        return found

    assert command(machine=Machine(ONE, [{**QUIET, "gpu_bytes": 0.78e9}]))[0] == 0
    assert known(0.78e9)["doubts"] == []
    (doubt,) = known(1.45e9)["doubts"]  # less than `IDLE` allows
    assert doubt == "now: 2 runs no longer fit: GPU memory: the runs need 8.07 GB and 7.55 are free"
    found = known(0.92e9)
    assert found["doubts"] == ["now: with these caps the runs may take 8.10 GB of GPU memory and 8.08 are free; they still fit with caps of 3.58, 3.58 GB"]
    os.remove(found["needs"])
    assert "is gone" in known(0.78e9)["doubts"][0]


def test_a_known_answer_without_a_cap_takes_what_it_took_alone(tmp_path):
    (tmp_path / "needs.json").write_text(json.dumps(needs()))
    a, _ = count_runs.parse(["--cells", "stack", "--cache", "-", "--margin", "0.12", "--scale", "smoke", "--testcore", "-", "--at", "start", "--ram-cap-gb", "99", "--card-cap-gb", "6.5"])
    found = {"needs": str(tmp_path / "needs.json"), "start": [{"cell": "stack", "gpu_cap_gb": 0.0}]}
    assert count_runs.outgrown(found, {"gpu_bytes": 0.7e9}, a) == []
    assert "may take 5.76 GB" in count_runs.outgrown(found, {"gpu_bytes": 0.8e9}, a)[0]


def test_the_game_s_file_is_in_the_key(tmp_path, monkeypatch, command):
    import shutil

    import gtharness.env

    shutil.copytree(gtharness.env.GAMES_DIR / "gunbird", tmp_path / "games" / "gunbird")
    monkeypatch.setattr(gtharness.env, "GAMES_DIR", tmp_path / "games")
    monkeypatch.setattr(gtharness.env, "core_library", lambda data_dir, core: str(tmp_path / "core.so"))
    a, _ = count_runs.parse(["--cells", "stack", "--cache", "-", "--margin", "0.12", "--scale", "full", "--data-dir", "-", "--rom-dir", "-", "--at", "start", "--ram-cap-gb", "99", "--card-cap-gb", "9"])
    before = count_runs.what(a, HAS)
    assert before["game"] == "gunbird" and count_runs.what(a, HAS) == before
    with open(tmp_path / "games" / "gunbird" / "game.toml", "a", encoding="utf-8") as f:
        f.write("# changed\n")
    after = count_runs.what(a, HAS)
    assert {k for k in after if after[k] != before[k]} == {"game_file_sha256"}


def test_what_runs_here_is_in_the_code():
    names = {os.path.relpath(p, os.path.dirname(os.path.dirname(profile_run._LIB))) for p in count_runs.code_files()}
    ends = lambda *path: any(n.endswith(os.path.join(*path)) for n in names)  # noqa: E731
    assert ends("gthrl", "ppo.py") and ends("speed", "probe.py") and ends("gthrun", "memguard.py") and ends("src", "trainer.py") and ends("gtharness", "vecenv.py")
    assert ends("gthrl", "fused.cu")  # a kernel's change changes the speed
    assert any(os.path.basename(n).startswith("_native") and n.endswith((".so", ".pyd")) for n in names)


def test_a_profile_ends_with_what_started_it(testcore, tmp_path):
    parent = subprocess.Popen([sys.executable, "-c", "input()"], stdin=subprocess.PIPE)
    p = subprocess.Popen([sys.executable, "-I", "-B", "-X", "utf8", profile_run.__file__, "--out", str(tmp_path / "out"), "--scale", "smoke", "--device", "cpu", "--testcore", testcore, "--at", "start", "--cases", "stack",
                          "--phases", "plain", "--evaluator", "idle", "--ram-cap-gb", "6", "--card-cap-gb", "9", "--gpu-cap-gb", "0", "--plain-s", "3600", "--warmup-iterations", "1", "--stop-with", str(parent.pid)],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        curve = tmp_path / "out" / "stack" / "state" / "runs" / "0-stack-seed1" / "curve.jsonl"
        end = time.time() + 300
        while not curve.exists():
            assert p.poll() is None and time.time() < end
            time.sleep(0.1)
        parent.kill()
        parent.wait()
        said, _ = p.communicate(timeout=120)
        assert p.returncode != 0 and "which started this, is gone" in said
    finally:
        for x in (parent, p):
            x.kill()
            x.wait()


@pytest.mark.skipif(not torch.cuda.is_available(), reason="needs an NVIDIA card")
def test_the_command_on_a_card(testcore, tmp_path):
    command = [sys.executable, "-I", "-B", "-X", "utf8", count_runs.__file__, "--cells", "lstm-kick", "stack", "--cache", str(tmp_path / "counts"), "--margin", "0.5", "--take-turns",
               "--scale", "smoke", "--testcore", testcore, "--at", "start", "--ram-cap-gb", "20", "--plain-s", "2", "--warmup-iterations", "3", "--card-cap-gb", "4"]
    answers = []
    gc.collect()
    torch.cuda.empty_cache()  # to the command this process is somebody else on the card
    for _ in range(2):
        done = subprocess.run(command, capture_output=True, text=True, timeout=1200)
        assert done.returncode in (0, count_runs.DOUBTFUL), done.stdout + done.stderr
        answers.append(json.loads(done.stdout.splitlines()[-1]))
        if done.returncode == count_runs.DOUBTFUL:
            pytest.skip("the machine is in use: %s" % answers[-1]["doubts"])
    first, known = answers
    assert first["runs"] == len(first["start"]) >= 1 and first["measured"][0]["sps_total"] > 0 and first["limit"] in ("GPU", "CPU", "GPU memory", "RAM")
    assert known == first
