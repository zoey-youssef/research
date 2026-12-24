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
"""2026-12-23-boss-coupling's. Only `WHOLE` trains here."""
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
    "whole-pair1": {
        "checkpoint.pt": "1049cb8b4e5e609e59189673def085c930a722df5e085824e606d320dd2c3c9d", "curve.jsonl": "4e85bb4571392e3836d36d7e981c87d5e99b95619611516907d3c848b24fc7ec",
        "episodes.jsonl": "31e3a2853356fc61bdb7c9c0429a8b33ede1b4fdb728bb6f260b296307296fc9", "snapshot": "f078f60aaebbdc06fab5306d8e31b96b987e22c1d862d3d97274efd2a16fd2f1",
    },
    "whole-pair2": {
        "checkpoint.pt": "5fcb8a4b32daacfea8afd860201c65838f217c68a654ec5c81b0fcad262a2369", "curve.jsonl": "ec3d3ee4a8b3328d46f2de203c00858e9b00482b8c1f672a3323cc0498a146b2",
        "episodes.jsonl": "ca042d866aef0912ce4d8cde25a3d161980db01a8be721af477caa59c96748c6", "snapshot": "ed90376470283a168418b327abf1567fe4a69ff72f344f5eb4dfb671d5ee108b",
    },
}
"""{run of 2026-12-23-boss-coupling that goes on here: the SHA-256 of its files at 2M steps}, as its done.json and training.json give them. "snapshot": `END`'s."""
BROUGHT = ("curve.jsonl", "episodes.jsonl", "checkpoint.pt")
"""What a run goes on from: its logs give the practice windows and the curves from the first step on."""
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
START_REACH = {"C-seed1": 62, "LR-seed1": 52}
"""Of the 300 reach games: how many the starting agents bring to the last form (results.json of 2026-12-23-boss-coupling). They aren't played again."""
LEAST_REACH = {"C-seed1": 80, "LR-seed1": 70}
LEAST_KILLS = {"C-seed1": 236, "LR-seed1": 253}
"""Of the 1,052 fixed games."""
KNOWN_REACH = {"whole-pair1": 54, "whole-pair2": 38}
"""What the runs' snapshots at 2M steps reach: `--stage before` must find it again."""
KNOWN_KILLS = {"whole-pair1": 307, "whole-pair2": 311}
LOOK_AT, LOOK_MOST = "4M", 52
"""The check on the way: a run of the second pair stops if its snapshot of this name reaches the last form in at most so many of the 300 games."""
LEAST_KEPT = 25
NEAR_S = (10.0, 40.0)
"""The practice games begun so long before the clear are counted apart in the reports."""
BOMB_DEAD, SHIP_DEAD = 32, 20
"""Steps after a bomb, and after a lost ship, until the button works again. The first is the median of 466 bombs, 25 to 37 (2026-12-23-sees-bombs, analysis/bomb-delay.md),
the second the shortest of 901 in 600 games of the starting agents, where the usual is a step or so more."""
REACH_PARTS = (70, 80, 90)
"""The reach games start so many seconds before the clear, up to 10 s more."""
GAME_WORKERS = 6
"""How many games the Mac plays at once."""

# When it stops (plan.md, "When it stops").
TRAINER_DEATHS = 4
BUDGET_MIN = 110
"""plan.md, "Budget": the training on TheaterPC with its margin."""
BEFORE_MIN, GRADE_MIN = 13, 77
"""The 2M snapshots' games on the Mac, and the later ones'."""
SHAKEDOWN_MIN = 11
WALL_LIMIT = 2.0
PROJECTION_MOST_MIN = 110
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
    """Where the learning rate would reach 0 without `hold_from`."""
    hold_from: int
    """The learning rate stays at the one in use at this step, the stored runs' last; 0: it falls all the way."""
    marks: tuple
    """((name, step), ...): the first iteration that reaches the step leaves a snapshot of that name."""
    critic_steps: int
    """Only the critic's last layer trains until here, and no window moves."""
    pull_end: int
    late_from: int
    """The practice games after this step are the ones the reports call the last ones."""
    window_games: int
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


RUNS = ((WHOLE, 1), (WHOLE, 2))
FULL = Scale(
    order=RUNS, num_envs=16, env_groups=2, num_steps=128, num_minibatches=4, stop_steps=6_000_640, schedule_steps=10_000_384, hold_from=2_000_896, marks=(("3M", 3_000_000), ("4M", 4_000_000), ("5M", 5_000_000)),
    critic_steps=500_000, pull_end=1_500_000, late_from=1_500_000, window_games=20, final_seeds=tuple(range(1000, 1040)), fixed_levels=(3, 4, 5, 7), fixed_each=263, reach_each=100,
    probe_n=32, checkpoint_every=100, workers=1, burst=8, eval_threads=2, trainer_threads=0, status_every_s=60.0,
)
SHAKE = dataclasses.replace(FULL, stop_steps=2_246_656, marks=(("3M", 2_062_336), ("4M", 2_123_776), ("5M", 2_185_216)), final_seeds=(1000, 1001), checkpoint_every=20, kill_at=1047)
"""120 iterations from the real checkpoints on; the kill comes after the second mark, between two checkpoints."""
SMOKE = Scale(
    order=RUNS, num_envs=2, env_groups=2, num_steps=16, num_minibatches=2, stop_steps=1152, schedule_steps=3840, hold_from=384, marks=(("3M", 560), ("4M", 768), ("5M", 960)),
    critic_steps=130, pull_end=300, late_from=300, window_games=3, final_seeds=(1000, 1001), fixed_levels=(1, 2), fixed_each=6, reach_each=2, probe_n=4, checkpoint_every=2, workers=1, burst=2, eval_threads=1, trainer_threads=1, status_every_s=1.0,
)
SMOKE_STORED = dataclasses.replace(SMOKE, stop_steps=384, hold_from=0, marks=())
"""The made-up stored runs, which the smoke trains first: boss-coupling's program."""
SCALES = {"full": FULL, "shake": SHAKE, "smoke": SMOKE, "smoke-stored": SMOKE_STORED}

END = "end"
"""The snapshot at the end of a run. The others have the names of `Scale.marks`."""
BEGAN, LAST = "2M", "6M"
"""What the reports call `END` of a stored run, and of one that went all the way here."""
KINDS = {"final": 0}
"""{kind of game beside the training: its priority}: full games. The others are `boss.games`'."""


def runs(scale):
    """[(arm, pair)] in the order they start."""
    return list(scale.order)


def run_name(arm, pair):
    return "%s-pair%d" % (arm, pair)


def agent_of(pair):
    return list(AGENTS)[pair - 1]


def player_name(run, mark):
    """The name under which a run's snapshot plays on the Mac."""
    return "%s-%s" % (run, mark)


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
    "The runs end at 6,000,640 steps, the first whole iteration past 6M; the snapshots are from 3,000,320, 4,001,792 and 5,001,216 steps.",
    "If two runs don't fit in memory together, they go on one after the other.",
]
