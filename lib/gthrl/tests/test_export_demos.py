"""export_demos.py end to end: test-core recordings, made as a person's are, exported for
first-loop's environment and read back."""

import functools
import json
import os
import shutil
from pathlib import Path

import numpy as np
import pytest

from gthrl import demos, export_demos

ENV = Path(__file__).resolve().parents[3] / "experiments/2026-12-09-first-loop/src/games.py"
TEST_GAME = demos.DemoGame(characters=("core",), character=None, character_check=None, boss=None, start_delay=0, continue_delay=0, ship_y=None)
A, L, SELECT, RIGHT = 1 << 8, 1 << 10, 1 << 2, 1 << 7  # RetroPad bits: shot, bomb (a life a frame), a coin (a life a frame), right


def record(env, directory, parts):
    """Plays ``parts`` (lists of (mask, frames)) as one sitting, a recording each, at one frame
    a step, as a person's are."""
    core, paths = env._core, []
    core.reset()
    for i, inputs in enumerate(parts):
        path = directory / ("first-loop-testcore-2026120%d-0000.gthrec" % (i + 1))
        core.start_recording(path, env.config, "first-loop-testcore", None, "human", "test", "CC0-1.0", 60)
        core.run_inputs([(m, 1) for m, n in inputs for _ in range(n)])
        core.finish_recording()
        paths.append(path)
    return paths


@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    core = os.environ.get("GTHRL_TESTCORE") or pytest.fail("run the tests through check.sh")
    tmp = tmp_path_factory.mktemp("demos")
    module = export_demos.load_env(ENV)
    protocol = dict(module.SMOKE_PROTOCOL, noop_max=3)
    env = module.make_env(module.EnvSpec.of(module.TESTCORE, protocol, core_path=core))
    autofire = [(A | RIGHT, 2), (RIGHT, 2)]
    try:
        paths = record(env, tmp / "recordings", [
            # 3 ships; autofire; a ship lost; on into the next part, which a cut at 203 leaves 3 over.
            [(SELECT, 3), (0, 20)] + autofire * 20 + [(L, 1), (0, 99)],
            [(A, 5), (0, 40), (L, 1), (0, 10), (L, 1), (0, 30), (SELECT, 2), (0, 30), (A, 8), (0, 21)],
        ])
        idle = record(env, tmp / "idle", [[(0, 20), (SELECT, 2), (0, 28)]])
    finally:
        env.close()
    out = tmp / "set"
    manifest = export_demos.export(
        paths + [idle[0].rename(idle[0].with_name("first-loop-testcore-20261209-0000.gthrec"))], out, env=ENV, game=module.TESTCORE, demo_game=TEST_GAME, protocol=protocol,
        data_dir=None, rom_dir=None, core_path=core, start_every_s=0.5, boss_lead_s=1, chunk_samples=16, jobs=2, log=lambda *_: None,
    )
    return out, manifest, paths


def test_the_manifest_matches_the_recordings_and_the_files(exported):
    out, manifest, paths = exported
    assert json.loads((out / demos.MANIFEST).read_text()) == json.loads(json.dumps(manifest))
    first, second, idle = manifest["recordings"]
    assert (first["exported"], second["exported"], idle["exported"]) == (True, True, False)
    assert idle["reason"] == "nothing to learn from: no direction, shot or bomb in its 50 frames"
    assert first["sitting"] == second["sitting"] == 0
    assert [(e["credit"], e["terminated"], e["lives_lost"]) for e in manifest["episodes"]] == [(1, True, 3), (2, False, 0)]
    # One credit runs over both recordings: a ship lost in the first, the last two in the second.
    assert (first["lives_lost"], second["lives_lost"], second["game_overs"], second["continues"]) == (1, 2, 1, 1)
    assert manifest["totals"]["steps"] == first["steps"] + second["steps"] == sum(manifest["totals"]["steps_by_character"].values()) == sum(manifest["totals"]["steps_by_stage"].values())
    for r in (first, second):
        with demos.DemoSet(out).open(r) as demo:
            assert len(demo.steps(scenes=True)) == r["steps"] and len(demo) == r["samples"] == r["observations_checked"]
    for s in manifest["start_points"]:
        assert (out / s["file"]).is_file()


