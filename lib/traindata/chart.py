"""Draws curves of chosen measures over training steps from the DuckDB file, as a PNG
(docs/training-data.md, "Charts").

One row of panels per measure, one column per arm. Each run is a thin line, their mean a thick
one. Every point is the mean over `--every` steps of the run's games or iterations; the picture
says so, and names the runs. Nothing else smooths the curves.

    chart.py --db ~/research-data/training.duckdb --experiment boss-survival \\
        --measure kills --measure outlasted --every 500000 --out curves.png
"""
import argparse
import os
import sys
import textwrap
from collections import namedtuple

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, MaxNLocator  # noqa: E402

# table, SQL value of a row, which rows count, title, axis, what a row is
Measure = namedtuple("Measure", "table value where title axis rows")
_PRACTICE = "(terms->>'late')::INT = 1"
MEASURES = {
    "kills": Measure("episodes", "100 * (terms->>'first_kill')::DOUBLE", _PRACTICE, "Practice games in which the agent killed the boss", "% of practice games", "practice games"),
    "outlasted": Measure("episodes", "100 * (terms->>'first_wait')::DOUBLE", _PRACTICE, "Practice games in which the agent outlasted the boss", "% of practice games", "practice games"),
    "score": Measure("episodes", "score", "true", "Score of a training game", "points", "training games"),
    "length": Measure("episodes", "length", "true", "Length of a training game", "steps", "training games"),
    "return": Measure("episodes", '"return"', "true", "Return of a training game", "reward", "training games"),
}
# The dataviz skill's reference palette, light: validated in this order.
COLOURS = ("#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")
SURFACE, INK, MUTED, GRID = "#ffffff", "#191919", "#666666", "#e6e6e6"


class ChartError(Exception):
    pass


def measure(con, name):
    """A named measure, or any number column of `iterations`."""
    if name in MEASURES:
        return MEASURES[name]
    types = {r[0]: r[1] for r in con.execute("DESCRIBE iterations").fetchall()}
    if types.get(name) not in ("DOUBLE", "BIGINT", "BOOLEAN"):
        numbers = sorted(k for k, t in types.items() if t in ("DOUBLE", "BIGINT", "BOOLEAN") and k not in ("line_no", "iteration", "global_step"))
        raise ChartError("no measure %r. Named: %s. Columns of iterations: %s" % (name, ", ".join(MEASURES), ", ".join(numbers)))
    column = '"%s"' % name.replace('"', '""')
    return Measure("iterations", column + "::DOUBLE", column + " IS NOT NULL", name, name, "iterations")


def runs_of(con, experiment, kind, arms, only, log=print):
    """{arm: [(run_id, "seed 1")]}. A run without a curve is left out and named in ``log``. Two runs of one arm and seed are refused: which of them
    counts is the caller's choice (``only``, a pattern of run ids)."""
    rows = con.execute(
        "SELECT run_id, arm, seed, pair FROM runs WHERE experiment = ? AND kind = ? AND run_id LIKE ? "
        "ORDER BY arm, TRY_CAST(seed AS INT), TRY_CAST(pair AS INT), run_id", [experiment, kind, only]).fetchall()
    drawn = {r[0] for r in con.execute("SELECT DISTINCT run_id FROM iterations").fetchall()}
    out = {}
    for run, arm, seed, pair in rows:
        if arms and arm not in arms:
            continue
        if run not in drawn:
            log("not drawn, it has no training iterations: %s" % run)
            continue
        label = "seed %s" % seed if seed != "unknown" else ("pair %s" % pair if pair != "unknown" else run.split("/")[1])
        for other, theirs in out.get(arm, ()):
            if theirs == label:
                raise ChartError("%s and %s are both %s, %s: choose with --runs" % (other, run, arm, label))
        out.setdefault(arm, []).append((run, label))
    missing = [a for a in arms or () if a not in out]
    if missing or not out:
        have = [r[0] for r in con.execute("SELECT DISTINCT arm FROM runs WHERE experiment = ? AND kind = ? ORDER BY 1", [experiment, kind]).fetchall()]
        raise ChartError("no runs of %s (kind %s) for %s; its arms: %s" % (experiment, kind, ", ".join(missing) or "any arm", ", ".join(have) or "none"))
    return {a: out[a] for a in arms or out}


