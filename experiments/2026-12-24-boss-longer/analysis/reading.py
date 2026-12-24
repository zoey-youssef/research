"""Puts what was looked at after the games into results.md, as the section "Reading the result". Every number is from results.json and training-games.csv here, from
2026-12-23-boss-coupling's training-games.csv (the starting agents' reach games, the 2M snapshots' late games) and 2026-12-22-boss-practice's (the starting agents' late
games): the same places and seeds. The games without bombs are in no-bomb-games.csv. It also corrects what `src/` writes as fixed text: the deviations, where the games are, and when
they were played. Run it after `--stage grade`, which writes results.md anew.

    python3 analysis/reading.py [<look.json> <folder of the games without bombs>...]

The arguments aren't in the repo: the answer to the check at 4M, and one folder of games per agent whose bomb was taken away. With them the games go
into no-bomb-games.csv, and the answer and the games' counts into results.json, `training.reading`; without them all is read from there."""

import csv
import importlib.util
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
COUPLING, PRACTICE = (os.path.join(HERE, "..", n) for n in ("2026-12-23-boss-coupling", "2026-12-22-boss-practice"))
AGENTS = (("1", "C-seed1"), ("2", "LR-seed1"))
MARKS = ("2M", "3M", "4M", "5M", "6M")
CSV, BARE = "training-games.csv", "no-bomb-games.csv"
FIXED = (
    ("- If two runs don't fit in memory together, they go on one after the other.", "- The check at 4M wasn't answered while the runs trained, so `whole-pair2` went on to the end instead of stopping. Why, and what the check would have said: \"Reading the result\".\n- Not in the plan: games without bombs, 300 for each 6M agent and each starting agent, looked at after the training. They decide nothing (\"Reading the result\")."),
    ("Every game is in [%s](%s)." % (CSV, CSV), "Every game that the plan asks for is in [%s](%s), the ones without bombs in [%s](%s)." % (CSV, CSV, BARE, BARE)),
    ("(the Mac; those that were played while the training went on aren't in its wall clock)", "(the Mac; all of them were played after the training had ended)"),
)
"""What `src/` writes as fixed text, and what holds."""
COLUMNS = ("agent", "place", "seed", "last_form", "boss_seconds", "boss_presses")


