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
"""The color runs' two arms, unchanged. The training has one of them: the frame rate that Zoey picked."""
ARMS = {a.name: a for a in (FOUR, TWO)}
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
GAME, PAIR = "s1945", "batsugun"
"""The game that the runs here learn: Strikers 1945. ``PAIR`` is the name of 2026-12-29-batsugun-longer's training, which the test games' code, kept from it and not used by this plan, still asks for. The pairs here are `PAIRS`. The code for a run of several games stays as 2026-12-27-two-games had it."""
GAMES = ("gunbird", "gunhed", "batsugunsp", GAME)
"""The games whose agents have the same buttons and pictures, so that one network could learn them all (`boss.env.alike`)."""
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
MEASURE_MIN = 14
"""The speed test ends after so many minutes, whatever it has; the trainers' time to leave is inside."""
DEVICE_CHECK_S = 180.0
CARD_CHECK_S = 600.0
"""The most that the checks on the card may take when they run alone, with the real stored networks (`boss.stage.card`)."""
"""The most of them for the checks on the card before it. Past it they count as failed, and the speed is measured all the same."""
GUARD_GRACE_S, MAX_TURN_S, SILENCE_S = 90.0, 60.0, 1800.0
QUIET_S = 600.0
"""A run that trains and has written nothing for so long is told of in an alarm; after `SILENCE_S` it is killed and its pair ends as a fault (plan.md, "What stops it")."""
STOPPED_EXIT, GPU_MEMORY_EXIT, MEASURE_EXIT, LOOK_EXIT, GAMES_EXIT, BEGIN_EXIT, TIME_EXIT, SILENT_EXIT = 12, 13, 16, 20, 21, 22, 23, 24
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
    stop: int
    """The one of them at which the pair can be stopped (`boss.reading.early`), when the context names a "judged" game, which the training here doesn't. Networks from it on get a video."""
    start: int = 0
    """The frames of the stored states that its runs go on from (`boss.begin`)."""
    drift: tuple = ()
    """The frames at which a run says how far its encoder has moved from where it began (`boss.drift`)."""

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


def pair(every, seeds=(1, 2)):
    """The two runs at a decision every so many frames."""
    return tuple((OF_EVERY[every], seed) for seed in seeds)


PER = 8192
"""Frames of an iteration."""
START = 0
"""No run here goes on from another experiment's stored whole state (`boss.begin`, kept from 2026-12-29-batsugun-longer for the checks that try it): a source gives its weights alone (`boss.start`)."""
ALL = "all"
"""What of a source comes along: every weight (`boss.start.ALL`; plan.md, "Every weight is carried")."""


@dataclasses.dataclass(frozen=True)
class Pair:
    """Two runs that take turns on the card: one that begins from a stored Gunbird network, and one from nothing (plan.md, "Pairs, passes and their order"). ``seeds``: of the two, the source's first.
    ``source``: the stored network of the first run, by its name in `boss.start.SOURCES`. ``carry``: what of it comes along, one of `boss.start.CARRY`."""

    seeds: tuple
    source: str
    carry: str

    @property
    def runs(self):
        return pair(4, self.seeds)

    @property
    def names(self):
        """(the run that begins from the source, the run from nothing)."""
        return tuple(run_name(*r) for r in self.runs)

    def start_of(self, run):
        """The name of the stored network that ``run`` begins from, or None for the one from nothing."""
        return self.source if run == self.names[0] else None

    def carry_of(self, run):
        return self.carry if run == self.names[0] else None


