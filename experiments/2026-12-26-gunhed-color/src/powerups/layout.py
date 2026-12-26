"""What boss/trace.py writes and analyze.py reads: a row for every 4 frames."""

COLUMNS = ("boss", "lives", "stage", "score", "reward", "power", "bombs", "x", "y", "plays", "weapon", "place", "value", "action", "playing")
"""``plays``: a ship plays that answers the stick. ``value``: the critic's estimate before the step. ``action``: the last decision of the 4 frames. ``weapon`` and ``place``: 0 in a game without them."""