def coupling():
    """boss-coupling's reading.py, for its comparison on the same places."""
    spec = importlib.util.spec_from_file_location("coupling_reading", os.path.join(COUPLING, "analysis", "reading.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def write_bare(path, folders):
    """The games without bombs, one row each."""
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        for folder in folders:
            for name in sorted(os.listdir(folder)):
                with open(os.path.join(folder, name), encoding="utf-8") as h:
                    g = json.load(h)
                w.writerow([os.path.basename(os.path.normpath(folder)), name[: name.rindex("-")], g["seed"], int(g["last_form"]), g["boss_seconds"], g["boss_presses"]])


def without_bombs(path, places=None):
    """{agent: its counts} from the file. ``places``: None, or those that every agent must have played."""
    by = {}
    with open(path, encoding="utf-8") as f:
        for g in csv.DictReader(f):
            by.setdefault(g["agent"], {})[g["place"], g["seed"]] = g
    for n, g in by.items():
        if any(int(x["boss_presses"]) for x in g.values()) or places is not None and g.keys() != places:
            raise SystemExit("%s: a bomb was pressed, or other places were played" % n)
    return {n: {"games": len(g), "reached": sum(int(x["last_form"]) for x in g.values()), "median_s": statistics.median(float(x["boss_seconds"]) for x in g.values())} for n, g in by.items()}


def replaced(md, old, new):
    """``md`` with ``old`` replaced once, also where an earlier run of this script did it."""
    if new in md:
        return md
    if md.count(old) != 1:
        raise SystemExit("results.md has no single %r" % old)
    return md.replace(old, new)


def main(*args):
    sys.dont_write_bytecode = True
    C, path = coupling(), os.path.join(HERE, "results.json")
    with open(path, encoding="utf-8") as f:
        results = json.load(f)
    if args:
        with open(args[0], encoding="utf-8") as f:
            look = json.load(f)
        write_bare(os.path.join(HERE, BARE), args[1:])
        results["training"]["reading"] = {"look_at_4M": look, "without_bombs": without_bombs(os.path.join(HERE, BARE))}
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(results, indent=1) + "\n")
    seen, runs, own = results["training"]["reading"], results["training"]["runs"], {}
    with open(os.path.join(HERE, CSV), encoding="utf-8") as f:
        for g in csv.DictReader(f):
            own.setdefault((g["kind"], g["run"], g["mark"]), {})[g["place"], g["seed"]] = g
    reach = {m: {p: own["reach", "whole-pair" + p, m] for p, _ in AGENTS} for m in MARKS}
    late = {"6M": {p: own["fixed", "whole-pair" + p, "6M"] for p, _ in AGENTS}}
    old = {n: C.by_run(C.rows(os.path.join(at, CSV), kind)) for n, at, kind in (("reach", COUPLING, "reach"), ("2M", COUPLING, "fixed"), ("start", PRACTICE, "fixed"))}
    reach["start"] = {p: old["reach"]["start-" + a] for p, a in AGENTS}
    late["start"], late["2M"] = {p: old["start"]["unchanged-" + a] for p, a in AGENTS}, {p: old["2M"]["whole-pair" + p] for p, _ in AGENTS}
    win = {k: g["start"].rsplit("-f", 1)[0] for d in (reach["6M"]["1"], late["6M"]["1"]) for k, g in d.items()}

    got, secs = (lambda g: int(g["last_form"])), (lambda g: float(g["boss_seconds"]))
    killed, waited = (lambda g: g["how"] == "killed"), (lambda g: g["how"] == "outlasted")
    cleared = lambda g: killed(g) or waited(g)  # noqa: E731
    diff = lambda games, than, of, pairs="12", x=100: "%+.1f (%+.1f to %+.1f)" % tuple(x * v for v in C.compare([(games["6M"][p], games[than][p]) for p in pairs], of, win))  # noqa: E731
    count = lambda games, of: " and ".join(str(sum(map(of, games[p].values()))) for p in "12")  # noqa: E731
    path_of = lambda p: ", ".join(str(sum(map(got, reach[m][p].values()))) for m in MARKS)  # noqa: E731
    look, bare = seen["look_at_4M"], without_bombs(os.path.join(HERE, BARE), reach["6M"]["1"].keys())
    if look["reached"] > 52 or runs["whole-pair2"]["done"]["stopped_early"] or runs["whole-pair2"]["early"]:
        raise SystemExit("the check at 4M went another way than the text below says")
    alone_games = {}
    with open(os.path.join(HERE, BARE), encoding="utf-8") as f:
        for g in csv.DictReader(f):
            alone_games.setdefault(g["agent"], {})[g["place"], g["seed"]] = g
    bare_diff = lambda p, a: "%+.1f (%+.1f to %+.1f)" % C.compare([(alone_games["whole-pair%s-6M-nobomb" % p], alone_games["start-%s-nobomb" % a])], secs, win)  # noqa: E731
    full = {p: [x["full_steps"] for x in runs["whole-pair" + p]["practice"]] for p, _ in AGENTS}
    low = lambda p: min(full[p])  # noqa: E731

    L = ["## Reading the result", "", "Looked at after the games. The verdict comes from the plan's rules, not from here. Differences are in points on the same places, with 95% ranges for luck in the games over the ten wins. **There is one run per agent, so luck in training is in none of the ranges.**", ""]
    L += ["- **The check at 4M wasn't answered while the runs trained, so it stopped nothing. It would have stopped `whole-pair2`:** its 4M snapshot reached the last form in %d of %d games, and more than 52 were needed. The cause was a mistake in the script that looked for new snapshots on TheaterPC. It joined two `if exist ... else ...` commands with `&`, and Windows' command line counts everything after the first `else` as part of it. With the first file there, the second was never looked at, so the script never reported a snapshot. The games were played after the training had ended. By the plan a stopped run counts as failed. `whole-pair2` also fails at 6M, so the verdict is the same either way. Its numbers at 5M and 6M exist only because the answer never came." % (look["reached"], look["games"])]
    L += ["- **Reach goes up and down without a trend.** At 2M, 3M, 4M, 5M and 6M, of 300: `whole-pair1` %s; `whole-pair2` %s. The agents end on opposite sides: against its starting agent `whole-pair1` is at %s and `whole-pair2` at %s, both together at %s. Against 2M, both together: %s. The last snapshot of `whole-pair2` is its best, but one snapshot after such swings doesn't show a rise." % (path_of("1"), path_of("2"), diff(reach, "start", got, "1"), diff(reach, "start", got, "2"), diff(reach, "start", got), diff(reach, "2M", got))]
    L += ["- **Only `whole-pair2` lasts longer in the fight from the middle,** in seconds against the starting agents: `whole-pair1` %s, `whole-pair2` %s. That wasn't a bar." % (diff(reach, "start", secs, "1", 1), diff(reach, "start", secs, "2", 1))]
    L += ["- **In the late games both agents kill the boss less often than at 2M, and outlast it more often.** Outlasting makes up for only part of the lost kills.", ""]
    L += ["| Late games, of 1,052 (C, LR) | Killed | Outlasted | Killed or outlasted |", "|---|---|---|---|"]
    L += ["| %s | %s | %s | %s |" % (label, *(count(late[k], of) for of in (killed, waited, cleared))) for label, k in (("Starting agents", "start"), ("At 2M", "2M"), ("At 6M", "6M"))]
    L += ["| 6M against %s, both | %s |" % (label, " | ".join(diff(late, k, of) for of in (killed, waited, cleared))) for label, k in (("the starting agents", "start"), ("2M", "2M"))]
    L += ["", "- **Full training games did get shorter and then longer again,** as in the earlier runs that this test was built on. `whole-pair1` went from %.0f steps in the first 0.5M to %.0f at its shortest and %.0f in the last, `whole-pair2` from %.0f to %.0f and %.0f. So the length of full games came back, fully for one and partly for the other, without both agents getting further into the boss fight." % (full["1"][0], low("1"), full["1"][-1], full["2"][0], low("2"), full["2"][-1])]
    alone = lambda n: "%d of %d, %.1f s" % (bare[n]["reached"], bare[n]["games"], bare[n]["median_s"])  # noqa: E731
    L += ["- **Without bombs no agent reaches the last form, before or after the training.** This was asked for after the training and isn't in the plan. The scores of all actions with the bomb were lowered by 1000, so that it was never pressed, and the same 300 places were played once (`C-seed1` for the boss-imitation test, before this one ended). Games that reach the last form, and the median fight:", ""]
    L += ["| Without bombs | Starting agent | At 6M |", "|---|---|---|"]
    L += ["| `whole-pair%s` (%s) | %s | %s |" % (p, a, alone("start-%s-nobomb" % a), alone("whole-pair%s-6M-nobomb" % p)) for p, a in AGENTS]
    L += ["", "  With bombs the 6M agents' median fights last %.1f and %.1f s. Against its starting agent, both without bombs, the fight changes by %s s on average for `whole-pair1` and %s s for `whole-pair2`. So `whole-pair2` stays alive a little longer without bombs too, which the longer training may have taught it, and `whole-pair1` doesn't. With one run per agent that isn't settled. The agents were trained with bombs, and one that had learned without them could do better. The games are in [%s](%s); the script that played them isn't in the repo." % (*(statistics.median(map(secs, reach["6M"][p].values())) for p in "12"), *(bare_diff(p, a) for p, a in AGENTS), BARE, BARE)]
    text, path = "\n".join(L), os.path.join(HERE, "results.md")
    with open(path, encoding="utf-8") as f:
        md = f.read()
    begin, end = "## Reading the result", "## Verdicts"
    if begin in md:
        md = md[: md.index(begin)] + md[md.index(end) :]
    if md.count("\n" + end) != 1:
        raise SystemExit("results.md has no single %r" % end)
    md = md.replace("\n" + end, "\n%s\n\n%s" % (text, end))
    for was, now in FIXED:
        md = replaced(md, was, now)
    with open(path, "w", encoding="utf-8") as f:
        f.write(md)
    print(text)


if __name__ == "__main__":
    main(*sys.argv[1:])
