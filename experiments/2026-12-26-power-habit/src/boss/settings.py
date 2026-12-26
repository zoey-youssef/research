"""Every setting of the training, in this one place (plan.md, "Method"). Standard library only, apart from `ppo_config`.

**Frames** are the game's own, of all 16 games of a run together, and everything is scheduled in them: both arms take the same number per iteration. Decisions are
frames over `Arm.every`. Times are seconds."""

from __future__ import annotations

import dataclasses

M = 1_000_000
PIECE = 2
"""The emulator runs so many frames at a time in both arms and gives one picture after each piece."""
PICTURES = 4
"""The network sees so many pictures, a piece apart: now, and 2, 4 and 6 frames ago."""
UNIT = 4
"""Frames, counted from a game's start: the reward's counts (a "step" whose score rises) and the logs' are taken over these in both arms, so the same play pays the same: the rule that
the reward check found equal on all 131 of its games (2026-12-25-reward-check, question 5)."""
REWARD = "out+scored"
"""What a count pays, in `hold.versions.weights`. Which counts there are is `boss.pay`'s: `RULES`."""
RULES = "BEFORE"
"""The name of `boss.pay`'s rules: "BEFORE" pays every stage clear, however the boss ended, and everything after it ("simple" in plan.md). "NOW" is the 200M run's."""
REWARD_SCALE = 10.0
KILL_STAGES = (0,)
"""For the rules "NOW" only."""


@dataclasses.dataclass(frozen=True)
class Arm:
    """``every``: frames per decision. The rest is per decision, and equal per frame between the arms."""

    name: str
    every: int
    gamma: float
    lam: float
    steps: int
    minibatches: int
    points: bool = False
    """Scoring pays by its points (`terms.LOG`, at `POINTS_M`) and not by the step."""
    given: float = 0.0
    """The share of new ships that begin with a shot level of `GIVEN`, in training only (`boss.shots`)."""
    clip_critic: bool = True
    """PPO's limit on how far a value may move in an update."""
    control: str = None
    """The colour runs' arm that this one is compared with; None for those themselves."""

    @property
    def held(self):
        """Pieces per decision, and so new pictures per decision."""
        return self.every // PIECE

    @property
    def stack(self):
        """How many decisions' pictures the network sees."""
        return PICTURES // self.held


FOUR = Arm("four", 4, 0.999, 0.95, 128, 4)
TWO = Arm("two", 2, 0.999**0.5, 0.975, 256, 4)
"""The colour runs' two arms, unchanged: the controls. None of them is trained here but in the checks."""
CHANGES = {"levels": {"given": 0.5}, "points": {"points": True}, "free": {"clip_critic": False}}
"""What each arm of plan.md changes, in the order in which they train ("free" is free-critic)."""
POINTS_M = 400.0
"""The points of a typical scoring step in Gunbird, frozen (2026-12-26-points-pay)."""
GIVEN = (1, 2, 3)
"""The levels that are given, each as likely."""
ARMS = {a.name: a for c in (FOUR, TWO) for a in (c, *(dataclasses.replace(c, name="%s%d" % (n, c.every), control=c.name, **what) for n, what in CHANGES.items()))}

RATE, RATE_THEN = 2.5e-4, 1e-4
"""The learning rate falls on a straight line from the first at the start to the second at `Scale.check` frames, and stays there."""
ENTROPY = 0.01
"""The entropy bonus stays, until a change that Zoey makes at a check-in (`boss.course`)."""

# The games' environment.
PROTOCOL = dict(
    frameskip=PIECE, maxpool=False, sticky_prob=0.25, noop_max=30, obs_size=(160, 112), grayscale=False, interpolation="area",
    max_episode_frames=288_000, later_episodes="reload", credits=1,
)
"""One and the same in both arms; `Arm.every` says over how many pieces a button is held."""
TOY_PROTOCOL = dict(PROTOCOL, obs_size=(48, 36), max_episode_frames=2400)
SHOT_SLOT, BOMB_SLOT = "shot", "bomb"

# When it pauses or stops.
DEATHS = 4
"""So many deaths of a trainer in a row, none of them past the next checkpoint, and that run stops."""
RAM_CAP_GB = 24.0
GPU_STOP_GB = 9.0
"""The most GPU memory two runs may take, the desktop's included."""
GPU_CAP_GB = 4.0
"""The most one trainer may take: past it, its own allocator raises. The 200M run's was 3.5, for a third of these pictures' size."""
STOP_FREE_GB = 20.0
GPU_LOOKS = 6
"""So many looks in a row, 5 s apart, over `GPU_STOP_GB` are a fault: another program's short peak isn't."""
MEASURE_MIN = 14
"""The speed test ends after so many minutes, whatever it has; the trainers' time to leave is inside."""
DEVICE_CHECK_S = 180.0
"""The most of them for the checks on the card before it. Past it they count as failed, and the speed is measured all the same."""
GUARD_GRACE_S, MAX_TURN_S, SILENCE_S = 90.0, 60.0, 1800.0
STOPPED_EXIT, GPU_MEMORY_EXIT, MEASURE_EXIT, LOOK_EXIT, GAMES_EXIT = 12, 13, 16, 20, 21
"""Exit codes beside gthrun.memguard's 3 (guard) and 5 (not finite)."""
CEILING = 10**12
"""The decisions that the trainer is told of: a checkpoint names them, and the runs have no end. Nothing is scheduled by it."""


