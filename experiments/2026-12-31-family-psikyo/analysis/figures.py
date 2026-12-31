"""Draws ../figures/answer.png from src/stored/agents.json: uv run --with matplotlib==3.10.3 analysis/figures.py [<the folder with agents.json> <the folder in which figures/ is made>]. Each agent's ships lost
a minute in stage 1 over stretches of 2M frames moved by 1M, each drawn at its middle, as the frames saved are read off them, with the stretches of the look and of the two questions shaded."""

import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(HERE, "src"))
sys.dont_write_bytecode = True
from boss import marks  # noqa: E402

M = 10**6
COLORS = {True: "#257de0", False: "#e76624"}
LABELS = {True: "from a stored Gunbird network, every weight", False: "from nothing"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e3e8ee", "axes.axisbelow": True, "axes.titlesize": 11, "axes.titlelocation": "left"})


def main(folder=os.path.join(HERE, "src", "stored"), out=HERE):
    with open(os.path.join(folder, "agents.json"), encoding="utf-8") as f:
        agents = json.load(f)
    end = max(a["feed"][-1]["frames"] for a in agents.values())
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    seen = set()
    for name, a in sorted(agents.items()):
        pts, src = marks.curve(a["feed"], end), a["source"] is not None
        ax.plot([(to - M) / M for to, _ in pts], [x for _, x in pts], color=COLORS[src], lw=1.3, marker="o", ms=2.5, label=None if src in seen else LABELS[src])
        seen.add(src)
    for span in (marks.LOOK, marks.FASTER, marks.LASTS):
        if span[1] <= end + marks.ROW:
            ax.axvspan(span[0] / M, span[1] / M, color="#f2f4f7", zorder=0)
    ax.set_yscale("log")
    ax.set_xlabel("frames, millions (the middle of each stretch of 2M)")
    ax.set_title("Ships lost a minute in stage 1 of training's own games; the readings are of the shaded stretches")
    ax.legend(frameon=False)
    fig.tight_layout()
    os.makedirs(os.path.join(out, "figures"), exist_ok=True)
    fig.savefig(os.path.join(out, "figures", "answer.png"), dpi=110)


if __name__ == "__main__":
    main(*sys.argv[1:])