def colours(con, experiment, kind, shown):
    """An arm's colour is its place among all the experiment's arms, so that choosing fewer
    doesn't repaint them; with more arms than colours, its place among those shown."""
    every = [r[0] for r in con.execute("SELECT DISTINCT arm FROM runs WHERE experiment = ? AND kind = ? ORDER BY 1", [experiment, kind]).fetchall()]
    order = every if len(every) <= len(COLOURS) else list(shown)
    return {arm: COLOURS[order.index(arm)] for arm in shown}


def curve(con, m, run, every):
    """[(steps at the bin's middle, mean, rows)]. Bin n holds the steps after n*every up to
    and including (n+1)*every, as the results' tables count them. A bin the run trained through
    for less than half is left out: a run that ends 400 steps into one has a game or two there,
    and they would draw a spike."""
    steps = [r[0] for r in con.execute("SELECT DISTINCT global_step FROM iterations WHERE run_id = ? AND global_step IS NOT NULL ORDER BY 1", [run]).fetchall()]
    if not steps:
        return []
    # A row is logged at its iteration's end, so the first one began a step length earlier.
    first, last = max(0, steps[0] - (steps[1] - steps[0] if len(steps) > 1 else 0)), steps[-1]
    rows = con.execute(
        "SELECT bin, avg(v), count(v) FROM (SELECT (greatest(global_step, 1) - 1) // {e} AS bin, ({v})::DOUBLE AS v FROM {t} WHERE run_id = ? AND {w}) "
        "WHERE isfinite(v) GROUP BY bin ORDER BY bin".format(e=int(every), v=m.value, t=m.table, w=m.where), [run]).fetchall()
    return [((n + 0.5) * every, y, count) for n, y, count in rows if min(last, (n + 1) * every) - max(first, n * every) >= every / 2]


def not_finite(con, m, run):
    """How many of the run's values are NaN or infinite: no mean can hold them."""
    return con.execute("SELECT count(*) FROM (SELECT ({v})::DOUBLE AS v FROM {t} WHERE run_id = ? AND {w}) WHERE v IS NOT NULL AND NOT isfinite(v)".format(v=m.value, t=m.table, w=m.where), [run]).fetchone()[0]


def pieces(points, every):
    """``points`` cut where a stretch has none, so that no line is drawn across it."""
    out = []
    for p in points:
        if out and p[0] - out[-1][-1][0] < 1.5 * every:
            out[-1].append(p)
        else:
            out.append([p])
    return out


def mean_curve(curves):
    """The runs' mean where every run has a point: dropping a run part-way would move the
    mean without any run changing."""
    at = [{x: y for x, y, _ in c} for c in curves]
    return [(x, sum(a[x] for a in at) / len(at)) for x in sorted(set.intersection(*(set(a) for a in at)))]


def steps_text(n):
    for size, unit in ((10 ** 6, "M"), (10 ** 3, "k")):
        if n >= size:
            return "%g%s" % (n / size, unit)
    return "%g" % n


