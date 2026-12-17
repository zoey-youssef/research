"""gthrl.distance: the clock by hand, and the wrapper on the test core."""

from pathlib import Path
from types import SimpleNamespace

import gymnasium as gym
import pytest
import rl_support
from gtharness import _native
from gtharness.env import RetroEnv
from gtharness.rewards import GameReward

from gthrl.demos import GAMES
from gthrl.distance import SCROLLS, Scroll, ScrollClock, ShipClock, StageClock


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


# A game played from a list: what RAM shows at the reset and after each 4-frame step.
SCROLL = Scroll(words=(0, 2), every=4)
BOSS_BYTE = 4


class Listed(gym.Env):
    credits, frameskip = 1, 4
    config = SimpleNamespace(ram_names=["playing", "lives", "stage"], reset_inputs=[([], 10)])

    def __init__(self, shown):
        self.shown = shown

    def memory(self, id):
        assert id == 2
        _, boss, _, _, y, x = self.shown[self.at]
        return y.to_bytes(2, "little") + x.to_bytes(2, "little") + bytes([boss])

    def _info(self):
        playing, _, lives, stage, _, _ = self.shown[self.at]
        return {"ram": {"playing": playing, "lives": lives, "stage": stage}, "episode_frame": 10 + 4 * self.at}

    def reset(self, *, seed=None, options=None):
        self.at = 0
        return None, self._info()

    def step(self, action):
        self.at += 1
        return None, 0.0, False, False, self._info()


def both(shown):
    """(the scroll clock's summary, the other's) of a `Listed` game."""
    out = []
    for e in (ScrollClock(Listed(shown), boss=BOSS_BYTE, ships=3, scroll=SCROLL), StageClock(Listed(shown), boss=BOSS_BYTE, ships=3)):
        e.reset()
        for _ in shown[1:]:
            e.step(0)
        out.append(e.summary())
    assert [s.pop("clock_kind") for s in out] == ["scroll", "no_boss"]
    return out


def play(n, y, x=0, *, lives=3, stage=0, by=1):
    """``n`` observations of play in which the stage moves ``by`` each, up to position ``y``."""
    return [(1, 0, lives, stage, y - by * (n - 1 - i), x) for i in range(n)]


def test_a_boss_on_time_gives_both_clocks_the_same():
    scroll, other = both(play(11, 20) + [(1, 1, 3, 0, 20, 0)] * 5 + [(1, 1, 0, 0, 20, 0)])
    assert scroll == other == {"distance": 40, "ships": [40] * 3, "clock": 40, "bosses": [{"stage": 0, "clock": 40, "ships_left": 3}]}


@pytest.mark.parametrize("wait", (1, 7, 32))
def test_a_late_boss_adds_nothing(wait):
    """The stage has stopped at 20, and the boss waits for a bomb to end."""
    scroll, other = both(play(11, 20) + [(1, 0, 3, 0, 20, 0)] * wait + [(1, 1, 3, 0, 20, 0)] * 5 + [(1, 1, 0, 0, 20, 0)])
    assert scroll == {"distance": 40, "ships": [40] * 3, "clock": 40, "bosses": [{"stage": 0, "clock": 40, "ships_left": 3}]}
    assert other["distance"] == 40 + 4 * wait


def test_a_ship_lost_while_the_boss_is_awaited_scores_the_scrolls_end():
    wait = [(1, 0, 3, 0, 20, 0)] * 5 + [(1, 0, 2, 0, 20, 0)] * 5
    scroll, other = both(play(11, 20) + wait + [(1, 1, 2, 0, 20, 0)] * 3 + [(1, 1, 0, 0, 20, 0)])
    assert scroll["ships"] == [40, 40, 40] and scroll["bosses"][0]["ships_left"] == 2
    assert other["ships"] == [64, 80, 80]


def test_a_boss_fight_that_scrolls_the_background_adds_nothing():
    fight = [(1, 1, 3, 0, 20 + 6 * i, 0) for i in range(9)]
    scroll, other = both(play(11, 20) + fight)
    assert scroll == other and scroll["clock"] == 40


def test_the_next_stage_goes_on_from_the_clock():
    """Boss late in stage 0; the position goes back to 0 in the scene, then stage 1 moves the
    other layer, first up and then back."""
    late = [(1, 0, 3, 0, 20, 0)] * 6 + [(1, 1, 3, 0, 20, 0)] * 4
    scene = [(0, 1, 3, 0, 20, 0)] * 2 + [(0, 1, 3, 0, 0, 0)] * 3
    second = [(1, 0, 3, 1, 0, x) for x in (1, 2, 3, 4, 3, 2, 1)] + [(1, 0, 2, 1, 0, 0)]
    stands = [(1, 0, 2, 1, 0, 0)] * 10  # a scene inside the stage holds it
    scroll, other = both(play(11, 20) + late + scene + second + stands + [(1, 0, 1, 1, 0, 1)])
    assert scroll["ships"] == [40 + 32, 40 + 32 + 4, 40 + 32 + 4]
    assert scroll["bosses"] == [{"stage": 0, "clock": 40, "ships_left": 3}]
    assert other["ships"] == [40 + 24 + 32, 40 + 24 + 32 + 40 + 4, 40 + 24 + 32 + 40 + 4]


