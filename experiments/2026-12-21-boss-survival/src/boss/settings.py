"""Every setting of stage B, in this one place (plan.md, "Stage B: training"). Standard library only,
apart from `ppo_config`. Steps are agent steps of all environments together; times are seconds."""

from __future__ import annotations

import dataclasses

ARMS = {"starts": "out+scored", "starts+hold": "hold+scored"}
"""{arm: its reward's name in `hold.versions.weights`}. The arms differ in nothing else (check_arms)."""
CONTROL, CANDIDATE = "starts", "starts+hold"

AGENTS = {  # results.md of 2026-12-15-gunbird-gamma, the checkpoints at step 20,004,864
    "C-seed1": "5879cd72c3d6624d7475f6e5600ce6829ed80baa749d02a172582e7a68c8bdbd",
    "LR-seed1": "9fa11465de80b0159b429fc597a7f905487f258fb5f9f4b3e8537f91e6e41b32",
    "C-seed2": "0a2275eb4982ac68736fd6cc11c1e6ee8505cf56105142571a9163440e59f787",
    "LR-seed2": "0bb0a1a9b0bd6e1c5dcc3759775be95b896dc90157f56f8144cb37e9404c69a0",
    "C-seed3": "f8e2891000d69692572a0c713a7aa06b72e5159811c41cff3cdf3134b117cedd",
    "LR-seed3": "10bc3766a23f55878bb77518f3bdb2362cfaa1cd30ad8cc330843051ed1f90bd",
}
"""{starting agent: its checkpoint's SHA-256}, one per pair, in the order the pairs run. The two kinds take
turns, so the stop rule after two pairs sees both."""

# The learner.
GAMMA, GAE_LAMBDA = 0.995, 0.95
LEARNING_RATE = 1.25e-4
REWARD_SCALE = 10.0
PULL = 0.5
"""The weight of the pull toward the starting agent, until `Scale.critic_steps`; 0 from `Scale.pull_end` on.
Only on steps on the way to the first boss (`boss.env.Training`): the starting agent knows that part."""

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
WINS = 13
"""Zoey's recorded wins over the first boss, the held-out ones included."""
LONG_FIGHT_S = 120.0

# When it stops (plan.md, "When it stops").
PAIRS_TO_JUDGE = 2
NEAR_CLEAR_S = 30.0
LEAST_DISTANCE = 2000.0
TRAINER_DEATHS = 4
BUDGET_MIN = 1955 - 135 - 15 - 120
"""plan.md, "Budget": the run's share less stage A, the start points and the shake-down, which have their own."""
SHAKEDOWN_MIN = 120
WALL_LIMIT = 2.0
PROJECTION_MOST_MIN = 27 * 60
GPU_STOP_GB = 8.5
"""The most GPU memory a pair may take, the desktop's included (the gamma run's)."""
GPU_CAP_GB = 3.5
STOP_FREE_GB = 4.0

# The machinery, as in the gamma run.
GAME_TRIES, GAME_TIMEOUT_S = 3, 3600.0
GUARD_GRACE_S, MAX_TURN_S, SILENCE_S = 90.0, 60.0, 1800.0
RESULTS_MIN = 60.0

LOAD_CHECK_EXIT, EVAL_EXIT, WALL_EXIT, STOPPED_EXIT, GPU_MEMORY_EXIT, TRAINER_EXIT, SHAKEDOWN_EXIT, DISK_EXIT, STARTS_EXIT = 7, 8, 9, 12, 13, 14, 16, 17, 18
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
    pairs: int
    num_envs: int
    env_groups: int
    num_steps: int
    num_minibatches: int
    total_steps: int
    """A run's length: whole rollouts. The learning rate reaches 0 there."""
    mid_steps: int
    end_steps: int
    """The snapshots' nominal steps; the last is taken at `total_steps`."""
    critic_steps: int
    """Only the critic's last layer trains until here."""
    pull_end: int
    window_games: int
    final_seeds: tuple
    held_seeds: tuple
    held_places: tuple
    """Where the held-out games start: ("clear" or "boss", so many seconds before it)."""
    record_seed: int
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


