"""Puts the sections "Reading the result" and "The aim at the boss" into results.md, with every number from results.json and aim.py's output, and the aim's numbers into results.json (`training.aim`).

    python3 analysis/reading.py <aim.py's output, one line of JSON per run>

Run it after `--stage grade`, which writes results.md anew. It changes no other section. aim.py's output comes from the Mac's folder of fixed
games, runs/<id>/skill, which keeps 40 recordings per player."""

import csv
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))


def beta_interval(a, b, seed=0, tries=20_000):
    """95% of the difference of two shares, in points; a, b: (kills, games)."""
    import random

    r = random.Random(seed)
    d = sorted(r.betavariate(a[0] + 0.5, a[1] - a[0] + 0.5) - r.betavariate(b[0] + 0.5, b[1] - b[0] + 0.5) for _ in range(tries))
    return 100 * (a[0] / a[1] - b[0] / b[1]), 100 * d[int(0.025 * tries)], 100 * d[int(0.975 * tries)]


def main():
    path = os.path.join(HERE, "results.md")
    with open(os.path.join(HERE, "results.json"), encoding="utf-8") as f:
        raw = f.read()
    res, end = json.loads(raw), raw[len(raw.rstrip()):]
    t = res["training"]
    with open(sys.argv[1], encoding="utf-8") as f:
        aim = [json.loads(x) for x in f if x.startswith("{")]
    with open(path, encoding="utf-8") as f:
        text = f.read()
    runs, sure = t["runs"], t["how_sure"]["runs"]
    of = lambda arm: [n for n in runs if runs[n]["arm"] == arm]  # noqa: E731
    pull, kill, later = of("later+pull"), of("later+kill"), of("later")
    parts = [[sum(sure[n]["parts"][i][k] for n in pull) for k in ("killed", "games")] for i in range(5)]
    early, late = ([sum(p[k] for p in some) for k in (0, 1)] for some in (parts[:2], parts[2:]))
    mine, theirs = [sum(p[k] for p in parts) for k in (0, 1)], [sum(runs[n]["window"][k] for n in pull) for k in ("killed", "games")]
    gap = beta_interval(mine, theirs)
    left = lambda names: " and ".join("%d" % runs[n]["fixed"]["outlasted"] for n in names)  # noqa: E731
    full = [sum(r["final_ended"]["killed"] for r in runs.values()), sum(r["final"]["games"] for r in runs.values())]
    above = lambda names: " and ".join("%.1f" % sum(sure[n]["gap"].values()) for n in names)  # noqa: E731
    wins = lambda names: " and ".join("%d" % runs[n]["fixed"]["killed"] for n in names)  # noqa: E731
    none, at = "%d and %d" % tuple(t["unchanged"][a]["killed"] for a in ("untrained-2", "untrained-3")), t["how_sure"]["same_places"]
    start = "; ".join("`%s` %+.1f to %+.1f" % (n, *(100 * x for x in sure[n]["to_start"])) for n in pull)
    lines = [
        "## Reading the result", "",
        "- **Only the hold keeps the kills, and it does so with both starting agents.** Why the others lose them isn't settled. Forgetting alone would bring an agent down to an untrained network, %s kills. `later` ends at %s and `later+kill` at %s. They also outlast the boss far more: `later` in %s fixed games, `later+kill` in %s, their starting agents in %s. So they learned something that works against the kill. The hold stops that as well as forgetting." % (none, wins(later), wins(kill), left(later), left(kill), " and ".join("%d" % t["unchanged"][a]["outlasted"] for a in ("C-seed1", "LR-seed1"))),
        "- **Kept, not gained.** Neither `later+pull` run differs clearly from its starting agent (95%% of the difference, in kills per 100 games: %s). In full games no run killed the boss: %d of %d." % (start, *full),
        "- **A hint that the skill still falls once the hold is gone.** The held runs killed in %d of %d practice games from 1.5M to 1.7M steps and in %d of %d after that. It isn't harder places: at the same win and level %.1f kills would be expected after 1.7M steps, and %d came (chance %.3f). But that cut was chosen after seeing the counts. At 1.75M and 1.8M the chance is %.3f and %.3f, at 1.6M and 1.9M %.2f and %.2f, and it is two runs. Over the whole time they killed in %.1f%%, their unchanged agents in the same windows in %.1f%% (difference %.1f points, 95%% %.1f to %.1f). The fixed games judge only the first 0.5M steps without the hold." % (*early, *late, at[1]["expected"], at[1]["killed"], at[1]["p"], at[2]["p"], at[3]["p"], at[0]["p"], at[4]["p"], 100 * mine[0] / mine[1], 100 * theirs[0] / theirs[1], *gap),
        "- **Waiting goes on without the stage bonus, and distance pays for it.** `later+kill` gets no bonus for outlasting the boss, and still outlasts it more often than `later`. Outlasting paid it %s more than losing, and %s of that is the distance after the clear. The game over comes in both endings, only later, so it isn't what pays. With the bonus, `later` got %s more. Two runs each can't show that taking the bonus away made the waiting worse." % (above(kill), " and ".join("%.1f" % sure[n]["gap"]["scroll"] for n in kill), above(later)),
        "- **One alarm, harmless.** In one practice game of `later+pull-pair1` the agent killed the first boss, cleared the stage with 3 ships and gained 10,000 points in stage 2 with no boss up. This arm isn't paid by points. What gave them wasn't looked up.",
        "",
    ]
    with open(os.path.join(HERE, "training-games.csv"), encoding="utf-8", newline="") as f:
        fights = [float(g["boss_seconds"]) for g in csv.DictReader(f) if g["kind"] == "final"]
    share = {a["agent"]: a["shots_from_under"] for a in aim}
    show = lambda x: "-" if x is None else "%.0f%%" % (100 * x)  # noqa: E731
    lines.insert(-1, "- **No full game got to the boss's last form.** The longest of the %d fights lasted %.0f s, half of them less than %.0f s, and the form was recognised in none of them. The fixed games begin %.0f to %.0f s before the stage clear, so they test a part of the fight that full games don't reach. A pass says nothing about getting there." % (len(fights), max(fights), statistics.median(fights), *t["how_sure"]["fixed_from"]))
    lines.insert(-1, "- **The aim agrees with the grades.** `later+pull` fires %s of its shots from under the boss's last form, its starting agents %s, the untrained networks %s, `later` %s and `later+kill` %s." % tuple(" and ".join(show(share[n]) for n in names) for names in (pull, ["unchanged-" + runs[n]["agent"] for n in pull], ["unchanged-untrained-2", "unchanged-untrained-3"], later, kill)))
    lines2 = [
        "## The aim at the boss", "",
        "The boss's last form in the fixed games: how often the ship is under it, and how many of its shots are fired from there. From the 40 recorded fixed games per player, on every fifth step where `analysis/aim.py` recognised the form. It misses many steps where the form is up. The picture it compares with is a piece of the game's graphics, so it isn't in the repo, and this table can't be made again from the repo alone. The numbers are also in results.json, `training.aim`. The plan meant the full games, but the form was recognised in none of their %d recordings. The replay is right: in the 24 full games compared, it gave the score and the number of steps that TheaterPC had stored." % len(fights), "",
        "| Player | Games | Steps with the form | Under it | Shots fired from under it |", "|---|---|---|---|---|",
        *("| `%s` | %d | %d | %s | %s |" % (a["agent"], a["games"], a["steps"], show(a["under"]), show(a["shots_from_under"])) for a in aim), "",
    ]
    for heading, new in (("## Verdicts", lines), ("## Is the reward being cheated?", lines2)):
        text = re.sub(r"\n%s\n.*?(?=\n## )" % re.escape(new[0]), "", text, flags=re.S)
        if text.count("\n" + heading + "\n") != 1:
            sys.exit("%s: %r isn't there once" % (path, heading))
        text = text.replace("\n" + heading + "\n", "\n" + "\n".join(new) + "\n" + heading + "\n")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    t["aim"] = {a["agent"]: {k: v for k, v in a.items() if k != "agent"} for a in aim}
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(res, f, indent=1)
        f.write(end)
    print("\n".join(lines + lines2))


main()
