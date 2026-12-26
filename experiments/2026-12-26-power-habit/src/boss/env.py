"""The training's environments (plan.md, "The two arms"). Both arms run one and the same emulator environment, `settings.PIECE` frames at a time; `Pieces` holds a decision's button over
`Arm.held` pieces and gives their pictures side by side as channels, oldest first. The policy sees pictures only. Torch-free: environment processes import it."""

from __future__ import annotations

import dataclasses
import functools

import gymnasium as gym
import numpy as np

import terms
from hold import versions
from scoring import game as G

from . import pay, reward, settings, shots
from .meters import PARTS, Meters

BY_POINTS = "scored-thousandths"
"""The log's count of what `terms.LOG` paid for scoring: `gthrl.readouts` keeps whole numbers only. The pay itself isn't rounded."""


@dataclasses.dataclass(frozen=True)
class Spec:
    """``game``: "gunbird" or "toy". ``protocol``: `settings.PROTOCOL`'s items, sorted."""

    game: str
    protocol: tuple
    data_dir: str = None
    rom_dir: str = None

    @staticmethod
    def of(game, protocol, data_dir=None, rom_dir=None):
        return Spec(game, tuple(sorted((k, tuple(v) if isinstance(v, list) else v) for k, v in protocol.items())), data_dir, rom_dir)

    @property
    def settings(self):
        return dict(self.protocol)

    @property
    def about(self):
        return G.GAMES[self.game]


def base(spec, record=None):
    """One emulator environment under the protocol, a piece per step, without a reward."""
    if spec.game == "toy":
        from . import toy

        return toy.Env(spec.settings)
    from gtharness.rewards import no_reward
    from gthrl import envs

    return envs.retro_env(spec.game, spec.data_dir, spec.rom_dir, reward=no_reward, fire_on_reset=False, record=record, **spec.settings)


def holds(spec, slot):
    """bool per action: whether it holds the button of ``slot``."""
    if spec.game == "toy":
        from . import toy

        return np.arange(toy.Env.n_actions) & (1 if slot == settings.SHOT_SLOT else 2) > 0
    from gthrl import envs

    config = envs.game_config(spec.game)
    bit = config.slots.index(slot)
    return np.array([bool(config.decode(a)[1] >> bit & 1) for a in range(config.n_actions)])


def allowed(spec):
    """bool per action: whether the policy may take it."""
    if spec.game == "toy":
        from . import toy

        return tuple([True] * toy.Env.n_actions)
    from gthrl import envs

    return tuple(bool(x) for x in envs.distinct_actions_mask(envs.game_config(spec.game)))


class Pieces(gym.Wrapper):
    """An arm's environment. After every piece it reads the game's memory, and `counted` is called for every `settings.UNIT` frames since the game's first observation. When
    the last ship is lost inside a unit, the rest of it is still played with the same button, as a step of 4 frames always did, so nothing that moves then is paid differently (the reward
    check's rule, 2026-12-25-reward-check, question 5). So the two arms count the same play alike, whatever the decision's length. Only the cap on a game's length can cut a unit."""

    def __init__(self, env, about, arm):
        super().__init__(env)
        if arm.every % settings.PIECE or settings.UNIT % settings.PIECE or settings.PICTURES % arm.held:
            raise ValueError("%s: a decision and a unit are whole pieces, and the pictures whole decisions" % (arm,))
        self.about, self.held = about, arm.held
        h, w, c = env.observation_space.shape
        self.observation_space = gym.spaces.Box(0, 255, (h, w, c * arm.held), np.uint8)

    def look(self):
        """(the scorer's row, `pay.ended_word`) now."""
        memory = self.unwrapped.memory(G.SYSTEM_RAM)
        return self.about.read(memory), pay.ended_word(self.about, memory)

    def begin(self, row, word):
        raise NotImplementedError

    def decided(self, action):
        """Before a decision's first piece."""

    def counted(self, row, word, frames):
        raise NotImplementedError

    def reset(self, *, seed=None, options=None):
        obs, info = self.env.reset(seed=seed, options=options)
        self.frame = self.counted_to = self.began = int(info["episode_frame"])
        self.begin(*self.look())
        return np.concatenate([obs] * self.held, axis=-1), info

    def step(self, action):
        self.decided(int(action))
        seen, terminated, truncated, whole = [], False, False, False
        while not truncated and (len(seen) < self.held or terminated and not whole):
            obs, _, ended, truncated, info = self.env.step(action)
            seen.append(np.array(obs))
            self.frame, terminated = int(info["episode_frame"]), terminated or ended
            whole = (self.frame - self.began) % settings.UNIT == 0
            if whole or truncated:
                self.counted(*self.look(), self.frame - self.counted_to)
                self.counted_to = self.frame
        seen += seen[-1:] * (self.held - len(seen))  # cut by the cap inside a decision
        return np.concatenate(seen[-self.held :], axis=-1), 0.0, terminated, truncated and not terminated, info