FULL = Scale(
    pairs=6, num_envs=16, env_groups=2, num_steps=128, num_minibatches=4, total_steps=10_000_384, mid_steps=5_000_000, end_steps=10_000_000,
    critic_steps=500_000, pull_end=1_500_000, window_games=20, final_seeds=tuple(range(1000, 1100)), held_seeds=tuple(range(2000, 2005)), held_places=(("clear", 15.0), ("clear", 45.0), ("clear", 75.0), ("boss", 10.0)), record_seed=7,
    probe_n=32, checkpoint_every=100, workers=1, burst=8, eval_threads=2, trainer_threads=0, status_every_s=60.0,
)
SHAKE = dataclasses.replace(
    FULL, pairs=1, total_steps=301_056, mid_steps=150_000, end_steps=300_000, critic_steps=60_000, pull_end=150_000, final_seeds=tuple(range(1000, 1010)),
    held_seeds=(2000,), checkpoint_every=20, kill_at=90,
)
SMOKE = Scale(
    pairs=3, num_envs=2, env_groups=2, num_steps=16, num_minibatches=2, total_steps=512, mid_steps=250, end_steps=500, critic_steps=130, pull_end=300, window_games=3,
    final_seeds=(1000, 1001, 1002), held_seeds=(2000,), held_places=(("clear", 5.0), ("clear", 10.0), ("boss", 5.0)), record_seed=7, probe_n=4, checkpoint_every=2, workers=1, burst=2, eval_threads=1, trainer_threads=1, status_every_s=1.0,
)
TRIAL = dataclasses.replace(
    SMOKE, pairs=1, num_steps=64, total_steps=2048, mid_steps=1000, end_steps=2000, critic_steps=512, pull_end=1500, final_seeds=(1000, 1001), held_places=FULL.held_places, probe_n=8, eval_threads=2, trainer_threads=2,
)
"""`trial_b.py`'s, on the Mac."""
SCALES = {"full": FULL, "shake": SHAKE, "smoke": SMOKE, "trial": TRIAL}

KINDS = {"final": 0, "held": 1, "record": 2}
"""{kind of evaluation game: its priority}."""


def runs(scale):
    """[(arm, pair)] in the order they start: both arms of a pair together."""
    return [(arm, pair) for pair in range(1, scale.pairs + 1) for arm in ARMS]


def run_name(arm, pair):
    return "%s-pair%d" % (arm, pair)


def agent_of(pair):
    return list(AGENTS)[pair - 1]


def late(env):
    """Whether environment ``env`` always starts late: every other one, so each group has as many."""
    return env % 2 == 0


def snapshots(scale):
    """{nominal step: the kinds of games its snapshot plays}."""
    return {scale.mid_steps: ("final",), scale.end_steps: ("final", "held", "record")}


def games_of(scale, kind):
    """[(start, seed)] of a kind. ``start``: None for a new game, else a place of `Scale.held_places` in a
    held-out win, as "<win>-<place>"."""
    if kind == "held":
        return [("%d-%d" % (w, p), s) for w in range(len(HELD_OUT)) for p in range(len(scale.held_places)) for s in scale.held_seeds]
    return [(None, s) for s in (scale.final_seeds if kind == "final" else (scale.record_seed,))]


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
    "The start points were cut by this experiment's own code, not by `lib/gthrl`'s export, which doesn't keep the stage's position. A point is used only if no ship is lost in the longest wait that a reset can add (34 frames).",
    "The pull toward the starting agent was cut to steps on the way to the first boss before the runs (plan.md, \"The pull\"): each of those steps is pulled as strongly as the first plan had it.",
    "The wait after a late start counts for the stop that is on, and pays nothing.",
    "The held-out games end at the stage clear.",
    "The stop rule after two pairs leaves the rules unapplied: they need all six pairs.",
    "If the two runs of a pair don't fit in memory together, they go on one after the other.",
]
