"""Every setting of the training, in this one place (plan.md, "Method"). Standard library only, apart from
`ppo_config`. Steps are agent steps of all environments together; times are seconds."""

from __future__ import annotations

import dataclasses

WAY, STAGE = "on the way", "the whole stage"
"""Where the pull toward the starting agent applies in stage 1: while the stage moves and no boss is up, or on every step in play. All arms here: `STAGE`."""


@dataclasses.dataclass(frozen=True)
class Arm:
    whole: bool
    """Practice games start anywhere in the fight from the first step on (`boss.starts.Windows`)."""
    bomb: bool
    """The bomb starts at 5% of steps, and neither the entropy bonus nor the pull acts on it (`boss.learner`, `BOMB_SHIFT`)."""


NEITHER, WHOLE, BOMB, BOTH = "neither", "whole", "bomb", "both"
ARMS = {NEITHER: Arm(False, False), WHOLE: Arm(True, False), BOMB: Arm(False, True), BOTH: Arm(True, True)}
"""plan.md's 2x2. `NEITHER` is 2026-12-22-boss-practice's `later+pull`, whose two runs are stored: it trains only in the checks and the smoke."""
REWARD = "out+scored"
"""Every arm's, in `hold.versions.weights`."""

AGENTS = {  # results.md of 2026-12-15-gunbird-gamma, the checkpoints at step 20,004,864
    "C-seed1": "5879cd72c3d6624d7475f6e5600ce6829ed80baa749d02a172582e7a68c8bdbd",
    "LR-seed1": "9fa11465de80b0159b429fc597a7f905487f258fb5f9f4b3e8537f91e6e41b32",
}
"""{starting agent: its checkpoint's SHA-256}. The first trains with seed 1, the second with seed 2."""
BOMB_SHIFT = {"C-seed1": -3.1426268510025794, "LR-seed1": -3.576317351340615}
"""What is added to the bomb actions' scores at the start, so that 5% of steps press it: measured on 10 games per agent from the boss's entrance."""
STORED = {
    "C-seed1": ("later+pull-pair1", "c34fd1a77b295ada70261f5a82d70d120b79bc56913168596f0afd5dfd4431a5"),
    "LR-seed1": ("later+pull-pair2", "54e894d0c7a373805678a6914dbea310c5ef699c7ec526456759b42e19b4750f"),
}
"""{starting agent: (the run of 2026-12-22-boss-practice that is its `NEITHER`, its snapshot's SHA-256)}."""
STARTS_SHA256 = "fd80762b9ca894ee2c05f719a7230dcb77cbc472f8d5b569dce59cb53fc87366"
"""The start points' manifest, as 2026-12-21-boss-survival cut it (its `run.sh --stage starts`); it names every point's own hash."""
FORM_SHA256 = "f6a6f5a41088a26d39530958490018eb15bf5476eaead3e4868fd78f8daf71ca"
"""The picture that the last form is found by (`boss.form`). A piece of a game picture, so it stays outside the repo."""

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

# The rules (plan.md, "Success criteria"). `boss.rules` applies them.
REACH_BY = (6, 100)
"""A fraction: how much more often than its starting agent and its stored run an agent must reach the last form."""
LEAST_KILLS = {"C-seed1": 236, "LR-seed1": 253}
"""Of the 1,052 fixed games."""
KNOWN_KILLS = {"start": {"C-seed1": 257, "LR-seed1": 282}, NEITHER: {"C-seed1": 271, "LR-seed1": 265}}
"""The fixed games that 2026-12-22-boss-practice's results.json gives; they aren't played again."""
LEAST_PRESSES, CLIMBED, LEAST_KEPT = (1, 100), (25, 100), 25
"""Share of steps with the bomb pressed: under the first the arm fails, from the second on the presses climbed back. Steps that a usable
bomb is kept: the starting agents keep one for 2, and for 15 and 18 once lowered to 5% presses, at most 21 by luck."""
COUPLED_BY = (10, 100)
EARLY_KILLS, EARLY_LEAST = (20, 100), 30
"""The look at `Scale.early_at`: the least share of kills in practice games begun `NEAR_S` before the clear; with fewer such games than the second it says nothing."""
NEAR_S = (10.0, 40.0)
BOMB_DEAD, SHIP_DEAD = 32, 20
"""Steps after a bomb, and after a lost ship, until the button works again. The first is the median of 466 bombs, 25 to 37 (2026-12-23-sees-bombs, analysis/bomb-delay.md),
the second the shortest of 901 in 600 games of the starting agents, where the usual is a step or so more."""
REACH_PARTS = (70, 80, 90)
"""The reach games start so many seconds before the clear, up to 10 s more."""
OLD_REACH = {"C-seed1": 31, "LR-seed1": 27}
"""Of the starting agents' first 50 games in each part: how many reached the last form when they were first played (58 of 300 together)."""
GAME_WORKERS = 6
"""How many games the Mac plays at once."""

