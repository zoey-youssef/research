"""The environment the smoke's recordings are exported with (gthrl.export_demos, ``env``): this
experiment's, with the reward terms of the real set, which came from first-loop's environment and the
harness's own reward. `gthrl.kickstart.score_rise_rewards` turns those terms into this run's reward."""

import os
import sys

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:  # the exporter's processes load this file alone
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from games import PROTOCOL, SMOKE_PROTOCOL, EnvSpec, action_mask, game_config, make_env  # noqa: E402, F401


def reward_of(config):
    from gtharness.rewards import GameReward

    return GameReward(config)
