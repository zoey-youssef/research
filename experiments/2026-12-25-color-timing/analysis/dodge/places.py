"""Where everything lies that isn't in this folder (README.md), and the readers of the two other experiments."""

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.environ["DODGE_PLACES"]) as f:
    P = {k: [os.path.expanduser(x) for x in v] if isinstance(v, list) else os.path.expanduser(v) for k, v in json.load(f).items()}
OUT = P["out"]
sys.path[:0] = [P["checkout"] + "/experiments/2026-12-25-color-timing/src", P["checkout"] + "/lib", P["survival"]]
with open(HERE + "/box.json") as f:
    BOX = json.load(f)["box"]


def rig():
    """2026-12-26-strong-shot's reader of the game's memory: the ship, the bullets and the enemies."""
    spec = importlib.util.spec_from_file_location("rig", P["rig"])
    m = sys.modules["rig"] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
