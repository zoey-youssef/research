"""Writes ../results.json and ../results.md from games.csv, curves.json, facts.json and parking.json here, and from the stored run's in 2026-12-27-two-games-taught. Standard library only: python3 analysis/reading.py. The rules are
marks.py's."""

import csv
import datetime
import json
import os
import random
import statistics as st

import marks

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
STORED = os.path.join(os.path.dirname(HERE), "2026-12-27-two-games-taught")
GAMES, MARKS, FPS, DRAWS = ("gunhed", "gunbird"), ("10M", "20M"), {"gunbird": 59.29, "gunhed": 59.82}, 4000
COUNTS = {"gunhed": (("reached_mini_boss", "minis_reached"), ("past_mini_boss", "minis_passed")), "gunbird": (("reached_boss", "bosses_reached"),)}
STILL = {"ships": 1.00, "reached": 74, "passed": 0, "return": 79.9}
"""Gunhed played by a ship that never moves and only shoots, 100 games: experiments/2026-12-26-gunhed-color/results.md. Typed from there."""
TEACHERS = {"reached": (54, 55), "passed": (3, 3)}
"""The teachers' games of 100 that reach and pass Gunhed's first mini-boss: experiments/2026-12-27-gunhed-longer/results.md. Typed from there."""


def load(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return json.load(f)


def table(folder, **only):
    out = {}
    with open(os.path.join(folder, "analysis", "games.csv"), encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if all(r[k] == v for k, v in only.items()):
                out.setdefault((r["game"], int(r["run"][-1]), r["mark"]), []).append({k: float(v) for k, v in r.items() if k not in ("pair", "game", "run", "mark")})
    return out


def rate(game, rows):
    ships, frames = (("ships_stage1",), "frames_stage1") if game == "gunbird" else (("ships_before", "ships_at", "ships_after"), "frames")
    return sum(r[k] for r in rows for k in ships) / (sum(r[frames] for r in rows) / FPS[game] / 60)


def band(draw):
    xs = sorted(draw() for _ in range(DRAWS))
    return xs[int(.025 * DRAWS)], xs[int(.975 * DRAWS) - 1]


def measure(facts):
    here, stored, rng, m = table(HERE), table(STORED, pair="taught"), random.Random(1), {}

    def put(name, value, unit, n, ci=None):
        m[name] = {"value": round(value, 4), "unit": unit, "n": n, **({"ci": {"low": round(ci[0], 4), "high": round(ci[1], 4), "level": .95}} if ci else {})}

    again = lambda x: [x[rng.randrange(len(x))] for _ in x]  # noqa: E731
    for g in GAMES:
        for mark in MARKS:
            for a in (1, 2):
                x, key = here[g, a, mark], "[%s, agent %d, %s]" % (g, a, mark)
                if [r["seed"] for r in x] != list(range(1000, 1100)):
                    raise SystemExit("%s: not the 100 starts" % key)
                put("ships_per_min" + key, rate(g, x), "lost ships a minute of play", 100, band(lambda: rate(g, again(x))))  # noqa: B023
                for name, unit in (("return", "reward of a game"), ("score", "points a game")):
                    put(name + key, st.mean(r[name] for r in x), unit, 100, band(lambda: st.mean(r[name] for r in again(x))))  # noqa: B023
                for name, k in (*COUNTS[g], ("past_stage_1", "clears"), ("cut_off", "truncated")):
                    put(name + key, sum(r[k] > 0 for r in x), "games", 100)
                put("distance_to_teacher" + key, facts["distance"][g][mark][a - 1], "share of even buttons' distance", 1)

            def ratio(pick):
                at = pick(list(range(100)))  # the same starts for all four agents, as they were played
                mine, theirs = (sum(rate(g, [t[g, a, mark][i] for i in at]) for a in (1, 2)) for t in (here, stored))  # noqa: B023
                return mine / theirs

            put("stays_over_stored[%s, %s]" % (g, mark), ratio(list), "share of the stored pair's ships lost a minute", 4, band(lambda: ratio(again)))  # noqa: B023
    m.update(facts["look"]["metrics"])
    return m


def parking(row):
    """The section on parking."""
    p = load(HERE, "analysis", "parking.json")
    now, old, teach = p["stays 20M"], p["stored 20M"], p["teachers"]
    pc = lambda xs, k, d=0: ", ".join("%.*f%%" % (d, 100 * x[k]) for x in xs)  # noqa: E731
    # What the words say.
    assert max(x["unmoved"] for x in now) < min(x["unmoved"] for x in old) and max(x["longest_stay_s"] for x in now) < 6 and max(x["parked"] for x in now) < .005 and all(a["in_the_corner"] < b["in_the_corner"] for a, b in zip(now, old)) and abs(now[1]["in_the_corner"] - teach[0]["in_the_corner"]) < .02
    return ["## Do they just park? (counted after the marks were read)", "", "No mark reads this. From the steps of the stored test games of Gunhed, 100 each, agents 1 and 2; a step is 4 frames.", "",
        row("", "Steps in which the ship stays where it is", "Time spent within 16 pixels for 5 s or longer", "Longest such stay", "Time in the bottom right corner"), "|---|---|---|---|---|",
        *(row(name, pc(p[k], "unmoved"), pc(p[k], "parked", 1), ", ".join("%.0f s" % x["longest_stay_s"] for x in p[k]), pc(p[k], "in_the_corner")) for k, name in (("stays 10M", "This run, 10M"), ("stays 20M", "**This run, 20M**"), ("stored 10M", "Stored run, 10M"), ("stored 20M", "Stored run, 20M"), ("teachers", "Teachers"))), "",
        "- **The gain over the stored run isn't longer parking.** At 20M the agents whose pull ended stand still more, and are in the corner more.",
        "- **Agent 2 is in the bottom right corner %.0f%% of the time,** as its teacher is (%.0f%%). So it may play much like a slowly moving parked ship there; that isn't tested." % (100 * now[1]["in_the_corner"], 100 * teach[0]["in_the_corner"]), ""]


def page(m, f, res, said, teach, alone):
    row = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    fmt = lambda x: "%.4g" % x if isinstance(x, float) else str(x)  # noqa: E731
    two = lambda k, g, own="20M": tuple(m["%s[%s, agent %d, %s]" % (k, g, a, own)]["value"] for a in (1, 2))  # noqa: E731
    old = load(STORED, "results.json")["metrics"]
    was = lambda k, g, own="20M": tuple(old["%s[%s, taught agent %d, %s]" % (k, g, a, own)]["value"] for a in (1, 2))  # noqa: E731
    pair = lambda x, d=2: "%.*f, %.*f" % (d, x[0], d, x[1])  # noqa: E731
    percent = lambda g, own: (lambda x: "%.0f%% (%.0f to %.0f%%)" % (100 * x["value"], 100 * x["ci"]["low"], 100 * x["ci"]["high"]))(m["stays_over_stored[%s, %s]" % (g, own)])  # noqa: E731
    # The words below hold for these numbers only: whoever changes the numbers has to read them again.
    assert said["drop"] == "stays away" and said["distance"] == {"10M": "close", "20M": "close"} and set(said["teachers"].values()) == {"level"} and said["warning"] is None and set(said["gunbird"].values()) == {"lower"}
    assert all(x["same"] and not x["resumed_at"] for x in f["same"]) and not f["early"]["stop"] and f["look"]["passed"] and f["weight"] == [.25] and not any(x["value"] for x in f["look"]["metrics"].values())
    assert min(two("ships_per_min", "gunhed")) < STILL["ships"] < max(two("ships_per_min", "gunhed")) and max(two("reached_mini_boss", "gunhed")) < STILL["reached"] and max(two("return", "gunhed")) < STILL["return"]
    curves, dist = load(HERE, "analysis", "curves.json"), f["distance"]["gunhed"]
    late = lambda who, g="gunhed": tuple(max(p["ships"] for p in curves[g]["%s %d" % (who, a)] if p["to"] > 8e6) for a in (1, 2))  # noqa: E731
    span = [x for k, v in dist.items() if int(k[:-1]) > 6 for x in v]
    speed, status, look = f["speed"], f["status"], f["look"]
    L = ["# two-games-pull-stays - does the drop stay away if the teachers' pull doesn't end?: results", "",
        "**By the plan's marks, yes: it stays away.** With the teachers' pull kept at a quarter, both agents still play Gunhed at their teachers' level after 20M frames of it. In the stored run, whose pull ended at 8M, that level was gone by 10M. They are level with their teachers, not better, and they still play much like them. **So this shows that the pull holds them there, not that the skill is their own.** Two agents give a lead, not a finding.", "",
        "100 test games for each agent, after 20M frames of the game. Fewer ships lost is better.", "",
        row("", "This run, agents 1 and 2", "Stored run, agents 1 and 2", "Teachers"), "|---|---|---|---|",
        row("**Gunhed**, ships lost a minute", "**%s**" % pair(two("ships_per_min", "gunhed")), pair(was("ships_per_min", "gunhed")), pair(teach["gunhed"])),
        row("Gunhed, games that reach the first mini-boss", "**%d, %d**" % two("reached_mini_boss", "gunhed"), "%d, %d" % was("reached_mini_boss", "gunhed"), "%d, %d" % TEACHERS["reached"]),
        row("Gunbird, ships lost a minute in stage 1", pair(two("ships_per_min", "gunbird")), pair(was("ships_per_min", "gunbird")), pair(teach["gunbird"])), "",
        "The teachers are crossed: agent 1's is the second number, agent 2's the first. Agent for agent the students are a little behind in Gunhed: they reach the mini-boss in %d games against %d and in %d against %d, and earn %.1f a game against %.1f and %.1f against %.1f." % (*(x for a in (0, 1) for x in (two("reached_mini_boss", "gunhed")[a], TEACHERS["reached"][1 - a])), *(x for a in (0, 1) for x in (two("return", "gunhed")[a], alone[1 - a]["return"]))), "",
        "**In Gunhed neither number shows play beyond a parked ship.** A ship that never moves and only shoots loses %.2f ships a minute, about as few as these agents and their teachers; it reaches the mini-boss more often than any of them, in %d of 100 games, and earns more, %.1f a game. So \"their teachers' level\" isn't a high one there. For better play Gunbird is the stronger evidence: fewer ships lost than in the stored run, and stage 1 passed in %d and %d of 100 games (stored run: %d and %d). By the plan it can't say whether the drop stays away." % (STILL["ships"], STILL["reached"], STILL["return"], *two("past_stage_1", "gunbird"), *was("past_stage_1", "gunbird")), "",
        "**What the plan proposes next:** let go. Go on from the states stored here with a slow fade of the pull to 0, beside the same agents with the pull kept. Only that shows whether the skill is theirs. Zoey decides.", "",
        "![Ships lost a minute in both games, in the test games and in training](figures/answer.png)", "",
        "Experiment `%s`, two agents (seeds 1 and 2) from scratch to 40M frames each, 20M of each game, trained on 2026-12-28 at research `%s`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py)." % (res["experiment"], res["commits"][0]["sha"][:8]), "",
        "## The marks", "", "### 1. Does the drop stay away?", "",
        "\"Lower\" needs a mean at least 15%% under the stored pair's, and both agents under both of its agents. \"Held\" in Gunhed needs that, and both agents at the first mini-boss in at least 30 of 100 games. A parked ship that only shoots would pass both parts, with %d games at the mini-boss, so \"held\" says that the level stayed, not that it is good play." % STILL["reached"], "",
        row("Game", "Frames of it", "This run", "Stored run", "This run against the stored", "Reach the mini-boss", "Reading"), "|---|---|---|---|---|---|---|"]
    L += [row(g.capitalize(), own, pair(two("ships_per_min", g, own)), pair(was("ships_per_min", g, own)), percent(g, own), "%d, %d" % two("reached_mini_boss", g, own) if g == "gunhed" else "-", "**%s**" % said[g][own] if g == "gunhed" else said[g][own]) for g in GAMES for own in MARKS]
    L += ["", "The ranges are 95%, for luck in the test games alone, not for luck between agents.", "",
        "- **Held at both marks is the plan's \"it stays away\".** If the drop were to come as before, the plan's odds for this reading are 0%; if half of the lead were lost, also 0%.",
        "- **Gunbird can't answer the question,** as the plan says: its drop was small. It is there to warn if the pull costs something, and it gives no warning: the agents lose fewer ships there than the stored ones, and get past stage 1 in %d and %d of 100 games (stored run: %d and %d)." % (*two("past_stage_1", "gunbird"), *was("past_stage_1", "gunbird")), "",
        "### 2. Better than the teachers, or level?", "",
        "**Level in both games, as far as two agents can tell.** \"Better\" in Gunhed needs a mean of at most 0.82 and both agents past the first mini-boss in at least 10 of 100 games; it is %.2f, and %d and %d games. In Gunbird it needs a mean of at most 1.13; it is %.2f." % (sum(two("ships_per_min", "gunhed")) / 2, *two("past_mini_boss", "gunhed"), sum(two("ships_per_min", "gunbird")) / 2), "",
        "### 3. Do they still play like their teachers?", "",
        "**Yes: close.** Over the last 1M frames before each mark the distance to the teacher in Gunhed is %s at 10M and %s at 20M, as a share of what even buttons would have. The plan calls up to 0.35 close. It is measured in the training's own games, not in the test games. From 6M on it stays between %.2f and %.2f in every stretch of 1M frames; in the stored run it had risen to 0.45 and 0.43 when the pull ended." % (pair(dist["10M"]), pair(dist["20M"]), min(span), max(span)), "",
        "By the plan's table that means: they are held at the teachers' level. Whether they would keep it alone stays open.", "",
        "## The training's own games", "", "No mark reads this. The agents change while they play these games, so the numbers aren't a test's. Ships lost a minute in Gunhed, agent 1 / agent 2:", "",
        row("Frames of the game", *("%dM to %dM" % (k, k + 2) for k in range(4, 20, 2))), "|" + "---|" * 9]
    for who, name in (("stays", "This run"), ("stored", "Stored run")):
        L.append(row(name, *(" / ".join("%.2f" % st.mean(p["ships"] for p in curves["gunhed"]["%s %d" % (who, a)] if k * 1e6 < p["to"] <= (k + 2) * 1e6) for a in (1, 2)) for k in range(4, 20, 2))))
    L += ["", "- **After 8M frames no stretch of 1M frames was worse than %.2f and %.2f** in this run; the stored run's worst were %.2f and %.2f." % (*late("stays"), *late("stored")),
        "- **The early look at 10M frames** let the runs go on: %.2f and %.2f ships a minute from 9M to 10M. It stops them at 1.35 for both." % tuple(f["early"]["lost"]), "",
        *parking(row), "## What this can't say", "",
        "- **Whether the skill is the agents' own.** Copying the teacher alone would look the same: level with them and close to them.",
        "- **Whether another strength of the pull would do as well or better.** Only a quarter was tried.",
        "- **Anything about new agents.** These are the same two seeds, two agents a side.",
        "- **Whether they play Gunhed better than a parked ship.** One that never moves and only shoots loses %.2f ships a minute, reaches the first mini-boss in %d of 100 games, never passes it, and earns %.1f a game; these agents earn %.1f and %.1f. So neither part of \"held\" shows better play than that. The plan's guard is the distance to the teacher: it shows that they play like their teachers, not that this is good play." % (STILL["ships"], STILL["reached"], STILL["return"], *two("return", "gunhed")),
        "- **Whether teachers are worth their own training,** 80M frames each.", "",
        "## Verdicts", "", "| Claim | Verdict | Evidence |", "|---|---|---|", "", "No claim is under test.", "", "## Metrics", "", "| Metric | Value | Unit | n | CI |", "|---|---|---|---|---|"]
    L += ["| %s | %s | %s | %d | %s |" % (k, fmt(x["value"]), x["unit"], x["n"], "[%s, %s] at 0.95" % (fmt(x["ci"]["low"]), fmt(x["ci"]["high"])) if "ci" in x else "") for k, x in m.items()]
    L += ["", "## Checks", "", *f["checks"],
        "- **It is the stored run up to where the pulls part:** at 10M frames in all, 5M of each game, every number of both networks is the stored run's. Neither run was ever paused or restarted. The pulls part at 12M.",
        "- **On the real games** (`--stage look`, on the Mac, at the commit that trained, run after the training): passed. No difference to the untaught build with the pull at weight 0, none to the single-game code in %d new games, and none in the pay of %s stored Gunbird credits." % (look["control"]["games"], "{:,}".format(look["stored"]["credits"])),
        "- **The speed test on the PC's card:** {:,.0f} decisions a second, {:.0f}% of the stored run's 1,283; the limit was 80%. Card {:.1f} GB of at most 9.".format(speed["decisions_per_s"], 100 * speed["decisions_per_s"] / 1282.9, speed["gpu_gb"]),
        "- **The pause with a made-up watcher, on the PC's card:** passed. **Both pause buttons,** in a start of the training that was then set aside: passed. **With a real full screen the return to the card hasn't been seen;** that test was put off. No pause came during this training.",
        "- **The rules** (`python3 analysis/marks.py check`) give the thresholds that the plan prints, and read the stored run as \"it comes anyway\". No reading here changes with the stored run's unrounded numbers.", "",
        "## Deviations from the plan", "",
        "Nothing in the training, the pull or the marks changed after the approval.", "",
        "- **Three things the plan left open** were fixed while the runs trained, before the first test game: the distance that belongs to a reading is the one at the last mark played; it is the sum of the distances over the sum of the even buttons'; and the stored run's numbers are the plan's rounded ones.",
        "- **The stored run's distance from 7M to 8M is 0.45 and 0.43 when counted so,** not 0.44 and 0.42 as the plan says. The plan's come from a coarser log, with a row every 0.2M frames of the game, whose rows don't end at 7M and 8M. It changes no reading.",
        "- **Added after the marks were read,** with no mark of its own: the section on parking (`analysis/parking.py`).",
        "- **The test games at 10M frames were played while the training still ran.** Nothing in the training was changed after them.",
        "- **The checks on the real games ran at the trained commit only after the training.**",
        "- **results.json is marked exploratory,** since the training isn't repeated (plan.md, \"Budget\"). Its `inputs` are those of the commit that trained. `env` lists the Mac's packages, where the test games ran; the PC's come from the same requirements.txt.", "",
        "## Figures", "", "One, at the top of the page.", "", "## Reproduce", "", "```sh", "python3 experiments/%s/analysis/reading.py" % res["experiment"], "uv run --with matplotlib==3.10.3 experiments/%s/analysis/figures.py" % res["experiment"], "```", "",
        "That writes this page, results.json and the figure again from the numbers kept beside them, in seconds. The training isn't repeated. The checks are `./run.sh --smoke` and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs> --stored <stored Gunbird games>`, about %.0f minutes, with the plan's tolerances: `single_game_differences` 0 and `untaught_differences` 0." % (look["wall_clock_s"] / 60), "",
        "## Notes", "", "- **Training:** %.1f hours, no fault, no pause, no restart. Peak on the card %.1f GB. No downloads." % (status["worked_min"] / 60, status["gpu_peak_gb"]),
        "- **Test games:** 800, %d cut off at 10 minutes." % sum(x["value"] for k, x in m.items() if k.startswith("cut_off")),
        "- **Kept for a follow-up,** on the PC, not in the repo: the networks, the optimizer and the random state of both agents at 5M, 10M and 20M frames of each game.", ""]
    return "\n".join(L)


def main():
    facts, marked = load(HERE, "analysis", "facts.json"), os.path.join(STORED, "results.json")
    if set(facts["frames"].values()) != {40_001_536} or any(facts["halted"]) or facts["status"]["paused"] or facts["status"]["stage"] != "done":
        raise SystemExit("the notes on the run don't hold")
    m = measure(facts)
    v = lambda k, g, own: tuple(m["%s[%s, agent %d, %s]" % (k, g, a, own)]["value"] for a in (1, 2))  # noqa: E731
    games = {g: {own: {"ships": v("ships_per_min", g, own), **({"reached": v("reached_mini_boss", g, own), "passed": v("past_mini_boss", g, own)} if g == "gunhed" else {})} for own in MARKS} for g in GAMES}
    shares = {own: tuple(facts["distance"]["gunhed"][own]) for own in MARKS}
    marks.exact(marked)
    said, other = marks.read(games, shares), marks.close_calls(games, shares)
    if other:
        raise SystemExit("the stored run's unrounded numbers read otherwise: %s" % other)
    single = load(STORED, "analysis", "facts.json")["alone"]
    teach, alone = {g: tuple(x["ships"] for x in single[g]["80M"]) for g in GAMES}, single["gunhed"]["80M"]
    assert all(abs(x - y) < .006 for g in GAMES for x, y in zip(teach[g], marks.TEACHERS[g])), "the plan's teachers aren't the stored ones"
    s = facts["status"]
    began, wall = datetime.datetime.fromtimestamp(s["t"] - 60 * s["worked_min"], datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), round(60 * s["worked_min"], 1)
    commits = facts["look"]["commits"]
    if any(c["dirty"] for c in commits):
        raise SystemExit("the checks ran on a dirty tree")
    res = {"schema": 1, "experiment": os.path.basename(HERE), "date": "2026-12-29", "commits": commits, "inputs": facts["look"]["inputs"], "exploratory": True, "tests": [], "verdicts": {}, "metrics": m, "seeds": [1, 2], "wall_clock_s": wall,
        "invocations": [{"start": began, "wall_s": wall, "sha": commits[0]["sha"], "dirty": False}], "env": {**facts["env"], "gpu": "NVIDIA GeForce RTX 3080 (the training, on TheaterPC; the rest of env is the Mac's)"}, "reading": said}
    for name, x in (("results.json", json.dumps(res, indent=2) + "\n"), ("results.md", page(m, facts, res, said, teach, alone))):
        with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as out:
            out.write(x)
    print(json.dumps(said, indent=1))


if __name__ == "__main__":
    main()
