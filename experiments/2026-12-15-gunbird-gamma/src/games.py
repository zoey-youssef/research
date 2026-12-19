"""The game, its settings and the environments (plan.md, "Settings"). The 2x2's games.py
(2026-12-12-gunbird-2x2), whose settings and reward it keeps. New: `evaluation_env` measures distance
with `ScrollClock` and reads what the boss measures need (`measures.Watch`).

Torch-free: `ProcessVecEnv` and the evaluator's processes are spawned, and each one imports the
main script (as ``__mp_main__``) and this module, so neither may pull in torch (a CUDA torch
import costs every environment process gigabytes on Windows).

One `EnvSpec` object makes every environment of a run, training and evaluation alike
(`make_env`), so the evaluation protocol is the training one by construction
(check_protocol). RAM reaches the reward, the episode end, ``info["ram"]``, the distance clock and the
measures, never the observation.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np

GUNBIRD = "gunbird"
TESTCORE = "first-loop-testcore"

WEIGHTS = dict(score_rise=1.0, life_loss=-1.0, stage_bonus=1.0)
"""plan.md's reward, `gthrl.rewards.ScoreRiseReward`'s arguments."""

GUNBIRD_WEIGHTS = {"stage_clear": 0.0, "score": 0.0, **WEIGHTS}
"""The weight of every logged term: the harness's own ``stage_clear`` and ``score`` are counted
but pay nothing."""

SHIPS = 3
"""Ships a credit gives, in Gunbird and in the test core's game."""

TABLE_WEIGHTS = {"stage_clear": 1.0, "life_loss": -1.0, "score": 0.00001}
"""The test core's `[reward]` table, which `GameReward` needs to be there and nothing uses."""

PROTOCOL = dict(
    frameskip=4,
    maxpool=True,
    sticky_prob=0.25,
    noop_max=30,
    obs_size=(160, 112),  # (height, width): half of the upright 320x224 screen
    grayscale=True,
    interpolation="area",
    max_episode_frames=288_000,
    later_episodes="reload",
    credits=1,
)
"""The full run's environment settings, training and evaluation (plan.md)."""

SMOKE_PROTOCOL = dict(PROTOCOL, obs_size=(48, 36), max_episode_frames=300)
"""The smoke's: the test core at a small size."""

SHOT_SLOT = "shot"
"""The action slot that fires, by the name the game's [buttons] table gives it (Gunbird: b =
"shot"; the test core: a = "shot"), for the tapped-against-held diagnosis."""

TESTCORE_BOSS = 3
"""The byte that stands for the boss's on the test core: the score's last two digits, so a "boss"
enters once, at the first point. Its games are too short to score 100, which would end the fight."""


TESTCORE_SCROLL = (0, 2)
"""The words that stand for the stage's position on the test core: the score's, so its "stage" moves while
the shot is held."""


def testcore_toml(weights):
    """The harness's test core as a game with lives and a `[reward]` table: a point a frame
    while shot (a) is held, a life a frame while bomb (l) is held; ``stage`` and ``cleared``
    read bytes the core never writes, and ``playing`` is 1 throughout. lib/gthrl's tests use
    the same game (tests/rl_support.py), which an experiment can't import."""
    table = ", ".join("%s = %r" % kv for kv in weights.items())
    return f"""
core = "gth_testcore"
settle_frames = 0
orientation = 0
content = {{ file = "none.gthc", size = 0, sha1 = "{"0" * 40}", crc32 = "00000000" }}
buttons = {{ a = "shot", l = "bomb" }}
reset = {{ script = [{{ press = ["select"], frames = {SHIPS} }}, {{ press = [], frames = 1 }}] }}
episode = {{ terminate = "lives == 0 || cleared" }}
reward = {{ {table} }}
[ram]
score = {{ memory = "system_ram", offset = 0, size = 4, encoding = "bcd" }}
lives = {{ memory = "system_ram", offset = 8, size = 1, encoding = "le" }}
stage = {{ memory = "system_ram", offset = 12, size = 1, encoding = "le" }}
cleared = {{ memory = "system_ram", offset = 13, size = 1, encoding = "le" }}
playing = {{ memory = "system_ram", offset = 12, size = 1, encoding = "le", equals = 0 }}
"""


@dataclasses.dataclass(frozen=True)
class EnvSpec:
    """Everything that makes one of the run's environments. ``game``: `GUNBIRD`, or `TESTCORE`
    for the smoke (``core_path`` then names the test core; ``data_dir`` and ``rom_dir`` are
    unused). ``protocol``: `PROTOCOL` or `SMOKE_PROTOCOL` as sorted items (hashable, picklable)."""

    game: str
    data_dir: str | None
    rom_dir: str | None
    core_path: str | None
    protocol: tuple

    @staticmethod
    def of(game, protocol, *, data_dir=None, rom_dir=None, core_path=None):
        if game == GUNBIRD and not (data_dir and rom_dir):
            raise ValueError("Gunbird needs the harness data dir and the ROM dir")
        if game == TESTCORE and not core_path:
            raise ValueError("the test core needs its library's path")
        items = tuple(sorted((k, tuple(v) if isinstance(v, list) else v) for k, v in protocol.items()))
        return EnvSpec(game, str(data_dir) if data_dir else None, str(rom_dir) if rom_dir else None, str(core_path) if core_path else None, items)

    @property
    def settings(self):
        return dict(self.protocol)

    @property
    def frameskip(self):
        return self.settings["frameskip"]


