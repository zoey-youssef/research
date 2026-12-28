"""The training's environments: the gamma run's game, with this experiment's reward and late starts, and the
watcher the measures are taken from. The policy sees frames only. Torch-free: environment processes import it."""

from __future__ import annotations

import dataclasses
import functools

import gymnasium as gym
import numpy as np

from scoring import game as G
from scoring import steps

from . import pay, progress, reward, settings, starts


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
    """One environment under the protocol, without a reward."""
    if spec.game == "toy":
        from . import toy

        return toy.Env(spec.settings)
    from gtharness.rewards import no_reward
    from gthrl import envs

    return envs.retro_env(spec.game, spec.data_dir, spec.rom_dir, reward=no_reward, fire_on_reset=False, record=record, **spec.settings)


def bombs(spec):
    """bool per action: whether it holds the bomb."""
    if spec.game == "toy":
        from . import toy

        return np.arange(toy.Env.n_actions) & 2 > 0
    from gthrl import envs

    config = envs.game_config(spec.game)
    bit = config.slots.index(settings.BOMB_SLOT)
    return np.array([bool(config.decode(a)[1] >> bit & 1) for a in range(config.n_actions)])


def actions(spec):
    """(bool per action: whether the policy may take it, bool per action: whether it holds the shot)."""
    if spec.game == "toy":
        from . import toy

        n = toy.Env.n_actions
        return tuple([True] * n), np.arange(n) % 2 == 1
    from gthrl import envs

    config = envs.game_config(spec.game)
    bit = config.slots.index(settings.SHOT_SLOT)
    return tuple(bool(x) for x in envs.distinct_actions_mask(config)), np.array([bool(config.decode(a)[1] >> bit & 1) for a in range(config.n_actions)])


def script_frames(env):
    """The frames of the game's reset script, which the scorer's tables don't count."""
    return sum(n for _, n in env.unwrapped.config.reset_inputs or [])


NOT_LATE = {"late": 0, "late_win": 0, "late_level": 0, "late_open": 0, "late_ds": 0}


class _Reads(gym.Wrapper):
    def __init__(self, env, about):
        super().__init__(env)
        self.about = about

    def look(self):
        """(the scorer's row, `pay.ended_word`) now."""
        memory = self.unwrapped.memory(G.SYSTEM_RAM)
        return self.about.read(memory), pay.ended_word(self.about, memory)


class Training(_Reads):
    """Pays ``weight`` on `reward.Counter`'s counts, which go into ``info["reward_terms"]``. ``info["pull"]``: whether the
    pull toward the starting agent applies to the observation it comes with: ``pull`` is `settings.WAY` (in stage 1 while the stage moves and
    no boss is up) or `settings.STAGE` (on every step in play there). ``late``: None, or (the folder of the start points, the file
    that holds the windows' levels now and whether they are released)."""

    def __init__(self, env, about, weight, late=None, *, pull, rules=pay.NOW):
        super().__init__(env, about)
        if pull not in (settings.WAY, settings.STAGE):
            raise ValueError("pull: %r" % (pull,))
        self.everywhere = pull == settings.STAGE
        self.weight, self.counter = weight, reward.Counter(about, rules)
        self.set, self.level_file = (starts.Set(late[0]), late[1]) if late else (None, None)
        self.rng = np.random.default_rng(0)

    def reset(self, *, seed=None, options=None):
        if seed is not None:
            self.rng = np.random.default_rng([int(seed), 1])
        self.first = dict(NOT_LATE)
        point = None
        if self.set is not None:
            now = progress.read_json(self.level_file)
            levels = now["levels"]
            point = self.set.draw(levels, self.rng)
            options = {"state": self.set.state(point), "credit": 1}
            win = point["recording"]
            self.first = {"late": 1, "late_win": self.set.wins.index(win) + 1, "late_level": levels[win] + 1, "late_open": int(now["released"]), "late_ds": round(10 * point["before_clear"])}
        obs, info = self.env.reset(seed=seed, options=options)
        self.frame = int(info["episode_frame"])
        self.counter.begin(*self.look(), start=point, frames=self.frame)
        info["reward_terms"], info["pull"] = {}, self.pulled(True)
        return obs, info

    def pulled(self, moved):
        now = self.counter.row
        return int(now["stage"] == 0 and now["playing"] > 0 and (self.everywhere or bool(moved and not now["boss"])))

    def step(self, action):
        obs, _, terminated, truncated, info = self.env.step(action)
        frame = int(info["episode_frame"])
        count = {**self.counter.step(*self.look(), frame - self.frame), **self.first}
        self.first, self.frame = dict(NOT_LATE), frame
        info["reward_terms"], info["pull"] = count, self.pulled(count["scroll"] > 0)
        paid = reward.pay(self.weight, count)
        # Of what was really paid, for the trial's mark: steps that still earned something after a boss was outlasted.
        count["shut_paid"] = int(self.counter.shut and paid > 0)
        return obs, paid, terminated, truncated, info


