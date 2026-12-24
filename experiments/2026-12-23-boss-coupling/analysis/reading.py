"""Puts what was looked at after the games into results.md: the section "Reading the result" and a note under "Practice". Every number is from results.json,
training-games.csv and boss-practice's training-games.csv, whose stored runs and starting agents played the same 1,052 late places (both experiments draw them from the
same start points with the same seeds; `check_as_before` compares the two draws). Run it after `--stage grade`, which writes results.md anew.

    python3 analysis/reading.py [<the training's state folder> <the start points' folder>]

The folders aren't in the repo. With them the practice games are matched to the test games and the presses are counted by eighth of the run, into results.json,
`training.reading`; without them those numbers are read from there."""

import csv
import json
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
OLD = os.path.join(HERE, "..", "2026-12-22-boss-practice", "training-games.csv")
AGENTS = (("1", "C-seed1"), ("2", "LR-seed1"))
ARMS = ("whole", "bomb", "both")
OLD_NAME = {"start": lambda p, a: "unchanged-" + a, "neither": lambda p, a: "later+pull-pair" + p}
SHIFTED = "15 and 18"
"""Steps that the starting agents keep a bomb once lowered to 5% presses (plan.md, "The bomb arms' own bars")."""


def rows(path, kind):
    with open(path, encoding="utf-8") as f:
        return [g for g in csv.DictReader(f) if g["kind"] == kind]


def by_run(games):
    out = {}
    for g in games:
        out.setdefault(g["run"], {})[g["place"], g["seed"]] = g
    return out


def compare(pairs, of, win, tries=4000):
    """The difference in ``of`` a game over [(a's games, b's)] on the same places, with its 95%, drawing the wins that the places are from anew; the pairs count alike."""
    r, sums = random.Random(0), []
    for a, b in pairs:
        if a.keys() != b.keys():
            raise SystemExit("two agents didn't play the same places")
        d = {}
        for k in a:
            d.setdefault(win[k], []).append(of(a[k]) - of(b[k]))
        sums.append({w: (sum(x), len(x)) for w, x in d.items()})
    wins = sorted(sums[0])
    mean = lambda ws: statistics.fmean(sum(s[w][0] for w in ws) / sum(s[w][1] for w in ws) for s in sums)  # noqa: E731
    each = sorted(mean(r.choices(wins, k=len(wins))) for _ in range(tries))
    return mean(wins), each[int(0.025 * tries)], each[int(0.975 * tries)]


