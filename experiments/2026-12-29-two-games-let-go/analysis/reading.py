"""Writes ../results.json and ../results.md from games.csv, curves.json, facts.json and parking.json here, and from the run's before it in 2026-12-28-two-games-pull-stays. Standard library only: python3 analysis/reading.py. The
rules are the plan's, in ../src/boss/marks.py."""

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

BEFORE = os.path.join(os.path.dirname(HERE), "2026-12-28-two-games-pull-stays")
GAMES, SIDES, AGENTS, MARKS, FPS, DRAWS = ("gunbird", "gunhed"), ("let-go", "kept"), (1, 2), ("29M", "29.5M"), {"gunbird": 59.29, "gunhed": 59.82}, 4000
FAR = {"gunhed": ("reached_mini_boss", "minis_reached"), "gunbird": ("past_stage_1", "clears")}
STILL = {"ships": 1.00, "reached": 74, "passed": 0, "return": 79.9}
"""Gunhed played by a ship that never moves and only shoots, 100 games: experiments/2026-12-26-gunhed-color/results.md. Typed from there."""


def load(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return json.load(f)


def table():
    out = {}
    with open(os.path.join(HERE, "analysis", "games.csv"), encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            out.setdefault((r["game"], r["side"], int(r["agent"]), r["mark"]), []).append({k: float(v) for k, v in r.items() if k not in ("game", "side", "agent", "mark")})
    return out


def teachers():
    """{game: [(ships lost a minute, games that get far) of each teacher]}: the 80M agents, 100 test games each on the same starts, from the experiments that trained them."""
    out = {}
    for g, name, far in (("gunbird", "2026-12-26-power-habit", "past_stage1"), ("gunhed", "2026-12-27-gunhed-longer", "minis_reached")):
        with open(os.path.join(os.path.dirname(HERE), name, "analysis", "games.csv"), encoding="utf-8", newline="") as f:
            rows = [r for r in csv.DictReader(f) if r["mark"] == "80M"]
        for a in AGENTS:
            x = [{k: float(r[k]) for k in ("seed", "frames", "ships_before", "ships_at", far, *(("ships_stage1", "frames_stage1") if g == "gunbird" else ("ships_after",)))} for r in rows if r["run"] == "four-seed%d" % a]
            if [r["seed"] for r in x] != list(range(1000, 1100)):
                raise SystemExit("teacher %d of %s: not the 100 starts" % (a, g))
            out.setdefault(g, []).append((rate(g, x), sum(r[far] > 0 for r in x)))
    return out


def rate(game, rows):
    ships, frames = (("ships_stage1",), "frames_stage1") if game == "gunbird" else (("ships_before", "ships_at", "ships_after"), "frames")
    return sum(r[k] for r in rows for k in ships) / (sum(r[frames] for r in rows) / FPS[game] / 60)


def band(draw):
    xs = sorted(draw() for _ in range(DRAWS))
    return xs[int(.025 * DRAWS)], xs[int(.975 * DRAWS) - 1]


def measure(t, facts):
    rng, m = random.Random(1), {}

    def put(name, value, unit, n, ci=None):
        m[name] = {"value": round(value, 4), "unit": unit, "n": n, **({"ci": {"low": round(ci[0], 4), "high": round(ci[1], 4), "level": .95}} if ci else {})}

    again = lambda x: [x[rng.randrange(len(x))] for _ in x]  # noqa: E731
    for g in GAMES:
        for side in SIDES:
            for a in AGENTS:
                for own in MARKS:
                    x, key = t[g, side, a, own], "[%s, %s, agent %d, %s]" % (g, side, a, own)
                    if [r["seed"] for r in x] != list(range(1000, 1100)):
                        raise SystemExit("%s: not the 100 starts" % key)
                    put("ships_per_min" + key, rate(g, x), "lost ships a minute of play", 100, band(lambda: rate(g, again(x))))  # noqa: B023
                    for name, unit in (("return", "reward of a game"), ("score", "points a game")):
                        put(name + key, st.mean(r[name] for r in x), unit, 100, band(lambda: st.mean(r[name] for r in again(x))))  # noqa: B023
                    counts = (("reached_mini_boss", "minis_reached"), ("past_mini_boss", "minis_passed")) if g == "gunhed" else (("reached_boss", "bosses_reached"),)
                    for name, k in (*counts, ("past_stage_1", "clears"), ("cut_off", "truncated")):
                        put(name + key, sum(r[k] > 0 for r in x), "games", 100)

        def ratio(pick):
            at = pick(list(range(100)))  # the same starts for all eight networks, as they were played
            let, kept = (sum(rate(g, [t[g, side, a, own][i] for i in at]) for a in AGENTS for own in MARKS) for side in SIDES)  # noqa: B023
            return let / kept

        put("let_go_over_kept[%s]" % g, ratio(list), "share of the kept pair's ships lost a minute", 4, band(lambda: ratio(again)))  # noqa: B023
    m.update(facts["look"]["metrics"])
    return m


def read(m):
    """The plan's reading, from the numbers here, by its rules in src/boss/marks.py."""
    got = lambda k, g, side, a: st.mean(m["%s[%s, %s, agent %d, %s]" % (k, g, side, a, own)]["value"] for own in MARKS)  # noqa: E731
    pairs = {g: {side: [(got("ships_per_min", g, side, a), got(FAR[g][0], g, side, a)) for a in AGENTS] for side in SIDES} for g in GAMES}
    games = {g: {"agents": pairs[g], **marks.of_game(g, pairs[g]["let-go"], pairs[g]["kept"])} for g in GAMES}
    return {"reading": marks.whole({g: x["reading"] for g, x in games.items()}, True), "games": games}


def page(m, f, res, said, curves, park):
    row = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    fmt = lambda x: "%.4g" % x if isinstance(x, float) else str(x)  # noqa: E731
    each = lambda k, g, side, d=2: "; ".join("%.*f, %.*f" % (d, m["%s[%s, %s, agent %d, 29M]" % (k, g, side, a)]["value"], d, m["%s[%s, %s, agent %d, 29.5M]" % (k, g, side, a)]["value"]) for a in AGENTS)  # noqa: E731
    ships = lambda g, side: "%.2f, %.2f" % tuple(s for s, _ in said["games"][g]["agents"][side])  # noqa: E731
    far = lambda g, side: "%g, %g" % tuple(n for _, n in said["games"][g]["agents"][side])  # noqa: E731
    old = load(BEFORE, "results.json")["metrics"]
    was = lambda k, g: tuple(old["%s[%s, agent %d, 20M]" % (k, g, a)]["value"] for a in AGENTS)  # noqa: E731
    percent = lambda g: (lambda x: "%.0f%% (%.0f to %.0f%%)" % (100 * x["value"], 100 * x["ci"]["low"], 100 * x["ci"]["high"]))(m["let_go_over_kept[%s]" % g])  # noqa: E731
    span = lambda g, who, k, a, b: st.mean(p[k] for p in curves[g][who] if a * 1e6 < p["to"] <= b * 1e6)  # noqa: E731
    first = {(x["start"], x["run"]): x for x in f["first_update"]}
    one, two = first["training", "let-go-seed1"], first["training", "kept-seed1"]
    again = lambda run: [x for x in f["first_update"] if x["run"] == run]  # noqa: E731
    nums = lambda x: {k: v for k, v in x.items() if k not in ("start", "run")}  # noqa: E731
    hed, bird, back, sides = said["games"]["gunhed"], said["games"]["gunbird"], f["read"]["restart"], f["read"]["sides"]
    taught, twin = teachers(), lambda g, a: said["games"][g]["agents"]["let-go"][a - 1][0] / said["games"][g]["agents"]["kept"][a - 1][0]
    learned = st.mean(x for x, _ in bird["agents"]["kept"]) / st.mean(x for x, _ in taught["gunbird"])
    late = {(g, a): [round(p["ships"], 2) for p in curves[g]["let-go %d" % a] if p["to"] > 26.5e6] for g in GAMES for a in AGENTS}
    # The words below hold for these numbers only: whoever changes the numbers has to read them again.
    assert said["reading"] == marks.HALF and (hed["reading"], bird["reading"]) == (marks.STAYS, marks.UNCLEAR) and not hed["better"] and not bird["better"] and bird["far"] == [False, True]
    assert hed["agents"]["let-go"][1][1] == 30 and [m["reached_mini_boss[gunhed, let-go, agent 2, %s]" % o]["value"] for o in MARKS] == [35, 25]
    assert .97 < twin("gunhed", 1) < 1.05 and .895 < learned < .905 and 1.13 < st.mean(x for x, _ in bird["agents"]["kept"]) and [n for _, n in taught["gunbird"]] == [27, 13]
    assert late["gunhed", 1][0] < 1.1 < 1.3 < late["gunhed", 1][1] and max(late["gunhed", 2][:-1]) < 1.13 < late["gunhed", 2][-1] and [round(x, 2) for g in ("gunhed", "gunbird") for x, _ in taught[g]] == [.93, 1.01, 1.32, 1.33]
    assert not sides["kept-seed1"]["same"] and sides["kept-seed2"]["same"] and all(not v for v in f["read"]["paused"].values()) and all(x["as_before"] for x in back.values()) and not any(x["stop"] for x in f["read"]["stops"])
    assert len(again("let-go-seed1")) == 3 and all(nums(x) == nums(one) for x in again("let-go-seed1")) and nums(two) != nums(one)
    assert all(nums(x) == nums(first["training", "kept-seed2"]) for x in again("let-go-seed2")) and len(f["first_update"]) == 8
    assert all(abs(one[k] - two[k]) < 1e-3 * abs(one[k]) for k in one if isinstance(one[k], float))
    assert f["look"]["passed"] and not any(x["value"] for x in f["look"]["metrics"].values()) and not f["look"]["older_harness"]["differences"]
    assert all(span(g, "let-go %d" % a, "distance", 26, 29.5) > .4 for g in GAMES for a in AGENTS) and max(p["distance"] for g in GAMES for a in AGENTS for p in curves[g]["kept %d" % a]) < .35
    unmoved = lambda side: [x["unmoved"] for a in AGENTS for x in park["%s %d" % (side, a)]]  # noqa: E731
    longest = lambda side: max(x["longest_stay_s"] for a in AGENTS for x in park["%s %d" % (side, a)])  # noqa: E731
    assert max(x["parked"] for v in park.values() for x in v) < .01 and longest("let-go") <= longest("kept")
    s, h, look = f["status"], f["hours"], f["look"]
    pc = h["before_min"] + s["worked_min"]
    L = ["# two-games-let-go - can the teachers go, slowly, without the skill going with them?: results", "",
        "**By the plan's marks the skill stays in Gunhed, but only just, at the limit because of agent 2, and is unclear in Gunbird.** The pull had been gone for 4M frames of each game.", "",
        "- **Gunhed:** agent 1 plays about as well as its twin that kept its teachers. Agent 2 loses %.0f%% more ships and reaches the first mini-boss in %g games instead of %g, exactly the plan's limit." % (100 * twin("gunhed", 2) - 100, hed["agents"]["let-go"][1][1], hed["agents"]["kept"][1][1]),
        "- **Gunbird:** both agents lose more ships, and one of the two hardly passes stage 1 any more.", "",
        "**For the three-game run the plan says: keep the pull at a quarter to the end.** Letting go can be tried from its stored end. Zoey decides.", "",
        "Agents 1 and 2, each the mean of its last two networks, at 29M and 29.5M frames of each game, 100 test games a network. Fewer ships lost is better.", "",
        row("", "Let go", "Pull kept", "Let go against kept", "The plan asks for", "Reading"), "|---|---|---|---|---|---|",
        row("**Gunbird**, ships lost a minute in stage 1", ships("gunbird", "let-go"), ships("gunbird", "kept"), "**%.2f times**" % bird["ratio"], "under 1.20 times", "**unclear**"),
        row("Gunbird, games past stage 1", far("gunbird", "let-go"), far("gunbird", "kept"), "", "at least 8, both agents", ""),
        row("**Gunhed**, ships lost a minute", ships("gunhed", "let-go"), ships("gunhed", "kept"), "**%.2f times**" % hed["ratio"], "under 1.20 times", "**stays, at the limit**"),
        row("Gunhed, games that reach the first mini-boss", far("gunhed", "let-go"), far("gunhed", "kept"), "", "at least 30, both agents", ""), "",
        "- **\"Stays\" in Gunhed hangs on agent 2.** It reaches the mini-boss in 35 games at 29M and in 25 at 29.5M. One game fewer and Gunhed would read \"unclear\", and so would the whole. The pair's %.2f times hides the difference: agent 1 is at %.2f, agent 2 at %.2f." % (hed["ratio"], twin("gunhed", 1), twin("gunhed", 2)),
        "- **Gunhed's level isn't a high one.** A ship that never moves and only shoots loses %.2f ships a minute and reaches the mini-boss in %d of 100 games. Gunbird is the better evidence for good play, and it is the one that suffers." % (STILL["ships"], STILL["reached"]),
        "- **Two agents a side** give a lead, not a finding.", "",
        "**One of the plan's checks failed.** Up to 20.5M frames of each game both sides have the same pull, so the plan expects the same network, number by number. Agent 2's are the same. Agent 1's aren't: its two sides part at 20M, in the first update, by less than a thousandth in each number noted. No mark uses this check, but for agent 1 \"the pull is all that differs\" isn't exactly true. The cause isn't known; more under [Deviations](#deviations-from-the-plan).", "",
        "![Ships lost a minute in training and in the test games, and the distance to the teachers, for both games](figures/answer.png)", "",
        "Experiment `%s`. Two agents (seeds 1 and 2) go on from 20M to 29.5M frames of each game, once with the pull falling to 0 between 20.5M and 25.5M and once with it kept at a quarter. Trained on 2026-12-29 at research `%s`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py)." % (res["experiment"], res["commits"][0]["sha"][:8]), "",
        "## The marks", "", "### 1. Does the skill stay?", "", "Each network by itself, at 29M, 29.5M; agent 1 before the semicolon, agent 2 after it:", "",
        row("", "Let go", "Pull kept", "The same agents at 20M"), "|---|---|---|---|",
        row("Gunbird, ships lost a minute in stage 1", each("ships_per_min", "gunbird", "let-go"), each("ships_per_min", "gunbird", "kept"), "%.2f; %.2f" % was("ships_per_min", "gunbird")),
        row("Gunbird, games past stage 1", each("past_stage_1", "gunbird", "let-go", 0), each("past_stage_1", "gunbird", "kept", 0), "%d; %d" % was("past_stage_1", "gunbird")),
        row("Gunhed, ships lost a minute", each("ships_per_min", "gunhed", "let-go"), each("ships_per_min", "gunhed", "kept"), "%.2f; %.2f" % was("ships_per_min", "gunhed")),
        row("Gunhed, games that reach the mini-boss", each("reached_mini_boss", "gunhed", "let-go", 0), each("reached_mini_boss", "gunhed", "kept", 0), "%d; %d" % was("reached_mini_boss", "gunhed")),
        row("Gunhed, games past the mini-boss", each("past_mini_boss", "gunhed", "let-go", 0), each("past_mini_boss", "gunhed", "kept", 0), "%d; %d" % was("past_mini_boss", "gunhed")), "",
        "- **Ships lost, let go against kept:** Gunbird %s, Gunhed %s. The ranges are 95%%, for luck in the test games alone, not for luck between agents or between networks." % (percent("gunbird"), percent("gunhed")),
        "- **In Gunbird the ships part fails and agent 1 rarely passes stage 1; agent 2 passes it often enough.** \"Goes\" needs both agents to fail there, so it is \"unclear\".",
        "- **Agent 2 swings:** past stage 1 in 4 games at 29M and in 27 at 29.5M. Its mean over the two networks is about where it was at 20M, while the same agent with the pull kept got better. Agent 1 let go is worse than it was at 20M: %.2f ships a minute against %.2f, and %g games past stage 1 against %d." % (bird["agents"]["let-go"][0][0], was("ships_per_min", "gunbird")[0], bird["agents"]["let-go"][0][1], was("past_stage_1", "gunbird")[0]),
        "- **By the plan's odds** this reading comes out in 59 to 62% of cases if only Gunbird loses half of its lead, in 23 to 25% if only Gunbird goes as it did before, in 13% if both lose a quarter, and in 8 to 11% if nothing is lost.", "",
        "### 2. Is letting go better?", "", "**Not read.** It needs at most 0.85 times the kept pair's ships in a game; here it is %.2f and %.2f times." % (bird["ratio"], hed["ratio"]), "",
        "### 3. Does the restart itself change anything?", "", "**No: the agents go on as before.** Ships lost a minute in the kept agents' own training games, 2M frames before and after the restart:", "",
        row("", "Before, agents 1 and 2", "After", "Allowed change"), "|---|---|---|---|",
        *(row(g.capitalize(), "%.2f, %.2f" % tuple(back[g]["before"]), "%.2f, %.2f" % tuple(back[g]["after"]), "%d%%" % round(100 * marks.WITHIN[g])) for g in GAMES), "",
        "## Against the teachers themselves", "", "For information, no mark reads it. The teachers are the 80M agents that learned one game each, one network a teacher, played on the same 100 starts:", "",
        row("", "Teachers 1 and 2", "Pull kept, agents 1 and 2", "Let go, agents 1 and 2"), "|---|---|---|---|",
        *(row(what, "%.2f, %.2f" % tuple(x for x, _ in taught[g]), ships(g, "kept"), ships(g, "let-go")) + "\n" + row(there, "%g, %g" % tuple(n for _, n in taught[g]), far(g, "kept"), far(g, "let-go")) for g, what, there in (("gunbird", "Gunbird, ships lost a minute in stage 1", "Gunbird, games past stage 1"), ("gunhed", "Gunhed, ships lost a minute", "Gunhed, games that reach the mini-boss"))), "",
        "In Gunbird the pair that kept its teachers now loses about 10% fewer ships than the teachers themselves (1.21 and 1.16 against 1.32 and 1.33, on the same 100 starts) and passes stage 1 in 26.5 and 39.5 of 100 games against 27 and 13. That is within what two agents trained alike can differ by, so it is a hint, not a finding. By the last plan's mark (at most 1.13) they are level.", "",
        "## What happens as the pull goes", "", "No mark reads this. The numbers are from the training's own games, played while the agents change. Let go / kept, means of both agents:", "",
        row("Frames of each game", "The pull, let go", "Gunbird, ships lost a minute in stage 1", "Gunhed, ships lost a minute", "Gunbird, distance to the teachers", "Gunhed, distance to the teachers"), "|---|---|---|---|---|---|"]
    mean2 = lambda g, side, k, a, b: st.mean(span(g, "%s %d" % (side, n), k, a, b) for n in AGENTS)  # noqa: E731
    for a, b, pull in ((20, 21, "a quarter"), (21, 23, "falling"), (23, 25, "falling"), (25, 26, "reaches 0 at 25.5M"), (26, 28, "0"), (28, 29.5, "0")):
        cell = lambda g, k, form: "%s / %s" % tuple(form % ((100 if k == "distance" else 1) * mean2(g, side, k, a, b)) for side in SIDES)  # noqa: B023, E731
        L.append(row("%gM to %gM" % (a, b), pull, cell("gunbird", "ships", "%.2f"), cell("gunhed", "ships", "%.2f"), cell("gunbird", "distance", "%.0f%%"), cell("gunhed", "distance", "%.0f%%")))
    L += ["", "- **They soon stop playing like their teachers.** The distance says how differently they press the buttons; 100% is as far away as even buttons would be. The plan calls up to 35% close and 40% or more their own way. It says nothing about how well they play.",
        "- **When more ships are lost differs by game.** In Gunbird from about 25M on, when the pull is nearly or wholly gone. In Gunhed later: agent 1 only after 27M, about 1.5M frames after the pull was gone, and agent 2 clearly only in the last half million frames, at %.2f." % late["gunhed", 2][-1],
        "- **The three early looks** let the pair go on: %s ships a minute in Gunhed, agents 1 and 2. It stops if both lose 1.25 or more. They look at Gunhed only." % ", then ".join("%.2f and %.2f" % tuple(x["lost"]) for x in f["read"]["stops"]),
        "- **They don't park more in Gunhed.** In the test games the ship stays where it is in %.0f to %.0f%% of steps let go and %.0f to %.0f%% kept, and no stay within 16 pixels is longer than %.0f and %.0f seconds." % (100 * min(unmoved("let-go")), 100 * max(unmoved("let-go")), 100 * min(unmoved("kept")), 100 * max(unmoved("kept")), longest("let-go"), longest("kept")), "",
        "## What this can't say", "",
        "- **Whether the skill would last longer.** They were alone for 4M frames of each game, and agent 2 was getting worse in Gunhed at the end.",
        "- **Why Gunbird suffers and Gunhed less.** Nothing here tests it.",
        "- **Whether a slower fall, or a later one, would do better.** One schedule was tried.",
        "- **Anything about new agents.** These are the same two seeds, two agents a side.",
        "- **Whether Gunhed's level is good play.** It is about a parked ship's.", "",
        "## Verdicts", "", "| Claim | Verdict | Evidence |", "|---|---|---|", "", "No claim is under test.", "", "## Metrics", "", "| Metric | Value | Unit | n | CI |", "|---|---|---|---|---|"]
    L += ["| %s | %s | %s | %d | %s |" % (k, fmt(x["value"]), x["unit"], x["n"], "[%s, %s] at 0.95" % (fmt(x["ci"]["low"]), fmt(x["ci"]["high"])) if "ci" in x else "") for k, x in m.items()]
    L += ["", "## Checks", "", *f["checks"],
        "- **Both sides equal at 20.5M: failed for agent 1,** passed for agent 2. See the deviations.",
        "- **On the real games** (`--stage look`, on the Mac, at the commit that trained, before the training): passed. No difference to the untaught build with the pull at weight 0, none to the single-game code in %d new games, none in the pay of %s stored credits, and none between this harness and the older one of the stored runs in %d kept games." % (look["control"]["games"], "{:,}".format(look["stored"]["credits"]), look["older_harness"]["games"]) if look["stored"]["credits"] else
        "- **On the real games** (`--stage look`, on the Mac, at the commit that trained, before the training): passed. No difference to the untaught build with the pull at weight 0, none to the single-game code in %d new games, and none between this harness and the older one of the stored runs in %d kept games." % (look["control"]["games"], look["older_harness"]["games"]),
        "- **The speed test on the PC's card:** passed, {:,.0f} decisions a second, 98% of the stored pair's; the limit was 80%. Card {:.1f} GB of at most 9. A trainer that was killed came back by itself.".format(f["speed"]["decisions_per_s"], f["speed"]["gpu_gb"]),
        "- **The pause with a made-up watcher, on the PC's card:** passed. **Both pause buttons,** in a start of the training that was then set aside: passed. **With a real full screen the return to the card hasn't been seen;** that test was put off. No pause came during this training.", "",
        "## Deviations from the plan", "", "Nothing in the training, the pull or the marks changed after the approval.", "",
        "- **Agent 1's two sides weren't equal at 20.5M.** The check compares the networks where the pulls begin to differ; neither run had been paused.",
        "  - **What differed:** the start, the settings and the counts of the first games were the same. After the first update (iteration %d) the critic's loss was %.7f let go and %.7f kept, the length of the gradient %.5f and %.5f: apart from the 6th and from the 5th digit on. The difference then grew." % (one["iteration"], one["v_loss"], two["v_loss"], one["grad_norm"], two["grad_norm"]),
        "  - **How often:** eight starts began from these two stored agents that day, in the speed test, the trial of the buttons and the training. Agent 1's let-go start gave the same first update all three times, and agent 2's all four are the same. Only the kept start of agent 1 differs. The numbers are in results.json, `first_update`.",
        "  - **What it touches:** both of agent 1's runs are whole and had the planned pull. They part at 20M instead of 20.5M, so some of agent 1's gap could come from that; how much isn't known. No mark uses the check.",
        "  - **The cause isn't known.** Convolution algorithms weren't chosen by timing (cudnn's benchmark mode is off). But the training doesn't ask for repeatable arithmetic on the card either, so equal numbers were never guaranteed, though the plan counted on them. Whether the PC logged a memory or disk error that day couldn't be read.",
        "- **The budget table was made more exact after the approval,** before the training: it now names the trial of the pause buttons, with 5 minutes more at worst.",
        "- **results.json is marked exploratory,** since the training isn't repeated (plan.md, \"Budget\"). Its `inputs` are those of the commit that trained. `env` lists the Mac's packages, where the test games ran; the PC's come from the same requirements.txt.", "",
        "## Figures", "", "One, near the top of the page. The other graphs of the plan (how far the games get, the pay, the shots and moves, and every graph of the earlier runs) are on a progress page outside the repo.", "", "## Reproduce", "", "```sh", "python3 experiments/%s/analysis/reading.py" % res["experiment"], "uv run --with matplotlib==3.10.3 experiments/%s/analysis/figures.py" % res["experiment"], "```", "",
        "That writes this page, results.json and the figure again from the numbers kept beside them, in seconds. The training isn't repeated. The checks are `./run.sh --smoke` and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`, about %.0f minutes, with the plan's tolerances: `single_game_differences` 0 and `untaught_differences` 0." % (look["wall_clock_s"] / 60), "",
        "## Notes", "", "- **On the PC:** %.1f of at most 6 hours: %.0f minutes of checks and trials, %.1f hours of training, no fault, no pause, no restart. Peak on the card %.1f GB. No downloads." % (pc / 60, h["before_min"], s["worked_min"] / 60, s["gpu_peak_gb"]),
        "- **Test games:** 1,600, %d cut off at 10 minutes, about 3 hours on the Mac." % sum(x["value"] for k, x in m.items() if k.startswith("cut_off")),
        "- **Kept for a follow-up,** on the PC, not in the repo: the networks, the optimizer and the random state of all four runs at 20.5M, 25.5M and 29.5M frames of each game.", ""]
    return "\n".join(L)


def main():
    facts, t = load(HERE, "analysis", "facts.json"), table()
    if set(facts["frames"].values()) != {59_006_976} or any(facts["halted"]) or facts["status"]["paused"] or facts["status"]["stage"] != "done":
        raise SystemExit("the notes on the run don't hold")
    m = measure(t, facts)
    said, there = read(m), facts["read"]
    for g in GAMES:  # what `--stage read` said at the commit that trained, from the summaries of the games
        assert said["games"][g]["reading"] == there["games"][g]["reading"] and abs(said["games"][g]["ratio"] - there["games"][g]["ratio"]) < 1e-3
    assert said["reading"] == there["reading"] and there["full"]
    s, commits = facts["status"], facts["look"]["commits"]
    if any(c["dirty"] for c in commits):
        raise SystemExit("the checks ran on a dirty tree")
    began, wall = datetime.datetime.fromtimestamp(s["t"] - 60 * s["worked_min"], datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), round(60 * s["worked_min"], 1)
    res = {"schema": 1, "experiment": os.path.basename(HERE), "date": "2026-12-29", "commits": commits, "inputs": facts["look"]["inputs"], "exploratory": True, "tests": [], "verdicts": {}, "metrics": m, "seeds": [1, 2], "wall_clock_s": wall,
        "invocations": [{"start": began, "wall_s": wall, "sha": commits[0]["sha"], "dirty": False}], "env": {**facts["env"], "gpu": "NVIDIA GeForce RTX 3080 (the training, on TheaterPC; the rest of env is the Mac's)"},
        "reading": {**said, "restart": there["restart"], "both_sides_equal_at_20.5M": {n: x["same"] for n, x in there["sides"].items()}}, "first_update": facts["first_update"]}
    for name, x in (("results.json", json.dumps(res, indent=2) + "\n"), ("results.md", page(m, facts, res, said, load(HERE, "analysis", "curves.json"), load(HERE, "analysis", "parking.json")))):
        with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as out:
            out.write(x)
    print(said["reading"], {g: round(x["ratio"], 4) for g, x in said["games"].items()})


if __name__ == "__main__":
    main()
