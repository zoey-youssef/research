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
    began: str = None
    """The arm whose stored runs, of the same seeds, it goes on from (`boss.begin`); None: it begins at frame 0."""
    lets_go: bool = False
    """Whether its pull falls to 0 over `Scale.ends`."""
    like: str = None
    """The arm that it is number by number until that one's pull begins to fall, and whose early stop ends it at the same frame."""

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
"""The color runs' two arms, unchanged."""
LET_GO, KEPT = dataclasses.replace(FOUR, name="let-go", began="four", lets_go=True), dataclasses.replace(FOUR, name="kept", began="four", like="let-go")
"""This experiment's two sides (plan.md, "Method"): the pull is all that differs."""
RATES = (FOUR, TWO)
"""What the checks of the two frame rates go over."""
ARMS = {a.name: a for a in (*RATES, LET_GO, KEPT)}
OF_EVERY = {a.every: a.name for a in (FOUR, TWO)}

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
TEST_FRAMES = 36_000
"""A test game ends after so many frames, 10 minutes: a ship that hides at a mini-boss could otherwise play for 80."""
GAMES = ("gunbird", "gunhed")
"""The games of a run, each in as many of its environments, in the order of their numbers in the log. The network isn't told them."""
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
CARD, CARD_WAIT_S = "card", 60.0
"""The reason of the pause for a full card. A game that Zoey starts can fill it before the watcher has seen the game: when it says so within this time, the pause is one for their use of the PC."""
GPU_LOOKS = 6
"""So many looks in a row, 5 s apart, over `GPU_STOP_GB` are a fault: another program's short peak isn't."""
MEASURE_MIN = 15
"""The speed test ends after so many minutes, whatever it has; the trainers' time to leave is inside."""
DEVICE_CHECK_S = 240.0
"""The most of them for the checks on the card before it. Past it they count as failed, and the speed is measured all the same."""
GUARD_GRACE_S, MAX_TURN_S, SILENCE_S = 90.0, 60.0, 1800.0
STOPPED_EXIT, GPU_MEMORY_EXIT, MEASURE_EXIT, LOOK_EXIT, GAMES_EXIT, BEGIN_EXIT, TIME_EXIT = 12, 13, 16, 20, 21, 22, 23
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
    """Snapshots before it."""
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
    keep: tuple
    """Marks before `check` whose whole checkpoint is kept too, optimizer included, so that training can branch off there."""
    fade: int
    """Frames at which the line of the teachers' pull comes to 0; the pull stays at its floor (`boss.teaching`)."""
    judged: int
    """Frames at which the early look says whether the network follows them: long over in the runs that go on from a stored state."""
    stops: tuple
    """The marks at which a pair can be stopped, by its training's own games (`boss.shared.stops`). `boss.games` notes `boss.reading.early` at the first, which stops nothing."""
    start: int = 0
    """The frames of the stored states that its runs go on from."""
    ends: tuple = None
    """The frames between which the pull of an arm that lets go falls from the floor to 0, on a straight line."""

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


def pair(arm):
    """The two runs of an arm."""
    return tuple((arm, seed) for seed in (1, 2))


def stored_name(name):
    """The stored run that the run ``name`` goes on from, or itself: its teachers are that one's."""
    arm, seed = name.rsplit("-seed", 1)
    return run_name(ARMS[arm].began or arm, int(seed))


PER = 8192
"""Frames of an iteration."""
START = 4883 * PER
"""Where the stored runs ended, 40M frames in all: 20M of each game."""
FULL = Scale(
    runs=pair("let-go") + pair("kept"), at_once=2, num_envs=16, env_groups=2, steps_over=1, minibatches_over=1, check=80 * M, early=tuple(k * M for k in range(41, 60)), probe_n=32, checkpoint_every=100, feed_every=50, norms_every=16, part=512,
    trainer_threads=0, status_every_s=60.0, ends_at=59 * M, tests=(58 * M, 59 * M), keep=(41 * M, 51 * M, 59 * M), fade=16 * M, judged=4 * M, stops=(53 * M, 55 * M, 57 * M), start=START, ends=(41 * M, 51 * M),
)
"""``check`` is the stored runs' own: the learning rate goes on along its old line, which ends there. In frames of both games, as everything here: half of each number is frames of one."""
HOURS = 6.0
"""The most that everything on TheaterPC may take, pauses not counted: then the runs save and stop (`scheduler.TIME_UP`)."""
SLOW = 0.8
"""The share of the stored pair's speed, by its own speed test on TheaterPC, under which the training doesn't start."""
MEASURED = START + 30 * PER
MEASURE = dataclasses.replace(FULL, runs=pair("let-go"), ends_at=MEASURED, early=(MEASURED,), tests=(), keep=(MEASURED,), stops=(), checkpoint_every=10, feed_every=10, status_every_s=5.0)
"""The speed test: 30 iterations of the first pair, from the stored states on."""
SMOKE = Scale(
    runs=(("four", 1), ("four", 2), ("two", 1), ("two", 2)), at_once=2, num_envs=2, env_groups=2, steps_over=16, minibatches_over=2, check=640, early=(128, 192, 320), probe_n=4, checkpoint_every=2, feed_every=2, norms_every=4, part=8,
    trainer_threads=1, status_every_s=0.5, ends_at=640, tests=(128, 192, 320), keep=(), fade=512, judged=448, stops=(192,),
)
_GAMES = dataclasses.replace(SMOKE, runs=pair("four"), keep=(128, 320))
_SIDES = dataclasses.replace(FULL, runs=pair("let-go") + pair("kept"), **{k: getattr(SMOKE, k) for k in ("num_envs", "steps_over", "minibatches_over", "probe_n", "checkpoint_every", "feed_every", "norms_every", "part", "trainer_threads", "status_every_s", "judged")}, check=1280, fade=512, start=640, ends=(768, 1024), early=tuple(range(704, 1217, 64)), ends_at=1216, tests=(1152, 1216), keep=(768, 1024, 1216), stops=(1088, 1152))
SCALES = {
    "full": FULL, "measure": MEASURE, "smoke": SMOKE, "look-games": dataclasses.replace(SMOKE, runs=(("four", 1),), at_once=1, check=64 * 100, early=(), tests=(), ends_at=64 * 100), "smoke-games": _GAMES,
    "smoke-stored": dataclasses.replace(_GAMES, check=1280, early=(128, 320, 640), keep=(128, 320, 640), tests=()), "smoke-sides": _SIDES,
    "smoke-speed": dataclasses.replace(_SIDES, runs=pair("let-go"), ends_at=1024, early=(1024,), tests=(), keep=(1024,), stops=(), checkpoint_every=4, feed_every=3),
    "smoke-pause": dataclasses.replace(SMOKE, runs=pair("four"), check=64 * 10**7, ends_at=64 * 10**7), "smoke-drop": dataclasses.replace(SMOKE, check=64 * 5000, ends_at=64 * 5000),
}
"""By name: the training, its speed test, and the smoke's; "smoke-stored" makes the states that "smoke-sides" goes on from, as the stored runs did for "full"."""


def ppo_config(scale, arm):
    from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig

    return PPOConfig(**{
        **CLEANRL_ATARI_PPO, "num_steps": scale.steps(arm), "num_minibatches": arm.minibatches // scale.minibatches_over, "learning_rate": RATE, "ent_coef": ENTROPY, "gamma": arm.gamma, "gae_lambda": arm.lam, "clip_vloss": True,
        "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": arm.stack,
    })


def kernels(device):
    return "fused" if device == "cuda" else "torch"
