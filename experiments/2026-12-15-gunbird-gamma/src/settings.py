"""plan.md's settings: the six arms, the shared phase 1s, the order of the runs, their lengths, and which
evaluations each snapshot gets. Standard library only, apart from `ppo_config` and `imitation_config`.

A run is (arm, seed), a phase 1 is (`P995` or `P999`, seed): both have a folder, a trainer process and
snapshots, so most code treats them alike."""

from __future__ import annotations

import dataclasses

ARMS = {
    "C": {"gamma": 0.995, "gae_lambda": 0.95, "rollout": 1, "clip_vloss": True},
    "V": {"gamma": 0.995, "gae_lambda": 0.95, "rollout": 1, "clip_vloss": False},
    "L": {"gamma": 0.995, "gae_lambda": 0.99, "rollout": 1, "clip_vloss": True},
    "R": {"gamma": 0.995, "gae_lambda": 0.95, "rollout": 4, "clip_vloss": True},
    "LR": {"gamma": 0.995, "gae_lambda": 0.99, "rollout": 4, "clip_vloss": True},
    "GLR": {"gamma": 0.999, "gae_lambda": 0.99, "rollout": 4, "clip_vloss": True},
}
"""In the order each seed's runs start, two at a time: `C`+`V`, `L`+`R`, `LR`+`GLR`. ``rollout``: how many times
`Scale.num_steps` a rollout is long, with as many times the minibatches, so a minibatch keeps its size. The arms
differ in nothing else (check_arms)."""
CONTROL = "C"
PAIRS = (("C", "V"), ("L", "R"), ("LR", "GLR"))

PHASE1S = {"P995": ARMS["C"], "P999": dict(ARMS["C"], gamma=0.999)}
"""The phase 1s of a seed. Phase 1 depends on gamma (the critic's targets) and on nothing else an arm sets."""


def phase1_of(arm):
    """The phase 1 that ``arm`` starts from."""
    return next(p for p, s in PHASE1S.items() if s["gamma"] == ARMS[arm]["gamma"])


# Exit codes: gthrun.memguard's 3 (guard) and 5 (non-finite), and these.
LOAD_CHECK_EXIT = 7
EVAL_EXIT = 8
WALL_EXIT = 9
BASELINE_EXIT = 10
PHASE1_EXIT = 11
STOPPED_EXIT = 12
"""A trainer was asked to stop, and saved."""
GPU_MEMORY_EXIT = 13
TRAINER_EXIT = 14
PROJECTION_EXIT = 15
SHAKEDOWN_EXIT = 16
"""The shake-down failed a check: too much memory for a pair, or a resume that isn't one."""

BUDGET_MIN = 4860
"""plan.md's `budget_wall_min`: past this projection no new run starts."""
SHAKEDOWN_MIN = 73 * 60
"""The most the shake-down may project for the whole run (plan.md, "The shake-down")."""
WALL_LIMIT = 2.0
TRAINER_RESTARTS = 3
GAME_TRIES = 3
GAME_TIMEOUT_S = 3600.0
"""A game of 288,000 frames, the cap, takes about 20 minutes; a worker silent for longer than
this is dead."""

GPU_STOP_GB = 8.5
"""The most GPU memory a pair may take in the shake-down, the desktop's included."""
GPU_CAP_GB = 3.5
"""The most each of two trainers' PyTorch may hold. With the desktop's 0.8 to 1.0 GB and what each process takes outside
PyTorch, two stay under the card's 9 GB; past it a trainer ends with `GPU_MEMORY_EXIT` instead of spilling into RAM."""
GUARD_GRACE_S = 90.0
"""How long the trainers have to save after the memory guard trips."""
MAX_TURN_S = 60.0
"""How long an update may hold the GPU's turn before the other run goes ahead; an update of 8,192 steps takes seconds."""

KICK = {
    "drop_before_loss": 30, "unknown_weight": 0.01, "batch_size": 256, "sequence_length": 64, "block": 64,
    "weight": 0.5, "temperature": 1.0,
}
"""The 2x2's kickstart. ``unknown_weight``: a recorded step's return teaches the critic unless
what the recording doesn't show would be over 1% of the weight in it."""