SOURCES = ("A1", "B2", "C1", "D2", "A2", "B1", "C2", "D1")
"""The eight sources in the order in which their pairs train (plan.md): the letter is the kind of Gunbird training (`boss.start.KINDS`), the digit its seed there. The first four pairs hold one source of every kind."""
PAIRS = {"pair%d" % (k + 1): Pair((11 + k, 21 + k), source, ALL) for k, source in enumerate(SOURCES)}
"""By name, in the order in which they train: the source agents have the seeds 11 to 18, the agents from nothing 21 to 28."""
MARK = 5 * M
"""Every run starts new games at each multiple of this, whether or not it stops there (`boss.trainer.Run.pieces`), and its network and whole state are kept: a pass may end at any of them, and a run that ended
there and went on is the run that never stopped."""
LINE = 80 * M
"""The learning rate falls along one straight line from `RATE` at the first frame to `RATE_THEN` here and stays there, whatever a run's end (plan.md, "Going on past 20M")."""
PASSES = (5 * M, 10 * M, 20 * M)
"""The ends of the plan's passes. The first two are read by the chain and by Zoey; a later end is a setting (`scale_to`)."""
FULL = Scale(
    runs=PAIRS["pair1"].runs, at_once=2, num_envs=16, env_groups=2, steps_over=1, minibatches_over=1, check=LINE, early=tuple(range(MARK, LINE, MARK)), probe_n=32, checkpoint_every=100, feed_every=50, norms_every=16, part=512,
    trainer_threads=0, status_every_s=60.0, ends_at=PASSES[-1], tests=(), keep=tuple(range(MARK, LINE, MARK)), stop=PASSES[-1], drift=(M // 10, M // 2, M, 5 * M, 10 * M, 20 * M),
)
"""A pair's run to the last pass's end. ``check`` is the rate's line; ``stop`` names nothing here: no mark stops a pair by this field. Only ``ends_at`` and ``runs`` differ between a pair's passes (`scale_to`)."""
KEPT = dataclasses.replace(
    FULL, runs=pair(4), early=(45 * M, 50 * M, 55 * M, 60 * M, 65 * M, 70 * M, 75 * M, 79_500_000), ends_at=80 * M, tests=(79_500_000, 80 * M), keep=(50 * M, 60 * M, 70 * M), stop=80 * M, start=4883 * PER, drift=(),
)
"""Nothing here trains by it. It is 2026-12-29-batsugun-longer's run, for which the tools that are kept from it were written (the start from whole states, the test games, the stop at a mark), and their
checks run on it as they did there."""
TODAY, SLOW = 1798.0, 0.7
"""Decisions a second of a pair of Gunbird agents on TheaterPC (plan.md, P17), and the share of it under which the training starts only once the supervisor has agreed (`--slow-agreed`)."""
TEN = 10 * M
"""The speed test says how many hours a pair takes for so many frames each."""
ARM = "four"
"""The one arm that trains here: a decision every 4 frames."""
LIMIT = 2.0
"""A pair may train for so many times the minutes that the speed test found for its frames, pauses not counted, over all its starts: then its runs save and stop (`scheduler.TIME_UP`; `boss.stage.work_s`)."""
MEASURED = 30 * PER
MEASURE = dataclasses.replace(FULL, ends_at=MEASURED, early=(MEASURED,), tests=(), keep=(MEASURED,), checkpoint_every=10, feed_every=10, status_every_s=5.0, drift=(M // 10, MEASURED))
"""The speed test: 30 iterations of each run of a pair, from its start."""
SMOKE = Scale(
    runs=(("four", 1), ("four", 2), ("two", 1), ("two", 2)), at_once=2, num_envs=2, env_groups=2, steps_over=16, minibatches_over=2, check=640, early=(128, 192, 320), probe_n=4, checkpoint_every=2, feed_every=2, norms_every=4, part=8,
    trainer_threads=1, status_every_s=0.5, ends_at=640, tests=(128, 192, 320), keep=(), stop=192,
)
_LONGER = dataclasses.replace(SMOKE, runs=pair(4), early=(384, 576), tests=(576, 640), keep=(384,), stop=640, start=320)
_FAR = dataclasses.replace(SMOKE, runs=pair(4, (5, 6)), check=64 * 1000, early=(320, 640, 960, 1280), keep=(320, 640, 960, 1280), tests=(), drift=(100, 320, 640), ends_at=1280)
"""The smoke's pair of a source run and a run from nothing, with a mark every 320 frames as the full run has one every 5M; "smoke-far-<end>" are its passes."""


def scale_to(pair, end):
    """The scale of the pair named ``pair`` to the frame ``end``: `FULL` with that pair's runs and that end, and nothing else changed. ``end`` must be a multiple of `MARK`."""
    if pair not in PAIRS or end <= 0 or end % MARK:
        raise KeyError("no scale for the pair %r to frame %r: the pairs are %s, and an end is a multiple of %d frames" % (pair, end, ", ".join(PAIRS), MARK))
    return dataclasses.replace(FULL, runs=PAIRS[pair].runs, ends_at=end)


def full(pair, end):
    """The name, in `SCALES`, of `scale_to`'s scale."""
    scale_to(pair, end)
    return "full-%s-%d" % (pair, end)


class _Scales(dict):
    """`SCALES`: beside the named ones, "full-<pair>-<end in frames>" for any end that `scale_to` takes, so that a later end is a setting and needs no change of code."""

    def __missing__(self, name):
        kind, _, rest = name.partition("-")
        pair, _, end = rest.rpartition("-")
        if kind != "full" or not end.isdigit():
            raise KeyError(name)
        return scale_to(pair, int(end))

    def __contains__(self, name):
        try:
            self[name]
        except KeyError:
            return False
        return True


STATE_GB, ROOM_GB = 0.1, 2.0
"""The room that a start asks of the disk: so much for each whole state that the pass will keep, well over its unmeasured size (16 at 20M are about 0.5 GB by the plan), and so much besides for the logs and what else is on the disk."""
TRAINS = tuple("full-%s-%d" % (p, e) for p in PAIRS for e in PASSES)
"""The names of the scales that the plan trains by: every pair to every pass's end."""
SCALES = _Scales({
    **{"full-%d" % e: dataclasses.replace(KEPT, runs=pair(e)) for e in OF_EVERY},  # the kept tools' (`KEPT`)
    **{"measure-" + n: dataclasses.replace(MEASURE, runs=p.runs) for n, p in PAIRS.items()},
    "smoke-far": _FAR, **{"smoke-far-%d" % e: dataclasses.replace(_FAR, ends_at=e) for e in (320, 640, 1280)},
    "smoke": SMOKE, "smoke-stored": dataclasses.replace(SMOKE, runs=pair(4), early=(128, 320), ends_at=320, tests=()), "smoke-longer": _LONGER, "smoke-speed": dataclasses.replace(_LONGER, ends_at=576, early=(576,), tests=(), keep=(576,), checkpoint_every=3, feed_every=3), "smoke-hours": dataclasses.replace(_LONGER, check=64 * 5000, ends_at=64 * 5000, tests=()), "look-games": dataclasses.replace(SMOKE, runs=(("four", 1),), at_once=1, check=64 * 100, early=(), tests=(), ends_at=64 * 100), "smoke-games": dataclasses.replace(SMOKE, runs=pair(4), keep=(320,)), "smoke-stop": dataclasses.replace(SMOKE, runs=pair(4), check=64 * 5000, ends_at=64 * 5000), "smoke-pause": dataclasses.replace(SMOKE, runs=pair(4), check=64 * 10**7, ends_at=64 * 10**7), "smoke-drop": dataclasses.replace(SMOKE, check=64 * 5000, ends_at=64 * 5000),
})
"""By name: a pair to an end ("full-pair3-10000000"), each pair's speed test, the kept tools' pair at 4 or 2 frames, and the smoke's; "smoke-stored" makes the states that "smoke-longer" and "smoke-speed" go on from."""


def ppo_config(scale, arm):
    from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig

    return PPOConfig(**{
        **CLEANRL_ATARI_PPO, "num_steps": scale.steps(arm), "num_minibatches": arm.minibatches // scale.minibatches_over, "learning_rate": RATE, "ent_coef": ENTROPY, "gamma": arm.gamma, "gae_lambda": arm.lam, "clip_vloss": True,
        "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": arm.stack,
    })


def kernels(device):
    return "fused" if device == "cuda" else "torch"
