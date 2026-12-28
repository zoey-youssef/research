"""Draws ../figures/*.png from curves.json, games.csv and facts.json. Needs matplotlib 3.10.3 (`uv run --with matplotlib==3.10.3 figures.py`)."""

import json
import os

import matplotlib
import numpy as np
from PIL import Image

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, MaxNLocator  # noqa: E402

HERE = os.path.dirname(os.path.realpath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "figures")
INK, SOFT, GRID, GREY = "#191919", "#666666", "#e6e6e6", "#8c8c8c"
WHO = (("taught 1", "taught, agent 1", "#257de0", "-"), ("taught 2", "taught, agent 2", "#f47230", "-"), ("untaught 1", "untaught, agent 1", GREY, "-"), ("untaught 2", "untaught, agent 2", GREY, (0, (4, 2))))
M, END = 1e6, 8
FREE = ("Return", "Randomness of move and shot")
"""The graphs whose axis doesn't start at 0."""
plt.rcParams.update({"font.size": 8, "axes.edgecolor": GRID, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .6})


def big(v, _=None):
    return "%g" % round(v, 4) if abs(v) < 1e4 else "%gk" % round(v / 1e3, 1)


def load(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return json.load(f)


def sheet(name, title, note, graphs, cols):
    """One PNG of small graphs: (title, unit, {series: [(x, y) or (x, y, low, high)]}, [(level, name)]). A graph with ranges is of test games: dots."""
    assert len({g[0] for g in graphs}) == len(graphs), "two graphs with one name"
    rows = -(-len(graphs) // cols)
    fig, axes = plt.subplots(rows, cols, figsize=(3.6 * cols, 2.15 * rows + .8), squeeze=False, dpi=110)
    for ax, (t, unit, series, refs) in zip(axes.flat, graphs):
        ys = [r for r, _ in refs]
        for key, _, color, dash in reversed(WHO):
            p = [q for q in series.get(key, ()) if q[1] is not None]
            if not p:
                continue
            ys += [v for q in p for v in q[1:]]
            dots = len(p[0]) == 4
            if dots:
                ax.fill_between([q[0] for q in p], [q[2] for q in p], [q[3] for q in p], color=color, alpha=.13, lw=0)
            ax.plot([q[0] for q in p], [q[1] for q in p], color=color, ls=dash, lw=1.5 if dots else 1.1, marker="o" if dots else None, ms=4, solid_capstyle="round", clip_on=False, zorder=3)
        assert ys, "%s is empty" % t
        ax.axvline(END, color=SOFT, lw=.8, ls=(0, (1, 2)))
        for y, what in refs:
            ax.axhline(y, color=SOFT, lw=.8, ls=(0, (1, 2)))
            ax.text(20.2, y, what, va="center", fontsize=6, color=SOFT)
        ax.set_title(t + ("\n" + unit if unit else ""), loc="left", fontsize=8)
        ax.set_xlim(0, 20)
        ax.yaxis.set_major_formatter(FuncFormatter(big))
        ax.yaxis.set_major_locator(MaxNLocator(4))
        ax.xaxis.set_major_locator(MaxNLocator(5, integer=True))
        if t not in FREE:
            assert min(ys) >= 0, t
            ax.set_ylim(0, 1.08 * max(ys))
        ax.tick_params(length=0)
    for ax in list(axes.flat)[len(graphs):]:
        ax.set_visible(False)
    fig.suptitle(title, x=.01, y=1 - .08 / fig.get_figheight(), ha="left", va="top", fontsize=11, fontweight="bold")
    fig.text(.01, 1 - .36 / fig.get_figheight(), note, ha="left", va="top", fontsize=7.5, color=SOFT)
    fig.legend(handles=[plt.Line2D([], [], color=c, ls=d, lw=2, label=n) for _, n, c, d in WHO], loc="lower left", bbox_to_anchor=(.005, 0), ncol=4, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, .3 / fig.get_figheight(), 1, 1 - .62 / fig.get_figheight()))
    path = os.path.join(OUT, name + ".png")
    fig.canvas.draw()
    Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3]).quantize(256, dither=Image.Dither.NONE).save(path, optimize=True)
    plt.close(fig)
    print("%s: %d graphs, %d KB" % (name, len(graphs), os.path.getsize(path) // 1000))
    assert os.path.getsize(path) <= 500_000, "docs/experiments.md allows 500 KB"


def main():
    curves, results, alone = load("curves.json"), load(os.path.join("..", "results.json"))["metrics"], load("facts.json")["alone"]
    os.makedirs(OUT, exist_ok=True)

    def tested(g, k):
        out = []
        for mark in (5, 10, 20):
            m = results.get("ships_per_min[%s, %s agent %s, %dM]" % (g, *k.split(), mark))
            if m:
                out.append((mark, m["value"], m["ci"]["low"], m["ci"]["high"]))
        return out

    line = lambda g, f: {k: [(p["x"] / M, f(p)) for p in curves[g][k]] for k, *_ in WHO}  # noqa: E731
    answer = []
    for g in curves:
        level = sum(x["ships"] for x in alone[g]["80M"]) / 2
        answer.append(("%s, test games" % g.capitalize(), "ships lost a minute%s, 100 games each" % (" in stage 1" if g == "gunbird" else ""), {k: tested(g, k) for k, *_ in WHO}, [(level, "teachers")]))
    for g in curves:
        answer.append(("%s, in training" % g.capitalize(), "ships lost a minute%s" % (" in stage 1" if g == "gunbird" else ""), line(g, lambda p: p["ships"]), []))
    sheet("answer", "What teaching brought", "By frames of that game in millions. Lower is better. Dotted upright line: the teachers' pull has ended (8M).\nShaded: what luck in the test games alone can do. The marks count at 20M. The test games at 5M were added later, for the taught pair only.", answer, 2)
    for g in curves:
        boss = "first boss" if g == "gunbird" else "first mini-boss"
        sheet(g + "-after-the-pull", "%s: what changes when the pull ends" % g.capitalize(), "From the training's own games, by frames of this game in millions; no mark reads this. A rate in training isn't a test game's.\nDotted line: the pull has ended (8M). The distance to the teacher is measured only up to there.", [
            ("Distance to the teacher", "share of what even buttons would have", line(g, lambda p: p["share"]), []), ("Return", "reward of a game", line(g, lambda p: p["return"]), []), ("Ships lost a minute", "in stage 1" if g == "gunbird" else "", line(g, lambda p: p["ships"]), []),
            ("Before the " + boss, "ships lost a minute", line(g, lambda p: p["ships_before"]), []), ("At the " + boss, "ships lost a minute", line(g, lambda p: p["ships_at"]), []), ("Play spent at the " + boss, "share", line(g, lambda p: p["time_at"]), []),
            ("Length of a game", "minutes", line(g, lambda p: p["minutes_a_game"]), []), ("Randomness of move and shot", "entropy, 2.89 is pure chance", line(g, lambda p: p["entropy_move_shot"]), []), ("Shot held", "share of the decisions", line(g, lambda p: p["shot_share"]), []),
        ], 3)


if __name__ == "__main__":
    main()
