"""The training's environments (plan.md, "The two arms"). Both arms run one and the same emulator environment, `settings.PIECE` frames at a time; `Pieces` holds a decision's button over
`Arm.held` pieces and gives their pictures side by side as channels, oldest first. The policy sees pictures only. Torch-free: environment processes import it."""

from __future__ import annotations

import concurrent.futures
import dataclasses
import functools
import multiprocessing

import gymnasium as gym
import numpy as np

from scoring import game as G

from . import pay, reward, settings, shots
from .meters import PARTS, Meters


@dataclasses.dataclass(frozen=True)
class Spec:
    """``game``: a name of `scoring.game.GAMES`. ``protocol``: `settings.PROTOCOL`'s items, sorted."""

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
    if spec.about.backend == "toy":
        from . import toy

        return toy.Env(spec.settings, back=spec.about.set_back)
    from gtharness.rewards import no_reward
    from gthrl import envs

    env = envs.retro_env(spec.game, spec.data_dir, spec.rom_dir, reward=no_reward, fire_on_reset=False, record=record, **spec.settings)
    return env if spec.about.fires == settings.SHOT_SLOT else Fires(env, fires(spec))


class Fires(gym.ActionWrapper):
    """The agent's shot button presses the one that the game fires with (`scoring.game.Game.fires`). The agent's own numbers of the actions stay those of the other games."""

    def __init__(self, env, to):
        super().__init__(env)
        self.to = to

    def action(self, action):
        return self.to[int(action)]


def fires(spec):
    """[per action of the agent, the harness's]: the shot goes to the game's `fires`; an action that already holds that button is not the agent's to take, and stays."""
    from gthrl import envs

    config = envs.game_config(spec.game)
    code, shot, other = {config.decode(a): a for a in range(config.n_actions)}, 1 << config.slots.index(settings.SHOT_SLOT), 1 << config.slots.index(spec.about.fires)
    return [code[move, buttons & ~shot | other] if buttons & shot and not buttons & other else code[move, buttons] for move, buttons in map(config.decode, range(config.n_actions))]


def holds(spec, slot):
    """bool per action: whether it holds the button of ``slot``."""
    if spec.about.backend == "toy":
        from . import toy

        return np.arange(toy.Env.n_actions) & (1 if slot == settings.SHOT_SLOT else 2) > 0
    from gthrl import envs

    config = envs.game_config(spec.game)
    bit = config.slots.index(slot)
    return np.array([bool(config.decode(a)[1] >> bit & 1) for a in range(config.n_actions)])


def shot_alone(spec):
    """The action that holds the shot and nothing else (lib/gthrl's look at the real game asks for it)."""
    if spec.about.backend == "toy":
        return 1
    from gthrl import envs

    config = envs.game_config(spec.game)
    return next(a for a in range(config.n_actions) if config.decode(a) == (0, 1 << config.slots.index(settings.SHOT_SLOT)))


def directions(spec):
    """[per action, the number of its direction, 0 for none]."""
    if spec.about.backend == "toy":
        from . import toy

        return [a >> 2 for a in range(toy.Env.n_actions)]
    from gthrl import envs

    config = envs.game_config(spec.game)
    return [config.decode(a)[0] for a in range(config.n_actions)]


def allowed(spec):
    """bool per action: whether the policy may take it."""
    if spec.about.backend == "toy":
        from . import toy

        return tuple([True] * toy.Env.n_actions)
    from gthrl import envs

    config = envs.game_config(spec.game)
    other = 0 if spec.about.fires == settings.SHOT_SLOT else 1 << config.slots.index(spec.about.fires)  # the agent presses it with its shot button
    return tuple(bool(x) and not config.decode(a)[1] & other for a, x in enumerate(envs.distinct_actions_mask(config)))