@dataclasses.dataclass(frozen=True)
class Scale:
    seeds: tuple
    num_envs: int
    num_steps: int
    num_minibatches: int
    """Both of the arms with ``rollout`` 1."""
    schedule_steps: int
    """Every run's length, where the learning rate's line reaches 0: whole rollouts of every arm."""
    stop_steps: int
    """The last snapshot's nominal step; the runs end at `schedule_steps`, less than a rollout past it."""
    mid_steps: int
    """Where the other set of final games is played."""
    pretrain_steps: int
    """Phase 1's nominal length; it runs the whole rollouts' worth of steps that fit in it."""
    fade_end: int
    """Where the pull toward the recorded play has faded to 0."""
    imitation_batch: int
    imitation_length: int
    imitation_save_every: int
    """Phase 1 looks at the held-out recording, keeps the network if it is the best so far, and
    saves, this often (in updates)."""
    snap_every: int
    eval_seeds: tuple
    imitation_seeds: tuple
    final_seeds: tuple
    clip_seed: int
    random_seeds: tuple
    probe_n: int
    checkpoint_every: int
    """In rollouts of an arm with ``rollout`` 1; the others save after as many steps."""
    shake_steps: int
    shake_skip: int  # iterations left out of the shake-down's speeds
    shake_pretrain_steps: int
    shake_kill: tuple
    """The shake-down's kill and resume, in iterations after phase 1 of the longest rollout: (a checkpoint every, killed
    at, ends at)."""
    env_groups: int
    workers: int
    """Evaluation workers while training."""
    burst: int
    """Evaluation workers while nothing trains."""
    eval_threads: int
    trainer_threads: int
    """torch's threads in a trainer (0: its default)."""
    status_every_s: float
    table_every: int
    boss_spread: int
    """How far apart, in frames, the first boss's entrances may be on the clock: one
    observation, since every game starts from the same script and so on the same map."""

    def steps(self, arm):
        """Steps per environment in a rollout of ``arm``."""
        return self.num_steps * shape(arm)["rollout"]

    def batch(self, arm):
        return self.num_envs * self.steps(arm)

    @property
    def longest(self):
        return max(self.batch(a) for a in ARMS)

    def pretraining(self, steps):
        """(the steps a phase 1 of nominally ``steps`` stands for, its updates): whole rollouts of every arm."""
        steps = steps // self.longest * self.longest
        if not steps or steps % self.imitation_batch:
            raise ValueError("phase 1's %d steps aren't a number of batches of %d" % (steps, self.imitation_batch))
        return steps, steps // self.imitation_batch


def shape(name):
    """The settings of an arm or of a phase 1."""
    return ARMS[name] if name in ARMS else PHASE1S[name]


FULL = Scale(
    seeds=(1, 2, 3), num_envs=16, num_steps=128, num_minibatches=4,
    schedule_steps=20_004_864, stop_steps=20_000_000, mid_steps=10_000_000, pretrain_steps=500_000, fade_end=2_500_000,
    imitation_batch=KICK["batch_size"], imitation_length=KICK["sequence_length"], imitation_save_every=100,
    snap_every=1_000_000, eval_seeds=tuple(range(1000, 1010)), imitation_seeds=tuple(range(1000, 1030)), final_seeds=tuple(range(1000, 1100)),
    clip_seed=7, random_seeds=tuple(range(5000, 5100)), probe_n=32, checkpoint_every=100,
    shake_steps=350_000, shake_skip=3, shake_pretrain_steps=50_000, shake_kill=(2, 5, 8), env_groups=2, workers=1, burst=8, eval_threads=2, trainer_threads=0,
    status_every_s=60.0, table_every=1_000_000, boss_spread=4,
)
SMOKE = Scale(
    seeds=(1, 2), num_envs=4, num_steps=4, num_minibatches=2,
    schedule_steps=384, stop_steps=380, mid_steps=190, pretrain_steps=70, fade_end=200,
    imitation_batch=8, imitation_length=4, imitation_save_every=1,
    snap_every=95, eval_seeds=(1000,), imitation_seeds=(1000,), final_seeds=(1000, 1001, 1002),
    clip_seed=7, random_seeds=(5000, 5001, 5002), probe_n=4, checkpoint_every=4,
    shake_steps=380, shake_skip=1, shake_pretrain_steps=64, shake_kill=(2, 3, 5), env_groups=2, workers=1, burst=2, eval_threads=1, trainer_threads=1,
    status_every_s=2.0, table_every=64, boss_spread=10_000,
)
SCALES = {"full": FULL, "smoke": SMOKE}

KINDS = ("record", "final", "imitation", "eval", "clip")
PRIORITY = {"record": 0, "final": 1, "imitation": 2, "eval": 3, "clip": 4}
"""The recorded game of a finished run goes ahead of everything."""


def run_name(arm, seed):
    return "%s-seed%d" % (arm, seed)


