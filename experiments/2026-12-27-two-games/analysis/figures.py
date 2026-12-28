"""Draws ../figures/*.png from curves.json: every graph of the live page (chain/page/index.html), for each game and for both. Needs matplotlib 3.10.3 (`uv run --with matplotlib==3.10.3 figures.py`)."""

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
WHO = (("four-seed1", "both games, agent 1", "#257de0", "-"), ("four-seed2", "both games, agent 2", "#f47230", "-"), ("alone1", "alone, agent 1", ALONE, "-"), ("alone2", "alone, agent 2", ALONE, (0, (4, 2))))
M = 1e6
FREE = ("Return", "Randomness of move and shot")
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
    fig.legend(handles=[plt.Line2D([], [], color=c, ls=d, lw=2, label=n) for _, n, c, d in lines], loc="lower left", bbox_to_anchor=(.005, 0), ncol=min(4, len(lines)), frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, .3 / fig.get_figheight(), 1, 1 - .5 / fig.get_figheight()))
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
    marks = []
    for g, D in c["games"].items():
        bird, name = g == "gunbird", g.capitalize()
        boss, area = ("first boss", "stage 1") if bird else ("first mini-boss", "area 1")
        share = lambda k: lambda s: None if s.get(k) is None else 100 * s[k] / s["games"]  # noqa: E731
        refs = lambda k, D=D, g=g: [(c["refs"][g]["random"][k], "random"), (c["refs"][g]["still"][k], "still ship")] if c["refs"][g] else []  # noqa: E731
        got = lambda f: f if callable(f) else lambda p: p.get(f)  # noqa: E731
        test = lambda t, unit, f, r=(), D=D: (t, unit, {k: [(s["x"], got(f)(s)) for s in D[k]["tests"]] for k, *_ in WHO}, list(r))  # noqa: E731
        line = lambda t, unit, f, r=(), D=D: (t, unit, {k: [(p["x"], got(f)(p)) for p in D[k]["curve"]] for k, *_ in WHO}, list(r))  # noqa: E731
        inside = lambda a, b, scale=1: lambda p: None if not p.get(a) or p[a][b] is None else scale * p[a][b]  # noqa: E731
        m = c["marks"][g]
        marks.append(test("%s, test games" % name, "ships lost a minute%s" % (" in stage 1" if bird else ""), m["field"], [(m["gain"], "gain"), (m["none"], "no loss"), (m["heavy"], "heavy")]))
        tests = [
            test("Ships lost a minute", "all stages", "ships", refs("ships")), test("Ships lost a minute in " + area, "", "ships1"), test("Before the " + boss, "ships lost a minute", inside("boss", "before")), test("At the " + boss, "ships lost a minute", inside("boss", "at")),
            test("Distance", "frames of new ground a game", "distance", refs("distance")), test("Score", "points", "score", refs("score")), test("Past " + area, "% of the games", share("past1")), test("Bombs", "a game", "bombs"),
            *(test("Shot presses a second " + w, "", inside("presses", k)) for k, w in (("before", "before the " + boss), ("at", "at the " + boss), ("after", "after it"))), test("Games cut off at 10 minutes", "% of the games", share("cut")),
            *([] if bird else [test("Reaches the first mini-boss", "% of the games", share("reached"), [(74, "still ship")]), test("Gets past the first mini-boss", "% of the games", share("past")), test("At area 1's boss", "% of the games", share("at_boss")),
                test("Mean place of the lost ships", "frames of new ground", "lost_at"), test("Ways covered again", "frames a game, unpaid", "again"), test("Play spent at a mini-boss", "%", lambda s: None if s.get("hidden") is None else 100 * s["hidden"], [(100 / 3, "a third")]), test("Ships that came back in place", "a game", "in_place")]),
            test("Mean shot level before the " + boss, "", "level"), test("Shot level as the %s comes" % boss, "", "level_in"), test("Shot level at the " + boss, "", "level_at"), test("Power-ups taken", "% of those seen, rough", lambda s: None if s.get("share") is None else 100 * s["share"]),
            *(test("Bomb pressed " + w, "% of decisions", inside("bomb", k, 100)) for k, w in (("usable", "when it can go off"), ("waiting", "right after another"), ("none", "with none left"))), test("A new ship keeps its first bomb", "seconds, median", "first_bomb_s"),
        ]
        sheet(g + "-tests", name + ": the test games", tests, 40 * M, "100 games of each saved network, by frames of this game in millions. Shaded: what luck in the test games alone can do.", dots=True, bands={k: [(s["x"], *s["band"]) for s in D[k]["tests"] if s.get("band")] for k, *_ in WHO})
        training = [
            line("Return", "reward of a mean training game", "returned", refs("return")), line("Ships lost a minute", "", "ships", refs("ships")), line("Ships lost a minute in " + area, "", "ships1"), line("Score of a game", "points", "score", refs("score")), line("New ground", "a game, paid", "paid", refs("distance")),
            line("Length of a game", "minutes", lambda p: None if p.get("length_s") is None else p["length_s"] / 60), line("Randomness of move and shot", "entropy, 2.89 is pure chance", "entropy_move_shot"), line("Randomness of the bomb button", "entropy, 0.69 is a coin flip", "entropy_bomb"),
            line("Commonest action", "share of the decisions", "commonest_action"), line("Critic", "share of the returns it explains", "explained"), line("Critic's error", "in reward", "value_off"),
            *([] if bird else [line("Critic on new ground", "share explained", "explained_new"), line("Critic on ground covered again", "share explained", "explained_covered")]), line("Spread of the advantages", "", "adv_std"), line("Change of the policy per update", "KL", "approx_kl"),
            line("Decisions at the limit of change", "share", "clipfrac"), line("Pull on the network", "gradient before the cut", "grad_norm"), line("Steps that are cut", "share", "grad_clipped"), line("The policy's part of the pull", "", "grad_policy"), line("The critic's part of the pull", "", "grad_critic"),
            *([] if bird else [line("Ways covered again", "a game, unpaid", "unpaid"), line("Play spent at a mini-boss", "share", "hidden", [(1 / 3, "a third")]), line("Mini-bosses reached", "a game", "reached"), line("Mini-bosses passed", "a game", "passed")]),
        ]
        sheet(g + "-training", name + ": the training", training, 40 * M, "Means over the training's own games, by frames of this game in millions. The agents alone take their pull from twice as many decisions, so theirs is shorter from less noise alone.")
        names = {"distance": "Distance", "stages cleared": "Stages cleared" if bird else "Areas cleared", "scoring": "Scoring", "lost ships": "Lost ships", "game over": "Game over"}
        pay = [line(t, "reward a game", inside("pay", k)) for k, t in names.items()]
        hands = [
            *(line("Shot presses a second " + w, "", inside("presses", k)) for k, w in (("before", "before the " + boss), ("at", "at the " + boss), ("after", "after it"))), line("Bombs used", "a game", "bombs"), line("Power-ups picked up", "a game", "got"), line("Shot level before the " + boss, "", "level"),
            *([] if bird else [line("Ships that came back in place", "a game", "in_place"), *(line("Weapon %d" % (k + 1), "share of the play", lambda p, k=k: p["weapons"][k] if p.get("weapons") else None) for k in range(4))]),
        ]
        sheet(g + "-pay-and-hands", name + ": what a game earns, and shooting, bombs and power-ups", pay + hands, 40 * M, "Means over the training's own games, by frames of this game in millions. Distance and scoring pay only on new ground; the rest is logged, never paid.")
        last = {k: D[k]["tests"][-1] for k, *_ in WHO}
        newest = [("Time to a lost ship, %s" % w, "seconds in play for each ship lost, by shot level", {k: [(x * M, y) for x, y, _ in s["life"][p]] for k, s in last.items() if s.get("life")}, []) for p, w in (("before", "before the " + boss), ("at", "at the " + boss))]
        if not bird:
            newest.append(("Weapons", "% of the play with weapon 1 to 4", {k: [((x + 1) * M, 100 * y) for x, y in enumerate(s["weapons"])] for k, s in last.items() if s.get("weapons")}, []))
        sheet(g + "-newest", name + ": the test games after 40M frames", newest, 5 * M, "Levels with fewer than 5 lost ships are left out.", dots=True)
    for g, D in c["games"].items():
        marks.append(("%s, in training" % g.capitalize(), "ships lost a minute; the price is read from this", {k: [(p["x"], p["ships"]) for p in D[k]["curve"]] for k, *_ in WHO}, []))
    for g, D in c["games"].items():  # a page built before the last test game would draw a graph without it
        assert all(D[k]["tests"][-1]["mark"] == ("80M" if k.startswith("four") else "40M") for k, *_ in WHO), g
    sheet("answer", "What sharing one network cost", [*marks[:2], *marks[2:]], 40 * M, "By frames of that game in millions. The marks count at 40M frames, for both agents together. Lower is better.")
    pair, both = WHO[:2], c["both"]
    plain = lambda t, unit, f, refs=(): (t, unit, {k: [(p["x"], f(p)) for p in both[k]] for k in both}, list(refs))  # noqa: E731

    def smooth(k, which, n=10):
        """Means of 10 points: a single angle is mostly noise."""
        p = [(q["x"], q["angles"][which]) for q in both[k] if q.get("angles") and q["angles"].get(which) is not None]
        return [(sum(x for x, _ in p[i:i + n]) / n, sum(y for _, y in p[i:i + n]) / n) for i in range(0, len(p) - n + 1, n)]

    kinds = [(k + w, "agent %d, %s" % (a + 1, n), WHO[a][2], d) for a, k in enumerate(both) for w, n, d in (("/cross", "Gunbird against Gunhed", "-"), ("/0", "two halves of Gunbird", (0, (5, 2))), ("/1", "two halves of Gunhed", (0, (1, 1.5))))]
    agree = [(t, "", {k + w: smooth(k, part + w) for k in both for w in ("/cross", "/0", "/1")}, [(0, "")]) for part, t in
        (("all", "The whole network"), ("policy", "The policy's parts"), ("critic", "The critic's parts"), ("critic-policy", "One's critic against the other's policy"), ("pictures", "Picture layers"), ("large", "Large layer"), ("outputs", "Outputs"))]
    sheet("both-agreement", "Do the games pull against each other?", agree, 80 * M, "Cosine between two gradients, means of 10 points, by frames in all in millions. Below 0 they pull against each other. The two halves of one game are the yardstick.", lines=kinds)
    sheet("both-run", "The run itself", [plain("Agreement of the parts as they are used", "cosine, every step", lambda p: p["turn"], [(0, "")]), plain("Learning rate, times 1000", "by plan", lambda p: 1000 * p["lr"]), plain("Randomness bonus", "by plan", lambda p: p["ent_coef"]),
        plain("Speed", "game frames a second of one run", lambda p: p["sps"]), plain("Share of the time spent playing", "against learning", lambda p: p["rollout_s"] / (p["rollout_s"] + p["update_s"]))], 80 * M, "By frames in all in millions.", lines=pair)


if __name__ == "__main__":
    main()
