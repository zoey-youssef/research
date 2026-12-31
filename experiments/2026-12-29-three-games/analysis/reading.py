"""Writes ../results.json and ../results.md from games.csv, lost.csv, played.json, curves.json and facts.json here, and from the games of the older runs in their own folders. Standard library only: python3 analysis/reading.py.
The rules are the plan's, in ../src/boss/marks.py."""

import csv
import datetime
import json
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(HERE, "src"))
from boss import marks  # noqa: E402

GAMES, AGENTS, LAST, DRAWS = ("gunbird", "gunhed", "batsugunsp"), (1, 2), ("19M", "19.5M", "20M"), 4000
FPS = {"gunbird": 59.29, "gunhed": 59.82, "batsugunsp": marks.shared.FPS["batsugunsp"]}
FAR = {"gunbird": ("past_stage_1", "clears"), "gunhed": ("reached_mini_boss", "minis_reached"), "batsugunsp": ("past_stage_1", "clears")}
COUNTS = {"gunbird": (("reached_boss", "bosses_reached"),), "gunhed": (("reached_mini_boss", "minis_reached"), ("past_mini_boss", "minis_passed")), "batsugunsp": (("reached_boss", "bosses_reached"),)}
ALONE = {"gunbird": (2.02, 1.90), "gunhed": (1.43, 1.47), "batsugunsp": (2.52, 2.48)}
"""The agents that learned one game alone, without teachers, at 20M frames: from plan.md, "Every game, against our agents that learned it alone"."""