@dataclasses.dataclass(frozen=True)
class Scale:
    runs: tuple
    """((arm, seed), ...) in the order in which they get a place."""
    at_once: int
    num_envs: int
    env_groups: int
    steps_over: int
    """The arms' steps and minibatches, divided by these: 1 in the full run."""
    minibatches_over: int
    check: int
    """Frames: the first pair makes room here, the learning rate has fallen, and every snapshot and turn after it is a multiple of it."""
    early: tuple
    """Snapshots before it. Only those that `tests` names play test games; the others are just kept."""
    probe_n: int
    checkpoint_every: int
    """In iterations, as the next two."""
    feed_every: int
    norms_every: int
    part: int
    """Decisions that go through the network at once in an update. A larger minibatch is worked out in equal parts whose gradients are added before the step (`boss.learner`): two of 1,024
    at once wouldn't fit on the card."""
    trainer_threads: int
    status_every_s: float
    ends_at: int
    """Frames at which every run stops, unless the course names it."""
    tests: tuple
    """The marks whose snapshots play the test games; so does every multiple of `check`."""

    def steps(self, arm):
        return arm.steps // self.steps_over

    def batch(self, arm):
        """Decisions per iteration."""
        return self.num_envs * self.steps(arm)

    def frames(self, arm):
        """Frames per iteration, the same in both arms."""
        return self.batch(arm) * arm.every

    def marks(self, since, now):
        """The marks (frames) that lie in (since, now]."""
        return [m for m in self.early if since < m <= now] + [k * self.check for k in range(since // self.check + 1, now // self.check + 1)]

    def tested(self, run, now):
        """The names of the marks up to frame ``now`` whose snapshots play the test games."""
        return [mark_name(m) for m in self.marks(0, now or 0) if m in self.tests or m % self.check == 0]

    @property
    def names(self):
        return [run_name(*r) for r in self.runs]


def run_name(arm, seed):
    return "%s-seed%d" % (arm, seed)


def mark_name(frames):
    return "%dM" % (frames // M) if frames % M == 0 else "%d" % frames


def pairs(every, names=tuple(CHANGES)):
    """The runs of the arms ``names`` at a decision every so many frames: two seeds of each, one arm after the other."""
    return tuple(("%s%d" % (n, every), seed) for n in names for seed in (1, 2))


FULL = Scale(
    runs=pairs(4), at_once=2, num_envs=16, env_groups=2, steps_over=1, minibatches_over=1, check=80 * M, early=tuple(k * M for k in (5, 10, 15, 20, 25, 30, 35, 40)), probe_n=32, checkpoint_every=100, feed_every=50, norms_every=16, part=512,
    trainer_threads=0, status_every_s=60.0, ends_at=40 * M, tests=(20 * M, 40 * M),
)
MEASURED = 30 * 8192
MEASURE = dataclasses.replace(FULL, check=MEASURED, ends_at=MEASURED, early=(), tests=(), checkpoint_every=10, feed_every=10, status_every_s=5.0)
"""The speed test: 30 iterations of each run."""
SMOKE = Scale(
    runs=(("levels4", 1), ("levels4", 2), ("points2", 1), ("points2", 2)), at_once=2, num_envs=2, env_groups=2, steps_over=16, minibatches_over=2, check=640, early=(128, 192, 320), probe_n=4, checkpoint_every=2, feed_every=2, norms_every=4, part=8,
    trainer_threads=1, status_every_s=0.5, ends_at=640, tests=(192, 320),
)
SCALES = {
    **{"full-%d" % e: dataclasses.replace(FULL, runs=pairs(e)) for e in (4, 2)}, **{"measure-%d" % e: dataclasses.replace(MEASURE, runs=pairs(e)) for e in (4, 2)},
    "controls-4": dataclasses.replace(FULL, runs=(("four", 1), ("four", 2))), "controls-2": dataclasses.replace(FULL, runs=(("two", 1), ("two", 2))),
    "smoke": SMOKE, "smoke-rest": dataclasses.replace(SMOKE, runs=(("levels2", 1), ("free2", 1), ("points4", 1), ("free4", 1)), ends_at=320), "smoke-controls": dataclasses.replace(SMOKE, runs=(("four", 1), ("four", 2), ("two", 1), ("two", 2)), ends_at=320),
    "smoke-drop": dataclasses.replace(SMOKE, runs=(("levels4", 1), ("levels4", 2), ("points4", 1), ("points4", 2)), check=64 * 5000, ends_at=64 * 5000),
}
"""By name: the runs of plan.md at 4 or 2 frames, the speed test of either, the colour runs whose games are played again here, and the smoke's. ``smoke-rest`` stops before the learning rate has fallen, as the full runs do."""


def ppo_config(scale, arm):
    from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig

    return PPOConfig(**{
        **CLEANRL_ATARI_PPO, "num_steps": scale.steps(arm), "num_minibatches": arm.minibatches // scale.minibatches_over, "learning_rate": RATE, "ent_coef": ENTROPY, "gamma": arm.gamma, "gae_lambda": arm.lam, "clip_vloss": arm.clip_critic,
        "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": arm.stack,
    })


def kernels(device):
    return "fused" if device == "cuda" else "torch"
