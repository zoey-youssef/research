"""Every setting of the training, in this one place (plan.md, "Method"). Standard library only, apart from
`ppo_config`. Steps are agent steps of all environments together; times are seconds."""

from __future__ import annotations

import dataclasses

WAY, STAGE = "on the way", "the whole stage"
"""Where the pull toward the starting agent applies in stage 1: while the stage moves and no boss is up, or on every step in play."""


@dataclasses.dataclass(frozen=True)
class Arm:
    reward: str
    """Its name in `hold.versions.weights`."""
    pull: str


CONTROL, KILL, PULLED = "later", "later+kill", "later+pull"
ARMS = {CONTROL: Arm("out+scored", WAY), KILL: Arm("kill+scored", WAY), PULLED: Arm("out+scored", STAGE)}
"""plan.md, "The three changes". The second and third each differ from the first in one setting (check_arms); in all of
them the windows wait until the policy trains (`boss.starts.Windows`)."""

AGENTS = {  # results.md of 2026-12-15-gunbird-gamma, the checkpoints at step 20,004,864
    "C-seed1": "5879cd72c3d6624d7475f6e5600ce6829ed80baa749d02a172582e7a68c8bdbd",
    "LR-seed1": "9fa11465de80b0159b429fc597a7f905487f258fb5f9f4b3e8537f91e6e41b32",
}
"""{starting agent: its checkpoint's SHA-256}. The first trains with seed 1, the second with seed 2."""
LOST = {
    "starts-5M": "e611fa8b641e12ec7f1cf965bfc521341600479231d9a579980d81dad65101cb",
    "starts+hold-5M": "9488c21372b26b7082fd169fe693558ee186386feb5025860b5b8c6b0576d6e9",
}
"""{agent of 2026-12-21-boss-survival's pair 1 at 5M steps: its snapshot's SHA-256}. Both had stopped killing the boss. The first
tests the measure (plan.md, Amendment 1, "New test before training"); both play A6's practice games."""
KNOWN_LOST = "starts-5M"
UNTRAINED = {"untrained-2": 2, "untrained-3": 3}
"""{network that never trained: the torch seed it is made with}. The two of analysis/skill_places.py: what no skill is worth at the fixed places."""
UNTRAINED_DIGEST = {
    "untrained-2": "11fd7ba18f71c67449da512fb3ce188b40ba959b3a0da6c6fbb1f5b90548b3d1",
    "untrained-3": "7c13b54113e89c6eb3e68bfce1ec2ba8d148e95f71f946d6dea07a04c8badb43",
}
"""Their weights' (`model.digest`)."""
LOST_WINDOWS = {
    "starts-5M": "a5aa6d4bfef56dfbfc287ddaccb8f2ecbdb62046edf2d84f551b12dd5fd106b3",
    "starts+hold-5M": "70165ff0dde1b7b2ae265133a23a76edc6df1dfb71db3f775a043d0c8eceafd1",
}
"""The files beside them, which hold the windows each had reached."""
STARTS_SHA256 = "fd80762b9ca894ee2c05f719a7230dcb77cbc472f8d5b569dce59cb53fc87366"
"""The start points' manifest, as 2026-12-21-boss-survival cut it (its `run.sh --stage starts`); it names every point's own hash."""

# The learner.
GAMMA, GAE_LAMBDA = 0.995, 0.95
LEARNING_RATE = 1.25e-4
REWARD_SCALE = 10.0
PULL = 0.5
"""The weight of the pull toward the starting agent, until `Scale.critic_steps`; 0 from `Scale.pull_end` on."""

# The late starts.
WINDOW_NEAR_S, WINDOW_FAR_S = 10.0, 20.0
"""Every win's first window: so long before its stage clear."""
WINDOW_STEP_S = 4.0
KILLS_TO_MOVE = 0.20
"""A win's window moves back as soon as so large a share of `Scale.window_games` are kills among its last so many games."""
BEFORE_BOSS_S = 10.0
"""The earliest start: so long before the boss enters."""
START_EVERY_S = 2.0
HELD_OUT = ("-93936-", "-97374-", "-1745-")
"""Wins that no game starts from; the stopped run's tests did."""
WINS = 13
"""Zoey's recorded wins over the first boss, the held-out ones included."""
LONG_FIGHT_S = 120.0