def make_training(spec, late, rules=pay.NOW):
    return Training(base(spec), spec.about, reward.weights(), late, pull=settings.STAGE, rules=rules)


def training_groups(spec, scale, late):
    """The run's environments as `gthrl.overlap.EnvGroups`; `settings.late` says which start late."""
    from gtharness.vecenv import ProcessVecEnv
    from gthrl.overlap import EnvGroups
    from gthrl.workclock import WorkClock

    per, made = scale.num_envs // scale.env_groups, []
    if per * scale.env_groups != scale.num_envs or sum(map(settings.late, range(scale.num_envs))) * 2 != scale.num_envs:
        raise ValueError("%d environments in %d groups: not equal groups with half of all starting late" % (scale.num_envs, scale.env_groups))
    clock = WorkClock(scale.num_envs)  # as `gthrl.overlap.make_groups` has, for the time log
    try:
        for g in range(scale.env_groups):
            made.append(ProcessVecEnv([clock.around(functools.partial(make_training, spec, late if settings.late(i) else None), i) for i in range(g * per, (g + 1) * per)], autoreset_mode="SameStep", copy=False, spin_wait=0.0))
        return EnvGroups(made, clock)
    except BaseException:
        for v in made:
            v.close()
        clock.close()
        raise


class Watched(_Reads):
    """An evaluation game, kept as one of the scorer's tables. ``start``: (`starts.Set`, a point), or None for a new
    game; a game from a point ends when the stage clears. ``pressed``: per step whether the agent chose an action with the ``bomb``.
    ``form``: None, or a `boss.form.Finder` that looks for the last form."""

    def __init__(self, env, about, shot, bomb, start=None, form=None):
        super().__init__(env, about)
        self.shot, self.bomb, self.start, self.form = shot, bomb, start, form

    def reset(self, *, seed=None, options=None):
        if self.start is not None:
            options = {"state": self.start[0].state(self.start[1]), "credit": 1}
        obs, info = self.env.reset(seed=seed, options=options)
        self.frame = int(info["episode_frame"])
        row, word = self.look()
        self.rows, self.words, self.frames, self.shots = [row], [word], [self.frame - (0 if self.start else script_frames(self))], [0]
        self.pressed = [False]
        self.find_form()
        return obs, info

    def step(self, action):
        obs, r, terminated, truncated, info = self.env.step(action)
        frame = int(info["episode_frame"])
        for kept, now in zip((self.rows, self.words), self.look()):
            kept.append(now)
        self.frames.append(frame - self.frame)
        self.shots.append(int(self.shot[int(action)]))
        self.pressed.append(bool(self.bomb[int(action)]))
        self.frame = frame
        self.find_form()
        stage = self.about.columns.index("stage")
        if self.start is not None and self.rows[-1][stage] > self.rows[0][stage]:
            terminated = True
        return obs, r, terminated, truncated, info

    def find_form(self):
        if self.form is not None:
            self.form.look(len(self.rows) - 1, dict(zip(self.about.columns, self.rows[-1])), self.unwrapped._core)

    def table(self):
        return steps.Table(self.about.columns, self.rows, self.frames, self.shots, self.rows[0])


def random_steps(env, mask, n, seed):
    """``n`` observations of random play."""
    allowed, rng = np.flatnonzero(mask), np.random.default_rng(seed)
    obs, _ = env.reset(seed=seed)
    out = [np.array(obs)]
    while len(out) < n:
        obs, _, terminated, truncated, _ = env.step(int(rng.choice(allowed)))
        if terminated or truncated:
            obs, _ = env.reset()
        out.append(np.array(obs))
    return np.stack(out)
