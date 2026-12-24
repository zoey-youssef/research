"""What the training's checks share."""

import numpy as np

from hold import versions
from scoring import steps

SCALE = 10.0


def toy_table(seed, n=900, skill=0.6, start=None):
    """The table of a made-up game, played as an environment steps it, a row a step; its ``words`` are `boss.pay.ended_word` per row."""
    from boss import pay, toy
    from scoring import game as G
    from scoring import toy as T

    core = toy.Core(audio=False, seed=seed)
    if start is not None:
        core.unserialize(start)
    act, rows, held, words = T.player(skill, seed), [G.TOY.read(core.memory(2))], [0], [pay.ended_word(G.TOY, core.memory(2))]
    first = rows[0]
    while core["lives"] and len(rows) < n:
        held.append(act(core))
        core.run_inputs([(held[-1], 4)])
        rows.append(G.TOY.read(core.memory(2)))
        words.append(pay.ended_word(G.TOY, core.memory(2)))
    return with_words(steps.Table(G.TOY.columns, rows, [0] + [4] * (len(rows) - 1), held, first), words)


def with_words(table, words=None, *, changes=()):
    """``table`` with ``words``: given, or a word that changes on the rows ``changes``."""
    table.words = list(words) if words is not None else [sum(t >= c for c in changes) for t in range(len(table))]
    return table


def scorer(table, game, name, rules=None):
    """(the scorer's counts of a one-credit table, the version's reward per step), under ``rules``."""
    from boss import pay

    credit = steps.Credit(0, len(table) - 1, True, True)
    counts = pay.counts(table, table.words, credit, steps.clock(table), game.fps, rules or pay.NOW)
    return counts, sum(w * counts[k] for k, w in versions.weights()[name].items())


def fed(counter, table, begin=0):
    """[the counts of each step] of a table fed to a started `boss.reward.Counter`."""
    return [counter.step(table.rows[t].tolist(), table.words[t], int(table.frames[t])) for t in range(begin + 1, len(table))]


def column(counts, name):
    return np.array([c[name] for c in counts], dtype=float)