# The verdict (plan.md, Amendment 1). `boss.rules` applies it.
BETTER_BY, KEPT_SHARE, LEAST_MOVES = (1, 10), (2, 3), 3
"""The first two as fractions: more kills a game than the starting agent, and the share kept of its lead over the untrained networks."""
SKILL_WORKERS = 6
"""How many fixed games the Mac plays at once."""

# When it stops (plan.md, "When it stops").
TRAINER_DEATHS = 4
BUDGET_MIN = 145
"""plan.md, "Budget" and Amendment 1: the training on TheaterPC, its full games and those in the last windows, and the margin."""
MEASURE_MIN, GRADE_MIN = 35, 40
"""The fixed games on the Mac, before and after the training."""
SHAKEDOWN_MIN = 10
SCORE_MIN = 100
WALL_LIMIT = 2.0
PROJECTION_MOST_MIN = 216
GPU_STOP_GB = 8.5
"""The most GPU memory two runs may take, the desktop's included (the gamma run's)."""
GPU_CAP_GB = 3.5
STOP_FREE_GB = 4.0
TOGETHER = 2
"""Runs that train at once."""

# The machinery, as in the gamma run.
GAME_TRIES, GAME_TIMEOUT_S = 3, 3600.0
GUARD_GRACE_S, MAX_TURN_S, SILENCE_S = 90.0, 60.0, 1800.0

LOAD_CHECK_EXIT, EVAL_EXIT, WALL_EXIT, STOPPED_EXIT, GPU_MEMORY_EXIT, TRAINER_EXIT, SHAKEDOWN_EXIT, DISK_EXIT, STARTS_EXIT, BLIND_EXIT = 7, 8, 9, 12, 13, 14, 16, 17, 18, 19
"""Exit codes beside gthrun.memguard's 3 (guard) and 5 (not finite)."""

PROTOCOL = dict(
    frameskip=4, maxpool=True, sticky_prob=0.25, noop_max=30, obs_size=(160, 112), grayscale=True, interpolation="area",
    max_episode_frames=288_000, later_episodes="reload", credits=1,
)
"""The gamma run's environment, in training and evaluation alike."""
TOY_PROTOCOL = dict(PROTOCOL, obs_size=(48, 36), max_episode_frames=2400)
SHOT_SLOT = "shot"


@dataclasses.dataclass(frozen=True)
class Scale:
    order: tuple
    """((arm, pair), ...): the runs in the order they start, `TOGETHER` at a time. A pair's number is its training seed."""
    num_envs: int
    env_groups: int
    num_steps: int
    num_minibatches: int
    stop_steps: int
    """A run's length: whole rollouts."""
    schedule_steps: int
    """Where the learning rate would reach 0: a passing run can be continued to there."""
    critic_steps: int
    """Only the critic's last layer trains until here, and no window moves."""
    pull_end: int
    late_from: int
    """The practice games after this step are the ones the reports call the last ones."""
    window_games: int
    final_seeds: tuple
    fixed_levels: tuple
    fixed_each: int
    """The verdict's games: so many from each of these levels."""
    window_each: int
    """The starting agent's games in the windows that a run had after `late_from`."""
    recorded_each: int
    """Of each level's games, the first so many are recorded."""
    probe_n: int
    checkpoint_every: int
    """In iterations."""
    workers: int
    burst: int
    """Evaluation workers while training, and while nothing trains."""
    eval_threads: int
    trainer_threads: int
    status_every_s: float
    kill_at: int = 0
    """An iteration at which the first run kills itself, once, to be resumed (the shake-down's); 0: never."""

    @property
    def batch(self):
        return self.num_envs * self.num_steps