def alike(specs):
    """Raises ValueError unless one network with one set of outputs fits every game: the same actions allowed, the same ones with the shot and with the bomb, and pictures of one shape."""
    for name, of in (("allowed actions", allowed), ("actions with the shot", lambda s: tuple(holds(s, settings.SHOT_SLOT).tolist())), ("actions with the bomb", lambda s: tuple(holds(s, settings.BOMB_SLOT).tolist())), ("protocol", lambda s: s.protocol)):
        for s in specs[1:]:
            if of(s) != of(specs[0]):
                raise ValueError("%s and %s differ in their %s" % (specs[0].game, s.game, name))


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
    """Pays ``weight`` on `reward.Counter`'s counts. They go into ``info["reward_terms"]`` with `Meters`' and `shots.Ships`', which nothing is paid for."""

    def __init__(self, env, about, arm, weight, shot, bomb, rules):
        super().__init__(env, about, arm)
        self.weight = weight
        self.counter, self.meters, self.ships = reward.Counter(about, rules), Meters(about, shot, bomb), shots.Ships(about)

    def begin(self, row, word):
        self.counter.begin(row, word)
        self.meters.begin(row)
        self.ships.begin(row)
        self.terms, self.paid = {}, 0.0

    def decided(self, action):
        self.meters.decided(action)

    def counted(self, row, word, frames):
        count = self.counter.step(row, word, frames)
        self.paid += reward.pay(self.weight, count)
        for k, v in {**count, **self.meters.step(row, frames), **self.ships.step(row, frames, PARTS[self.meters.part])}.items():
            self.terms[k] = self.terms.get(k, 0) + v

    def reset(self, *, seed=None, options=None):
        obs, info = super().reset(seed=seed, options=options)
        info["reward_terms"], info["covered"] = {}, 0
        return obs, info

    def step(self, action):
        obs, _, terminated, truncated, info = super().step(action)
        info["reward_terms"] = self.terms  # {} after a decision that ends inside a unit
        info["covered"] = int(self.counter.ground.covered)  # for the critic's error only (`boss.learner`)
        paid, self.terms, self.paid = self.paid, {}, 0.0
        return obs, paid, terminated, truncated, info


def make_training(spec, arm):
    """``arm``: its name."""
    arm = settings.ARMS[arm]
    return Training(base(spec), spec.about, arm, reward.weights(), holds(spec, settings.SHOT_SLOT), holds(spec, settings.BOMB_SLOT), getattr(pay, settings.RULES))


def plays(games, scale):
    """The number of each environment's game: the groups take the games in turn."""
    per = scale.num_envs // scale.env_groups
    return [(i // per) % games for i in range(scale.num_envs)]


def training_groups(spec, scale, arm):
    """The run's environments as `gthrl.overlap.EnvGroups`, which refuses pictures or actions of another shape. ``spec``: a `Spec`, or a list of them, one a game: a group plays one game (`plays`)."""
    from gtharness.vecenv import ProcessVecEnv
    from gthrl.overlap import EnvGroups
    from gthrl.workclock import WorkClock

    per, made, specs = scale.num_envs // scale.env_groups, [], spec if isinstance(spec, list) else [spec]
    which = plays(len(specs), scale)
    clock = WorkClock(scale.num_envs)  # as `gthrl.overlap.make_groups` has, for the time log
    try:
        for g in range(scale.env_groups):
            made.append(ProcessVecEnv([clock.around(functools.partial(make_training, specs[which[i]], arm), i) for i in range(g * per, (g + 1) * per)], autoreset_mode="SameStep", copy=False, spin_wait=0.0))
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


def pictures_of_each(specs, mask, n, seed):
    """``n`` of `random_pictures`, as many of every game, one game after another. A process can hold one emulator core only, so each game has one of its own."""
    each = [n // len(specs) + (k < n % len(specs)) for k in range(len(specs))]
    out = []
    for spec, m in zip(specs, each):
        with concurrent.futures.ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn")) as pool:
            out.append(pool.submit(random_pictures, spec, mask, m, seed).result())
    return np.concatenate(out)
