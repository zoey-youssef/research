"""gthrl.demos: the action rule, and episodes, rewards, start points and stacks on made-up
timelines. test_export_demos.py exports recordings; test_demos_gunbird.py checks the real set."""

import dataclasses

import numpy as np
import pytest

from gthrl import demos

SHOT, BOMB = 0, 1  # the slots' bits


def gunbird_config():
    from gthrl import envs

    return envs.game_config("gunbird")


def hold(direction, buttons, frames):
    return [(direction, buttons)] * frames


def mapped(frames, before=0):
    """step_actions of one unbroken run of (direction, buttons) frames, 4 to a step."""
    x = np.array(frames).reshape(-1, 4, 2)
    previous = np.concatenate([[before], x[:-1, 3, 1]])
    starts = np.arange(len(x)) == 0
    d, b, varies = demos.step_actions(x[:, :, 0], x[:, :, 1], previous, starts, shot_bit=SHOT, bomb_bit=BOMB)
    return d.tolist(), (b & 1).tolist(), (b >> 1).tolist(), varies.tolist()


# --- The action rule


def test_each_of_the_36_actions_round_trips():
    from gthrl import envs

    config = gunbird_config()
    actions = np.flatnonzero(envs.distinct_actions_mask(config))
    assert len(actions) == 36
    seen = set()
    for action in actions:
        direction, buttons = config.decode(int(action))
        # Held for two steps from rest, as the environment would hold it.
        d, b, varies = demos.step_actions(np.full((2, 4), direction), np.full((2, 4), buttons), np.array([0, buttons]), np.array([True, False]), shot_bit=config.slots.index("shot"), bomb_bit=config.slots.index("bomb"))
        assert [config.encode(int(x), int(y)) for x, y in zip(d, b)] == [action, action]
        assert not varies.any()
        seen.add(int(action))
    assert len(seen) == 36


def test_autofire_becomes_alternating_presses_whatever_its_phase():
    for phase in range(4):
        frames = [(0, int((f + phase) % 4 < 2)) for f in range(24)]
        _, shot, _, varies = mapped(frames, before=int((phase - 1) % 4 < 2))
        assert shot == [1, 0, 1, 0, 1, 0], phase
        assert all(v == [False, True, False] for v in varies)


def test_a_tap_is_one_press_and_a_hold_stays_held():
    tap = hold(0, 0, 5) + hold(0, 1, 1) + hold(0, 0, 10)
    assert mapped(tap)[1] == [0, 1, 0, 0]
    assert mapped(hold(0, 0, 4) + hold(0, 1, 12) + hold(0, 0, 4))[1] == [0, 1, 1, 1, 0]
    # A press held from before the run isn't a new one, but it is held.
    assert mapped(hold(0, 1, 8), before=1)[1] == [1, 1]


def test_the_direction_is_the_longest_held_and_the_latest_of_equals():
    assert mapped(hold(3, 0, 3) + hold(5, 0, 1))[0] == [3]
    assert mapped(hold(3, 0, 1) + hold(5, 0, 3))[0] == [5]
    assert mapped(hold(3, 0, 2) + hold(5, 0, 2))[0] == [5]
    assert mapped([(1, 0), (2, 0), (3, 0), (1, 0)])[0] == [1]
    assert mapped(hold(3, 0, 2) + hold(5, 0, 2))[3] == [[True, False, False]]


def test_a_one_frame_bomb_is_kept():
    assert mapped(hold(0, 0, 6) + hold(0, 2, 1) + hold(0, 0, 5))[2] == [0, 1, 0]


# --- Episodes, rewards and start points on a made-up timeline

GAME = demos.DemoGame(characters=("only",), character=None, character_check=None, boss=0, start_delay=3, continue_delay=2, ship_y=None)
NAMES = ["lives", "stage", "score", "playing", "cleared", "game_over", "boss"]


def made_up(parts=(60,)):
    """60 frames: attract, a game from frame 11 (two ships), a stage cleared at 22 behind a
    scene (20 to 21) after a boss at 17, GAME OVER at 34, a continue at 40, the game's end at 55."""
    ram = {n: np.zeros(60, dtype=np.int64) for n in NAMES}
    at = lambda a, b: slice(a - 1, b)  # noqa: E731  (frames a to b, 1-based)
    ram["cleared"][at(1, 5)] = 1
    ram["lives"][at(8, 29)] = 2
    ram["lives"][at(30, 33)] = 1
    ram["lives"][at(40, 49)] = 2
    ram["playing"][at(11, 19)] = ram["playing"][at(22, 54)] = 1
    ram["stage"][at(22, 54)] = 1
    ram["boss"][at(17, 21)] = 255
    ram["score"][at(18, 60)] = 100
    ram["score"][at(40, 60)] = 101  # the continue's digit
    ram["score"][at(45, 60)] = 301
    ram["cleared"][at(55, 60)] = 1
    ram["game_over"] = (ram["lives"] == 0).astype(np.int64)
    table = np.stack([ram[n] for n in NAMES], axis=1)
    cuts = [0, *np.cumsum(parts)]
    return demos.Timeline(NAMES, [("r%d" % i, table[a:b]) for i, (a, b) in enumerate(zip(cuts, cuts[1:]))])


