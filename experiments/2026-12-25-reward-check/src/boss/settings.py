"""The settings of 2026-12-24-long-run that `boss.pay` and `boss.reward` read."""

REWARD, REWARD_SCALE = "out+scored", 10.0
"""What a count pays, in `hold.versions.weights`, and what training multiplies it by."""
KILL_STAGES = (0,)
"""The stages, from 0, whose boss must be killed for the clear to pay."""
