"""Draws ../figures from games.csv and curves.json: uv run --with matplotlib==3.10.3 analysis/figures.py."""

import csv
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
MARKS = (10, 20, 30, 40)
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e3e8ee", "axes.axisbelow": True, "axes.titlesize": 11, "axes.titlelocation": "left", "figure.dpi": 110})

with open(os.path.join(HERE, "analysis", "games.csv"), encoding="utf-8") as f:
    GAMES = list(csv.DictReader(f))
with open(os.path.join(HERE, "analysis", "curves.json"), encoding="utf-8") as f:
    CURVES = json.load(f)
with open(os.path.join(HERE, "results.json"), encoding="utf-8") as f:
    METRICS = json.load(f)["metrics"]


def tests(ax, name, share=False):
    for run, (who, color, mark) in RUNS.items():
        m = [METRICS["%s[%s, %dM]" % (name, who, k)] for k in MARKS]
        y = [x["value"] for x in m]
        err = [[x["value"] - x["ci"]["low"] for x in m], [x["ci"]["high"] - x["value"] for x in m]] if "ci" in m[0] else None
        ax.errorbar(MARKS, y, yerr=err, color=color, marker=mark, ms=5, lw=1.6, capsize=3, label=who)
    ax.set_xticks(MARKS)
    ax.set_xlabel("frames, millions")


def line(ax, y, text, color="#5b6b7d"):
    ax.axhline(y, color=color, lw=1, ls="--")
    ax.annotate(text, (1, y), xycoords=("axes fraction", "data"), xytext=(-2, 2), textcoords="offset points", ha="right", va="bottom", fontsize=8.5, color=color)


def curve(ax, of):
    for run, (who, color, _) in RUNS.items():
        rows = CURVES[run]["lines"]
        groups = [rows[k : k + 3] for k in range(0, len(rows) - 2, 3)]
        ax.plot([g[-1]["frames"] / M for g in groups], [of(g) for g in groups], color=color, lw=1.4, label=who)
    ax.set_xlabel("frames, millions")
    ax.set_xlim(0, 41)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "figures", name))
    plt.close(fig)


total = lambda g, k: sum(r[k] for r in g)  # noqa: E731
mean = lambda k: lambda g: total(g, k) / len(g)  # noqa: E731
a_game = lambda k: lambda g: total(g, k) / total(g, "games")  # noqa: E731
ships = lambda g: total(g, "ships") / total(g, "played") * FPS * 60  # noqa: E731
learns, doesnt = shared.MARKS[GAME]
blind, rand = shared.REFS[GAME]["blind"], shared.REFS[GAME]["random"]

fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
tests(left, "ships_per_min")
curve(right, ships)
for ax, text in ((left, "In the test games: ships lost a minute"), (right, "In training: ships lost a minute")):
    ax.set_title(text)
    line(ax, learns, "it learns, up to %.2f" % learns)
    line(ax, rand["ships"], "random play")
    line(ax, blind["ships"], "best blind ship")
line(left, doesnt, "it doesn't, over %.2f" % doesnt)
left.set_ylim(1.5, 4)
left.set_xlim(7, 43)
left.legend(frameon=False, loc="lower left")
save(fig, "answer.png")

fig, axes = plt.subplots(2, 3, figsize=(11, 6))
for ax, (name, text, ref) in zip(axes.flat, (("reached_boss", "Reaches the first boss, of 100", 32), ("past_stage_1", "Passes stage 1, of 100", 0), ("return", "Return of a game", blind["return"]), ("score", "Score of a game", blind["score"]), ("bombs", "Bombs used in a game", None))):
    tests(ax, name)
    ax.set_title(text)
    if ref is not None:
        line(ax, ref, "best blind ship")
ax = axes.flat[5]
for run, (who, color, mark) in RUNS.items():
    for part, ls, what in (("before", "-", "way"), ("at", ":", "boss")):
        y = []
        for k in MARKS:
            x = [g for g in GAMES if g["run"] == run and g["mark"] == "%dM" % k]
            y.append(sum(int(g["ships_" + part]) for g in x) / sum(int(g["frames_" + part]) for g in x) * FPS * 60)
        ax.plot(MARKS, y, color=color, marker=mark, ms=5, ls=ls, lw=1.6, label="%s, %s" % (who, what))
ax.set_title("Ships lost a minute, way and boss")
ax.set_xticks(MARKS)
ax.set_xlabel("frames, millions")
ax.set_ylim(1.5, 6.6)
ax.legend(frameon=False, fontsize=8, ncol=2, loc="upper center")
axes.flat[0].legend(frameon=False, loc="upper left")
save(fig, "tests.png")

fig, axes = plt.subplots(3, 4, figsize=(13, 8.5))
for ax, (text, of) in zip(axes.flat, (("Return of a game", a_game("return")), ("Score of a game", a_game("score")), ("First boss beaten, of 100 games", lambda g: 100 * a_game("kills")(g)), ("Bombs used in a game", a_game("bombs")),
        ("Entropy: how random its buttons are", mean("entropy")), ("Critic: share of the return explained", mean("explained_variance")), ("Critic's error", mean("v_loss")), ("Size of the gradient", mean("grad_norm")),
        ("Change of the policy, approximate KL", mean("approx_kl")), ("Learning rate", mean("lr")), ("Share of decisions with the shot", mean("shot_share")), ("Decisions a second, each run", mean("sps")))):
    curve(ax, of)
    ax.set_title(text)
axes.flat[0].legend(frameon=False)
save(fig, "training.png")