def game_reward():
    from gtharness.rewards import GameReward

    return GameReward(gunbird_config())


def test_episodes_are_single_credits_and_the_select_screen_is_outside():
    episodes, events = demos.find_episodes(made_up(), GAME)
    assert [(e.game, e.credit, e.first, e.end) for e in episodes] == [(0, 1, 14, 34), (0, 2, 42, 50)]
    assert [(v["kind"], v["frame"], v["credit"]) for v in events] == [
        ("game_start", 11, 1), ("boss", 17, 1), ("stage_clear", 22, 1), ("life_lost", 30, 1),
        ("game_over", 34, 1), ("continue", 40, 2), ("game_over", 50, 2), ("game_end", 55, 2),
    ]


def test_a_recording_that_stops_in_play_leaves_its_episode_open():
    t = made_up()
    cut = demos.Timeline(NAMES, [("r", t.ram[:28])])
    (episode,), _ = demos.find_episodes(cut, GAME)
    assert (episode.end, episode.last) == (None, 28)


def grid(parts):
    out, offset = [], 0
    for n in parts:
        out.append(np.arange(4, n, 4) + offset)
        offset += n
    return np.concatenate(out)


def test_rewards_sum_to_the_ram_across_gaps_and_joins():
    reward = game_reward()
    terms = list(reward.weights)
    # Whole; cut at 23 and 46 (3 and 2 frames left over); and with the sample whose step holds
    # the stage clear (20 to 24) missing, as when Start skips the scene.
    for parts, missing in (((60,), None), ((23, 23, 14), None), ((60,), 20)):
        t = made_up(parts)
        episodes, events = demos.find_episodes(t, GAME)
        obs = grid(parts)
        obs = obs[obs != missing]
        indexed = list(enumerate(episodes))
        r = demos.step_rewards(t, obs, indexed, frameskip=4, reward=reward)
        of = demos.episode_of(obs, indexed)
        sums = {i: dict(zip(terms, r["reward_terms"][of == i].sum(0).tolist())) for i in (0, 1)}
        assert sums == {0: {"stage_clear": 1, "life_loss": 2, "score": 100}, 1: {"stage_clear": 0, "life_loss": 1, "score": 200}}, (parts, missing)
        demos.check_rewards(r, terms, of, obs, t, indexed, events)
        assert r["terminated"].sum() == 2 and all(r["terminated"][np.flatnonzero(of == i)[-1]] for i in (0, 1))
        np.testing.assert_allclose(r["reward"], r["reward_terms"] @ [reward.weights[k] for k in terms], rtol=1e-6)
        r["reward_terms"][np.flatnonzero(of == 0)[0], 0] += 1
        with pytest.raises(ValueError, match="stage_clear sums to 2 over its steps, 1 in RAM"):
            demos.check_rewards(r, terms, of, obs, t, indexed, events)


def test_start_points_are_in_play_on_the_step_grid():
    t = made_up((23, 37))
    episodes, events = demos.find_episodes(t, GAME)
    frames, missing = demos.start_frames(t, episodes, events, GAME, frameskip=4, every=8, boss_lead=4)
    # The second recording's grid is its own: 23 + 4k. Frame 12 is before the episode (14).
    assert frames == {16: ["stage_start", "interval"], 27: ["interval", "stage_start"], 31: ["interval"], 43: ["interval"]}
    assert missing == [{"kind": "pre_boss", "frame": 13}]


def test_stacks_fill_as_the_trainer_s():
    import torch
    from gthrl.ppo import FrameStack

    obs = np.arange(1, 9, dtype=np.uint8).reshape(8, 1, 1, 1)
    start = np.array([1, 0, 0, 0, 0, 1, 0, 0], dtype=bool)
    stack = FrameStack(1, 4, (1, 1, 1), torch.device("cpu"))
    expected = np.concatenate([stack.push(torch.from_numpy(obs[i : i + 1]), torch.tensor([bool(start[i])])).numpy().copy() for i in range(8)])
    index = demos.stack_indices(start, np.arange(8), 4)
    assert (obs[index].reshape(8, 4) == expected.reshape(8, 4)).all()


def test_the_game_table_is_complete():
    for name, game in demos.GAMES.items():
        assert len(game.characters) == len(game.character_check[1]) == len(set(game.character_check[1]))
        assert dataclasses.asdict(game)["boss"] is not None, name