def load(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return json.load(f)


def rows(*path):
    with open(os.path.join(*path), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def numbers(r):
    return {k: float(v) for k, v in r.items() if k not in ("game", "who", "run", "mark") and v != ""}


def hundred(xs, what):
    if [r["seed"] for r in xs] != list(range(1000, 1100)):
        raise SystemExit("%s: not the 100 starts" % (what,))
    return xs


def table():
    """{(game, who, mark): [a game]}: this run's agents, their teachers (80M frames of one game) and the two-game pair at 20M, all on the same 100 starts."""
    t, older = {}, os.path.dirname(HERE)
    for r in rows(HERE, "analysis", "games.csv"):
        t.setdefault((r["game"], r["who"], r["mark"]), []).append(numbers(r))
    for r in rows(older, "2026-12-28-two-games-pull-stays", "analysis", "games.csv"):
        if r["mark"] == "20M":
            t.setdefault((r["game"], "two games %s" % r["run"][-1], "20M"), []).append(numbers(r))
    for g, name, far in (("gunbird", "2026-12-26-power-habit", "past_stage1"), ("gunhed", "2026-12-27-gunhed-longer", "minis_reached")):
        for r in rows(older, name, "analysis", "games.csv"):
            if r["mark"] == "80M" and r["run"].startswith("four-seed"):
                x = numbers(r)
                t.setdefault((g, "teacher %s" % r["run"][-1], "80M"), []).append({**x, FAR[g][1]: x[far]})
    return {k: hundred(x, k) for k, x in t.items()}


def rate(game, xs):
    ships, frames = (("ships_stage1",), "frames_stage1") if game == "gunbird" else (("ships_before", "ships_at", "ships_after"), "frames")
    return sum(r[k] for r in xs for k in ships) / (sum(r[frames] for r in xs) / FPS[game] / 60)


def far(game, xs):
    return sum(r[FAR[game][1]] > 0 for r in xs)


def band(draw):
    xs = sorted(draw() for _ in range(DRAWS))
    return xs[int(.025 * DRAWS)], xs[int(.975 * DRAWS) - 1]


def measure(t, facts):
    rng, m = random.Random(1), {}

    def put(name, value, unit, n, ci=None):
        m[name] = {"value": round(value, 4), "unit": unit, "n": n, **({"ci": {"low": round(ci[0], 4), "high": round(ci[1], 4), "level": .95}} if ci else {})}

    again = lambda x: [x[rng.randrange(len(x))] for _ in x]  # noqa: E731
    for g in GAMES:
        for a in AGENTS:
            for own in ("10M", *LAST):
                x, key = t[g, "agent %d" % a, own], "[%s, agent %d, %s]" % (g, a, own)
                put("ships_per_min" + key, rate(g, x), "lost ships a minute of play", 100, band(lambda: rate(g, again(x))))  # noqa: B023
                for name, unit in (("return", "reward of a game"), ("score", "points a game")):
                    put(name + key, st.mean(r[name] for r in x), unit, 100, band(lambda: st.mean(r[name] for r in again(x))))  # noqa: B023
                for name, k in (*COUNTS[g], ("past_stage_1", "clears"), ("cut_off", "truncated")):
                    put(name + key, sum(r[k] > 0 for r in x), "games", 100)

        def ratio(others, whose=AGENTS, g=g):
            """The pair's (or one agent's) ships over those of the others, all on the same starts, as they were played."""
            def of(at):
                pick = lambda who, own: rate(g, [t[g, who, own][i] for i in at])  # noqa: E731
                return st.mean(pick("agent %d" % a, own) for a in whose for own in LAST) / st.mean(pick(*o) for o in others)
            return of(range(100)), band(lambda: of([rng.randrange(100) for _ in range(100)]))

        if g != "batsugunsp":
            value, ci = ratio([("two games %d" % a, "20M") for a in AGENTS])
            put("three_over_two_games[%s]" % g, value, "share of the two-game pair's ships lost a minute", 2, ci)
        for a in AGENTS:  # agent 1 learned from the teachers with seed 2, agent 2 from those with seed 1
            value, ci = ratio([("teacher %d" % (3 - a), "80M")], (a,))
            put("over_its_teacher[%s, agent %d]" % (g, a), value, "share of its own teacher's ships lost a minute", 1, ci)
    m.update(facts["look"]["metrics"])
    return m


def read(t, facts):
    """The plan's reading, from the games here, by its rules in src/boss/marks.py; the distance and the slope are those of `--stage read`, from the training's logs."""
    there, games = facts["read"]["games"], {}
    for g in GAMES:
        sets = [[t[g, "agent %d" % a, own] for own in LAST] for a in AGENTS]
        ships, reached = [st.mean(rate(g, x) for x in s) for s in sets], [st.mean(far(g, x) for x in s) for s in sets]
        games[g] = {"ships": ships, "far": reached, **marks.of_game(g, ships, None if g == "gunbird" else reached)}
    answer = marks.whole(games)
    return {"answer": answer, "row": marks.row(answer, games, {g: there[g]["slope"]["falling"] for g in GAMES}, {g: there[g]["far"] for g in GAMES}), "games": games}


def where_lost(facts):
    """{game: [for each agent {"lost": n, "way", "boss", "later": the share of its lost ships, of its play and of its practice, and ships a minute there}]}: stage 1 up to its boss (in Gunhed the first mini-boss and all ground around it), that
    boss, and everything after stage 1."""
    lost, played, out = rows(HERE, "analysis", "lost.csv"), load(HERE, "analysis", "played.json"), {}
    part = lambda stage, boss: "later" if int(stage) > 1 else "boss" if boss else "way"  # noqa: E731
    for g in GAMES:
        for a in AGENTS:
            mine = [part(r["stage"], r["at_boss"] == "1") for r in lost if (r["game"], r["agent"]) == (g, str(a))]
            time = dict.fromkeys(("way", "boss", "later"), 0)
            for k, (n, _) in played["%s %d" % (g, a)].items():
                stage, what, _ = k.split()
                time[part(stage, what == "boss")] += n
            p = facts["practice"][g]["agent %d" % a]
            fight = p["frames_mini"] if g == "gunhed" else p["frames_boss"]
            practised = {"later": p["frames"] - p["frames_stage1"], "boss": fight, "way": p["frames_stage1"] - fight}
            out.setdefault(g, []).append({"lost": len(mine), **{k: {"of_lost": mine.count(k) / len(mine), "of_play": time[k] / sum(time.values()), "of_practice": practised[k] / p["frames"], "per_min": mine.count(k) / (time[k] / FPS[g] / 60) if time[k] else None} for k in time}})
    return out


def sum_min(g, a):
    """Minutes that agent ``a`` played ``g`` in the test games at 19M to 20M."""
    return sum(n for n, _ in load(HERE, "analysis", "played.json")["%s %d" % (g, a)].values()) / FPS[g] / 60


def spots(g, a, n=2):
    """The ``n`` stretches of 10 seconds on the way in which agent ``a`` loses most: [(stage, from second, share of its lost ships, games of 300 that get there)]."""
    lost, played = [r for r in rows(HERE, "analysis", "lost.csv") if (r["game"], r["agent"]) == (g, str(a))], load(HERE, "analysis", "played.json")["%s %d" % (g, a)]
    count = {}
    for r in lost:
        if r["at_boss"] == "0":
            key = (int(r["stage"]), int(r["way"]) // 600)
            count[key] = count.get(key, 0) + 1
    best = sorted(count.items(), key=lambda x: -x[1])[:n]
    return [(s, 10 * k, c / len(lost), played["%d way %d" % (s, k)][1]) for (s, k), c in best]


def page(m, f, res, said, places):
    row = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    fmt = lambda x: "%.4g" % x if isinstance(x, float) else str(x)  # noqa: E731
    two = lambda xs, d=2: ", ".join("%.*f" % (d, x) for x in xs)  # noqa: E731
    G, T = said["games"], f["read"]["games"]
    val = lambda k, g, a, own: m["%s[%s, agent %d, %s]" % (k, g, a, own)]["value"]  # noqa: E731
    each = lambda k, g, d=2: "; ".join(two([val(k, g, a, own) for own in ("10M", *LAST)], d) for a in AGENTS)  # noqa: E731
    share = lambda k: "%.0f%% (%.0f to %.0f%%)" % (100 * m[k]["value"], 100 * m[k]["ci"]["low"], 100 * m[k]["ci"]["high"])  # noqa: E731
    t = table()
    of = lambda g, who, mark: ([rate(g, t[g, "%s %d" % (who, a), mark]) for a in AGENTS], [far(g, t[g, "%s %d" % (who, a), mark]) for a in AGENTS])  # noqa: E731
    pair, teach = {g: of(g, "two games", "20M") for g in GAMES[:2]}, {g: of(g, "teacher", "80M") for g in GAMES}
    cross = lambda xs: xs[::-1]  # noqa: E731  agent 1's teacher first, which has seed 2
    names, look, jobs = marks.NAMES, f["look"], {j["what"]: j["minutes"] for j in f["jobs"]}
    train = next(v for k, v in jobs.items() if k.startswith("the training"))
    games_h = sum(v for k, v in jobs.items() if "100 stored" in k or "24 sets" in k) / 60
    before = sum(jobs.values()) - train - 60 * games_h
    over = {(g, a): m["over_its_teacher[%s, agent %d]" % (g, a)]["value"] for g in GAMES for a in AGENTS}
    slope = lambda g: "; ".join("%.2f, %.2f" % x for x in zip(T[g]["slope"]["before"], T[g]["slope"]["after"]))  # noqa: E731
    half = {g: [val("ships_per_min", g, a, "10M") for a in AGENTS] for g in GAMES}
    gain = {g: G[g]["mean"] / st.mean(half[g]) - 1 for g in GAMES}
    fell = {(g, a): G[g]["ships"][a - 1] / half[g][a - 1] - 1 for g in GAMES for a in AGENTS}
    lost = [r for r in rows(HERE, "analysis", "lost.csv") if r["game"] == "gunhed"]
    unmet = [sum(r["agent"] == str(a) and r["boss_met"] == "0" for r in lost) / sum(r["agent"] == str(a) for r in lost) for a in AGENTS]
    # The words below hold for these numbers only: whoever changes the numbers has to read them again.
    assert said["answer"] == marks.YES and said["row"] == 6 and all(G[g]["held"] and not G[g]["costs"] for g in marks.OLD) and all(G[g]["learned"] for g in GAMES)
    assert not any(T[g]["far"] or T[g]["slope"]["falling"] for g in GAMES) and .95 < m["three_over_two_games[gunbird]"]["value"] < 1 < m["three_over_two_games[gunhed]"]["value"] < 1.03
    assert all(1.0 < over["batsugunsp", a] < 1.12 for a in AGENTS) and all(1.0 < over["gunhed", a] < 1.15 for a in AGENTS) and over["gunbird", 1] < 1 < over["gunbird", 2] < 1.1
    assert f["copy"]["reading"] == "between" and all(x["games"] == x["identical"] == 100 for x in f["pc_games"].values()) and not any(f["read"]["paused"].values()) and not sum(x["value"] for k, x in m.items() if k.startswith("cut_off"))
    assert look["passed"] and not any(x["value"] for x in look["metrics"].values()) and not look["older_harness"]["differences"]
    assert max(gain["gunbird"], gain["batsugunsp"]) < -.12 and -.05 < gain["gunhed"] < 0 and fell["gunbird", 2] < -.18 < -.08 < fell["gunbird", 1] < 0 and all(fell["batsugunsp", a] < -.1 for a in AGENTS)
    assert min(unmet) > .5 and set(f["pc_games"]) == set(GAMES) and max(x["later"]["of_practice"] for g in GAMES for x in places[g]) < .115
    B, H, N = places["gunbird"], places["gunhed"], places["batsugunsp"]
    assert all(x["boss"]["of_lost"] > .6 and x["boss"]["of_practice"] > .6 for x in B) and all(x["way"]["of_lost"] > .75 for x in H) and all(x["way"]["of_lost"] > .45 and x["boss"]["of_lost"] > .25 for x in N)
    assert max(x["later"]["of_lost"] for g in GAMES for x in places[g]) < .21 and max(x["boss"]["of_practice"] for x in H) < .03
    pct = lambda xs: ", ".join("%.0f%%" % (100 * x) for x in xs)  # noqa: E731
    label = {"way": "stage 1, on the way", "boss": "stage 1's boss", "later": "after stage 1"}
    lines = [row("**%s**, %s" % (names[g], "the first mini-boss" if g == "gunhed" and k == "boss" else label[k]), pct(x[k]["of_lost"] for x in places[g]), pct(x[k]["of_practice"] for x in places[g]), two([x[k]["per_min"] for x in places[g]], 1)) for g in GAMES for k in ("way", "boss", "later") if any(x[k]["of_play"] for x in places[g])]
    rare = lambda g: sum((x["later"]["of_lost"] + (x["boss"]["of_lost"] if g == "gunhed" else 0)) for x in places[g]) / 2  # noqa: E731
    fast = [x[k]["per_min"] / (x["lost"] / sum_min(g, a)) for g in GAMES for a, x in zip(AGENTS, places[g]) for k in (("later", "boss") if g == "gunhed" else ("later",)) if x[k]["per_min"]]
    ground = lambda g: "; ".join("agent %d %s" % (a, " and ".join("%d to %d s into stage %d (%.0f%%, reached in %d of 300 games)" % (at, at + 10, s, 100 * c, n) for s, at, c, n in spots(g, a))) for a in AGENTS)  # noqa: E731
    L = ["# three-games - can one network learn a third game, Batsugun, without getting worse at the two it could already play?: results", "",
        "**By the plan's marks: yes.** After 20M frames of each game one network plays Gunbird and Gunhed about as well as the network that learned only those two, and Batsugun clearly better than our agents that learned it alone.", "",
        "- **\"Held\" means that no large cost was seen.** A true loss of 15% in both old games would still read \"held\" in both in about one case in four (plan.md).",
        "- **Two agents** give a lead, not a finding.",
        "- **The next step by the plan's table** is row 6: see where ships are lost. A count that was defined after the result finds most of them at places which practice reaches often. By the plan's rule that points to longer training; it doesn't show that longer training would help. Zoey decides.",
        "- **Were they still getting better?** None met the plan's test for \"still falling\": in both agents at least 5% fewer ships lost in training over the last 4M frames than over the 4M before. The 5% is a guess. The test games from 10M on show more, and the games differ:", "",
        row("Ships lost a minute in test games", "10M frames", "19M to 20M", "The pair's change", ""), "|---|---|---|---|---|",
        *[row(names[g], two(half[g]), two(G[g]["ships"]), "%.0f%%" % (100 * gain[g]), how) for g, how in (("gunbird", "mostly agent 2"), ("batsugunsp", "both agents, slowly"), ("gunhed", "level"))], "",
        "So longer training has some support in Batsugun and in Gunbird, there mostly for agent 2, and none in Gunhed.", "",
        "Agents 1 and 2, each the mean of its networks at 19M, 19.5M and 20M frames of each game, 100 test games a network. Fewer ships lost is better.", "",
        row("", "Three games", "Two games", "Alone, without teachers", "The plan asks for", "Reading"), "|---|---|---|---|---|---|",
        *[row("**%s**, ships lost a minute%s" % (names[g], " in stage 1" if g == "gunbird" else ""), "%s, mean **%.2f**" % (two(G[g]["ships"]), G[g]["mean"]), two(pair[g][0]) if g in pair else "", two(ALONE[g]),
            "mean at most %.2f, for \"learned\" %.2f" % (marks.HELD[g], marks.LEARNED[g][0]) if g in marks.OLD else "mean at most %.2f" % marks.LEARNED[g][0], "**held, learned**" if g in marks.OLD else "**learned**") for g in GAMES],
        row("Gunhed, games that reach the first mini-boss", two(G["gunhed"]["far"], 0), two(pair["gunhed"][1], 0), "1, 2", "25 on average", ""),
        row("Batsugun, games past stage 1", two(G["batsugunsp"]["far"], 0), "", "8, 7", "14 on average", ""),
        row("Gunbird, games past stage 1", two(G["gunbird"]["far"], 0), two(pair["gunbird"][1], 0), "", "no mark", ""), "",
        "- **Against the two-game pair, on the same 100 starts:** Gunbird %s of its ships lost a minute, Gunhed %s. The ranges are 95%%, for luck in the test games alone, not for luck between agents." % (share("three_over_two_games[gunbird]"), share("three_over_two_games[gunhed]")),
        "- **\"Learned\" isn't \"plays well\".** In Gunhed a ship that never moves and only shoots loses 1.00 a minute and reaches the mini-boss in 74 of 100 games. Whether these agents park there wasn't measured. In Batsugun the best ship that doesn't look loses 2.75 and never passes stage 1 (plan.md).",
        "- **It says \"with teachers\", not \"because of them\":** there is no three-game run without teachers.",
        "- **Batsugun's comparison is uneven.** The older agents had no teachers, and there is no pair that learned Batsugun alone with them. So all of its lead may come from the teaching, and what sharing a network costs Batsugun isn't known.", "",
        "![Ships lost a minute in training and in the test games, and the distance to the teachers, for the three games](figures/answer.png)", "",
        "Experiment `%s`. Two agents (seeds 1 and 2) learn all three games from nothing, 20M frames of each, with teachers whose pull falls to a quarter and stays. Trained on 2026-12-30 at research `%s`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py)." % (res["experiment"], res["commits"][0]["sha"][:8]), "",
        "## Each network by itself", "", "At 10M, 19M, 19.5M and 20M frames of each game; agent 1 before the semicolon, agent 2 after it:", "", row("", "Ships lost a minute", "Games that get far"), "|---|---|---|",
        *[row("%s (%s)" % (names[g], FAR[g][0].replace("_", " ")), each("ships_per_min", g), each(FAR[g][0], g, 0)) for g in GAMES], "",
        "- **Agent 2 was behind in Gunbird half way** (%.2f at 10M) and has closed part of the gap." % val("ships_per_min", "gunbird", 2, "10M"), "",
        "## Beside the marks", "", "### Distance to the teachers and slope", "",
        row("", "Distance, share of even buttons'", "Far from", "Ships lost a minute in training, 12M to 16M, 16M to 20M; agent 1; agent 2"), "|---|---|---|---|",
        *[row(names[g], two(T[g]["share"]), two(marks.FAR[g]), slope(g)) for g in GAMES], "",
        "- **Not far in any game, and in none still falling:** that would need 5% fewer ships from 16M on, in both agents. Here Gunbird counts in the whole game, as the plan's code reads it; everywhere else on this page it counts in stage 1. In stage 1 the reading is the same.",
        "- **The early look at 10M frames** let both go on; no game was over its mark.", "",
        "### Each agent against its own teachers", "", "For information, no mark reads it. Agent 1 learned from the 80M agents with seed 2, agent 2 from those with seed 1. Same 100 starts, one network a teacher:", "",
        row("", "Their teachers", "Agents 1 and 2", "Agent 1 over its teacher", "Agent 2 over its teacher", "Get far: teachers", "Get far: agents"), "|---|---|---|---|---|---|---|",
        *[row(names[g], two(cross(teach[g][0])), two(G[g]["ships"]), *(share("over_its_teacher[%s, agent %d]" % (g, a)) for a in AGENTS), two(cross(teach[g][1]), 0), two(G[g]["far"], 0)) for g in GAMES], "",
        "- **Clearly behind are Gunhed's agent 2 and Batsugun's agent 1.** The other four ranges include 100%, so they can't be told from their teachers by these games. The teachers had 80M frames of their one game, the agents 20M.",
        "- **\"Get far\"** is stage 1 passed in Gunbird and Batsugun, the first mini-boss reached in Gunhed.", "",
        "## Where ships are lost", "", "A first count for row 6, chosen after the result was known, from the stored traces of the 1,800 test games at 19M to 20M; no new games. It goes by the place where the ship was. Agents 1 and 2:", "",
        row("", "Share of the ships lost", "Share of practice, 16M to 20M", "Ships lost a minute there"), "|---|---|---|---|", *lines, "",
        "- **Most ships are lost where practice goes often:** in Gunbird at stage 1's boss, in Gunhed on the way of stage 1, in Batsugun in stage 1.",
        "- **In Gunhed \"on the way\" isn't \"before ever reaching the mini-boss\":** the game sets a lost ship back. %s of the ships are lost before the game has reached it once, the others after. And the 97 and 99%% of practice are the whole way in one number, so they don't show how often practice gets to its late stretches." % pct(unmet).replace(", ", " and "),
        "- **Places that practice rarely reaches** (after stage 1, and Gunhed's mini-boss; each at most 11%% of an agent's practice, a line drawn here, not in the plan) take %.0f%% of the lost ships in Gunbird, %.0f%% in Gunhed and %.0f%% in Batsugun, mean of both agents. But there ships go %.1f to %.0f times as fast as in the whole game, so these places will matter more once stage 1 is safer." % (*(100 * rare(g) for g in GAMES), min(fast), max(fast)),
        "- **The worst 10 seconds on the way,** with the share of all lost ships:", *["  - %s: %s" % (names[g], ground(g)) for g in GAMES],
        "- **What it can't say:** why they are lost there, and whether more practice there would help.", "",
        "## Verdicts", "", row("Claim", "Verdict", "Evidence"), "|---|---|---|", "", "No claim is under test.", "",
        "## Metrics", "", row("Metric", "Value", "Unit", "n", "CI"), "|---|---|---|---|---|",
        *[row(k, fmt(x["value"]), x["unit"], x["n"], "[%s, %s] at %s" % (fmt(x["ci"]["low"]), fmt(x["ci"]["high"]), x["ci"]["level"]) if "ci" in x else "") for k, x in m.items()], "",
        "## Checks", "", *f["checks"],
        "- **On the real games** (`--stage look`, on the Mac, at the commit that trained, before the training): passed. No difference to the two-game code on two games, none to the single-game code on one in %d games, and none between this harness and the older one in %d kept games." % (look["control"]["games"], look["older_harness"]["games"]),
        "- **All checks on Windows too,** where it trained: passed. **The device check** (loading the teachers, saving, loading and resuming, random numbers): passed on the processor, the Mac's GPU and the PC's card.",
        "- **The speed test on the PC's card:** passed, %.0f decisions a second. Card %.1f GB of at most 9, memory %.1f GB of at most 24." % (f["speed"]["decisions_per_s"], f["speed"]["gpu_gb"], f["speed"]["ram_gb"]),
        "- **The pause with a made-up watcher, on the PC's card,** and **both pause buttons,** in a start of this training that was then set aside: passed. **With a real full screen the return to the card hasn't been seen;** that test isn't done. No pause came during the training or the test games.",
        "- **The PC plays as the Mac does:** in each game one set of 100 test games was played on both. Batsugun's was first played on the Mac (its 80M agent) and again on the PC, with two pauses in between, before this run's games; Gunbird's and Gunhed's (agent 1 at 20M) first on the PC, and again on the Mac afterwards. **All 300 are the same in every button and result;** how likely each action was differs by at most %.1g." % max(x["odds_apart"] for x in f["pc_games"].values()), "",
        "## Deviations from the plan", "", "Nothing in the training, the teachers or the marks changed after the approval.", "",
        "- **The copy test said \"between\", not \"room enough\",** because of Gunhed (%.3f of the way to its teacher in the joint copy, %.3f alone). By the plan that stopped everything. Zoey decided on 2026-12-30 to run it all the same (plan.md, summary). The table of next steps assumes \"room enough\". Against the two-game pair no such gap shows in Gunhed's play." % (f["copy"]["joint"]["gunhed"], f["copy"]["rounds"][-1]["single"]["gunhed"]),
        "- **All 24 sets of test games were played on the PC, not on the Mac** (approved by Zoey, 2026-12-30), 8 games at once on the processor, by the training's own `src/` through [chain/pc/games_on_pc.py](chain/pc/games_on_pc.py). Batsugun's comparison above came first, the other two after the reading ([chain/compare_games.py](chain/compare_games.py)). The older runs that they are compared with were played on the Mac.",
        "- **The first start trained nothing.** One of the checks failed on Windows, where a helper process didn't notice that its parent had ended. It was repaired in `f6bc828e`, and every check ran on Windows before the second start. Not all of them had run there before the first.",
        "- **At `2bfc2ec0`, the commit of that first start, the device check hadn't run on the Mac's GPU:** it asked for a number format which that GPU lacks. That too was repaired in `f6bc828e`, where it passed. The two-game runs before make no claim to such a pass.",
        "- **Where ships are lost** and **each agent against its own teachers** were added after the result.",
        "- **results.json is marked exploratory,** since the training isn't repeated (plan.md, \"Budget\"). Its `inputs` are those of the commit that trained and played. `env` lists the Mac's packages, where the numbers were read; the PC's come from the same requirements.txt.", "",
        "## Figures", "", "One, near the top of the page. The plan's other graphs are on a progress page outside the repo.", "", "## Reproduce", "", "```sh", "python3 experiments/%s/analysis/reading.py" % res["experiment"], "uv run --with matplotlib==3.10.3 experiments/%s/analysis/figures.py" % res["experiment"], "```", "",
        "That writes this page, results.json and the figure again from the numbers kept beside them, in seconds. Those numbers come from [analysis/collect.py](analysis/collect.py), which needs the run's own files; they aren't in the repo. The training isn't repeated. The checks are `./run.sh --smoke` (about 20 minutes) and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>` (about %.0f minutes), with the plan's tolerances: `two_game_differences` 0, `single_game_differences` 0, `reward_differences` 0 and `entry_differences` 0." % (look["wall_clock_s"] / 60), "",
        "## Notes", "", "- **On the PC:** %.1f hours. %.1f for checks, trials and the first start, %.1f for the training with its set-up, against 7.8 planned for these and 9.75 at worst; and %.1f for the test games, planned on the Mac. No fault, pause or restart in the training. No downloads." % (sum(jobs.values()) / 60, before / 60, train / 60, games_h),
        "- **Test games:** 2,400, none cut off at 10 minutes.",
        "- **Kept for a follow-up,** on the PC, not in the repo: the networks, the optimizer and the random state of both agents at 5M, 10M and 20M frames of each game.", ""]
    return "\n".join(L)


def main():
    facts, t = load(HERE, "analysis", "facts.json"), table()
    if set(facts["frames"].values()) != {60_002_304} or facts["status"]["paused"] or facts["status"]["stage"] != "done":
        raise SystemExit("the notes on the run don't hold")
    m, said, there = measure(t, facts), read(t, facts), facts["read"]
    for g in GAMES:  # what `--stage read` said at the commit that trained, from the summaries of the games
        assert all(abs(x - y) < 1e-3 for x, y in zip(said["games"][g]["ships"], there["games"][g]["ships"])) and all(said["games"][g][k] == there["games"][g][k] for k in ("learned", "not_learned"))
    assert (said["answer"], said["row"]) == (there["answer"], there["row"]) and there["ended"] and not there["stopped"]
    s, commits, places = facts["status"], facts["look"]["commits"], where_lost(facts)
    if any(c["dirty"] for c in commits):
        raise SystemExit("the checks ran on a dirty tree")
    began, wall = datetime.datetime.fromtimestamp(s["t"] - 60 * s["worked_min"], datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), round(60 * s["worked_min"], 1)
    res = {"schema": 1, "experiment": os.path.basename(HERE), "date": "2026-12-30", "commits": commits, "inputs": facts["look"]["inputs"], "exploratory": True, "tests": [], "verdicts": {}, "metrics": m, "seeds": [1, 2], "wall_clock_s": wall,
        "invocations": [{"start": began, "wall_s": wall, "sha": commits[0]["sha"], "dirty": False}], "env": {**facts["env"], "gpu": "NVIDIA GeForce RTX 3080 (the training, on TheaterPC; the rest of env is the Mac's)"},
        "reading": {**said, "distance": {g: there["games"][g]["share"] for g in GAMES}, "slope": {g: there["games"][g]["slope"] for g in GAMES}}, "where_lost": places, "test_games_on_the_pc": facts["pc_games"]}
    for name, x in (("results.json", json.dumps(res, indent=2) + "\n"), ("results.md", page(m, facts, res, said, places))):
        with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as out:
            out.write(x)
    print(said["answer"], "row", said["row"], {g: round(x["mean"], 4) for g, x in said["games"].items()})


if __name__ == "__main__":
    main()
