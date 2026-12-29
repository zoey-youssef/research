"""Draws ../figures/*.png from curves.json: every graph of the live page (chain/page/index.html), new agents and old. Needs matplotlib 3.10.3 (`uv run --with matplotlib==3.10.3 figures.py`)."""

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
INK, SOFT, GRID, ALONE = "#191919", "#666666", "#e6e6e6", "#8c8c8c"
WHO = (*(("new%d" % (k + 1), "shot held, agent %d" % (k + 1), c, "-") for k, c in enumerate(("#257de0", "#f47230", "#8a4fd0", "#b8860b"))), ("alone1", "had to learn to fire, agent 1", ALONE, "-"), ("alone2", "had to learn to fire, agent 2", ALONE, (0, (4, 2))))
M = 1e6
SHIPS = [(1.85, "random, firing"), (1.0, "never moves")]
"""Ships lost a minute without learning, both with the shot held (plan.md, P3 and P7)."""
FREE = ("Return", "Randomness of the move", "Randomness of all choices")
"""The graphs whose axis doesn't start at 0, as on the live page."""
plt.rcParams.update({"font.size": 8, "axes.edgecolor": GRID, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "text.color": INK, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .6})


def big(v, _=None):
    return "%g" % round(v, 4) if abs(v) < 1e4 else "%gk" % round(v / 1e3, 1)


