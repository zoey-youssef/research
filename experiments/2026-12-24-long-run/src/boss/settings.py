"""Every setting of the training, in this one place (plan.md, "Method" and "Amendment 1"). Standard library only, apart from
`ppo_config`. Steps are agent steps of all environments together; times are seconds."""

from __future__ import annotations

import dataclasses
import math

WAY, STAGE = "on the way", "the whole stage"
"""Where the pull toward the starting agent applies in stage 1: while the stage moves and no boss is up, or on every step in play. Here: `STAGE`."""
REWARD = "out+scored"
"""What a count pays, in `hold.versions.weights`. Which steps count is `boss.pay`'s."""

AGENTS = {  # results.md of 2026-12-15-gunbird-gamma, the checkpoints at step 20,004,864
    "C-seed1": "5879cd72c3d6624d7475f6e5600ce6829ed80baa749d02a172582e7a68c8bdbd",
    "GLR-seed3": "aef096008b742d020b7d83ed70a579acbf47503af2c4051ea4e38705d1f00b8c",
}
"""{starting agent: its checkpoint's SHA-256}. The first trains with seed 1, the second with seed 2."""
STARTS_SHA256 = "fd80762b9ca894ee2c05f719a7230dcb77cbc472f8d5b569dce59cb53fc87366"
"""The start points' manifest, as 2026-12-21-boss-survival cut it (its `run.sh --stage starts`); it names every point's own hash."""
HELD_SHA256 = "7fdf74f9548400b266f0de67f1ef53e1d9e4039b0d9f5229dd52359b9baee69c"
"""The same of the points in the three held-out wins, every `START_EVERY_S` through the fight (`boss.cut.cut` with those three recordings alone): only `boss.games.HELD` starts there."""
FORM_SHA256 = "f6a6f5a41088a26d39530958490018eb15bf5476eaead3e4868fd78f8daf71ca"
"""The picture that the last form is found by (`boss.form`). A piece of a game picture, so it stays outside the repo."""


# The learner. The schedules' numbers may still change before the trial: nothing else has to change with them.


@dataclasses.dataclass(frozen=True)
class Schedule:
    """``start`` until ``falls`` of the run's length is over, ``end`` from ``there`` of it on, and between them ``shape``: "linear", "cosine", or
    "exponential" (the same factor every step)."""

    start: float
    end: float
    falls: float
    there: float
    shape: str

    def __post_init__(self):
        if not 0 <= self.falls < self.there <= 1 or self.shape not in ("linear", "cosine", "exponential") or self.shape == "exponential" and not (self.start > 0 and self.end > 0):
            raise ValueError("not a schedule: %r" % (self,))

    def at(self, step, length):
        """The value of the iteration that begins at ``step`` of a run of ``length`` steps."""
        done = (step / length - self.falls) / (self.there - self.falls)
        if done <= 0:
            return self.start
        if done >= 1:
            return self.end
        if self.shape == "exponential":
            return self.start * (self.end / self.start) ** done
        if self.shape == "cosine":
            done = (1 - math.cos(math.pi * done)) / 2
        return self.start + (self.end - self.start) * done


GAMMA, GAE_LAMBDA = 0.999, 0.95
RATE = Schedule(1e-4, 1e-5, falls=0.45, there=0.75, shape="exponential")
"""The learning rate: held to 90M, a tenth from 150M on."""
ENTROPY = Schedule(0.003, 0.001, falls=0.2, there=0.45, shape="exponential")
"""The entropy bonus: held to 40M, a third from 90M on."""
WARM = (1e-3, False)
"""While only the critic trains: its learning rate, and whether its loss is clipped."""
CLIP_VALUE = True
"""Whether the critic's loss is clipped (`clip_vloss`): within an iteration no value is pushed further than 0.1. On, as in boss-longer; off while only the critic trains (`WARM`), where it slows the critic (plan.md, "The longer look ahead")."""
REWARD_SCALE = 10.0
PULL = 0.5
"""The weight of the pull toward the starting agent, while only the critic trains; 0 from `Scale.pull_end` on."""

# The reward (`boss.pay`).
KILL_STAGES = (0,)
"""The stages, from 0, whose boss must be killed for the clear to pay."""

# The late starts.
WINDOW_NEAR_S, WINDOW_FAR_S = 10.0, 20.0
"""Every win's first window: so long before its stage clear."""
WINDOW_STEP_S = 4.0
KILLS_TO_MOVE = 0.20
"""A win's window moves back as soon as so large a share of `Scale.window_games` are kills among its last so many games. No window moves here: practice is over the whole fight."""
BEFORE_BOSS_S = 10.0
"""The earliest start: so long before the boss enters."""
START_EVERY_S = 2.0
HELD_OUT = ("-93936-", "-97374-", "-1745-")
"""Wins that no practice starts from. The games in `boss.games.HELD` do."""
WINS = 13
"""Zoey's recorded wins over the first boss, the held-out ones included."""
LONG_FIGHT_S = 120.0

