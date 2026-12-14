"""plan.md's settings: the four cells, the order of the runs, their lengths, and which evaluations
each snapshot gets. Standard library only, apart from `ppo_config` and `imitation_config`."""

from __future__ import annotations

import dataclasses

CELLS = {
    "stack": {"network": "stack", "kick": False},
    "lstm": {"network": "lstm", "kick": False},
    "stack-kick": {"network": "stack", "kick": True},
    "lstm-kick": {"network": "lstm", "kick": True},
}
"""In the order each seed's runs start. The cells differ in nothing else but phase 1's length (`LONG_PHASE1`; check_cells)."""


def network(cell, lstm_norm):
    """The name in `model.NETWORKS` of ``cell``'s network. ``lstm_norm`` ("yes" or "no"): whether the LSTM reads
    the encoder through a LayerNorm. NOT IN THE PLAN YET: the user decides (plan.md, "Open: the LSTM's gates")."""
    name = CELLS[cell]["network"]
    return name + "-norm" if name == "lstm" and lstm_norm == "yes" else name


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
PHASE1_LENGTH_EXIT = 16
"""A finished phase 1 on disk isn't of the length and rate its cell has now."""

BUDGET_MIN = 5760
"""plan.md's `budget_wall_min`, and also the most the whole run may be projected to take (plan.md, "Plan changes")."""
WALL_LIMIT = 2.0
TRAINER_RESTARTS = 3
GAME_TRIES = 3
GAME_TIMEOUT_S = 3600.0
"""A game of 288,000 frames, the cap, takes about 20 minutes; a worker silent for longer than
this is dead."""

BARS = {"commit_gb": 25.0, "gpu_gb": 8.5, "combined_speed": 1.15}
"""plan.md, "Two runs at once"."""
GUARD_GRACE_S = 90.0
"""How long the trainers have to save after the memory guard trips: an LSTM's iteration with two
runs going takes about 10 s, a start of phase 1 longer."""

KICK = {
    "drop_before_loss": 30, "unknown_weight": 0.01, "batch_size": 256, "sequence_length": 64, "block": 64,
    "weight": 0.5, "temperature": 1.0,
}
"""plan.md, "The kickstart". ``unknown_weight``: a recorded step's return teaches the critic unless
what the recording doesn't show would be over 1% of the weight in it."""
LONG_PHASE1 = ("lstm-kick",)
LONG_PHASE1_RATE = 1.25e-4
"""plan.md, "Plan changes": the cells whose phase 1 is longer and gentler (`Scale.long_pretrain_steps`)."""
UNRECORDED_LENGTH = {"steps": 499_712, "learning_rate": 2.5e-4}
"""What a phase1.json without ``length`` ran: the code before `LONG_PHASE1` had one length for every cell."""
HELD_OUT = {"pick": "24107-0011", "judge": "24107-0012"}
"""The last two recordings exported (the ends of their ids), held out of phase 1: the first picks
which update's network to keep, the second judges it (plan.md, "Plan changes")."""


