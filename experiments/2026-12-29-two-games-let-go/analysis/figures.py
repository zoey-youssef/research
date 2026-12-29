"""Draws ../figures/answer.png from curves.json and results.json. Needs matplotlib 3.10.3 (`uv run --with matplotlib==3.10.3 figures.py`)."""

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
INK, SOFT, GRID = "#191919", "#666666", "#e6e6e6"
WHO = tuple(("%s %d" % (side, a), "%s, agent %d" % (name, a), color, "-" if a == 1 else (0, (4, 2))) for side, name, color in (("let-go", "let go", "#257de0"), ("kept", "pull kept", "#f47230"), ("before", "before the restart", "#8c8c8c")) for a in (1, 2))
plt.rcParams.update({"font.size": 8, "axes.edgecolor": GRID, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .6})


def load(*path):
    with open(os.path.join(HERE, *path), encoding="utf-8") as f:
        return json.load(f)


def main():
    curves, m = load("analysis", "curves.json"), load("results.json")["metrics"]
    fig, axes = plt.subplots(2, 2, figsize=(8, 5.9), dpi=130, height_ratios=(3, 2))
    for col, g in enumerate(("gunbird", "gunhed")):
        top = 0
        for who, _, color, dash in reversed(WHO):
            p = curves[g][who]
            for ax, k in ((axes[0, col], "ships"), (axes[1, col], "distance")):
                ax.plot([x["to"] / 1e6 - .25 for x in p], [x[k] * (100 if k == "distance" else 1) for x in p], color=color, ls=dash, lw=1.3, zorder=3)
            top = max([top] + [x["ships"] for x in p])
            side, a = who.split()
            for j, own in enumerate(("29M", "29.5M")):
                x = m.get("ships_per_min[%s, %s, agent %s, %s]" % (g, side, a, own))
                if x:
                    at = 30.6 + 2 * j + .3 * (int(a) - 1) + (.8 if side == "kept" else 0)
                    axes[0, col].errorbar([at], [x["value"]], yerr=[[x["value"] - x["ci"]["low"]], [x["ci"]["high"] - x["value"]]], fmt="o" if a == "1" else "s", ms=4, color=color, elinewidth=1, zorder=4)
                    top = max(top, x["ci"]["high"])
        for r, ax in enumerate(axes[:, col]):
            for at in (20.5, 25.5):
                ax.axvline(at, color=SOFT, lw=.9, ls=(0, (1, 2)))
            ax.set(xlim=(15, 34.3), xticks=(15, 20, 25, 29.5), ylim=(0, 1.08 * top if r == 0 else 170))
            ax.tick_params(length=0)
        axes[0, col].axvline(30.05, color=GRID, lw=1)
        axes[0, col].text(30.25, .04 * top, "test\ngames", fontsize=7, color=SOFT, va="bottom")
        axes[0, col].set_title("%s: ships lost a minute%s" % (g.capitalize(), " in stage 1" if g == "gunbird" else ""), loc="left", fontsize=8.5)
        axes[1, col].set_title("%s: distance to the teachers, %% of even buttons'" % g.capitalize(), loc="left", fontsize=8.5)
    fig.suptitle("Without the teachers both get worse in Gunbird, in Gunhed mostly agent 2", x=.01, y=.99, ha="left", va="top", fontsize=11.5, fontweight="bold")
    fig.text(.01, .945, "By millions of frames of that game. Fewer ships lost is better. Dotted lines: the let-go side's pull begins to fall (20.5M) and is 0 (25.5M).\nLines: the training's own games. Points at the right: 100 test games each, first at 29M, then at 29.5M (circles agent 1, squares agent 2).\nBars: luck in the test games (95%).", ha="left", va="top", fontsize=7, color=SOFT)
    fig.legend(handles=[plt.Line2D([], [], color=c, ls=d, lw=2, label=n) for _, n, c, d in WHO], loc="lower left", bbox_to_anchor=(.005, 0), ncol=3, frameon=False, fontsize=7)
    fig.tight_layout(rect=(0, .075, .985, .885), h_pad=1.4, w_pad=2)
    os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
    path = os.path.join(HERE, "figures", "answer.png")
    fig.savefig(path)
    print(os.path.getsize(path) // 1000, "KB")
    assert os.path.getsize(path) <= 500_000, "docs/experiments.md allows 500 KB"


if __name__ == "__main__":
    main()
