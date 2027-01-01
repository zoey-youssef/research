"""Draws ../figures/answer.png from src/stored/agents.json: uv run --with matplotlib==3.10.3 analysis/figures.py [<the folder with agents.json> <the folder in which figures/ is made>]. Each agent's ships lost
a minute in stage 1 over stretches of 2M frames moved by 1M, each drawn at its middle, as the frames saved are read off them, with the stretches of the look and of the two questions shaded; under it the gain of the sources over the frames with its range (`boss.more.over_frames`; exploratory)."""

import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(HERE, "src"))
sys.dont_write_bytecode = True
from boss import marks, more  # noqa: E402

M = 10**6
COLORS = {True: "#257de0", False: "#e76624"}
LABELS = {True: "from a stored Gunbird network, every weight", False: "from nothing"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e3e8ee", "axes.axisbelow": True, "axes.titlesize": 11, "axes.titlelocation": "left"})


def main(folder=os.path.join(HERE, "src", "stored"), out=HERE):
    with open(os.path.join(folder, "agents.json"), encoding="utf-8") as f:
        agents = json.load(f)
    end = -(-max(a["feed"][-1]["frames"] for a in agents.values()) // M) * M  # the rows end a little before each whole million
    fig, (ax, low) = plt.subplots(2, 1, figsize=(7.6, 7.0), sharex=True, gridspec_kw={"height_ratios": [3, 2]})
    seen = set()
    for name, a in sorted(agents.items()):
        pts, src = marks.curve(a["feed"], end), a["source"] is not None
        ax.plot([(to - M) / M for to, _ in pts], [x for _, x in pts], color=COLORS[src], lw=1.3, marker="o", ms=2.5, label=None if src in seen else LABELS[src])
        seen.add(src)
    for span in (marks.LOOK, marks.FASTER, marks.LASTS):
        if span[1] <= end:
            for one in (ax, low):
                one.axvspan(span[0] / M, span[1] / M, color="#f2f4f7", zorder=0)
    ax.set_yscale("log")
    over = more.over_frames(agents, end)
    xs = [(o["span"][0] + M) / M for o in over]
    low.fill_between(xs, [100 * o["range"][0] for o in over], [100 * o["range"][1] for o in over], color="#257de0", alpha=0.18, lw=0, label="95% range (Welch's), each stretch on its own")
    low.plot(xs, [100 * o["gain"] for o in over], color="#257de0", lw=1.5, marker="o", ms=3, label="the gain: how many fewer ships the sources lose, %")
    low.axhline(0, color="#52606d", lw=0.8)
    for y in (-100 * marks.WITHIN, 100 * marks.WITHIN):
        low.axhline(y, color="#9aa5b1", lw=0.8, ls="--")
    low.set_title("The gain over the frames, exploratory (dashed: the plan's 10% for a \"no\" at 8M to 10M)")
    low.legend(frameon=False, fontsize=8, loc="lower left")
    low.set_xlabel("frames, millions (the middle of each stretch of 2M)")
    ax.set_title("Ships lost a minute in stage 1 of training's own games (read in the shaded stretches)")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%.1f"))
    ax.yaxis.set_minor_formatter(matplotlib.ticker.FormatStrFormatter("%.1f"))
    ax.legend(frameon=False)
    fig.tight_layout()
    os.makedirs(os.path.join(out, "figures"), exist_ok=True)
    fig.savefig(os.path.join(out, "figures", "answer.png"), dpi=110)


if __name__ == "__main__":
    main(*sys.argv[1:])
