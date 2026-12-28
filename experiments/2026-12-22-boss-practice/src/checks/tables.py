"""Hand-made step tables for the checks."""

from scoring import game as G
from scoring import steps

GAME = G.TOY


def table(rows, *, frames=4, buttons=None, start=None):
    """``rows``: dicts of the fields that differ from the row before (the first: from a new game's)."""
    state = dict.fromkeys(GAME.columns, 0)
    state.update(lives=3, playing=1, state=17, bombs=2)
    first = [state[c] for c in GAME.columns]
    out = []
    for r in rows:
        state.update(r)
        out.append([state[c] for c in GAME.columns])
    return steps.Table(GAME.columns, out, [0] + [frames] * (len(out) - 1), buttons if buttons is not None else [0] * len(out), first if start is None else start)
