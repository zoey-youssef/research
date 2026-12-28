"""Made-up Gunbird games, one row per decision."""

import numpy as np

from scoring import game as G
from scoring import steps

COLUMNS = G.GUNBIRD.columns


def game(*parts, frames=4, start_word=0):
    """(table, words, credit). ``parts``: (how many rows, {column: value}, scroll per row, points per row, change of the word 0x7908 on the first row). A new game's row comes first; a credit that
    ends without ships is over."""
    now = {**dict.fromkeys(COLUMNS, 0), "lives": 3, "playing": 1, "state": 17, "bombs": 2}
    rows, words, word = [[now[c] for c in COLUMNS]], [start_word], start_word
    for n, change, scroll, points, turn in parts:
        now.update(change)
        word += turn
        for _ in range(n):
            now["scroll0"] += scroll
            now["score"] += points
            rows.append([now[c] for c in COLUMNS])
            words.append(word)
    table = steps.Table(COLUMNS, rows, [0] + [frames] * (len(rows) - 1), [0] * len(rows), rows[0])
    return table, np.array(words), steps.Credit(0, len(rows) - 1, not table["lives"][-1], True)


def fight(kill):
    """50 rows of the way, 10 of them scoring; 150 of a boss that all score; a clear with or without a kill; 25 of stage 2, 5 of them scoring; a ship lost; the game over."""
    end = (1, {}, 0, 10_000, 1) if kill else (1, {}, 0, 0, 1)
    return game((40, {}, 1, 0, 0), (10, {}, 1, 100, 0), (150, {"boss": 1}, 0, 100, 0), end, (1, {"stage": 1, "boss": 0}, 0, 0, 0), (20, {}, 1, 0, 0), (5, {}, 1, 100, 0), (1, {"lives": 2}, 0, 0, 0), (1, {"lives": 0}, 0, 0, 0))