def draw(con, experiment, names, every, out, kind="main", arms=None, only="%", title=None):
    """Writes the PNG and returns {(measure, arm): {"runs": {label: curve}, "mean": curve}}."""
    if every < 1:
        raise ChartError("--every must be at least 1")
    runs = runs_of(con, experiment, kind, arms, only)
    if len(runs) > len(COLOURS):
        raise ChartError("%d arms, and colours for %d: choose with --arm" % (len(runs), len(COLOURS)))
    colour_of = colours(con, experiment, kind, runs)
    measures = [measure(con, n) for n in names]
    data, lost = {}, []
    for name, m in zip(names, measures):
        for arm, members in runs.items():
            curves = {label: curve(con, m, run, every) for run, label in members}
            for run, label in members:
                n = not_finite(con, m, run)
                if n:
                    lost.append("%d of %s, %s (%s)" % (n, arm, label, name))
            empty = [label for label, c in curves.items() if not c]
            if empty:
                raise ChartError("%s of %s has no %s over a stretch of %s steps" % (", ".join(empty), arm, name, steps_text(every)))
            data[name, arm] = {"runs": curves, "mean": mean_curve(list(curves.values())) if len(curves) > 1 else []}

    plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED})
    rows, cols = len(names), len(runs)
    width = max(4.2 * cols, 6.4)
    extra = 0.18 * (1 + len("; ".join(lost)) // int(width * 14 - 30)) if lost else 0
    height = 2.9 * rows + 1.7 + extra
    fig, axes = plt.subplots(rows, cols, figsize=(width, height), sharex=True, sharey="row", squeeze=False, facecolor=SURFACE)
    fig.subplots_adjust(left=0.75 / width, right=1 - 0.2 / width, top=1 - 1.55 / height, bottom=(1.05 + extra) / height, wspace=0.08, hspace=0.3)
    for i, (name, m) in enumerate(zip(names, measures)):
        for j, arm in enumerate(runs):
            ax, colour, d = axes[i][j], colour_of[arm], data[name, arm]
            ax.set_facecolor(SURFACE)
            ax.grid(axis="y", color=GRID, linewidth=0.8)
            ax.set_axisbelow(True)
            for side in ("top", "right", "left"):
                ax.spines[side].set_visible(False)
            ax.spines["bottom"].set_color(GRID)
            ax.tick_params(length=0)
            alone = len(d["runs"]) == 1
            lines = [(c, 2.4 if alone else 1, 1 if alone else 0.6) for c in d["runs"].values()] + [(d["mean"], 2.8, 1)]
            for points, thick, alpha in lines:
                for piece in pieces(points, every):
                    # Not clipped: the axis would cut a line along 0 in half.
                    ax.plot([p[0] for p in piece], [p[1] for p in piece], color=colour, linewidth=thick, alpha=alpha, clip_on=False, zorder=3,
                            solid_capstyle="round", solid_joinstyle="round", marker="o" if len(piece) == 1 else None, markersize=2 * thick)
            if i == 0:
                box = ax.get_position()
                fig.text(box.x0, box.y1 + 0.6 / height, arm, fontsize=11, fontweight="bold", color=INK)
                fig.text(box.x0, box.y1 + 0.4 / height, "%d run%s: %s" % (len(d["runs"]), "" if alone else "s", ", ".join(d["runs"])), fontsize=9, color=MUTED)
            if j == 0:
                ax.set_ylabel(m.axis)
                ax.yaxis.set_major_locator(MaxNLocator(5))
                ax.set_title(m.title, loc="left", fontsize=10, color=INK)
            if i == rows - 1:
                ax.set_xlabel("training steps")
                ax.xaxis.set_major_locator(MaxNLocator(6))
                ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: steps_text(x)))
        if min(p[1] for arm in runs for c in data[name, arm]["runs"].values() for p in c) >= 0:
            axes[i][0].set_ylim(bottom=0)
        axes[i][0].set_xlim(left=0)
    fig.text(0.2 / width, 1 - 0.4 / height, title or experiment, fontsize=14, fontweight="bold", color=INK)
    note = "Each point: the mean of %s steps' %s. " % (steps_text(every), " or ".join(dict.fromkeys(m.rows for m in measures)))
    note += "Thin: one run. Thick: the runs' mean, where all have data." if any(len(r) > 1 for r in runs.values()) else "One run per arm."
    note += "\nA stretch that a run trained through for less than half is left out."
    if lost:
        note += "\n" + textwrap.fill("Left out as NaN or infinite: %s." % "; ".join(lost), int(width * 14))
    fig.text(0.2 / width, (0.5 + extra) / height, note, fontsize=8.5, color=MUTED, va="top")
    fig.savefig(out, dpi=160, facecolor=SURFACE, metadata={"Software": None})
    plt.close(fig)
    return data


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--db", required=True)
    p.add_argument("--experiment", required=True)
    p.add_argument("--measure", action="append", required=True, help="repeat for more: %s, or a number column of iterations" % ", ".join(MEASURES))
    p.add_argument("--every", type=int, required=True, help="steps each point is the mean of")
    p.add_argument("--arm", action="append", help="repeat for more; default all")
    p.add_argument("--kind", default="main", help="runs.kind (default main: no smokes, shake-downs, pilots or measurements)")
    p.add_argument("--runs", default="%", help="SQL LIKE pattern of run ids, when an arm has a seed twice")
    p.add_argument("--title")
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    try:
        with duckdb.connect(os.path.expanduser(a.db), read_only=True) as con:
            draw(con, a.experiment, a.measure, a.every, os.path.expanduser(a.out), a.kind, a.arm, a.runs, a.title)
    except (ChartError, duckdb.Error) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
