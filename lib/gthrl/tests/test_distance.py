"""gthrl.distance: the clock by hand, and the wrapper on the test core."""

from pathlib import Path

import pytest
import rl_support
from gtharness import _native
from gtharness.env import RetroEnv
from gtharness.rewards import GameReward

from gthrl.distance import ShipClock, StageClock


def clock(steps, ships=3, frames=0):
    """``steps``: (playing, boss, lives, stage) per 4-frame observation, the first at the reset."""
    keys = ("playing", "boss", "lives", "stage")
    c = ShipClock(ships, frames=frames, **dict(zip(keys, steps[0])))
    for s in steps[1:]:
        c.advance(4, **dict(zip(keys, s)))
    return c.summary()


def test_ships_boss_and_scene_by_hand():
    play, boss = (1, 0, 3, 0), (1, 1, 2, 0)
    steps = [play, play, (1, 0, 2, 0), (1, 0, 2, 0), boss, boss, (0, 0, 2, 1), (1, 0, 2, 1), (1, 0, 1, 1), (1, 0, 0, 1)]
    out = clock(steps, frames=6)
    # 6 + 4 + 4 at the first loss, + 4 to the boss, nothing in its fight or the scene, then 3 steps.
    assert out == {"distance": (14 + 26 + 30) / 3, "ships": [14, 26, 30], "clock": 30, "bosses": [{"stage": 0, "clock": 18, "ships_left": 2}]}
    longer = steps[:5] + [boss] * 50 + steps[5:]
    assert clock(longer, frames=6) == out


def test_ships_left_at_the_end_score_the_last_value():
    assert clock([(1, 0, 3, 0)] * 4 + [(1, 0, 2, 0)] + [(1, 0, 2, 0)] * 3)["ships"] == [16, 28, 28]


def test_a_ship_lost_to_the_boss_scores_its_entrance():
    assert clock([(1, 0, 3, 0)] * 3 + [(1, 1, 3, 0)] * 9 + [(1, 1, 0, 0)])["ships"] == [8, 8, 8]


def test_an_extra_ship_counts_as_one_more():
    assert clock([(1, 0, 1, 0), (1, 0, 2, 0), (1, 0, 1, 0), (1, 0, 0, 0)], ships=1) == {"distance": 10.0, "ships": [8, 12], "clock": 12, "bosses": []}
    with pytest.raises(ValueError, match="ships lost"):
        clock([(1, 0, 3, 0), (1, 0, 0, 0)], ships=2)


def test_a_boss_at_the_start_is_refused():
    with pytest.raises(ValueError, match="boss byte"):
        clock([(1, 1, 3, 0)])


# The test core with `playing` on the lives byte, and as a "boss" the score's hundreds.
BOSS = 2


def env(core, *, playing=True, credits=1, noop_max=0):
    toml = rl_support.rewarded_toml()
    if playing:
        toml += 'playing = { memory = "system_ram", offset = 8, size = 1, encoding = "le" }\n'
    config = _native.GameConfig.parse(toml, "distance test")
    return RetroEnv(
        config, core_path=core, content_path=None, system_dir=Path(core).parent, frameskip=4, obs_size=(24, 32), action_format="flat", reward=GameReward(config),
        reset_state=None, sticky_prob=0.0, max_episode_frames=2000, credits=credits, noop_max=noop_max, later_episodes="reload", maxpool=False, grayscale=True,
    )


def test_the_wrapper_reads_the_game(testcore):
    e = StageClock(env(testcore, noop_max=30), boss=BOSS, ships=rl_support.LIVES)
    try:
        with pytest.raises(ValueError, match="no game"):
            e.summary()
        for seed in (1, 2):  # a reset starts a new game's clock
            _, info = e.reset(seed=seed)
            script = rl_support.LIVES + 1
            noops = info["episode_frame"] - script
            for _ in range(10):
                e.step(0)
            while info["ram"]["score"] < 100:
                _, _, _, _, info = e.step(rl_support.SHOT)
            # No shot is held in the no-ops; the score passes 99 on the 25th step of shots.
            at = noops + 4 * 10 + 4 * 24
            assert e.summary()["clock"] == at and e.summary()["bosses"] == [{"stage": 0, "clock": at, "ships_left": 3}]
            for _ in range(5):
                e.step(rl_support.SHOT)
            _, _, terminated, _, _ = e.step(rl_support.BOMB)  # a life a frame
            assert terminated and e.summary()["ships"] == [at] * 3 and e.summary()["distance"] == at
            assert e.summary()["clock_kind"] == "no_boss"
    finally:
        e.close()


def test_the_wrapper_refuses_other_games(testcore):
    for kw, match in (({"playing": False}, "playing"), ({"credits": 2}, "one credit")):
        e = env(testcore, **kw)
        try:
            with pytest.raises(ValueError, match=match):
                StageClock(e, boss=BOSS, ships=3)
        finally:
            e.close()
