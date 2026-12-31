"""Draws ../figures/answer.png from curves.json and results.json. Needs matplotlib 3.10.3 (`uv run --with matplotlib==3.10.3 figures.py`)."""

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
INK, SOFT, GRID = "#191919", "#666666", "#e6e6e6"
AGENTS = (("agent 1", "#257de0", "-", "o"), ("agent 2", "#f47230", (0, (4, 2)), "s"))
GAMES = {"gunbird": ("Gunbird", "1.58: held", 1.58), "gunhed": ("Gunhed", "1.19: held", 1.19), "batsugunsp": ("Batsugun", "2.30: learned", 2.30)}
plt.rcParams.update({"font.size": 8, "axes.edgecolor": GRID, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .6, "axes.axisbelow": True})


def load(*path):
    with open(os.path.join(HERE, *path), encoding="utf-8") as f:
        return json.load(f)


def main():
    curves, m = load("analysis", "curves.json"), load("results.json")["metrics"]
    fig, axes = plt.subplots(2, 3, figsize=(9.6, 5.6), dpi=130, height_ratios=(3, 2))
    for col, (g, (name, mark, most)) in enumerate(GAMES.items()):
        up, low = axes[:, col]
        for who, color, dash, shape in AGENTS:
            p = curves[g][who]
            for ax, k, by in ((up, "ships", 1), (low, "distance", 100)):
                ax.plot([x["to"] / 1e6 - .25 for x in p], [by * x[k] for x in p], color=color, ls=dash, lw=1.3, zorder=3)
            for j, own in enumerate(("19M", "19.5M", "20M")):
                x = m["ships_per_min[%s, %s, %s]" % (g, who, own)]
                up.errorbar([21.6 + 1.3 * j + (.45 if who == "agent 2" else 0)], [x["value"]], yerr=[[x["value"] - x["ci"]["low"]], [x["ci"]["high"] - x["value"]]], fmt=shape, ms=3.5, color=color, elinewidth=1, zorder=4)
        top = 1.05 * max(x["ships"] for who, *_ in AGENTS for x in curves[g][who])
        up.plot([0, 25.4], [most, most], color=INK, lw=.9, ls=(0, (1, 2)), zorder=2)
        up.text(20.5, .03 * top, "dotted: " + mark, fontsize=7, ha="right", va="bottom", color=INK)
        up.axvline(20.8, color=GRID, lw=1)
        up.text(21.1, .03 * top, "test games", fontsize=7, color=SOFT)
        for ax in (up, low):
            ax.set(xlim=(0, 25.6), xticks=(0, 5, 10, 15, 20))
            ax.tick_params(length=0)
        up.set_ylim(0, top)
        low.set_ylim(0, 90)
        up.set_title("%s: ships lost a minute%s" % (name, " in stage 1" if g == "gunbird" else ""), loc="left", fontsize=8.5)
        low.set_title("Distance to the teacher, % of even buttons'", loc="left", fontsize=8.5)
    fig.suptitle("One network learned all three games, with no large cost to the two old ones", x=.01, y=.99, ha="left", va="top", fontsize=11.5, fontweight="bold")
    fig.text(.01, .945, "By millions of frames of that game. Fewer ships lost is better. Lines: the training's own games. Points: 100 test games each, at 19M, 19.5M and 20M, with 95% ranges.\nDotted: the plan's mark for the mean of both agents' test games.", va="top", fontsize=7.5, color=SOFT)
    fig.legend(handles=[plt.Line2D([], [], color=c, ls=d, marker=s, ms=4, lw=2, label=n) for n, c, d, s in AGENTS], loc="lower left", bbox_to_anchor=(.005, 0), ncol=2, frameon=False, fontsize=7.5)
    fig.tight_layout(rect=(0, .045, .99, .91), h_pad=1.4, w_pad=1.6)
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    path = os.path.join(HERE, "figures", "answer.png")
    fig.savefig(path)
    print(os.path.getsize(path) // 1000, "KB")
    assert os.path.getsize(path) <= 500_000, "docs/experiments.md allows 500 KB"


if __name__ == "__main__":
    main()