def factory(spec):
    """The one environment factory of a run: training's `ProcessVecEnv` and every evaluation
    take it, so both play under the same settings object (check_protocol)."""
    import functools

    return functools.partial(make_env, spec)


def game_config(spec):
    from gtharness import _native

    if spec.game == TESTCORE:
        return _native.GameConfig.parse(testcore_toml(TABLE_WEIGHTS), "gunbird-gamma smoke")
    from gthrl import envs as genvs

    return genvs.game_config(spec.game)


def reward_of(config):
    """plan.md's reward for ``config``'s game."""
    from gthrl.rewards import ScoreRiseReward

    return ScoreRiseReward(config, **WEIGHTS)


def make_env(spec, record=None):
    """One environment of the run: flat actions, plan.md's reward, ``spec``'s settings.
    Module-level, so ``functools.partial(make_env, spec)`` pickles into spawned processes."""
    s = spec.settings
    config = game_config(spec)
    reward = reward_of(config)
    if spec.game == TESTCORE:
        from gtharness.env import RetroEnv

        return RetroEnv(
            config,
            core_path=spec.core_path,
            content_path=None,
            system_dir=Path(spec.core_path).parent,
            frameskip=s["frameskip"],
            obs_size=tuple(s["obs_size"]),
            action_format="flat",
            reward=reward,
            reset_state=None,
            sticky_prob=s["sticky_prob"],
            max_episode_frames=s["max_episode_frames"],
            credits=s["credits"],
            noop_max=s["noop_max"],
            later_episodes=s["later_episodes"],
            maxpool=s["maxpool"],
            grayscale=s["grayscale"],
            interpolation=s["interpolation"],
            record=record,
            game_id=TESTCORE,
        )
    from gthrl import envs as genvs

    return genvs.retro_env(spec.game, spec.data_dir, spec.rom_dir, reward=reward, fire_on_reset=False, record=record, **s)


def action_mask(config):
    """The policy's actions: each direction, shot and bomb combination once (36 of Gunbird's
    144 flat actions; check_actions)."""
    from gthrl import envs as genvs

    return genvs.distinct_actions_mask(config)


def shot_of_action(config, slot):
    """bool [n_actions]: whether each flat action holds the shot slot."""
    bit = config.slots.index(slot)
    return np.array([bool(config.decode(a)[1] >> bit & 1) for a in range(config.n_actions)])


def action_parts(config):
    """{"direction": each flat action's direction, "shot": whether it holds the shot}, as class
    numbers, for `gthrl.kickstart.held_out`."""
    direction = [config.decode(a)[0] for a in range(config.n_actions)]
    classes = {d: i for i, d in enumerate(sorted(set(direction)))}
    return {"direction": np.array([classes[d] for d in direction]), "shot": shot_of_action(config, SHOT_SLOT).astype(int)}


def evaluation_env(spec, record=None):
    """`make_env`'s environment inside the clock that measures distance, `ScrollClock`, and the reader of
    the boss measures (plan.md, "The measures, fixed now"). Its ``summary()`` has both."""
    import measures
    from gthrl.demos import GAMES
    from gthrl.distance import SCROLLS, Scroll, ScrollClock

    if spec.game == TESTCORE:
        boss, scroll, read = TESTCORE_BOSS, Scroll(words=TESTCORE_SCROLL, every=4), measures.read_testcore
    else:
        boss, scroll, read = GAMES[spec.game].boss, SCROLLS[spec.game], measures.read_gunbird
    return measures.Watch(ScrollClock(make_env(spec, record=record), boss=boss, ships=SHIPS, scroll=scroll), read)


def random_game(spec, mask, seed):
    """One game of the random policy: uniform over the masked actions, drawn from
    ``numpy.random.default_rng(seed)``, under the evaluation protocol. Returns its
    `gthrl.readouts.readout` with its seed and its distance."""
    from gthrl.readouts import readout

    allowed = np.flatnonzero(np.asarray(mask))
    env = evaluation_env(spec)
    try:
        rng = np.random.default_rng(int(seed))
        env.reset(seed=int(seed))
        ret, length, terms = 0.0, 0, {}
        while True:
            _, r, terminated, truncated, info = env.step(int(rng.choice(allowed)))
            ret += float(r)
            length += 1
            for k, v in info.get("reward_terms", {}).items():
                terms[k] = terms.get(k, 0) + int(v)
            if terminated or truncated:
                return {"seed": int(seed), **readout(ret=ret, length=length, terms=terms, final=info, terminated=terminated, truncated=truncated), **env.summary()}
    finally:
        env.close()


def record_to(directory, recorder, player):
    """How this run records a game; the recordings show ROM output and are never shared."""
    from gtharness.record import Record

    return Record(directory=directory, recorder=recorder, player=player, license="LicenseRef-not-shared", checks_every=30)


def probe_frames(spec, mask, *, n, frame_stack_max, seed):
    """``n + frame_stack_max - 1`` consecutive observations of one random game ([T, H, W, C]
    uint8), the load check's fixed input; a game that ends early is
    followed by the next one."""
    allowed = np.flatnonzero(np.asarray(mask))
    rng = np.random.default_rng(seed)
    env = make_env(spec)
    try:
        obs, _ = env.reset(seed=seed)
        frames = [np.array(obs)]
        while len(frames) < n + frame_stack_max - 1:
            obs, _, terminated, truncated, _ = env.step(int(rng.choice(allowed)))
            if terminated or truncated:
                obs, _ = env.reset()
            frames.append(np.array(obs))
    finally:
        env.close()
    return np.stack(frames)