SIX = ((CONTROL, 1), (KILL, 1), (PULLED, 1), (PULLED, 2), (CONTROL, 2), (KILL, 2))
FULL = Scale(
    order=SIX, num_envs=16, env_groups=2, num_steps=128, num_minibatches=4, stop_steps=2_000_896, schedule_steps=10_000_384, critic_steps=500_000, pull_end=1_500_000, late_from=1_500_000, window_games=20,
    final_seeds=tuple(range(1000, 1040)), fixed_levels=(3, 4, 5, 7), fixed_each=263, window_each=100, recorded_each=10,
    probe_n=32, checkpoint_every=100, workers=1, burst=8, eval_threads=2, trainer_threads=0, status_every_s=60.0,
)
SHAKE = dataclasses.replace(
    FULL, order=((KILL, 1), (PULLED, 1)), stop_steps=301_056, schedule_steps=1_501_184, critic_steps=75_000, pull_end=225_000, late_from=225_000,
    final_seeds=(1000, 1001), window_each=4, checkpoint_every=20, kill_at=90,
)
SMOKE = Scale(
    order=SIX, num_envs=2, env_groups=2, num_steps=16, num_minibatches=2, stop_steps=768, schedule_steps=3840, critic_steps=130, pull_end=300, late_from=300, window_games=3,
    final_seeds=(1000, 1001), fixed_levels=(1, 2), fixed_each=6, window_each=3, recorded_each=1, probe_n=4, checkpoint_every=2, workers=1, burst=2, eval_threads=1, trainer_threads=1, status_every_s=1.0,
)
TRIAL = dataclasses.replace(
    SMOKE, order=((KILL, 1), (PULLED, 1)), num_steps=64, stop_steps=2048, schedule_steps=10_240, critic_steps=512, pull_end=1500, late_from=1500, fixed_levels=FULL.fixed_levels, fixed_each=2, window_each=2, probe_n=8, eval_threads=2, trainer_threads=2,
)
"""`trial_b.py`'s, on the Mac."""
SCALES = {"full": FULL, "shake": SHAKE, "smoke": SMOKE, "trial": TRIAL}

END = "end"
"""The one snapshot of a run and of a starting agent."""
KINDS = {"window": 0, "final": 1}
"""{kind of evaluation game beside the training: its priority}: in the run's last windows, and full games. The fixed games are `boss.skill`'s."""


def runs(scale, held_back=()):
    """[(arm, pair)] in the order they start, without the arms that may not train. The shake-down trains `CONTROL` in the place of one."""
    if len(scale.order) < len(SIX):
        return [(CONTROL if arm in held_back else arm, pair) for arm, pair in scale.order]
    return [(arm, pair) for arm, pair in scale.order if arm not in held_back]


def run_name(arm, pair):
    return "%s-pair%d" % (arm, pair)


def agent_of(pair):
    return list(AGENTS)[pair - 1]


def reference(agent):
    """The name under which an agent that doesn't train plays."""
    return "unchanged-" + agent


REFERENCES = [*map(reference, AGENTS)]
"""Those that play beside the training, in the runs' last windows."""


def late(env):
    """Whether environment ``env`` always starts late: every other one, so each group has as many."""
    return env % 2 == 0


def ppo_config(scale):
    from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig

    from . import model

    return PPOConfig(**{
        **CLEANRL_ATARI_PPO, "num_steps": scale.num_steps, "num_minibatches": scale.num_minibatches, "learning_rate": LEARNING_RATE, "gamma": GAMMA, "gae_lambda": GAE_LAMBDA,
        "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": model.FRAME_STACK,
    })


def kernels(device):
    return "fused" if device == "cuda" else "torch"


DEVIATIONS = [
    "Where the plan leaves the fixed places open: game i of a level starts from win i mod 10, at a point drawn once from that win's window at the level. The runs, the starting agents and the stopped run's agent get the same points and seeds, each untrained network its own.",
    "The untrained networks are the two that helped to choose the levels, with new start points and seeds.",
    "The starting agent's games in a run's last windows start from the wins and levels of 100 of the run's own practice games that ended after 1.5M steps, spread evenly over them.",
    "The release takes effect at the end of the first iteration that reaches 500,000 steps (501,760). A practice game counts if it began after that.",
    "The wait after a late start counts for the stop that is on, and pays nothing.",
    "A free slot takes the next run in the plan's order; it doesn't wait for the run beside it to end.",
    "A practice game that outlasts the boss counts neither for nor against moving its window back: it is left out of the last 20 games.",
    "If two runs don't fit in memory together, they go on one after the other.",
]
