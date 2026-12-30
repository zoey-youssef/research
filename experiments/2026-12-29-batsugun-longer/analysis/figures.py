"""Draws ../figures from curves.json and results.json, and the tests up to 40M frames from 2026-12-28-batsugun-alone's results.json: uv run --with matplotlib==3.10.3 analysis/figures.py."""

import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(HERE, "src"))
sys.dont_write_bytecode = True
from boss import shared  # noqa: E402

M, FPS, GAME = 10**6, 59.63, "batsugunsp"
RUNS = {"four-seed1": ("agent 1", "#257de0", "o"), "four-seed2": ("agent 2", "#e76624", "s")}
MARKS = (10, 20, 30, 40, 79.5, 80)
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e3e8ee", "axes.axisbelow": True, "axes.titlesize": 11, "axes.titlelocation": "left", "figure.dpi": 110})


def read(*p):
    with open(os.path.join(HERE, *p), encoding="utf-8") as f:
        return json.load(f)


CURVES = read("analysis", "curves.json")
METRICS = {**read("..", "2026-12-28-batsugun-alone", "results.json")["metrics"], **read("results.json")["metrics"]}


def curve(ax, of):
    for run, (who, color, _) in RUNS.items():
        rows = CURVES[run]["lines"]
        groups = [rows[k : k + 3] for k in range(0, len(rows) - 2, 3)]
        ax.plot([g[-1]["frames"] / M for g in groups], [of(g) for g in groups], color=color, lw=1.4, label=who)
    ax.axvline(40, color="#8a97a6", lw=1, ls=":")
    ax.set_xlabel("frames, millions")
    ax.set_xlim(0, 82)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "figures", name))
    plt.close(fig)


total = lambda g, k: sum(r[k] for r in g)  # noqa: E731
mean = lambda k: lambda g: total(g, k) / len(g)  # noqa: E731
a_game = lambda k: lambda g: total(g, k) / total(g, "games")  # noqa: E731
ships = lambda g: total(g, "ships") / total(g, "played") * FPS * 60  # noqa: E731

fig, ax = plt.subplots(figsize=(9, 4.4))
curve(ax, ships)
for run, (who, color, mark) in RUNS.items():
    m = [METRICS["ships_per_min[%s, %gM]" % (who, k)] for k in MARKS]
    y = [x["value"] for x in m]
    ax.errorbar(MARKS, y, yerr=[[x["value"] - x["ci"]["low"] for x in m], [x["ci"]["high"] - x["value"] for x in m]], color=color, marker=mark, ms=6, lw=0, elinewidth=1.4, capsize=3, label=who + ", 100 test games")
for y, text in ((shared.MARK[GAME], "the mark: a mean under %.2f" % shared.MARK[GAME]), (shared.REFS[GAME]["blind"]["ships"], "best ship that doesn't look")):
    ax.axhline(y, color="#5b6b7d", lw=1, ls="--")
    ax.annotate(text, (0.99, y), xycoords=("axes fraction", "data"), xytext=(0, 3), textcoords="offset points", ha="right", va="bottom", fontsize=9, color="#5b6b7d")
ax.annotate("this run", (40, 3.7), xytext=(5, 0), textcoords="offset points", fontsize=9, color="#5b6b7d")
ax.set_title("Ships lost a minute: lines in training, points in the test games")
ax.set_ylim(1.5, 4)
ax.legend(frameon=False, ncol=2, loc="upper right", fontsize=9)
save(fig, "answer.png")

fig, axes = plt.subplots(3, 4, figsize=(13, 8.5))
for ax, (text, of) in zip(axes.flat, (("Return of a game", a_game("return")), ("Score of a game", a_game("score")), ("First boss beaten, of 100 games", lambda g: 100 * a_game("kills")(g)), ("Bombs used in a game", a_game("bombs")),
        ("Entropy: how random its buttons are", mean("entropy")), ("Critic: share of the return explained", mean("explained_variance")), ("Critic's error", mean("v_loss")), ("Size of the gradient", mean("grad_norm")),
        ("Change of the policy, approximate KL", mean("approx_kl")), ("Learning rate", mean("lr")), ("Share of decisions with the shot", mean("shot_share")), ("Decisions a second, each run", mean("sps")))):
    curve(ax, of)
    ax.set_title(text)
axes.flat[0].legend(frameon=False)
save(fig, "training.png")