# The trial's marks (plan.md, "The trial"). The parts of a run they are read over are shares of `Scale.trial_steps`.
FALLS_BY = 0.05
"""So much must the entropy of move and shot fall, from the critic's own steps to the trial's last eighth."""
ENTROPY_LEAST, ACTION_MOST = 1.0, 0.5
KILLS_LEAST, OUTLASTED_LEAST = 20, 5
"""In finished games of a run, or the reward counts as untested."""
CRITIC_LEAST = {"full": 0.80, "late": 0.10}
"""So much of the returns' variance the critic must explain over the trial's last quarter. In full games it decides on the discount. In late games it only finds a critic that is broken:
the starting agents' warmed-up critics reach 0.23 and 0.27 there, on 815 and 750 games, with 95% intervals from 0.18 on (plan.md, "The longer look ahead")."""
SPS_LEAST, TIMED_LEAST = 1600, 0.99
LOST_BY_PAUSE, LOST_BY_KILL = 1, 100
RAM_CAP_GB = 24.0
GROWTH_PARTS, GROWTH_T = 8, 3.707
"""Whether memory grows is read from the means of so many parts of the trial; the other is Student's t for a one-sided 99.5% at 6 degrees of freedom."""

# The games on the Mac.
KNOWN_REACH = {"C-seed1": 62, "GLR-seed3": 60}
"""Of the 300 places: how many the starting agents bring to the last form (C-seed1: results.json of 2026-12-23-boss-coupling; GLR-seed3: measured on 2026-12-24): the first stage must find it again."""
BOMB_DEAD, SHIP_DEAD = 32, 20
"""Steps after a bomb, and after a lost ship, until the button works again. The first is the median of 466 bombs, 25 to 37 (2026-12-23-sees-bombs, analysis/bomb-delay.md),
the second the shortest of 901 in 600 games of the starting agents, where the usual is a step or so more."""
REACH_PARTS = (70, 80, 90)
"""The reach games start so many seconds before the clear, up to 10 s more."""
GAME_WORKERS = 6
"""How many games the Mac plays at once."""
VIDEO_FPS, VIDEO_CRF = 30, 30

# When it pauses or stops (plan.md, "Pausing, restarts and faults").
DEATHS = 4
"""So many deaths of a trainer in a row, none of them past the next checkpoint, and that run stops."""
BUDGET_MIN = 3890
"""plan.md, "Budget": the training on TheaterPC."""
SHAKEDOWN_MIN = 15
BEFORE_MIN = 20
"""The starting agents' 600 games: what is reproduced."""
MAC_MIN = 1400
"""The Mac's games over the whole run: 13 times about 90 minutes, and the late places."""
WALL_LIMIT = 2.0
GPU_STOP_GB = 9.0
"""The most GPU memory two runs may take, the desktop's included."""
GPU_CAP_GB = 3.5
STOP_FREE_GB = 20.0
GPU_LOOKS = 6
"""So many looks in a row, 5 s apart, over `GPU_STOP_GB` are a fault: another program's short peak isn't."""

# The machinery, as in the gamma run.
GAME_TRIES, GAME_TIMEOUT_S = 3, 3600.0
GUARD_GRACE_S, MAX_TURN_S, SILENCE_S = 90.0, 60.0, 1800.0

LOAD_CHECK_EXIT, EVAL_EXIT, STOPPED_EXIT, GPU_MEMORY_EXIT, TRAINER_EXIT, SHAKEDOWN_EXIT, STARTS_EXIT, BLIND_EXIT = 7, 8, 12, 13, 14, 16, 18, 19
"""Exit codes beside gthrun.memguard's 3 (guard) and 5 (not finite)."""

PROTOCOL = dict(
    frameskip=4, maxpool=True, sticky_prob=0.25, noop_max=30, obs_size=(160, 112), grayscale=True, interpolation="area",
    max_episode_frames=288_000, later_episodes="reload", credits=1,
)
"""The gamma run's environment, in training and evaluation alike."""
TOY_PROTOCOL = dict(PROTOCOL, obs_size=(48, 36), max_episode_frames=2400)
SHOT_SLOT, BOMB_SLOT = "shot", "bomb"

M = 1_000_000