def read(state, starts, late, win):
    """{run: {"presses": its bomb presses by eighth, "near", "killed", "expected"}}: the last quarter's practice games begun 10 to 40 s before the clear from where test games
    also began (the same win, the same 5 s), their kills, and those that the run's own test games would give there."""
    with open(os.path.join(starts, "starts.json"), encoding="utf-8") as f:
        points = [p for p in json.load(f)["points"] if p["place"] is None]
    far, wins, out = {p["file"]: p["before_clear"] for p in points}, sorted({p["recording"] for p in points}), {}
    lines = lambda run, name: [json.loads(x) for x in open(os.path.join(state, "runs", run, name), encoding="utf-8")]  # noqa: E731, SIM115
    for run in ("%s-pair%s" % (a, p) for a in ARMS for p, _ in AGENTS):
        curve, rate = lines(run, "curve.jsonl"), {}
        last = curve[-1]["global_step"]
        for k, g in late[run].items():
            rate.setdefault((win[k], int(far[g["start"]] // 5)), []).append(g["how"] == "killed")
        got = [0, 0, 0.0]
        for e in lines(run, "episodes.jsonl"):
            t = e["terms"]
            if t["late"] and 100 <= t["late_ds"] <= 400 and e["global_step"] > 0.75 * last:
                same = rate.get((wins[t["late_win"] - 1], t["late_ds"] // 50))
                if same:
                    got = [got[0] + 1, got[1] + t["first_kill"], got[2] + statistics.fmean(same)]
        out[run] = {"presses": [statistics.fmean(x["bomb_share"] for x in curve if k * last / 8 < x["global_step"] <= (k + 1) * last / 8) for k in range(8)], "near": got[0], "killed": got[1], "expected": got[2]}
    return out


def main(*folders):
    now, path = os.path.join(HERE, "training-games.csv"), os.path.join(HERE, "results.json")
    late, reach = {**by_run(rows(OLD, "fixed")), **by_run(rows(now, "fixed"))}, by_run(rows(now, "reach"))
    win = {k: g["start"].rsplit("-f", 1)[0] for r in (late["whole-pair1"], reach["whole-pair1"]) for k, g in r.items()}
    with open(path, encoding="utf-8") as f:
        results = json.load(f)
    if folders:
        results["training"]["reading"] = read(*folders, late, win)
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(results, indent=1) + "\n")
    seen, bombs = results["training"]["reading"], {n: r["bombs"] for n, r in results["training"]["runs"].items()}

    killed, waited = (lambda g: g["how"] == "killed"), (lambda g: g["how"] == "outlasted")
    cleared = lambda g: killed(g) or waited(g)  # noqa: E731
    two = lambda name, of: " and ".join(str(sum(map(of, late[name(p, a)].values()))) for p, a in AGENTS)  # noqa: E731
    new = lambda arm: lambda p, a: "%s-pair%s" % (arm, p)  # noqa: E731
    say = lambda d, x=100: "%+.1f (%+.1f to %+.1f)" % tuple(x * v for v in d)  # noqa: E731
    at_end = lambda arm, kind, of: say(compare([(late[new(arm)(p, a)], late[OLD_NAME[kind](p, a)]) for p, a in AGENTS], of, win))  # noqa: E731
    middle = lambda arm, kind, of, x=100: say(compare([(reach[new(arm)(p, a)], reach["%s-%s" % (kind, a)]) for p, a in AGENTS], of, win), x)  # noqa: E731
    got, secs = (lambda g: int(g["last_form"])), (lambda g: float(g["boss_seconds"]))
    how = [g["how"] for r in reach.values() for g in r.values()]
    if set(how) != {"lost"}:
        raise SystemExit("a game from the middle wasn't lost: the text below doesn't hold")
    share = lambda n: 100 * bombs[n]["pressed"] / bombs[n]["steps"]  # noqa: E731
    keep = lambda n: "%d for %.1f" % (bombs[n]["kept"], bombs[n]["by_chance"])  # noqa: E731
    L = ["## Reading the result", "", "Looked at after the games. The verdicts come from the plan's rules, not from here. Differences are in points on the same places, both agents together, with 95% ranges for luck in the games over these ten wins. **Each arm has one run per agent, so luck in training is in none of the ranges.**", ""]
    L += ["- **No arm gets further into the fight: no gain, and if anything a small loss.** Change in reach against the stored runs: " + ", ".join("`%s` %s" % (a, middle(a, "neither", got)) for a in ARMS) + ". Against the starting agents: " + ", ".join("`%s` %s" % (a, middle(a, "start", got)) for a in ARMS) + ". The bar was +6 against both. In these games the fight is also a little shorter than the stored runs', in seconds: " + ", ".join("`%s` %s" % (a, middle(a, "neither", secs, 1)) for a in ARMS) + "."]
    L += ["- **Nobody survives from the middle.** All %d games from 70 to 100 s before the clear, of all ten agents, were lost. None even outlasted the boss." % len(how)]
    L += ["- **`whole` kills more in the late games, but mostly where the stored runs outlast the boss.** That wasn't a bar, and it was picked out afterwards. Against the starting agents it does clear more often.", ""]
    L += ["| Late games, of 1,052 | Killed (C, LR) | Outlasted (C, LR) |", "|---|---|---|"]
    L += ["| %s | %s | %s |" % (label, two(name, killed), two(name, waited)) for label, name in (("Starting agents", OLD_NAME["start"]), ("Stored runs", OLD_NAME["neither"]), *(("`%s`" % a, new(a)) for a in ARMS))]
    L += ["", "| Difference | Killed | Outlasted | Killed or outlasted |", "|---|---|---|---|"]
    L += ["| `%s` against the %s | %s | %s | %s |" % (a, label, *(at_end(a, kind, of) for of in (killed, waited, cleared))) for a, kind, label in (("whole", "neither", "stored runs"), ("whole", "start", "starting agents"), ("bomb", "neither", "stored runs"), ("both", "neither", "stored runs"))]
    L += ["", "- **`bomb` outlasts the boss more often instead of killing it.** Its missing kills are about matched by games in which it outlasts the boss, and outlasting still earns the bonus in this test. `both` simply loses more often."]
    L += ["- **In three of the four runs the bomb presses rise again.** `bomb-pair1` and `both-pair1` tripled, and `bomb-pair1` was still climbing at the end. Only `bomb-pair2` stays near 5%. By eighth of the run, in %: " + "; ".join("`%s` %s" % (n, ", ".join("%.1f" % (100 * x) for x in seen[n]["presses"])) for n in ("bomb-pair1", "bomb-pair2", "both-pair1", "both-pair2")) + ". The change kept them under 25%% up to 2M steps; for longer nothing is known. `whole`, with the bonus and the pull on the bomb, presses on %.0f%% and %.0f%% of steps in the games from the middle. Which of the change's three parts matters can't be told." % (share("whole-pair1"), share("whole-pair2"))]
    L += ["- **Nothing shows that the agents save bombs.** Median steps that a usable bomb is kept, and what random presses at the same rate would give: " + "; ".join("`%s` %s" % (n, keep(n)) for n in ("bomb-pair1", "bomb-pair2", "both-pair1", "both-pair2")) + ". `both-pair2` keeps one longer than chance, but so do the starting agents when they are merely lowered to 5%% presses, without any training: %s steps for 13. All four are below the bar of 25." % SHIFTED]
    L += ["- **An opinion on the plan's option to train on to 4M steps: not worth it.** Reach rose in no arm."]
    matched = lambda arms: tuple(sum(seen["%s-pair%s" % (a, p)][k] for a in arms for p, _ in AGENTS) for k in ("killed", "expected"))  # noqa: E731
    b = [seen["bomb-pair" + p] for p, _ in AGENTS]
    note = ("**The last column can't be compared over time or between arms where windows move, as in `bomb`.** A window moves back once its win is mastered, so late in the run the games begun 10 to 25 s before the clear come almost only from wins that no agent finishes. "
            "Matched to each run's own late test games (the same win, the same 5 s), the last quarter's games should have given `bomb` %.0f and %.0f kills. They gave %d of %d and %d of %d: a little fewer, not a collapse. For `whole` and `both` together it is %d kills where %.0f were expected."
            % (b[0]["expected"], b[1]["expected"], b[0]["killed"], b[0]["near"], b[1]["killed"], b[1]["near"], *matched(("whole", "both"))))
    path = os.path.join(HERE, "results.md")
    with open(path, encoding="utf-8") as f:
        md = f.read()
    for begin, end, text in (("## Reading the result", "## Verdicts", "\n".join(L)), (note[:40], "## The bomb while training", note)):
        if begin in md:
            i = md.index(begin)
            md = md[:i] + md[md.index(end, i) :]
        if md.count("\n" + end) != 1:
            raise SystemExit("results.md has no single %r" % end)
        md = md.replace("\n" + end, "\n%s\n\n%s" % (text, end))
    with open(path, "w", encoding="utf-8") as f:
        f.write(md)
    print("\n".join(L) + "\n\n" + note)


if __name__ == "__main__":
    main(*sys.argv[1:3])