def test_a_reset_forgets_the_last_games_position():
    e = ScrollClock(Listed(play(3, 20)), boss=BOSS_BYTE, ships=3, scroll=SCROLL)
    for _ in range(2):
        e.reset()
        assert e.summary()["clock"] == 0
        e.step(0)
        e.step(0)
        assert e.summary()["clock"] == 8


class Gunbird(Listed):
    """``shown`` is the stage's position after each step: RAM 0x218, 0x21C and 0x21E."""

    def memory(self, id):
        ram = bytearray(0x300)
        for at, word in zip((0x218, 0x21C, 0x21E), self.shown[self.at]):
            ram[at : at + 2] = word.to_bytes(2, "little")
        return bytes(ram)

    def _info(self):
        return {"ram": {"playing": 1, "lives": 3, "stage": 0}, "episode_frame": 10 + 4 * self.at}


@pytest.mark.parametrize(
    "positions, counted",
    [
        # Where the real game moves one word alone, 4 frames apart.
        ([(0, 0, 0), (1, 0, 0), (2, 0, 0), (3, 0, 0)], 12),  # the fourth stage
        ([(96, 369, 2), (96, 369, 3)], 4),  # the fifth, sideways
        ([(0, 336, 0), (0, 337, 0), (0, 339, 0), (0, 341, 0)], 12),  # the sixth
        ([(1088, 1088, 128)] * 4, 0),  # an early stage's end, its boss still to come
    ],
)
def test_gunbirds_clock_sees_each_of_its_words(positions, counted):
    e = ScrollClock(Gunbird(positions), boss=GAMES["gunbird"].boss, ships=3, scroll=SCROLLS["gunbird"])
    e.reset()
    for _ in positions[1:]:
        e.step(0)
    assert e.summary()["clock"] == counted


def test_a_frameskip_set_after_wrapping_is_refused():
    game = Listed(play(3, 20))
    e = ScrollClock(game, boss=BOSS_BYTE, ships=3, scroll=SCROLL)
    e.reset()
    e.step(0)
    game.frameskip = 3
    with pytest.raises(ValueError, match="multiple of 4 frames, not 3"):
        e.step(0)
    with pytest.raises(ValueError, match="multiple of 4 frames, not 3"):
        e.reset()


@pytest.mark.parametrize("word", (4, 10_000_000))  # `Listed` has 5 bytes: half a word, and none
def test_a_word_outside_ram_is_refused(word):
    e = ScrollClock(Listed(play(3, 20)), boss=BOSS_BYTE, ships=3, scroll=Scroll(words=(0, word), every=4))
    with pytest.raises(ValueError, match="outside the 5 bytes"):
        e.reset()


def test_a_scroll_that_cannot_be_seen_is_refused():
    """Gunbird's slowest stages move a pixel every 4 frames, and its screen shakes in periods of 4:
    observations of 2 frames would miss the one, of 6 take the other for a moving stage."""
    for frames, fine in ((2, False), (4, True), (6, False), (8, True)):
        game = Listed([])
        game.frameskip = frames
        if fine:
            ScrollClock(game, boss=BOSS_BYTE, ships=3, scroll=SCROLLS["gunbird"])
        else:
            with pytest.raises(ValueError, match="multiple of 4 frames, not %d" % frames):
                ScrollClock(game, boss=BOSS_BYTE, ships=3, scroll=SCROLLS["gunbird"])
    with pytest.raises(ValueError, match="at least one word"):
        ScrollClock(Listed([]), boss=BOSS_BYTE, ships=3, scroll=Scroll(words=(), every=4))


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


def test_the_scroll_clock_reads_the_game(testcore):
    """The score's last four digits as the stage's position: it stands still without a shot."""
    e = ScrollClock(env(testcore, noop_max=30), boss=BOSS, ships=rl_support.LIVES, scroll=Scroll(words=(BOSS,), every=4))
    try:
        for seed in (1, 2):
            _, info = e.reset(seed=seed)
            noops = info["episode_frame"] - (rl_support.LIVES + 1)
            for action, clock in ((0, 0), (rl_support.SHOT, 40), (0, 40), (rl_support.SHOT, 80)):
                for _ in range(10):
                    e.step(action)
                assert e.summary()["clock"] == noops + clock
            assert e.summary()["clock_kind"] == "scroll"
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
