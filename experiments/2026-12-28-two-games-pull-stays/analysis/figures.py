"""Draws ../figures/answer.png from curves.json and the two runs' results.json. Needs matplotlib 3.10.3 (`uv run --with matplotlib==3.10.3 figures.py`)."""

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import marks  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
INK, SOFT, GRID = "#191919", "#666666", "#e6e6e6"
WHO = (("stays", 1, "pull stays, agent 1", "#257de0", "-"), ("stays", 2, "pull stays, agent 2", "#f47230", "-"), ("stored", 1, "pull ended (stored run), agent 1", "#8c8c8c", "-"), ("stored", 2, "pull ended (stored run), agent 2", "#8c8c8c", (0, (4, 2))))
plt.rcParams.update({"font.size": 8, "axes.edgecolor": GRID, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .6})


def load(*path):
    with open(os.path.join(HERE, *path), encoding="utf-8") as f:
        return json.load(f)


def main():
    curves, here, stored = load("analysis", "curves.json"), load("results.json")["metrics"], load("..", "2026-12-27-two-games-taught", "results.json")["metrics"]
    fig, axes = plt.subplots(2, 2, figsize=(8, 5.4), dpi=130)
    for col, g in enumerate(("gunhed", "gunbird")):
        for r, ax in enumerate(axes[:, col]):
            top = 0
            for who, a, _, color, dash in reversed(WHO):
                if r:
                    p = [(x["to"] / 1e6 - .5, x["ships"]) for x in curves[g]["%s %d" % (who, a)]]
                else:
                    ms, name = (here, "ships_per_min[%s, agent %d, %dM]") if who == "stays" else (stored, "ships_per_min[%s, taught agent %d, %dM]")
                    got = [(k, ms[name % (g, a, k)]) for k in (5, 10, 20) if name % (g, a, k) in ms]
                    p = [(k + .18 * (2 * a - 3) + (.1 if who == "stays" else -.1), x["value"]) for k, x in got]
                    ax.errorbar([x for x, _ in p], [y for _, y in p], yerr=[[x["value"] - x["ci"]["low"] for _, x in got], [x["ci"]["high"] - x["value"] for _, x in got]], fmt="none", ecolor=color, elinewidth=1, zorder=2)
                ax.plot([x for x, _ in p], [y for _, y in p], color=color, ls=dash, lw=1.6 if r == 0 else 1.3, marker=None if r else "o", ms=5, zorder=3)
                top = max([top] + [y for _, y in p])
            level = sum(marks.TEACHERS[g]) / 2
            ax.axhline(level, color=SOFT, lw=.9, ls=(0, (1, 2)))
            ax.text(21.1, level, "teachers", va="center", fontsize=7, color=SOFT)
            ax.axvline(8, color=SOFT, lw=.9, ls=(0, (1, 2)))
            ax.set(xlim=(0, 20.8), ylim=(0, 1.12 * top), xticks=(0, 5, 10, 15, 20))
            ax.set_title("%s, %s\nships lost a minute%s" % (g.capitalize(), "in training" if r else "100 test games an agent", " in stage 1" if g == "gunbird" else ""), loc="left", fontsize=8.5)
            ax.tick_params(length=0)
    fig.suptitle("With the pull kept, Gunhed's drop stays away in both agents", x=.01, y=.99, ha="left", va="top", fontsize=11.5, fontweight="bold")
    fig.text(.01, .945, "By millions of frames of that game. Lower is better. Upright dotted line: the stored run's pull has ended (8M). Bars: luck in the test games (95%).\nUp to 5M both runs are the same agents, so the test games at 5M are the stored run's.", ha="left", va="top", fontsize=7.5, color=SOFT)
    fig.legend(handles=[plt.Line2D([], [], color=c, ls=d, lw=2, label=n) for _, _, n, c, d in WHO], loc="lower left", bbox_to_anchor=(.005, 0), ncol=4, frameon=False, fontsize=7.5)
    fig.tight_layout(rect=(0, .04, .985, .95), h_pad=1.6, w_pad=2.5)
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    path = os.path.join(HERE, "figures", "answer.png")
    fig.savefig(path)
    print(os.path.getsize(path) // 1000, "KB")
    assert os.path.getsize(path) <= 500_000, "docs/experiments.md allows 500 KB"


if __name__ == "__main__":
    main()
