"""What stage B's checks share. They need `lib/gthrl` and its harness, which a full stage A doesn't have."""

import os

import numpy as np

from hold import versions
from scoring import steps

SKIPPED = "skipped: a full stage A trains nothing, and has no training environment"
SCALE = 10.0


def skips():
    return not os.environ.get("BOSS_SURVIVAL_TRAINS")


def toy_table(seed, n=900, skill=0.6, start=None):
    """(table, [the actions]) of a made-up game, played as an environment steps it; a table row a step."""
    from boss import toy
    from scoring import game as G
    from scoring import toy as T

    core = toy.Core(audio=False, seed=seed)
    if start is not None:
        core.unserialize(start)
    act, rows, held = T.player(skill, seed), [G.TOY.read(core.memory(2))], [0]
    first = rows[0]
    while core["lives"] and len(rows) < n:
        held.append(act(core))
        core.run_inputs([(held[-1], 4)])
        rows.append(G.TOY.read(core.memory(2)))
    return steps.Table(G.TOY.columns, rows, [0] + [4] * (len(rows) - 1), held, first)


def scorer(table, game, name):
    """(the scorer's counts of a one-credit table, the version's reward per step)."""
    credit = steps.Credit(0, len(table) - 1, True, True)
    counts = versions.counts(table, credit, steps.clock(table), game.fps)
    return counts, sum(w * counts[k] for k, w in versions.weights()[name].items())


def fed(counter, table, begin=0):
    """[the counts of each step] of a table fed to a started `boss.reward.Counter`."""
    return [counter.step(table.rows[t].tolist(), int(table.frames[t])) for t in range(begin + 1, len(table))]


def column(counts, name):
    return np.array([c[name] for c in counts], dtype=float)