@dataclasses.dataclass(frozen=True)
class Scale:
    seeds: tuple
    num_envs: int
    num_steps: int
    num_minibatches: int
    schedule_steps: int
    """Where the learning rate's line reaches 0."""
    stop_steps: int
    """A run ends with the first whole rollout at or past this."""
    pretrain_steps: int
    """Phase 1's nominal length; it runs the whole rollouts' worth of steps that fit in it."""
    long_pretrain_steps: int
    """The same for the cells of `LONG_PHASE1`."""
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
    measure_steps: int
    measure_pretrain_steps: int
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
    """How far apart, in frames, the first boss's entrances may be on the clock (P9): one
    observation, since every game starts from the same script and so on the same map."""

    @property
    def batch(self):
        return self.num_envs * self.num_steps

    @property
    def last_iteration(self):
        return -(-self.stop_steps // self.batch)

    @property
    def total(self):
        """The steps of every run, kickstarted or not."""
        return self.last_iteration * self.batch

    def pretraining(self, steps):
        """(whole rollouts a phase 1 of nominally ``steps`` stands for, its steps, its updates)."""
        rollouts = steps // self.batch
        steps = rollouts * self.batch
        if steps % self.imitation_batch:
            raise ValueError("phase 1's %d steps aren't a number of batches of %d" % (steps, self.imitation_batch))
        return rollouts, steps, steps // self.imitation_batch


FULL = Scale(
    seeds=(1, 2, 3), num_envs=16, num_steps=128, num_minibatches=4,
    schedule_steps=25_000_000, stop_steps=10_000_000, pretrain_steps=500_000, long_pretrain_steps=1_500_000, fade_end=2_500_000,
    imitation_batch=KICK["batch_size"], imitation_length=KICK["sequence_length"], imitation_save_every=100,
    snap_every=1_000_000, eval_seeds=tuple(range(1000, 1010)), imitation_seeds=tuple(range(1000, 1030)), final_seeds=tuple(range(1000, 1100)),
    clip_seed=7, random_seeds=tuple(range(5000, 5100)), probe_n=32, checkpoint_every=100,
    measure_steps=300_000, measure_pretrain_steps=50_000, env_groups=2, workers=1, burst=8, eval_threads=2, trainer_threads=0,
    status_every_s=60.0, table_every=1_000_000, boss_spread=4,
)
SMOKE = Scale(
    seeds=(1,), num_envs=4, num_steps=4, num_minibatches=2,
    schedule_steps=320, stop_steps=125, pretrain_steps=35, long_pretrain_steps=67, fade_end=80,
    imitation_batch=8, imitation_length=4, imitation_save_every=1,
    snap_every=50, eval_seeds=(1000,), imitation_seeds=(1000,), final_seeds=(1000, 1001, 1002),
    clip_seed=7, random_seeds=(5000, 5001, 5002), probe_n=4, checkpoint_every=2,
    measure_steps=240, measure_pretrain_steps=16, env_groups=2, workers=1, burst=2, eval_threads=1, trainer_threads=1,
    status_every_s=2.0, table_every=50, boss_spread=10_000,
)
SCALES = {"full": FULL, "smoke": SMOKE}

KINDS = ("record", "final", "imitation", "eval", "clip")
PRIORITY = {"record": 0, "final": 1, "imitation": 2, "eval": 3, "clip": 4}
"""The recorded game of a finished run goes ahead of everything (plan.md, "The recorded game")."""


def run_name(cell, seed):
    return "%s-seed%d" % (cell, seed)


def order(seeds):
    """Every run, in the order they start: no cell's next seed before all four have the current
    one (plan.md, "What runs")."""
    return [(cell, seed) for seed in seeds for cell in CELLS]


def next_run(runs, finished, running):
    """The next run in line, or None. An interrupted one comes first, since it is earliest."""
    return next((r for r in runs if r not in finished and r not in running), None)


def phase1_steps(scale, cell):
    """The nominal length of ``cell``'s phase 1."""
    return scale.long_pretrain_steps if cell in LONG_PHASE1 else scale.pretrain_steps


def phase1_rate(ppo, cell):
    """The learning rate ``cell``'s phase 1 starts from; PPO's own is the same in every cell."""
    return LONG_PHASE1_RATE if cell in LONG_PHASE1 else ppo.learning_rate


def phase1_length(scale, ppo, cell):
    """What phase1.json records as ``length``."""
    return {"steps": scale.pretraining(phase1_steps(scale, cell))[1], "learning_rate": phase1_rate(ppo, cell)}


def snapshots(scale, cell):
    """{nominal step: the evaluation kinds its snapshot gets} of one run. Phase 1 takes none
    before its end."""
    out = {b: ("eval", "clip") for b in range(scale.snap_every, scale.stop_steps, scale.snap_every)}
    if CELLS[cell]["kick"]:
        ends = phase1_steps(scale, cell)
        out = {b: kinds for b, kinds in out.items() if b > ends}
        out[ends] = ("imitation",)
    out[scale.stop_steps] = ("record", "final")
    return dict(sorted(out.items()))


def seeds_of(scale, kind):
    return {"record": (scale.clip_seed,), "clip": (scale.clip_seed,), "final": scale.final_seeds, "imitation": scale.imitation_seeds, "eval": scale.eval_seeds}[kind]


def ppo_config(scale, network):
    """The reward smoke's PPO: CleanRL's for Atari with gamma 0.995, no life-loss episode ends
    and no reward clipping."""
    from gthrl.ppo import CLEANRL_ATARI_PPO, PPOConfig

    import model

    return PPOConfig(**{
        **CLEANRL_ATARI_PPO, "num_steps": scale.num_steps, "num_minibatches": scale.num_minibatches, "gamma": 0.995,
        "life_loss_ends_episode": False, "reward_clip": None, "frame_stack": model.NETWORKS[network]["frame_stack"],
    })


def imitation_config(scale, ppo):
    from gthrl.kickstart import ImitationConfig

    return ImitationConfig(batch_size=scale.imitation_batch, sequence_length=scale.imitation_length, max_grad_norm=ppo.max_grad_norm, adam_eps=ppo.adam_eps)


def learning_rate(scale, start, step):
    """`gthrl.ppo.Trainer`'s line from the rate ``start``, at ``step`` agent steps, for phase 1."""
    iterations = scale.schedule_steps // scale.batch
    return start * (1.0 - (step // scale.batch) / iterations)


def two_at_once(commit_gb, gpu_gb, combined):
    """plan.md's three bars, as a list of those that fail ([]: run two at once). ``gpu_gb`` is
    None without a GPU."""
    out = []
    if not commit_gb <= BARS["commit_gb"]:
        out.append("memory commit %.1f GB, over %g" % (commit_gb, BARS["commit_gb"]))
    if gpu_gb is not None and not gpu_gb <= BARS["gpu_gb"]:
        out.append("GPU memory %.1f GB, over %g" % (gpu_gb, BARS["gpu_gb"]))
    if not combined >= BARS["combined_speed"]:
        out.append("combined speed %.2f, under %g" % (combined, BARS["combined_speed"]))
    return out


RUN_GAMES_MIN, RESULTS_MIN = 10.0, 40.0
"""plan.md, "Budget": a run's recorded and final games, and the results."""


def measured_pair(hold):
    """The two runs the measure stage tries side by side, as cells: the heaviest of each network
    (the kickstarted one) that isn't held, or two of the one network left, if need be of one cell."""
    free = [c for c in CELLS if c not in hold]
    if not free:
        raise ValueError("every cell is held")
    heaviest = [next((c for c in (n + "-kick", n) if c in free), None) for n in ("stack", "lstm")]
    if None not in heaviest:
        return heaviest
    one = sorted(free, key=lambda c: not CELLS[c]["kick"])
    return (one * 2)[:2] if len(one) == 1 else one


def projected_min(steps_left, sps, parallel, spent_min, unfinished):
    """The whole run's minutes: those spent, and what is left at these speeds.

    Args:
        steps_left: {(cell, seed): agent steps it still has to train}.
        sps: {network: one run's steps per second with ``parallel`` going}.
        unfinished: how many runs still have their final games ahead of them.
    """
    seconds = sum(n / sps[CELLS[cell]["network"]] for (cell, _), n in steps_left.items())
    return spent_min + seconds / 60 / parallel + RUN_GAMES_MIN * unfinished + RESULTS_MIN