@dataclasses.dataclass(frozen=True)
class Scale:
    pairs: tuple
    """The runs, by their training seed. All train at once."""
    num_envs: int
    env_groups: int
    num_steps: int
    num_minibatches: int
    length: int
    """The policy's training: whole rollouts, counted from where the critic's own ends (`critic_steps`). The schedules end here, and every other step below counts from there too."""
    stages: tuple
    """((name, step of the policy's training), ...): when the agents are measured."""
    apart: int
    """A stage's `SNAPSHOTS` snapshots are so many steps apart, the last one at the stage's step."""
    critic_steps: int
    """Whole rollouts before the policy's training, in which only the critic's last layer trains."""
    pull_end: int
    window_games: int
    full_each: int
    """Of a stage's games, how many each snapshot plays: full games, held-out places, greedy ones, ones without bombs."""
    held_each: int
    part_each: int
    reach_each: int
    """The reach games: so many from each of `REACH_PARTS`, all of them for every snapshot."""
    fixed_levels: tuple
    fixed_each: int
    """The late places: so many from each of these levels."""
    fixed_at: tuple
    """The stages whose last snapshot plays the late places too."""
    probe_n: int
    probe_games: int
    """The probes' stored frames: so many games, of so many steps at most, and every which step is kept."""
    probe_steps: int
    probe_every: int
    checkpoint_every: int
    """In iterations."""
    feed_every: int
    """In iterations: a line of ``feed.jsonl`` sums up so many."""
    norms_every: int
    """In iterations: how often the policy's and the critic's gradients are measured apart."""
    trial_steps: int
    """The trial's marks are read once every run is here."""
    settle_s: float
    """How long after a trainer's start a look at the memory doesn't count for its growth."""
    looks_least: int
    """So many looks the trial needs to say anything about growth; 0: it may say nothing."""
    trainer_threads: int
    status_every_s: float

    @property
    def batch(self):
        return self.num_envs * self.num_steps

    @property
    def stop_steps(self):
        """All the steps of a run, the critic's own included, as a trainer counts them."""
        return self.critic_steps + self.length

    @property
    def marks(self):
        """((snapshot's name, step of the policy's training), ...) in order: a run leaves each at the first iteration that reaches its step."""
        out = {}
        for name, at in self.stages:
            for k in reversed(range(SNAPSHOTS)):
                out[at - k * self.apart] = snapshot_name(name, at, k, self.apart)
        return tuple((out[at], at) for at in sorted(out))

    def snapshots(self, stage):
        """The names of a stage's snapshots in order."""
        at = dict(self.stages)[stage]
        return tuple(name for name, step in self.marks if at - (SNAPSHOTS - 1) * self.apart <= step <= at)


SNAPSHOTS = 4


def snapshot_name(stage, at, back, apart):
    return "%dM" % ((at - back * apart) // M) if apart >= M else stage if not back else "%s-%d" % (stage, back)


PAIRS = (1, 2)
FULL = Scale(
    pairs=PAIRS, num_envs=16, env_groups=2, num_steps=128, num_minibatches=4, length=200_001_536, stages=tuple(("%dM" % k, k * M) for k in (5, 10, 20, 40, 60, 80, 100, 120, 140, 160, 180, 200)), apart=M,
    critic_steps=512_000, pull_end=1_000_000, window_games=20, full_each=25, held_each=25, part_each=75, reach_each=100, fixed_levels=(3, 4, 5, 7), fixed_each=263, fixed_at=("100M", "200M"),
    probe_n=32, probe_games=60, probe_steps=1600, probe_every=20, checkpoint_every=100, feed_every=50, norms_every=16, trial_steps=4 * M, settle_s=300.0, looks_least=24, trainer_threads=0, status_every_s=60.0,
)
SHAKE = dataclasses.replace(FULL, length=245_760, stages=(("s", 204_800),), apart=20_480, critic_steps=40_960, pull_end=81_920, checkpoint_every=20, trial_steps=204_800, looks_least=0)
"""120 iterations from the real starting agents, through every phase of the training."""
SMOKE = Scale(
    pairs=PAIRS, num_envs=2, env_groups=2, num_steps=16, num_minibatches=2, length=1152, stages=(("a", 480), ("b", 1152)), apart=96,
    critic_steps=128, pull_end=192, window_games=3, full_each=1, held_each=1, part_each=1, reach_each=2, fixed_levels=(1, 2), fixed_each=3, fixed_at=("b",),
    probe_n=4, probe_games=18, probe_steps=120, probe_every=6, checkpoint_every=2, feed_every=5, norms_every=4, trial_steps=960, settle_s=0.0, looks_least=0, trainer_threads=1, status_every_s=1.0,
)
SCALES = {"full": FULL, "shake": SHAKE, "smoke": SMOKE}

CEILING = 2
"""The trainer is told of so many times the run's length, so that a finished run can go on past its end: a checkpoint names the length it was made for. Every schedule is `Schedule`'s, which ends at the run's own."""


def run_name(pair):
    return "%s-long" % agent_of(pair)


def agent_of(pair):
    return list(AGENTS)[pair - 1]


def late(env):
    """Whether environment ``env`` always starts late: every other one, so each group has as many."""
    return env % 2 == 0


def ppo_config(scale):
    from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig

    from . import model

    return PPOConfig(**{
        **CLEANRL_ATARI_PPO, "num_steps": scale.num_steps, "num_minibatches": scale.num_minibatches, "learning_rate": RATE.start, "ent_coef": ENTROPY.start, "gamma": GAMMA, "gae_lambda": GAE_LAMBDA, "clip_vloss": CLIP_VALUE,
        "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": model.FRAME_STACK,
    })


def kernels(device):
    return "fused" if device == "cuda" else "torch"
