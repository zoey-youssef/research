"""Writes ../results.json and ../results.md from games.csv, curves.json and facts.json here. Standard library only: python3 analysis/reading.py. The marks and the price are src/boss/shared.py's, run by `--stage compare`."""

import csv
import datetime
import json
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(HERE, "src"))
sys.dont_write_bytecode = True
from boss import shared  # noqa: E402

M, DRAWS, TRAINED, HARNESS = 1_000_000, 4000, "361d9e9637ea27f56c1e92d6c495b525874ae01d", "993122e25bfa6c8a2817238352a67f538c3afd50"
PAIRS, MARKS, GAMES, RUNS = ("taught", "untaught"), ("10M", "20M"), ("gunbird", "gunhed"), ("four-seed1", "four-seed2")
STILL = 1.00
"""Ships lost a minute in Gunhed by a ship that never moves and only shoots, 100 games: experiments/2026-12-26-gunhed-color/results.md. The one result here that is typed from another page."""


def load(name):
    with open(os.path.join(HERE, "analysis", name), encoding="utf-8") as f:
        return json.load(f)


def rate(game, rows):
    """Ships lost a minute, as the game's mark counts them: Gunbird's in stage 1, Gunhed's in all of the play."""
    ships, frames = (("ships_stage1",), "frames_stage1") if game == "gunbird" else (("ships_before", "ships_at", "ships_after"), "frames")
    return sum(r[k] for r in rows for k in ships) / (sum(r[frames] for r in rows) / shared.FPS[game] / 60)


def band(draw):
    xs = sorted(draw() for _ in range(DRAWS))
    return xs[int(.025 * DRAWS)], xs[int(.975 * DRAWS) - 1]


def reads_gain(true, spread, n=100_000):
    """How often the mark reads "a gain" when the taught agents truly lose ``true`` times the ships and one agent's number has this spread (its standard deviation as a share, luck in the test games included)."""
    rng = random.Random(1)
    return sum(shared.read([true * rng.gauss(1, spread) for _ in PAIRS], [rng.gauss(1, spread) for _ in PAIRS]) == shared.GAIN for _ in range(n)) / n


def priced(level, others, own, spread):
    """`shared.saved` with another spread between two agents trained alike than the plan's."""
    was, shared.SPREAD = shared.SPREAD, spread
    try:
        return shared.saved(shared.price(level, others), own)
    finally:
        shared.SPREAD = was


def measure(facts):
    with open(os.path.join(HERE, "analysis", "games.csv"), encoding="utf-8") as f:
        every = [{k: v if k in ("pair", "game", "run", "mark") else float(v) for k, v in r.items()} for r in csv.DictReader(f)]
    metrics, rng, sets = {}, random.Random(0), {}
    for r in every:
        sets.setdefault((r["game"], r["pair"], RUNS.index(r["run"]) + 1, r["mark"]), []).append(r)

    def put(name, value, unit, n, ci=None):
        metrics[name] = {"value": round(value, 4), "unit": unit, "n": n, **({"ci": {"low": round(ci[0], 4), "high": round(ci[1], 4), "level": .95}} if ci else {})}

    again = lambda x: [x[rng.randrange(len(x))] for _ in x]  # noqa: E731
    for (g, pair, a, mark), x in sorted(sets.items(), key=lambda s: (GAMES.index(s[0][0]), int(s[0][3][:-1]), s[0][1:3])):
        key = "[%s, %s agent %d, %s]" % (g, pair, a, mark)
        if len(x) != 100 or [r["seed"] for r in x] != list(range(1000, 1100)):
            raise SystemExit("%s: not the 100 starts" % key)
        put("ships_per_min" + key, rate(g, x), "lost ships a minute of play", 100, band(lambda: rate(g, again(x))))  # noqa: B023
        for name, unit in (("return", "reward of a game"), ("score", "points a game")):
            put(name + key, st.mean(r[name] for r in x), unit, 100, band(lambda: st.mean(r[name] for r in again(x))))  # noqa: B023
        for name, k in ((("reached_mini_boss", "minis_reached"), ("past_mini_boss", "minis_passed")) if g == "gunhed" else (("reached_boss", "bosses_reached"),)) + (("past_stage_1", "clears"), ("cut_off", "truncated")):
            put(name + key, sum(r[k] > 0 for r in x), "games", 100)
    for g in GAMES:
        for mark in MARKS:
            of = [[sets[g, pair, a, mark] for a in (1, 2)] for pair in PAIRS]

            def ratio(pick):
                starts = pick(list(range(100)))  # the same starts for all four agents, as they were played
                t, u = ([rate(g, [x[i] for i in starts]) for x in p] for p in of)  # noqa: B023
                return sum(t) / sum(u)

            put("taught_over_untaught[%s, %s]" % (g, mark), ratio(list), "share of the untaught pair's ships lost a minute", 4, band(lambda: ratio(again)))  # noqa: B023
            said = facts["compared"]["marks"][{"10M": "20M", "20M": "40M"}[mark]][g]
            mine = [[metrics["ships_per_min[%s, %s agent %d, %s]" % (g, pair, a, mark)]["value"] for a in (1, 2)] for pair in PAIRS]
            if any(abs(x - y) > .001 for p, q in zip(mine, (said["taught"], said["untaught"])) for x, y in zip(p, q)) or shared.read(*mine) != said["reading"]:
                raise SystemExit("%s at %s: the table says %s and the plan's comparison said %s" % (g, mark, mine, said))
    for run, a in zip(RUNS, (1, 2)):
        for g in GAMES:
            put("distance_to_teacher_at_4M[%s, agent %d]" % (g, a), facts["early_look"][run]["games"][g]["share"], "share of even buttons' distance", 1)
    metrics.update(facts["look"]["metrics"])
    return metrics


