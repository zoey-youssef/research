"""What trace.py writes and analyze.py reads."""

COLUMNS = ("boss", "lives", "stage", "score", "reward", "power", "timer", "bombs", "x", "y", "state", "safe", "value", "action", "playing", "character", "changed")
"""``state``: the ship's, 17 while it plays, 1 from a hit (and in scenes), 65 as the next flies in.
``safe``: frames the ship can't be hit yet. ``value``: the critic's estimate before the step. ``changed``: 1 on the
step after which a paired test changed the game. The addresses are in the harness's games/gunbird/README.md, but
``safe``'s (0x346), which only this analysis uses."""
P, B = 0x3551C, 0x35534
"""The kinds of a power-up and of a bomb on screen."""
