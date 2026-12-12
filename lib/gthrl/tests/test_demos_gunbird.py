"""The exported Gunbird set against the training environment. Needs the ROM and an export, so
CI skips it. Run it after an export (README.md, "Demonstrations"):

    GTHRL_DEMOS=<the set> GTHRL_DATA_DIR=<harness data> GTH_ROM_DIR=<ROMs> lib/gthrl/check.sh
"""

import os
import sys
from pathlib import Path

import numpy as np
import pytest

from gthrl import demos, export_demos

FIRST_LOOP = Path(__file__).resolve().parents[3] / "experiments/2026-12-09-first-loop/src"
NEEDS = ("GTHRL_DEMOS", "GTHRL_DATA_DIR", "GTH_ROM_DIR")
pytestmark = pytest.mark.skipif(not all(os.environ.get(k) for k in NEEDS), reason="needs %s" % ", ".join(NEEDS))


@pytest.fixture(scope="module")
def demoset():
    return demos.DemoSet(os.environ["GTHRL_DEMOS"])


@pytest.fixture(scope="module")
def games():
    return export_demos.load_env(FIRST_LOOP / "games.py")


@pytest.fixture
def make(games):
    """Environments of first-loop, one at a time (a process holds one core)."""
    made = []

    def build(**kwargs):
        spec = games.EnvSpec.of("gunbird", games.PROTOCOL, data_dir=os.environ["GTHRL_DATA_DIR"], rom_dir=os.environ["GTH_ROM_DIR"])
        made.append(games.make_env(spec, **kwargs))
        return made[-1]

    yield build
    for env in made:
        env.close()


def test_the_set_is_first_loop_s(demoset, games):
    m = demoset.manifest
    assert {k: tuple(v) if isinstance(v, list) else v for k, v in m["protocol"].items()} == games.PROTOCOL
    assert m["reward_weights"] == games.GUNBIRD_WEIGHTS
    assert len(m["actions"]["mask"]) == 36
    assert {e["character"] for e in m["episodes"]} <= set(demos.GAMES["gunbird"].characters)
    for r in m["recordings"]:
        assert r["exported"] or r["reason"]
        if r["exported"]:
            assert r["observations_checked"] == r["samples"]


def test_the_shard_exporter_renders_what_env_step_returns(demoset, make, tmp_path):
    """`RetroEnv.step`'s own observations, sticky actions and no-ops included, against the shard
    of the recording it made of them, from one start point per character."""
    from gtharness.record import Record
    from gtharness.shards import Shard, ShardOptions, export_shards

    rng = np.random.default_rng(0)
    mask = np.array(demoset.manifest["actions"]["mask"])
    points = {p["character"]: p for p in demoset.start_points(safe_only=True)}
    assert len(points) == 5
    env = make(record=Record(directory=tmp_path, recorder="scripted", player="test", license="CC0-1.0", checks_every=60))
    seen = []
    for seed, p in enumerate(points.values()):
        obs, _ = env.reset(seed=seed, options={"state": demoset.state(p)})
        seen.append([np.array(obs)])
        for _ in range(150):
            obs, _, terminated, truncated, _ = env.step(int(rng.choice(mask)))
            seen[-1].append(np.array(obs))
            if terminated or truncated:
                break
    maxpool, grayscale = env.maxpool, env.grayscale
    env.close()
    options = ShardOptions(
        obs_size=(160, 112), crop="game", orientation="game", frameskip="recorded", filter="all", chunk_samples=64,
        interpolation="area", maxpool=maxpool, grayscale=grayscale, sprites=False, sprite_masks=False,
    )
    results = export_shards(env.recordings, tmp_path / "shards", os.environ["GTHRL_DATA_DIR"], options, jobs=1, rom_dir=os.environ["GTH_ROM_DIR"])
    assert len(results) == 5
    for result, frames in zip(results, seen):
        assert result.error is None
        with Shard(result.shard) as shard:
            got = np.concatenate([shard.frames(c) for c in range(shard.frame_chunks)])
        # The first sample is the no-op start's; the last observation has no action after it.
        np.testing.assert_array_equal(got[1:], np.stack(frames[:-1]))


def test_the_environment_starts_from_every_point(demoset, make):
    env = make()
    for p in demoset.start_points(safe_only=True):
        for seed in (0, 1):
            obs, info = env.reset(seed=seed, options={"state": demoset.state(p)})
            assert obs.shape == (160, 112, 1) and obs.max() > 0
            assert (info["ram"]["stage"], info["ram"]["lives"]) == (p["stage"], p["lives"]), p["file"]
            assert not env.step(0)[2]


def test_the_ship_answers_where_each_episode_begins(demoset, make):
    """Every game and continue: the first observation of its episode is one from which a press
    moves the ship, so no select screen or continue screen is in an episode."""
    env = make()
    core, config = env._core, env.config
    table = config.joypad_table()
    left, right = table[config.encode(7, 0)], table[config.encode(3, 0)]
    first = {}
    for p in demoset.start_points(safe_only=False):
        first.setdefault(p["episode"], p)
    assert len(first) == len(demoset.manifest["episodes"])
    for p in first.values():
        x = []
        for mask in (left, right):
            core.unserialize(demoset.state(p))
            core.run_inputs([(mask, 4), (0, 2)])
            x.append(core.read_ram(config)[0]["x"])
        assert x[0] < x[1], p


def test_a_batch_goes_through_first_loop_s_networks(demoset, games, monkeypatch):
    import torch

    monkeypatch.syspath_prepend(str(FIRST_LOOP))
    monkeypatch.delitem(sys.modules, "model", raising=False)
    import model

    mask = games.action_mask(games.game_config(games.EnvSpec.of("gunbird", games.PROTOCOL, data_dir="x", rom_dir="x")))
    for arm, a in model.ARMS.items():
        policy = model.make_policy(arm, (160, 112, 1), mask, "gunbird")
        batch = next(demoset.batches(16, frame_stack=a["frame_stack"], rng=np.random.default_rng(0), recordings_in_memory=1, scenes=False, characters=["Yuan-Nang"]))
        logits = model.logits(policy, torch.from_numpy(batch["obs"]), torch.device("cpu"))
        chosen = logits.gather(1, torch.from_numpy(batch["action"])[:, None])
        assert logits.shape == (16, 144) and (chosen > -1e8).all()
