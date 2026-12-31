"""Draws ../figures from curves.json and results.json: uv run --with matplotlib==3.10.3 analysis/figures.py [<the folder with curves.json> <the folder with results.json, where figures/ is made>]."""

import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
M = 10**6
COLORS = {"taught": "#257de0", "untaught": "#0f9d8a", "fresh": "#e76624"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e3e8ee", "axes.axisbelow": True, "axes.titlesize": 11, "axes.titlelocation": "left"})


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return json.load(f)


def main(folder=os.path.join(HERE, "analysis"), out=HERE):
    curves, said = read(folder, "curves.json"), read(out, "results.json")["reading"]
    read_names = set(said["sources"] + said["fresh"])
    os.makedirs(os.path.join(out, "figures"), exist_ok=True)

    def lines(ax, of, what):
        seen = set()
        for name, a in sorted(curves.items()):
            xs, ys = of(a)
            kind = a["kind"]
            ax.plot(xs, ys, color=COLORS[kind], lw=1.5, ls="-" if name in read_names else ":", marker="o", ms=3, label=None if kind in seen else {"taught": "from a taught two-game network", "untaught": "from an untaught one", "fresh": "from nothing"}[kind])
            seen.add(kind)
        ax.set_xlabel("frames, millions")
        ax.set_title(what)

    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    lines(ax, lambda a: ([s["to"] / M for s in a["stretches"] if s["to"] <= 10 * M], [s["ships"] for s in a["stretches"] if s["to"] <= 10 * M]), "Ships lost a minute in training's own games, by 2M frames; the reading is the last point")
    ax.axvspan(8, 10, color="#f2f4f7", zorder=0)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "figures", "answer.png"), dpi=110)
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
    groups = lambda a, k=3: [a["lines"][i : i + k] for i in range(0, len(a["lines"]) - k + 1, k)]  # noqa: E731
    lines(axes[0], lambda a: ([g[-1]["frames"] / M for g in groups(a)], [sum(q["entropy"] for q in g) / len(g) for g in groups(a)]), "Entropy of the choices")
    lines(axes[1], lambda a: ([g[-1]["frames"] / M for g in groups(a)], [sum(q["return"] for q in g) / max(1, sum(q["games"] for q in g)) for g in groups(a)]), "Return of a game")
    lines(axes[2], lambda a: ([d["frames"] / M for d in a["drift"]], [d["drift"] for d in a["drift"]]), "The encoder's drift from its start (1 minus the cosine)")
    axes[2].set_xscale("log")
    fig.tight_layout()
    fig.savefig(os.path.join(out, "figures", "training.png"), dpi=110)


if __name__ == "__main__":
    main(*sys.argv[1:])