class Training(Pieces):
    """Pays ``weight`` on `reward.Counter`'s counts. They go into ``info["reward_terms"]`` with `Meters`' and `shots.Ships`', which nothing is paid for. In an arm with ``points`` scoring pays
    by `terms.LOG` instead, and today's scoring steps are only counted. ``given``: the share of new ships that get a shot level (`shots.Giver`); 0 in every test game."""

    def __init__(self, env, about, arm, weight, shot, bomb, rules, given=0.0):
        super().__init__(env, about, arm)
        self.by_points = arm.points
        self.weight = {**weight, versions.SCORED: 0.0} if arm.points else weight
        self.counter, self.meters, self.ships = reward.Counter(about, rules), Meters(about, shot, bomb), shots.Ships(about)
        self.giver = shots.Giver(about, given) if given else None

    def begin(self, row, word):
        self.counter.begin(row, word)
        self.meters.begin(row)
        self.ships.begin(row)
        if self.giver:
            self.giver.begin(row)
        self.scoring = terms.Counter(terms.LOG, settings.POINTS_M)
        self.terms, self.paid = {}, 0.0

    def decided(self, action):
        self.meters.decided(action)

    def counted(self, row, word, frames):
        score = self.counter.row["score"]
        count = self.counter.step(row, word, frames)
        self.paid += reward.pay(self.weight, count)
        if self.by_points:
            now = self.counter.row
            scored = self.scoring.step(now["score"] - score, playing=now["playing"], lives=now["lives"], hold=self.counter.hold)
            self.paid += scored
            count[BY_POINTS] = round(1000 * scored)
        for k, v in {**count, **self.meters.step(row, frames), **self.ships.step(row, frames, PARTS[self.meters.part])}.items():
            self.terms[k] = self.terms.get(k, 0) + v
        if self.giver:
            self.give(row)

    def give(self, row):
        """The level of a ship that has just begun to play. What compares rows is told of it: a given level is no P picked up."""
        level = self.giver.step(row, self.unwrapped._core)
        if level is None:
            return
        self.terms[shots.NEW] = self.terms.get(shots.NEW, 0) + 1
        self.ships.new(level)
        if level:
            self.meters.row.update(shots.fields(level))
            self.terms[shots.GIVEN % level] = self.terms.get(shots.GIVEN % level, 0) + 1

    def reset(self, *, seed=None, options=None):
        if self.giver and seed is not None:
            self.giver.seeded(seed)
        obs, info = super().reset(seed=seed, options=options)
        info["reward_terms"] = {}
        return obs, info

    def step(self, action):
        obs, _, terminated, truncated, info = super().step(action)
        info["reward_terms"] = self.terms  # {} after a decision that ends inside a unit
        paid, self.terms, self.paid = self.paid, {}, 0.0
        return obs, paid, terminated, truncated, info


def make_training(spec, arm):
    """``arm``: its name. The only place that lets ships be given a level."""
    arm = settings.ARMS[arm]
    return Training(base(spec), spec.about, arm, reward.weights(), holds(spec, settings.SHOT_SLOT), holds(spec, settings.BOMB_SLOT), getattr(pay, settings.RULES), arm.given)


def training_groups(spec, scale, arm):
    """The run's environments as `gthrl.overlap.EnvGroups`."""
    from gtharness.vecenv import ProcessVecEnv
    from gthrl.overlap import EnvGroups
    from gthrl.workclock import WorkClock

    per, made = scale.num_envs // scale.env_groups, []
    clock = WorkClock(scale.num_envs)  # as `gthrl.overlap.make_groups` has, for the time log
    try:
        for g in range(scale.env_groups):
            made.append(ProcessVecEnv([clock.around(functools.partial(make_training, spec, arm), i) for i in range(g * per, (g + 1) * per)], autoreset_mode="SameStep", copy=False, spin_wait=0.0))
        return EnvGroups(made, clock)
    except BaseException:
        for v in made:
            v.close()
        clock.close()
        raise


def random_pictures(spec, mask, n, seed):
    """[n, H, W, C]: single pictures, a piece apart, of random play."""
    env, can, rng = base(spec), np.flatnonzero(mask), np.random.default_rng(seed)
    try:
        obs, _ = env.reset(seed=seed)
        out = [np.array(obs)]
        while len(out) < n:
            obs, _, terminated, truncated, _ = env.step(int(rng.choice(can)))
            if terminated or truncated:
                obs, _ = env.reset()
            out.append(np.array(obs))
    finally:
        env.close()
    return np.stack(out)