def page(m, f, res):
    row = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    fmt = lambda x: "%.4g" % x if isinstance(x, float) else str(x)  # noqa: E731
    v = lambda k, g, pair, a, own="20M": m["%s[%s, %s agent %d, %s]" % (k, g, pair, a, own)]  # noqa: E731
    two = lambda k, g, pair, own="20M": tuple(v(k, g, pair, a, own)["value"] for a in (1, 2))  # noqa: E731
    ships = lambda g, pair, own="20M": "%.2f, %.2f" % two("ships_per_min", g, pair, own)  # noqa: E731
    ratio = lambda g, own: m["taught_over_untaught[%s, %s]" % (g, own)]  # noqa: E731
    percent = lambda x: "%.0f%% (%.0f to %.0f%%)" % (100 * x["value"], 100 * x["ci"]["low"], 100 * x["ci"]["high"])  # noqa: E731
    marks = {own: f["compared"]["marks"][both] for own, both in (("10M", "20M"), ("20M", "40M"))}
    teach, fade, how, look = {g: tuple(x["ships"] for x in f["alone"][g]["80M"]) for g in GAMES}, f["fade"], f["play"], f["look"]
    apart = {own: [abs(x - y) / st.mean((x, y)) for g in GAMES for pair in PAIRS for x, y in [two("ships_per_min", g, pair, own)]] for own in MARKS}
    # Two draws of a normal lie 1.128 standard deviations apart on average. From the four pairs at 20M, and from all eight.
    spreads = {"20M": st.mean(apart["20M"]) / 1.128, "all": st.mean(apart["10M"] + apart["20M"]) / 1.128}
    chance = {k: 100 * reads_gain(1, x) for k, x in spreads.items()}
    either = {k: 100 - (100 - x) ** 2 / 100 for k, x in chance.items()}
    wide = {own: {g: [priced(p["level"], f["untaught_stretches"][g], marks[own][g]["own_frames"], spreads["all"]) for p in marks[own][g]["price"]] for g in GAMES} for own in MARKS}
    plans = {own: {g: [priced(p["level"], f["untaught_stretches"][g], marks[own][g]["own_frames"], shared.SPREAD) for p in marks[own][g]["price"]] for g in GAMES} for own in MARKS}
    assert plans == {own: {g: [p["saved"] for p in marks[own][g]["price"]] for g in GAMES} for own in MARKS}, "the untaught log isn't the one of the plan's comparison"
    at = lambda g, who, frm: next(w for w in fade[g][who] if w["from"] == frm * M)  # noqa: E731
    # The words below hold for these numbers only: whoever changes the numbers has to read them again.
    readings = {own: {g: marks[own][g]["reading"] for g in GAMES} for own in MARKS}
    assert readings == {"10M": {"gunbird": shared.GAIN, "gunhed": shared.UNREADABLE}, "20M": {"gunbird": shared.GAIN, "gunhed": shared.UNREADABLE}} and f["compared"]["proposal"].startswith("go on to 40M")
    saved = {g: [p["saved"] for p in marks["20M"][g]["price"]] for g in GAMES}
    assert wide["20M"]["gunbird"] == [{"from": 20 * M, "to": None}, {"from": 6 * M, "to": None}]
    assert saved["gunbird"] == [{"from": 20 * M, "to": None}] * 2 and saved["gunhed"] == [{"from": -16 * M, "to": 4 * M}] * 2
    assert min(min(two("ships_per_min", "gunhed", p)) for p in PAIRS) > STILL and min(two("ships_per_min", "gunbird", "taught")) > max(teach["gunbird"]) and f["compared"]["gunhed_teachers"] == "80M"
    assert look["passed"] and look["commits"][0]["sha"] == TRAINED and not look["commits"][0]["dirty"] and look["inputs"] == res["inputs"] and not any(x["value"] for x in look["metrics"].values())
    L = ["# two-games-taught - does one network learn Gunbird and Gunhed in fewer frames when our single-game agents teach it?: results", "",
        "**By the plan's marks, teaching brought a gain in Gunbird: %.0f%% fewer ships lost after 20M frames of the game, and frames saved: at least 20M with the plan's range for luck between agents, at least 6M with the wider one that we measured. In Gunhed the reading is \"not readable\": the pairs are level there.** Looked at only after the marks, and read by none of them: while it was taught, the pair was far ahead in Gunhed too, and it lost that after the teaching ended. Two agents a side give a lead, not a finding." % (100 - 100 * ratio("gunbird", "20M")["value"]), "",
        "Ships lost a minute in 100 test games, after 20M frames of that game. Lower is better.", "",
        row("Game", "Taught, agents 1 and 2", "Untaught, agents 1 and 2", "Taught against untaught", "The plan's reading"), "|---|---|---|---|---|",
        *(row(n, ships(g, "taught"), ships(g, "untaught"), percent(ratio(g, "20M")), "**%s**" % marks["20M"][g]["reading"].capitalize()) for g, n in (("gunbird", "Gunbird, stage 1"), ("gunhed", "Gunhed"))), "",
        "The ranges are 95%, for luck in the test games alone.", "",
        "**By the plan's table this means: go on to 40M frames of each game, to see whether the lead lasts.** Zoey decides.", "",
        "Four limits belong beside these numbers:", "",
        "- **\"Not readable\" in Gunhed doesn't mean that teaching does nothing.** By the plan's table a true gain of 15% reads as one only 49% of the time, and one of 10% only 22%.",
        "- **Our agents differ more than the plan assumed** (added after the results): the two agents of a pair lie %.0f to %.0f%% apart at 20M frames and %.0f to %.0f%% at 10M, not about 5.5%%. So the mark reads \"a gain\" by chance alone in about %.0f%% of cases a game (with the spread at 20M) to %.0f%% (with all eight pairs), not in 1.5%%; in at least one of the two games in about %.0f to %.0f%%. So few pairs hardly fix a spread. Gunbird's lead also shows at 10M frames and all through the training logs, but those are the same four agents." % (*(100 * x for own in ("20M", "10M") for x in (min(apart[own]), max(apart[own]))), chance["20M"], chance["all"], either["20M"], either["all"]),
        "- **The teachers' own training isn't counted:** 80M frames for each of the four.",
        "- **Ships lost a minute is a weak measure in Gunhed.** A ship that never moves and only shoots loses %.2f a minute, fewer than any agent in this table. That number has no range." % STILL, "",
        "Experiment `%s`, two agents (seeds 1 and 2) from scratch to 40M frames each, 20M of each game, trained on 2026-12-28 at research `%s`, exploratory. Compared with the untaught pair of `2026-12-27-two-games` at equal frames. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py)." % (res["experiment"], TRAINED[:8]), "",
        "![Ships lost a minute in both games, in the test games and in training](figures/answer.png)", "",
        "## The marks", "", "A gain needs a mean at least 15% lower and both taught agents under both untaught ones. 20M decides; 10M is shown beside it.", "",
        row("Game", "Frames of it", "Taught", "Untaught", "Taught against untaught", "Reading"), "|---|---|---|---|---|---|"]
    L += [row(g.capitalize(), own, ships(g, "taught", own), ships(g, "untaught", own), percent(ratio(g, own)), marks[own][g]["reading"]) for g in GAMES for own in MARKS]
    L += ["", "- **Gunhed at 10M:** the taught pair is %.0f%% worse on average. That comes from agent 2 (%.2f); agent 1 lies between the untaught ones. It is 2M frames after the teachers' pull had ended; see below." % (100 * ratio("gunhed", "10M")["value"] - 100, two("ships_per_min", "gunhed", "taught", "10M")[1]),
        "- **The teachers themselves** lose %.2f and %.2f in Gunbird and %.2f and %.2f in Gunhed. No taught agent was as good at 10M or 20M; at 5M three of the four numbers were close (below)." % (*teach["gunbird"], *teach["gunhed"]), "",
        "## Frames saved", "", "After how many frames of a game was the untaught pair as good, less the frames the taught pair had? From the training logs. The plan's range lets two agents trained alike differ by 5.5%%. That is too narrow, so the last column has the spread of all eight pairs, %.0f%% (added after the results)." % (100 * spreads["all"]), "",
        row("Game", "Frames of it", "Agent", "As good as after, by the plan's range", "Frames saved, by the plan's range", "Frames saved, by the measured spread"), "|---|---|---|---|---|---|"]
    give = lambda x: "%dM or more" % (x["from"] // M) if x["to"] is None else "%dM to %dM" % (x["from"] // M, x["to"] // M)  # noqa: E731
    L += [row(g.capitalize(), own, k + 1, p["words"], give(p["saved"]), give(wide[own][g][k])) for g in GAMES for own in MARKS for k, p in enumerate(marks[own][g]["price"])]
    L += ["", "The untaught pair trained to 40M frames of each game, so \"or more\" is where its log ends. In Gunhed the untaught agents hardly change for long stretches, so a small difference in ships moves the range by many frames.", ""]
    L += after(m, f, row, two, ships, at)
    L += agent2(how, row)
    L += ["## What the plan expected, and what follows", "",
        "- **Expected:** fewer ships lost at 10M frames, with a smaller lead at 20M. In Gunbird the lead is there at both, and about as large (%.0f%% and %.0f%%). In Gunhed it is there at neither, only earlier, while the teachers pulled." % tuple(100 - 100 * ratio("gunbird", own)["value"] for own in MARKS),
        "- **What follows,** by the plan's table: a gain in one game and no loss at 20M in the other means going on to 40M.",
        "- **Worth thinking about before that** (ours, not the plan's): a pull that ends later or never quite reaches 0, since Gunhed's lead and part of Gunbird's went when it ended. That is another run, and nothing here tests it.", "",
        "## What this can't say", "",
        "- **Whether the lead lasts** to 40M frames of each game.",
        "- **Whether another strength or length of the pull would do better:** only one was tried.",
        "- **How much comes from the teachers' habits,** and why the lead shrank when the pull ended.",
        "- **Anything about learning from stored games.** Here the student plays, and the teacher answers live for every picture.", "",
        "## Verdicts", "", "| Claim | Verdict | Evidence |", "|---|---|---|", "", "No claim is under test.", "", "## Metrics", "", "| Metric | Value | Unit | n | CI |", "|---|---|---|---|---|"]
    L += ["| %s | %s | %s | %d | %s |" % (k, fmt(x["value"]), x["unit"], x["n"], "[%s, %s] at 0.95" % (fmt(x["ci"]["low"]), fmt(x["ci"]["high"])) if "ci" in x else "") for k, x in m.items()]
    early, speed, status = f["early_look"], f["speed"], f["status"]
    share = lambda run: ", ".join("%s %.2f" % (g.capitalize(), early[run]["games"][g]["share"]) for g in GAMES)  # noqa: E731
    L += ["", "## Checks", "", *f["checks"],
        "- **On the real games** (`--stage look`, on the Mac, at the commit that trained, run after the training): passed. No difference to the untaught build with the pull at weight 0, none to the single-game code in %d new games, and none in the pay of %s stored Gunbird credits." % (look["control"]["games"], "{:,}".format(look["stored"]["credits"])),
        "- **The early look at 4M frames** (2M of each game) passed in both games and both agents. Distance to the teacher as a share of what even buttons would have, limit 0.75: agent 1 %s; agent 2 %s." % (share("four-seed1"), share("four-seed2")),
        "- **The speed test on the PC's card:** %s decisions a second, %.0f%% of the untaught code's 1,456 the same night; the limit was 60%%. Card %.1f GB of at most 9." % ("{:,.0f}".format(speed["decisions_per_s"]), 100 * speed["decisions_per_s"] / speed["untaught_decisions_per_s"], speed["gpu_gb"]),
        "- **With the real 80M teachers on the real games, tiny runs on the Mac before the training** (12 rounds each) were mixed. In Gunhed the pull brought both students nearer to the teacher (0.77 and 0.65 of even buttons' distance; 1.03 and 1.02 without it). In Gunbird they came nearer in rounds 2 to 8 and lost it again: 1.05 and 1.02 over the last six rounds, 1.03 and 1.04 without. On fixed stored pictures, a third seed with the pull reached 0.34 in Gunbird and only 1.06 in Gunhed; it has no run without the pull beside it.",
        "- **The pause with a made-up watcher, on the PC's card:** passed. **With the PC's own watcher and a real full screen it hasn't passed,** as for the untaught pair: that test was put off. No pause came during this training.",
        "- **games.csv against the plan's own comparison:** `analysis/reading.py` stops if the ships lost a minute or a reading differ.", "",
        "## Deviations from the plan", "",
        "Nothing in the training, the pull or the marks changed after the approval. Only checks before the training did:", "",
        "- **The device check's picture size and limits:** they were written on the Mac's small made-up pictures. One part built its teacher for that size, and two limits failed at the training's 160x112.",
        "- **How far a distance taken the wrong way round must lie from the right one:** 1% instead of 2%. On the card's own draw it lay 1.6% away while the distance itself was right. The match is still held to 0.1%, so a distance taken the wrong way round still fails.",
        "- **The training started at 04:21,** not at about 02:45, after those two fixes. It took %.1f hours; planned were 3.2 to 4.1." % (status["worked_min"] / 60),
        "- **The checks on the real games ran at the trained commit only after the training.**",
        "- **Added after the marks were read,** with no mark of their own: the test games at 5M frames of each game (`analysis/early_games.py`, the same code and starts with another mark), the section on the end of the pull, the one on agent 2 in Gunhed, and the wider spread between agents with what follows from it.",
        "- **results.json is marked exploratory,** since the training isn't repeated (plan.md, \"Budget\"). Its `inputs` are those of the commit that trained. `env` lists the Mac's packages, where the test games ran; the PC's come from the same requirements.txt.", "",
        "## Figures", "", "The first is at the top of the page.", "", "![Gunhed: what changes when the pull ends](figures/gunhed-after-the-pull.png)", "", "![Gunbird: what changes when the pull ends](figures/gunbird-after-the-pull.png)", "",
        "## Reproduce", "", "```sh", "python3 experiments/%s/analysis/reading.py" % res["experiment"], "uv run --with matplotlib==3.10.3 experiments/%s/analysis/figures.py" % res["experiment"], "```", "",
        "That writes this page, results.json and the figures again from the numbers kept beside them, in seconds. The training isn't repeated. The checks are `./run.sh --smoke` and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs> --stored <stored Gunbird games>`, about %.0f minutes, with the plan's tolerances: `single_game_differences` 0 and `untaught_differences` 0." % (look["wall_clock_s"] / 60), "",
        "## Notes", "", "- **Training:** no fault, no pause, no restart. Peak on the card %.1f GB. No downloads." % status["gpu_peak_gb"], "- **Test games:** 1,600 for the taught pair and the untaught pair at 10M, of which 400 at 5M weren't planned; %d cut off at 10 minutes." % sum(x["value"] for k, x in m.items() if k.startswith("cut_off")), ""]
    return "\n".join(L)


def after(m, f, row, two, ships, at):
    """The section on the end of the pull."""
    teach = {g: tuple(x["ships"] for x in f["alone"][g]["80M"]) for g in GAMES}
    v5 = lambda k, g: tuple(m["%s[%s, taught agent %d, 5M]" % (k, g, a)]["value"] for a in (1, 2))  # noqa: E731
    who = [("taught", 1), ("taught", 2), ("untaught", 1), ("untaught", 2)]
    get = lambda g, k, frm, whom=who: [at(g, "%s %d" % w, frm)[k] for w in whom]  # noqa: E731
    pair = who[:2]
    logs = load("curves.json")["gunhed"]
    best = [min(p["ships"] for p in logs["taught %d" % a] if p["x"] > 10 * M) for a in (1, 2)]
    swing = [next(p["ships"] for p in logs["untaught 1"] if p["x"] == x * M) for x in (5.5, 6.5, 8)]
    # What the words say.
    assert all(b > 1.15 * a for a, b in zip(get("gunhed", "ships", 4, pair), best)) and swing[1] > 1.3 * swing[0] and swing[2] < 1.03 * swing[0]
    assert all(a < b for g in GAMES for a, b in zip(get(g, "share", 7, pair), get(g, "share_just_before_the_end", 8, pair)))
    hed5, hed10, bird5, bird10 = v5("ships_per_min", "gunhed"), two("ships_per_min", "gunhed", "taught", "10M"), v5("ships_per_min", "gunbird"), two("ships_per_min", "gunbird", "taught", "10M")
    assert max(hed5) < min(two("ships_per_min", "gunhed", "untaught", "10M")) and max(hed5) < 1.08 and all(b > 1.3 * a for a, b in zip(hed5, hed10)) and all(b > 1.2 * a for a, b in zip(bird5, bird10))
    assert abs(bird5[0] - max(teach["gunbird"])) < .02 and min(teach["gunhed"]) < hed5[1] < max(teach["gunhed"]) and v5("past_stage_1", "gunbird") == (12, 2) and two("past_stage_1", "gunbird", "taught", "10M") == two("past_stage_1", "gunbird", "taught") == (0, 0)
    assert all(1 < a / b < 1.1 for a, b in zip(v5("ships_per_min", "gunhed"), reversed(teach["gunhed"])))
    assert all(b > 1.6 * a for a, b in zip(get("gunhed", "share", 4, pair), get("gunhed", "share", 7, pair))) and all(b - a < .12 for a, b in zip(get("gunhed", "ships", 4, pair), get("gunhed", "ships", 7, pair)))
    assert all(b < .56 * a for a, b in zip(get("gunhed", "return", 7, pair), get("gunhed", "return", 9, pair))) and all(abs(a - b) < .09 for a, b in zip(get("gunhed", "shot_share", 7, pair), get("gunhed", "shot_share", 9, pair)))
    pay = lambda k, frm: [at("gunhed", "taught %d" % a, frm)["pay_a_game"][k] for a in (1, 2)]  # noqa: E731
    lines = lambda name, g, k, d=2: row(name, *(" / ".join("-" if x is None else "%.*f" % (d, x) for x in get(g, k, frm, pair)) for frm in (4, 6, 7, 8, 9, 10)))  # noqa: E731
    head = [row("Frames of the game", "4M to 6M", "6M to 7M", "7M to 8M", "8M to 9M", "9M to 10M", "10M to 12M"), "|---|---|---|---|---|---|---|", row("Weight of the pull, mean", *("%.2f" % at("gunhed", "taught 1", frm)["weight"] for frm in (4, 6, 7, 8, 9, 10)))]
    table = lambda g, boss: [*head, lines("Distance to the teacher, share of even buttons'", g, "share"), lines("Ships lost a minute", g, "ships"), lines("... before the " + boss, g, "ships_before"), lines("... at the " + boss, g, "ships_at"), lines("Share of the play at the " + boss, g, "time_at"),  # noqa: E731
        lines("Return of a game", g, "return", 1), lines("Randomness of move and shot", g, "entropy_move_shot"), lines("Shot held", g, "shot_share"),
        row("Ships lost a minute, untaught pair", *(" / ".join("%.2f" % x for x in get(g, "ships", frm, who[2:])) for frm in (4, 6, 7, 8, 9, 10))), ""]
    return ["## When the pull ends (added after the marks were read)", "", "No mark reads this section. The teachers' pull fell to 0 at 8M frames of each game.", "",
        "**In Gunhed the taught pair played nearly as well as its teachers while it was taught, and lost that within 2M frames of the pull's end.** The test games at 5M frames were added to check what the training logs showed. 5M is the only network stored from the taught stretch, so it wasn't picked for its result. Networks are also stored at 15M; those weren't played.", "",
        row("Ships lost a minute, 100 test games", "Taught, 5M", "Taught, 10M", "Taught, 20M", "Untaught, 10M", "Untaught, 20M", "Teachers"), "|---|---|---|---|---|---|---|",
        *(row(g.capitalize(), "**%.2f, %.2f**" % v5("ships_per_min", g), ships(g, "taught", "10M"), ships(g, "taught"), ships(g, "untaught", "10M"), ships(g, "untaught"), "%.2f, %.2f" % teach[g]) for g in GAMES), "",
        "The teachers are crossed: agent 1's teacher is the second number, agent 2's the first. In Gunhed at 5M each agent lost %.0f and %.0f%% more ships than its own teacher." % tuple(100 * a / b - 100 for a, b in zip(hed5, reversed(teach["gunhed"]))), "",
        "- **Gunhed:** at 5M they reached the first mini-boss in %d and %d of 100 games and got past it in %d and %d; at 10M they reached it in %d and %d, at 20M in %d and %d." % (*v5("reached_mini_boss", "gunhed"), *v5("past_mini_boss", "gunhed"), *two("reached_mini_boss", "gunhed", "taught", "10M"), *two("reached_mini_boss", "gunhed", "taught")),
        "- **Gunbird lost some too, but stayed ahead.** At 5M agent 1 was as good as the teachers, and the two got past stage 1 in %d and %d of 100 games. At 10M and 20M neither did." % v5("past_stage_1", "gunbird"),
        "- **There are no test games of the untaught pair at 5M.** In the training logs it lost %.2f and %.2f in Gunhed between 4M and 6M." % tuple(get("gunhed", "ships", 4, who[2:])), "",
        "**What changes first,** from the training logs, agent 1 / agent 2. A rate in training isn't a test game's: the agent changes while it plays, and a window cuts games off. So compare along a row, not with the table above.", "",
        "Gunhed:", "", *table("gunhed", "first mini-boss"), "Gunbird:", "", *table("gunbird", "first boss"),
        "The distance is measured only while the teachers pull, so there is none after 8M. In the last few iterations before that it was still growing: %.2f / %.2f in Gunhed and %.2f / %.2f in Gunbird." % tuple(x for g in ("gunhed", "gunbird") for x in get(g, "share_just_before_the_end", 8, pair)), "",
        "- **First the choices move away from the teacher's,** while the pull still fades (6M to 8M). In Gunhed the agents hardly lose more ships yet.",
        "- **Then, once the pull is gone** (from 8M in Gunhed for agent 1, a little later for agent 2), they lose more ships, both before the mini-boss and at it, and spend less of the play there.",
        "- **Their own reward falls as well.** In Gunhed a training game's return went from %.0f and %.0f (7M to 8M) to %.0f and %.0f (9M to 10M). Nearly all of that is less new ground (%.0f and %.0f to %.0f and %.0f) and less scoring. So they didn't trade ships for more reward." % (*get("gunhed", "return", 7, pair), *get("gunhed", "return", 9, pair), *pay("scroll", 7), *pay("scroll", 9)),
        "- **The shot changes little,** and they get a little surer of their moves, in Gunbird more than in Gunhed.",
        "- **Why it happens is open.** The drop comes in both agents, at or soon after the pull's end, and from 10M to 20M neither gets back to its earlier level in any half million frames (at best %.2f and %.2f, from %.2f and %.2f). The untaught pair has swings too: its agent 1 went from %.2f to %.2f ships a minute between 5M and 6.5M, with no pull, but it was back at %.2f by 8M. Only one fade was tried, so this shows no cause." % (*best, *get("gunhed", "ships", 4, pair), *swing), ""]


def agent2(how, row):
    """The section on agent 2 in Gunhed at 10M."""
    who = ("taught 1, 10M", "taught 2, 10M", "untaught 1, 10M", "untaught 2, 10M", "alone 2, 10M", "alone 1, 80M")
    x = [how[w] for w in who]
    far = [w["reached"]["100000"]["games"] for w in x]
    assert far[:5] == [42, 9, 34, 63, 9] and all(min(w[k] for w in x if w is not x[1]) <= x[1][k] <= max(w[k] for w in x if w is not x[1]) for k in ("shot_held", "shot_presses_per_s")) and x[1]["lost_in_first_section"] > .9
    pc = lambda k: ["%.0f%%" % (100 * w[k]) for w in x]  # noqa: E731
    near = [w["reached"]["5000"]["score_there"] for w in x[:2]]
    assert abs(near[0] / near[1] - 1) < .05
    return ["## Agent 2 in Gunhed at 10M (added after the marks were read)", "", "It lost 1.92 ships a minute there and scored 7,648 a game, agent 1 1.47 and 18,698. Was it the shot? Read from the stored test games, 100 each; no mark reads it.", "",
        row("", "Taught 1", "**Taught 2**", "Untaught 1", "Untaught 2", "Alone 2, 10M", "Teacher of taught 2"), "|---|---|---|---|---|---|---|",
        row("Shot held, share of the decisions", *pc("shot_held")), row("Shot presses a second", *("%.1f" % w["shot_presses_per_s"] for w in x)), row("Games that reach the level's second section", *far), row("Ships lost in the first section", *pc("lost_in_first_section")),
        row("No direction pressed", *pc("no_direction")), row("Time in the bottom right corner", *pc("in_the_corner")), "",
        "- **It isn't the shot.** Agent 2 holds and presses it within the range of the others.",
        "- **It doesn't get far.** It loses its ships shortly before the second section. Up to the same place (5,000 pixels) it scores what agent 1 does: %.0f against %.0f. So the low score comes mostly from short games." % (near[1], near[0]),
        "- **It followed its teacher as closely as agent 1** during the fade (up to 8M; the table above), so it wasn't taught worse by that measure.",
        "- **It isn't special to teaching:** agent 2 that learned Gunhed alone gets as far as seldom at 10M.",
        "- **By 20M it is the better of the two again** (1.29). Why it fails at that stretch at 10M isn't measured. The stored games don't hold how sure it was of its buttons; in the training log both were about equally sure.", ""]


def main():
    facts = load("facts.json")
    m = measure(facts)
    if set(facts["frames"].values()) != {40_001_536} or any(facts["halted"]) or facts["status"]["paused"]:
        raise SystemExit("the notes on the run don't hold")
    s = facts["status"]
    began, wall = datetime.datetime.fromtimestamp(s["t"] - 60 * s["worked_min"], datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), round(60 * s["worked_min"], 1)
    marks = facts["compared"]["marks"]["40M"]
    res = {"schema": 1, "experiment": os.path.basename(HERE), "date": "2026-12-28", "commits": [{"repo": "research", "sha": TRAINED, "dirty": False}, {"repo": "game-transformer-harness", "sha": HARNESS, "dirty": False}], "inputs": facts["look"]["inputs"], "exploratory": True, "tests": [], "verdicts": {},
        "metrics": m, "seeds": [1, 2], "wall_clock_s": wall, "invocations": [{"start": began, "wall_s": wall, "sha": TRAINED, "dirty": False}], "env": {**facts["env"], "gpu": "NVIDIA GeForce RTX 3080 (the training, on TheaterPC; the rest of env is the Mac's)"},
        "reading": {g: {"at": "20M frames of the game", **{k: x[k] for k in ("taught", "untaught", "ratio", "reading")}} for g, x in marks.items()}, "proposal": facts["compared"]["proposal"]}
    for name, x in (("results.json", json.dumps(res, indent=2) + "\n"), ("results.md", page(m, facts, res))):
        with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(x)
    print(json.dumps(res["reading"]))


if __name__ == "__main__":
    main()