def sheet(name, title, graphs, end, note, lines=None, dots=False, bands=None):
    """One PNG of small graphs: [(title, unit, {series: [(x, y)]}, [(level, name)])]. A graph without a single value is left out and named in the note."""
    assert len({g[0] for g in graphs}) == len(graphs), "two graphs with one name"
    empty = [g[0] for g in graphs if not any(y is not None for p in g[2].values() for _, y in p)]
    graphs = [g for g in graphs if g[0] not in empty]
    cols = 2 if len(graphs) in (2, 4) else min(3, len(graphs))
    rows = -(-len(graphs) // cols)
    fig, axes = plt.subplots(rows, cols, figsize=(3.6 * cols, 2.15 * rows + .8), squeeze=False, dpi=110)
    lines = lines or WHO
    for ax, (t, unit, series, refs) in zip(axes.flat, graphs):
        for key, _, color, dash in reversed(lines):
            p = [(x / M, y) for x, y in series.get(key, ()) if y is not None]
            if p and bands and key in bands and t == "Ships lost a minute":
                ax.fill_between([x / M for x, *_ in bands[key]], [b[1] for b in bands[key]], [b[2] for b in bands[key]], color=color, alpha=.13, lw=0)
            if p:
                ax.plot(*zip(*p), color=color, ls=dash, lw=1.5 if dots else 1.1, marker="o" if dots or len(p) <= 3 else None, ms=4, solid_capstyle="round", clip_on=False, zorder=3)
        for y, what in refs:
            ax.axhline(y, color=SOFT, lw=.8, ls=(0, (1, 2)))
            ax.text(end / M * 1.01, y, what, va="center", fontsize=6, color=SOFT)
        ax.set_title(t + ("\n" + unit if unit else ""), loc="left", fontsize=8)
        ax.set_xlim(0, end / M)
        ax.yaxis.set_major_formatter(FuncFormatter(big))
        ax.yaxis.set_major_locator(MaxNLocator(4))
        ax.xaxis.set_major_locator(MaxNLocator(4, integer=True))
        ys = [y for p in series.values() for _, y in p if y is not None]
        if t not in FREE and min(ys) >= 0:
            ax.set_ylim(0, 1.08 * max([*ys, *(y for y, _ in refs)]) or 1)
        elif t not in FREE and max(ys) <= 0:
            ax.set_ylim(1.08 * min(ys), 0)
        ax.tick_params(length=0)
    for ax in list(axes.flat)[len(graphs):]:
        ax.set_visible(False)
    fig.suptitle(title, x=.01, y=1 - .08 / fig.get_figheight(), ha="left", va="top", fontsize=11, fontweight="bold")
    grey = [g[0] for g in graphs if lines is WHO and not any(y is not None for k in ("alone1", "alone2") for _, y in g[2].get(k, ()))]
    if grey:
        note += " No grey lines, as the older logs lack it: %s." % ", ".join(grey)
    if empty:
        note += " No value was recorded for: %s." % ", ".join(empty)
    fig.text(.01, 1 - .36 / fig.get_figheight(), note, ha="left", va="top", fontsize=7.5, color=SOFT, wrap=True)
    fig.legend(handles=[plt.Line2D([], [], color=c, ls=d, lw=2, label=n) for _, n, c, d in lines], loc="lower left", bbox_to_anchor=(.005, 0), ncol=min(3 if cols > 2 else 2, len(lines)), frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, (.5 if cols > 2 else .7) / fig.get_figheight(), 1, 1 - .5 / fig.get_figheight()))
    path = os.path.join(OUT, name + ".png")
    fig.canvas.draw()
    Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3]).quantize(256, dither=Image.Dither.NONE).save(path, optimize=True)
    plt.close(fig)
    size = os.path.getsize(path)
    print("%s: %d graphs, %d KB%s" % (name, len(graphs), size // 1000, ", empty: %s" % empty if empty else ""))
    assert size <= 500_000, "docs/experiments.md allows 500 KB"


def main():
    with open(os.path.join(HERE, "curves.json"), encoding="utf-8") as f:
        c = json.load(f)
    os.makedirs(OUT, exist_ok=True)
    D = {**{"new%d" % (k + 1): x for k, x in enumerate(c["new"].values())}, **{"alone%d" % (k + 1): x for k, x in enumerate(c["stored"].values())}}
    for x in D.values():  # curves made before the last test game would draw a graph without it
        assert x["tests"][-1]["mark"] == "20M"
    end, boss, marks = 20 * M, "first mini-boss", [(c["marks"]["helps"], "helps"), (c["marks"]["not_worth"], "not worth it")]

    def got(f):
        return f if callable(f) else lambda p: p.get(f)

    def test(t, unit, f, r=()):
        return t, unit, {k: [(s["x"], got(f)(s)) for s in D[k]["tests"]] for k, *_ in WHO}, list(r)

    def line(t, unit, f, r=()):
        return t, unit, {k: [(p["x"], got(f)(p)) for p in D[k]["curve"]] for k, *_ in WHO}, list(r)

    def inside(a, b, scale=1):
        return lambda p: None if not p.get(a) or p[a][b] is None else scale * p[a][b]

    def share(k):
        return lambda s: None if s.get(k) is None else 100 * s[k] / s["games"]

    def percent(k):
        return lambda s: None if s.get(k) is None else 100 * s[k]

    reach = test("Reaches the first mini-boss", "% of the test games", share("reached"), [(74, "never moves")])
    sheet("answer", "Does it help to hold the shot?", [
        test("Ships lost a minute, test games", "the marks count for the four agents' mean at 20M", "ships", [*marks, SHIPS[1]]), line("Ships lost a minute, in training", "", "ships", [SHIPS[1]]),
        line("Randomness of all choices", "entropy; chance is 2.89, for grey 3.58", "entropy"), reach], end, "By frames in millions. Lower is better for ships lost.")
    sheet("tests", "The test games", [
        test("Ships lost a minute", "all stages", "ships", SHIPS), test("Ships lost a minute in area 1", "", "ships1"), test("Before the " + boss, "ships lost a minute", inside("boss", "before")), test("At the " + boss, "ships lost a minute", inside("boss", "at")),
        test("New ground", "frames a game, in the test games", "distance"), test("Score", "points", "score", [(80_560, "never moves")]), test("Past area 1", "% of the games", share("past1")), test("Bombs", "a game", "bombs"),
        test("Decisions with the shot", "%", percent("shot")), test("Decisions without a direction", "%; parking from 24", percent("still"), [(24, "parking")]), test("Spread of the places", "points; parking at 24 or less", "places", [(24, "parking")]), test("Play in the most used square", "%, 64 by 64 points", percent("most_used")),
        *(test("Shot presses a second " + w, "", inside("presses", k)) for k, w in (("before", "before the " + boss), ("at", "at the " + boss), ("after", "after it"))), test("Games cut off at 10 minutes", "% of the games", share("cut")),
        reach, test("Gets past the first mini-boss", "% of the games", share("past"), [(0, "never moves")]), test("At area 1's boss", "% of the games", share("at_boss")),
        test("Mean place of the lost ships", "frames of new ground", "lost_at"), test("Ways covered again", "frames a game, unpaid", "again"), test("Play spent at a mini-boss", "%", percent("hidden"), [(100 / 3, "a third")]), test("Ships that came back in place", "a game", "in_place"),
        test("Mean shot level before the " + boss, "", "level"), test("Shot level as the %s comes" % boss, "", "level_in"), test("Shot level at the " + boss, "", "level_at"), test("Power-ups taken", "% of those seen, rough", percent("share")),
        *(test("Bomb pressed " + w, "% of decisions", inside("bomb", k, 100)) for k, w in (("usable", "when it can go off"), ("waiting", "right after another"), ("none", "with none left"))), test("A new ship keeps its first bomb", "seconds, median", "first_bomb_s"),
    ], end, "100 games of each saved network, by frames in millions. Shaded: what luck in the test games alone can do.", dots=True, bands={k: [(s["x"], *s["band"]) for s in D[k]["tests"] if s.get("band")] for k, *_ in WHO})
    sheet("training", "The training", [
        line("Return", "reward of a mean training game", "returned"), line("Ships lost a minute", "", "ships", SHIPS), line("Ships lost a minute in area 1", "", "ships1"), line("Score of a game", "points", "score"), line("New ground", "a game, paid", "paid"),
        line("Length of a game", "minutes", lambda p: None if p.get("length_s") is None else p["length_s"] / 60), line("Randomness of the move", "entropy; chance is 2.20, for grey 2.89 with the shot", "entropy_move_shot"), line("Randomness of the bomb button", "entropy, 0.69 is a coin flip", "entropy_bomb"),
        line("Shot button", "% of the decisions", percent("shot_share")), line("Bomb button", "% of the decisions", percent("bomb_share")),
        line("Commonest action", "share of the decisions", "commonest_action"), line("Critic", "share of the returns it explains", "explained"), line("Critic's error", "in reward", "value_off"),
        line("Critic on new ground", "share explained", "explained_new"), line("Critic on ground covered again", "share explained", "explained_covered"), line("Spread of the advantages", "", "adv_std"), line("Change of the policy per update", "KL", "approx_kl"),
        line("Decisions at the limit of change", "share", "clipfrac"), line("Pull on the network", "gradient before the cut", "grad_norm"), line("Steps that are cut", "share", "grad_clipped"), line("The policy's part of the pull", "", "grad_policy"), line("The critic's part of the pull", "", "grad_critic"),
        line("Ways covered again", "a game, unpaid", "unpaid"), line("Play spent at a mini-boss", "share", "hidden", [(1 / 3, "a third")]), line("Mini-bosses reached", "a game", "reached"), line("Mini-bosses passed", "a game", "passed"),
    ], end, "Means over the training's own games, by frames in millions.")
    pay = [line(t, "reward a game", inside("pay", k)) for k, t in (("distance", "Distance"), ("stages cleared", "Areas cleared"), ("scoring", "Scoring"), ("lost ships", "Lost ships"), ("game over", "Game over"))]
    sheet("pay-and-hands", "What a game earns, and shooting, bombs and power-ups", [
        *pay, *(line("Shot presses a second " + w, "", inside("presses", k)) for k, w in (("before", "before the " + boss), ("at", "at the " + boss), ("after", "after it"))), line("Bombs used", "a game", "bombs"), line("Power-ups picked up", "a game", "got"), line("Shot level before the " + boss, "", "level"),
        line("Ships that came back in place", "a game", "in_place"), *(line("Weapon %d" % (k + 1), "share of the play", lambda p, k=k: p["weapons"][k] if p.get("weapons") else None) for k in range(4)),
    ], end, "Means over the training's own games, by frames in millions. Distance and scoring pay only on new ground; the rest is logged, never paid.")
    last = {k: D[k]["tests"][-1] for k, *_ in WHO}
    newest = [("Time to a lost ship, " + w, "seconds in play for each ship lost, by shot level", {k: [(x * M, y) for x, y, _ in s["life"][p]] for k, s in last.items() if s.get("life")}, []) for p, w in (("before", "before the " + boss), ("at", "at the " + boss))]
    newest.append(("Weapons", "% of the play with weapon 1 to 4", {k: [((x + 1) * M, 100 * y) for x, y in enumerate(s["weapons"])] for k, s in last.items() if s.get("weapons")}, []))
    sheet("newest", "The test games after 20M frames", newest, 5 * M, "Levels with fewer than 5 lost ships are left out.", dots=True)

    def pace(t, unit, f):
        return t, unit, {"new%d" % (k + 1): [(p["x"], f(p)) for p in x["pace"]] for k, x in enumerate(c["new"].values())}, []

    sheet("run", "The run itself", [pace("Learning rate, times 1000", "by plan", lambda p: 1000 * p["lr"]), pace("Speed", "game frames a second of one run", lambda p: p["sps"]), pace("Share of the time spent playing", "against learning", lambda p: p["rollout_s"] / (p["rollout_s"] + p["update_s"]))], end, "By frames in millions.", lines=WHO[:4])


if __name__ == "__main__":
    main()