def release_of(text):
    """(run name, number) of ``--release``'s NAME:N, the N-th failure of that run or phase 1. The number keeps a resume,
    which repeats every argument, from releasing a later failure that nobody has seen. ValueError for anything else."""
    name, _, n = text.rpartition(":")
    if name not in {run_name(*x) for x in order(FULL.seeds) + phase1_order(FULL.seeds)} or not n.isascii() or not n.isdigit() or int(n) < 1:
        raise ValueError("%r isn't RUN:N, the N-th failure of a run or phase 1, such as L-seed2:1" % text)
    return name, int(n)


def order(seeds):
    """Every run, in the order they start: seed by seed, each seed's pairs in `PAIRS`' order."""
    return [(arm, seed) for seed in seeds for pair in PAIRS for arm in pair]


def phase1_order(seeds):
    return [(p, seed) for seed in seeds for p in PHASE1S]


def next_run(runs, finished, running):
    """The next run in line, or None. An interrupted one comes first, since it is earliest."""
    return next((r for r in runs if r not in finished and r not in running), None)


def snapshots(scale, name):
    """{nominal step: the evaluation kinds its snapshot gets} of an arm's run, or of a phase 1."""
    if name in PHASE1S:
        return {scale.pretrain_steps: ("imitation",)}
    out = {b: ("eval", "clip") for b in range(scale.snap_every, scale.stop_steps, scale.snap_every) if b > scale.pretrain_steps}
    out[scale.mid_steps] = ("final", "clip")
    out[scale.stop_steps] = ("record", "final")
    return dict(sorted(out.items()))


def seeds_of(scale, kind):
    return {"record": (scale.clip_seed,), "clip": (scale.clip_seed,), "final": scale.final_seeds, "imitation": scale.imitation_seeds, "eval": scale.eval_seeds}[kind]


def games_of(scale, name):
    """How many evaluation games a run or a phase 1 gets."""
    return sum(len(seeds_of(scale, k)) for kinds in snapshots(scale, name).values() for k in kinds)


def ppo_config(scale, name):
    """CleanRL's PPO for Atari with the arm's settings, no life-loss episode ends and no reward clipping. For a phase 1:
    its gamma, and what it shares with PPO (the rate, the gradient's clip)."""
    from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig

    import model

    a = shape(name)
    return PPOConfig(**{
        **CLEANRL_ATARI_PPO, "num_steps": scale.steps(name), "num_minibatches": scale.num_minibatches * a["rollout"],
        "gamma": a["gamma"], "gae_lambda": a["gae_lambda"], "clip_vloss": a["clip_vloss"],
        "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": model.FRAME_STACK,
    })


def checkpoint_every(scale, arm):
    """In the arm's own rollouts."""
    return max(1, scale.checkpoint_every // ARMS[arm]["rollout"])


def imitation_config(scale, ppo):
    from gthrl.kickstart import ImitationConfig

    return ImitationConfig(batch_size=scale.imitation_batch, sequence_length=scale.imitation_length, max_grad_norm=ppo.max_grad_norm, adam_eps=ppo.adam_eps)


def learning_rate(scale, start, step):
    """`gthrl.ppo.Trainer`'s line from the rate ``start``, at ``step`` agent steps, for phase 1: it falls a step every
    rollout of the control's length."""
    batch = scale.batch(CONTROL)
    return start * (1.0 - (step // batch) / (scale.schedule_steps // batch))


def kernels(device):
    """What computes the encoder in the updates: our own kernels, which are CUDA's only (lib/gthrl's README)."""
    return "fused" if device == "cuda" else "torch"


PHASE1_MIN, RESULTS_MIN = 15.0, 60.0
"""plan.md, "Budget": one phase 1 with its blind control, and the results."""


def pair_speeds(sps):
    """``sps``, {arm: steps/s}, with each arm's the mean of its pair's. Two runs take turns by whole updates, so beside a run of
    512 steps one of 128 gets fewer of them and goes slower than its half, and the other faster. When the faster ends, the next
    starts, so what a pair trains together is what counts; adding up each arm's own time would count too much."""
    return {a: sum(sps[b] for b in pair) / len(pair) for pair in PAIRS for a in pair}


def projected_min(steps_left, sps, parallel, spent_min, games_left, game_s, phase1s_left):
    """The whole run's minutes: those spent, and what is left at these speeds. The evaluator's one worker plays beside
    the trainers, so its games count only if they take longer than the training.

    Args:
        steps_left: {(arm, seed): agent steps it still has to train}.
        sps: {arm: one run's steps per second with ``parallel`` going}.
        games_left: evaluation games still to play, ``game_s`` seconds each.
        phase1s_left: how many phase 1s are still to train.
    """
    training = sum(n / sps[arm] for (arm, _), n in steps_left.items()) / 60 / parallel
    return spent_min + PHASE1_MIN * phase1s_left / parallel + max(training, games_left * game_s / 60) + RESULTS_MIN