def test_labels_follow_the_inputs(exported):
    out, manifest, _ = exported
    with demos.DemoSet(out).open(manifest["recordings"][0]) as demo:
        config = export_demos.load_env(ENV).game_config(export_demos.env_spec(export_demos.load_env(ENV), {"game": "first-loop-testcore", "protocol": {}, "data_dir": None, "rom_dir": None, "core_path": "x"}))
        frame, action = demo["episode_frame"], demo["action"]
        right = 3  # clockwise from up
        # Frames 24 to 103 hold right and autofire.
        inside = np.flatnonzero((frame >= 24) & (frame < 100) & demo["valid"])
        assert {config.decode(int(a))[0] for a in action[inside]} == {right}
        shot = [config.decode(int(a))[1] & 1 for a in action[inside]]
        assert shot[: len(shot) // 2 * 2] in ([1, 0] * (len(shot) // 2), [0, 1] * (len(shot) // 2))
        assert demo["firing"][inside].all()
        # The coin frames are no action, and the recording's last, cut-short step isn't either.
        assert not demo["valid"][frame < 3].any()
        assert (action[~demo["valid"]] == -1).all()
        # The score goes up a point a frame of shot: 40 here, and the last step also covers the
        # next recording's frames up to its first observation, 4 of them shot.
        score = demo["reward_terms"][:, manifest["reward_terms"].index("score")]
        assert (score[:-1].sum(), score[-1], demo["covers"][-1]) == (40, 4, 203 - 200 + 4)


def test_a_changed_observation_fails_the_recording(exported, tmp_path, monkeypatch):
    out, manifest, paths = exported
    module = export_demos.load_env(ENV)
    task = {"recording": str(paths[0]), "shard": str(out / manifest["recordings"][0]["shard"]), "env": str(ENV), "game": module.TESTCORE, "demo_game": TEST_GAME, "data_dir": None, "rom_dir": None, "core_path": os.environ["GTHRL_TESTCORE"]}
    protocol = manifest["protocol"]
    assert export_demos.replay({**task, "protocol": protocol})["compared"] == manifest["recordings"][0]["samples"]
    # Without max-pooling, or with another resize, the environment's observations differ.
    with pytest.raises(ValueError, match="isn't the environment's"):
        export_demos.replay({**task, "protocol": {**protocol, "maxpool": False, "interpolation": "bicubic"}})


def test_the_environment_starts_from_every_start_point(exported):
    out, manifest, _ = exported
    demoset = demos.DemoSet(out)
    points = demoset.start_points(safe_only=False)
    assert points and any("interval" in p["kinds"] for p in points) and any("stage_start" in p["kinds"] for p in points)
    module = export_demos.load_env(ENV)
    env = module.make_env(module.EnvSpec.of(module.TESTCORE, manifest["protocol"], core_path=os.environ["GTHRL_TESTCORE"]))
    try:
        for p in points:
            _, info = env.reset(seed=1, options={"state": demoset.state(p)})
            assert (info["ram"]["score"], info["ram"]["lives"]) == (p["score"], p["lives"])
            assert not env.step(0)[2]
    finally:
        env.close()


def steps_of(demo, steps):
    return zip(map(bytes, demo.stacked(steps, 4)), demo["action"][steps].tolist())


def read(batches):
    return sorted((bytes(o), int(a)) for b in batches for o, a in zip(b["obs"], b["action"]))


def test_batches_give_each_valid_step_once(exported):
    out, manifest, _ = exported
    demoset = demos.DemoSet(out)
    batches = list(demoset.batches(7, frame_stack=4, rng=np.random.default_rng(0), recordings_in_memory=2, scenes=True))
    assert sum(len(b["action"]) for b in batches) == manifest["totals"]["steps"]
    h, w = manifest["protocol"]["obs_size"]
    assert batches[0]["obs"].shape == (7, 4, h, w) and batches[0]["obs"].dtype == np.uint8
    allowed = set(manifest["actions"]["mask"])
    assert all(set(b["action"].tolist()) <= allowed for b in batches)
    # The same steps as reading them in order.
    expected = []
    for r in demoset.recordings():
        with demoset.open(r) as demo:
            expected += list(steps_of(demo, demo.steps(scenes=True)))
    assert read(batches) == sorted(expected)
    assert list(demoset.batches(7, frame_stack=4, rng=np.random.default_rng(0), recordings_in_memory=2, scenes=True, characters=["nobody"])) == []


def test_export_refuses_a_used_directory(exported):
    out, manifest, paths = exported
    with pytest.raises(SystemExit, match="isn't empty"):
        export_demos.export(paths, out, env=ENV, game="first-loop-testcore", demo_game=TEST_GAME, data_dir=None, rom_dir=None, core_path=None, start_every_s=1, boss_lead_s=1, chunk_samples=16, jobs=1)


# --- Two characters, a gap, a join and an episode's end, to the frame

# The score's hundreds (a BCD byte) stand for the character: shots between the credits change it.
TWO = demos.DemoGame(characters=("Red", "Blue"), character=2, character_check=None, boss=None, start_delay=0, continue_delay=0, ship_y=None)


@pytest.fixture(scope="module")
def two(tmp_path_factory):
    """Red's credit is frames 1 to 57 of the first recording: a coin at 15 inside a step that
    also shoots, a fresh press in the next one, a coin at 25 on the frame after an observation
    (so the harness drops that sample), ships lost from 41 on. Blue's begins at 165 and runs
    into the second recording, the first stopping 3 frames past its last observation."""
    tmp = tmp_path_factory.mktemp("two")
    module = export_demos.load_env(ENV)
    protocol, core = dict(module.SMOKE_PROTOCOL, noop_max=3), os.environ["GTHRL_TESTCORE"]
    env = module.make_env(module.EnvSpec.of(module.TESTCORE, protocol, core_path=core))
    first = [(SELECT, 3), (0, 9), (A, 2), (SELECT, 1), (0, 1), (A, 2), (0, 6), (SELECT, 1), (0, 15)]
    first += [(L, 1), (0, 3)] * 5 + [(A, 100), (0, 4), (SELECT, 2), (0, 17)]
    assert sum(n for _, n in first) == 183
    try:
        paths = record(env, tmp / "recordings", [first, [(A, 8), (0, 32)]])
    finally:
        env.close()
    export_demos.export(
        paths, tmp / "set", env=ENV, game=module.TESTCORE, demo_game=TWO, protocol=protocol, data_dir=None, rom_dir=None, core_path=core,
        start_every_s=0.5, boss_lead_s=1, chunk_samples=16, jobs=2, log=lambda *_: None,
    )
    task = {"recording": str(paths[0]), "env": str(ENV), "game": module.TESTCORE, "protocol": protocol, "data_dir": None, "rom_dir": None, "core_path": core}
    return demos.DemoSet(tmp / "set"), task


def test_runs_break_at_gaps_joins_and_episode_ends(two):
    demoset, _ = two
    frames = []
    for r in demoset.recordings():
        with demoset.open(r) as demo:
            frames.append([demo["episode_frame"][a:b].tolist() for a, b in demo.runs()])
            for a, b in demo.runs():
                assert len(set(demo["episode"][a:b].tolist())) == 1
    every = lambda a, b: list(range(a, b + 1, 4))  # noqa: E731
    assert frames == [[every(4, 20), every(28, 56), every(168, 180)], [every(4, 36)]]


def test_a_press_after_a_coin_is_a_shot(two):
    demoset, _ = two
    with demoset.open(demoset.recordings()[0]) as demo:
        at = {f: i for i, f in enumerate(demo["episode_frame"].tolist())}
        # The step with the coin is no action, so nothing was held before the press after it.
        assert [bool(demo["valid"][at[f]]) for f in (8, 12, 16, 20)] == [True, False, True, True]
        assert [int(demo["action"][at[f]]) for f in (8, 12, 16, 20)] == [0, -1, 1, 0]


def test_a_character_s_batches_hold_only_its_steps(two):
    demoset, _ = two
    both = demoset.recordings()[0]
    assert both["characters"] == ["Blue", "Red"]
    assert [len(demoset.recordings([c])) for c in ("Red", "Blue")] == [1, 2]
    of = {e["index"]: e["character"] for e in demoset.manifest["episodes"]}
    batches = functools.partial(demoset.batches, 5, frame_stack=4, recordings_in_memory=1, scenes=True)
    seen = {}
    for c in ("Red", "Blue"):
        expected = []
        for r in demoset.recordings():
            with demoset.open(r) as demo:
                steps = [i for i in demo.steps(scenes=True) if of[int(demo["episode"][i])] == c]
                expected += steps_of(demo, steps) if steps else []
        seen[c] = read(batches(rng=np.random.default_rng(0), characters=[c]))
        assert len(seen[c]) == demoset.manifest["totals"]["steps_by_character"][c] == 12
        assert seen[c] == sorted(expected)
    assert seen["Red"] != seen["Blue"]
    assert {p["character"] for p in demoset.start_points(safe_only=False, characters=["Red"])} == {"Red"}


def test_scenes_are_the_caller_s_choice(two, tmp_path):
    demoset, _ = two
    shutil.copytree(demoset.root, tmp_path / "set")
    entry = demoset.recordings()[1]
    path = tmp_path / "set" / entry["labels"]
    with np.load(path) as z:
        labels = dict(z)
    labels["scene"][:3] = True  # the test core has no scenes
    np.savez_compressed(path, **labels)
    changed = demos.DemoSet(tmp_path / "set")
    with changed.open(entry) as demo:
        assert demo.steps(scenes=True).tolist() == list(range(9))
        assert demo.steps(scenes=False).tolist() == list(range(3, 9))
    count = lambda **k: sum(len(b["action"]) for b in changed.batches(5, frame_stack=1, rng=np.random.default_rng(0), recordings_in_memory=1, **k))  # noqa: E731
    assert (count(scenes=True), count(scenes=False)) == (24, 21)
    with pytest.raises(TypeError, match="scenes"):
        count()


# --- Start points that aren't safe


class Hazard:
    """The environment's core in a game that hits a ship left idle for ``after`` frames: it
    takes a life on that frame, or (``by`` "y") sends the ship below the screen before the life
    goes. Only with two lives or fewer, so other points stay safe."""

    def __init__(self, core, after, by):
        self._core, self._after, self._by, self._idle = core, after, by, 0

    def __getattr__(self, name):
        return getattr(self._core, name)

    def unserialize(self, state):
        self._idle = 0
        self._core.unserialize(state)

    def run_inputs(self, inputs):
        for mask, n in inputs:
            for _ in range(n):
                self._idle = 0 if mask else self._idle + 1
                hit = self._by == "lives" and self._idle == self._after and self._core.memory(2)[8] <= 2
                self._core.run_inputs([(L if hit else mask, 1)])

    def read_ram(self, config):
        ram, ended = self._core.read_ram(config)
        return {**ram, "y": -16 if self._by == "y" and self._idle >= self._after and ram["lives"] <= 2 else 64}, ended


@pytest.mark.parametrize("by", ["lives", "y"])
def test_a_start_the_longest_noop_start_loses_is_marked(two, tmp_path, monkeypatch, by):
    demoset, task = two
    game = demos.DemoGame(**{**vars(TWO), "ship_y": (32, 272)})
    opened = export_demos.open_env

    def open_env(t):
        env = opened(t)
        env._core = Hazard(env._core, env.noop_max + env.frameskip, by)
        return env

    monkeypatch.setattr(export_demos, "open_env", open_env)
    # Five ships at 40, two at 52.
    points = export_demos.save_starts({**task, "demo_game": game, "frames": [40, 52], "out": str(tmp_path)})
    assert [(p["frame"], p["survives_noops"]) for p in points] == [(40, True), (52, False)]


def test_safe_only_leaves_out_the_unsafe_starts(two):
    demoset = demos.DemoSet(two[0].root)
    points = demoset.manifest["start_points"]
    assert len(points) >= 2 and all(p["survives_noops"] for p in points)
    points[0]["survives_noops"] = False
    assert demoset.start_points(safe_only=True) == points[1:]
    assert demoset.start_points(safe_only=False) == points
