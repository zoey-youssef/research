"""Puts the section "Reading the result" into results.md, with every number from results.json, training-games.csv and boss-practice's training-games.csv (the same 1,052
late places for its two stored runs and the starting agents). Run it after `--stage grade`, which writes results.md anew.

    python3 analysis/reading.py

Everything here was looked at after the games; plan.md's rules are in the other sections."""

import csv
import json
import os
import random
import statistics

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
OLD = os.path.join(HERE, "..", "2026-12-22-boss-practice", "training-games.csv")
AGENTS = (("1", "C-seed1"), ("2", "LR-seed1"))


def rows(path, kind):
    with open(path, encoding="utf-8") as f:
        return [g for g in csv.DictReader(f) if g["kind"] == kind]


def by_run(games, of):
    out = {}
    for g in games:
        out.setdefault(g["run"], {})[g["place"], g["seed"]] = of(g)
    return out


def paired(pairs, tries=4000, seed=0):
    """(difference in points, its 95%) of [(a's places, b's)], drawing places anew; the pairs count alike."""
    r = random.Random(seed)
    diffs = []
    for a, b in pairs:
        if a.keys() != b.keys():
            raise SystemExit("two agents didn't play the same places")
        diffs.append([a[k] - b[k] for k in a])
    each = sorted(statistics.fmean(statistics.fmean(r.choices(d, k=len(d))) for d in diffs) for _ in range(tries))
    return tuple(100 * x for x in (statistics.fmean(map(statistics.fmean, diffs)), each[int(0.025 * tries)], each[int(0.975 * tries)]))


def main():
    now = os.path.join(HERE, "training-games.csv")
    late = {**by_run(rows(OLD, "fixed"), lambda g: int(g["how"] == "killed")), **by_run(rows(now, "fixed"), lambda g: int(g["how"] == "killed"))}
    reach = by_run(rows(now, "reach"), lambda g: int(g["last_form"]))
    old = {"start": lambda p, a: "unchanged-" + a, "neither": lambda p, a: "later+pull-pair" + p}
    say = lambda d: "%+.1f points, 95%% %+.1f to %+.1f" % d  # noqa: E731
    kills = lambda arm: " and ".join(str(sum(late["%s-pair%s" % (arm, p)].values())) for p, _ in AGENTS)  # noqa: E731
    was = lambda kind: " and ".join(str(sum(late[old[kind](p, a)].values())) for p, a in AGENTS)  # noqa: E731
    reached = {arm: paired([(reach["%s-pair%s" % (arm, p)], reach["neither-" + a]) for p, a in AGENTS]) for arm in ("whole", "bomb", "both")}
    for arm in reached:
        if len(late["%s-pair1" % arm]) != 1052:
            raise SystemExit("late games are missing")
    more = {k: paired([(late["whole-pair" + p], late[old[k](p, a)]) for p, a in AGENTS]) for k in old}
    less = paired([(late["both-pair" + p], late["whole-pair" + p]) for p, _ in AGENTS])
    how = [g["how"] for g in rows(now, "reach")]
    with open(os.path.join(HERE, "results.json"), encoding="utf-8") as f:
        metrics = json.load(f)["metrics"]
    share = lambda n: 100 * metrics["bomb_share[%s]" % n]["value"]  # noqa: E731
    L = ["## Reading the result", "", "Looked at after the games. The rules' answers are above and below.", ""]
    L += ["- **No arm gets further into the fight.** Against the stored runs the reach changed by %s for `whole`; %s for `bomb`; %s for `both`. The bar was 6 points above both the stored run and the starting agent." % tuple(say(reached[a]) for a in ("whole", "bomb", "both"))]
    L += ["- **Nobody wins from the middle.** None of the %d games from 70 to 100 s before the clear, of all ten agents, ended with a kill." % len(how) if "killed" not in how else "- **%d of the %d games from the middle ended with a kill.**" % (how.count("killed"), len(how))]
    L += ["- **`whole` finishes better, which wasn't a bar.** It killed in %s of the 1,052 late games, the stored runs in %s, the starting agents in %s. On the same places that is %s against the stored runs, and %s against the starting agents. The ranges cover luck in the games, not luck between training runs, and this was picked out afterwards." % (kills("whole"), was("neither"), was("start"), say(more["neither"]), say(more["start"]))]
    L += ["- **With the bomb change on top, late kills were fewer.** `both` killed in %s: %s against `whole`. Again without the luck between training runs." % (kills("both"), say(less))]
    L += ["- **Without the bonus and the pull the presses stay low, but nothing shows that the agents save bombs.** They end at %.0f%%, %.0f%%, %.0f%% and %.0f%% of steps (`bomb`, then `both`), after a start at about 5%%. `whole`, which keeps both, stays at %.0f%% and %.0f%%. A usable bomb is kept about as long as random presses at the same rate would keep it. Which of the change's three parts holds the presses down can't be told." % (*(share(n) for n in ("bomb-pair1", "bomb-pair2", "both-pair1", "both-pair2")), share("whole-pair1"), share("whole-pair2"))]
    text = "\n".join(L)
    path = os.path.join(HERE, "results.md")
    with open(path, encoding="utf-8") as f:
        md = f.read()
    if "## Reading the result" in md:
        i = md.index("## Reading the result")
        md = md[:i] + md[md.index("## Verdicts") :]
    md = md.replace("## Verdicts", text + "\n\n## Verdicts", 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(md)
    print(text)


if __name__ == "__main__":
    main()