# When it stops (plan.md, "When it stops").
TRAINER_DEATHS = 4
BUDGET_MIN = 130
"""plan.md, "Budget": the training on TheaterPC with its margin."""
BEFORE_MIN, GRADE_MIN = 30, 65
"""The stored agents' games on the Mac, and the trained ones'."""
SHAKEDOWN_MIN = 11
WALL_LIMIT = 2.0
PROJECTION_MOST_MIN = 234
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
SHOT_SLOT, BOMB_SLOT = "shot", "bomb"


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
    early_at: int
    """When every run of the second pair is looked at once (`boss.rules.early`): kills since ``early_kills_from``, presses since ``early_presses_from``."""
    early_kills_from: int
    early_presses_from: int
    early_stops: bool
    """Whether that look can end a run."""
    final_seeds: tuple
    fixed_levels: tuple
    fixed_each: int
    """The late kills' games: so many from each of these levels."""
    reach_each: int
    """The reach games: so many from each of `REACH_PARTS`."""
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


SIX = ((WHOLE, 1), (BOMB, 1), (BOTH, 1), (WHOLE, 2), (BOMB, 2), (BOTH, 2))
FULL = Scale(
    order=SIX, num_envs=16, env_groups=2, num_steps=128, num_minibatches=4, stop_steps=2_000_896, schedule_steps=10_000_384, critic_steps=500_000, pull_end=1_500_000, late_from=1_500_000, window_games=20,
    early_at=1_000_000, early_kills_from=750_000, early_presses_from=900_000, early_stops=True, final_seeds=tuple(range(1000, 1040)), fixed_levels=(3, 4, 5, 7), fixed_each=263, reach_each=100,
    probe_n=32, checkpoint_every=100, workers=1, burst=8, eval_threads=2, trainer_threads=0, status_every_s=60.0,
)
SHAKE = dataclasses.replace(
    FULL, order=((BOTH, 1), (BOMB, 2)), stop_steps=301_056, schedule_steps=1_501_184, critic_steps=75_000, pull_end=225_000, late_from=225_000,
    early_at=150_000, early_kills_from=112_500, early_presses_from=135_000, early_stops=False, final_seeds=(1000, 1001), checkpoint_every=20, kill_at=90,
)
SMOKE = Scale(
    order=SIX, num_envs=2, env_groups=2, num_steps=16, num_minibatches=2, stop_steps=768, schedule_steps=3840, critic_steps=130, pull_end=300, late_from=300, window_games=3,
    early_at=384, early_kills_from=300, early_presses_from=340, early_stops=False, final_seeds=(1000, 1001), fixed_levels=(1, 2), fixed_each=6, reach_each=2, probe_n=4, checkpoint_every=2, workers=1, burst=2, eval_threads=1, trainer_threads=1, status_every_s=1.0,
)
TRIAL = dataclasses.replace(
    SMOKE, order=((BOTH, 1), (BOMB, 2)), num_steps=64, stop_steps=2048, schedule_steps=10_240, critic_steps=512, pull_end=1500, late_from=1500, early_at=1024, early_kills_from=800, early_presses_from=900, fixed_levels=FULL.fixed_levels, fixed_each=2, probe_n=8, eval_threads=2, trainer_threads=2,
)
"""`trial.py`'s, on the Mac."""
SCALES = {"full": FULL, "shake": SHAKE, "smoke": SMOKE, "trial": TRIAL}

END = "end"
"""The one snapshot of a run and of a starting agent."""
KINDS = {"final": 0}
"""{kind of game beside the training: its priority}: full games. The others are `boss.games`'."""


def runs(scale):
    """[(arm, pair)] in the order they start."""
    return list(scale.order)


def run_name(arm, pair):
    return "%s-pair%d" % (arm, pair)


def agent_of(pair):
    return list(AGENTS)[pair - 1]


def reference(kind, agent):
    """The name under which an agent that doesn't train here plays. ``kind``: "start", or `NEITHER`."""
    return "%s-%s" % (kind, agent)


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
    "The release takes effect at the end of the first iteration that reaches 500,000 steps (501,760), and the look at 1M steps comes after the first one that reaches it (1,001,472).",
    "The wait after a late start counts for the stop that is on, and pays nothing.",
    "A free slot takes the next run in the plan's order; it doesn't wait for the run beside it to end.",
    "In `bomb`, a practice game that outlasts the boss counts neither for nor against moving its window back, as in the stored runs.",
    "If two runs don't fit in memory together, they go on one after the other.",
]
