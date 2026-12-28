"""Writes ../results.json and ../results.md from games.csv, curves.json and facts.json here. Standard library only: python3 analysis/reading.py. The marks and the price are src/boss/shared.py's, the code that spoke the reading as the games were played."""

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

M, DRAWS, TRAINED, HARNESS = 1_000_000, 4000, "003be3d534b17fb634fa2d53b75b485f39a13c5e", "993122e25bfa6c8a2817238352a67f538c3afd50"
RUNS, OWN = {"four-seed1": "agent 1", "four-seed2": "agent 2"}, {"40M": "20M", "80M": "40M"}  # frames in all: frames of a game
STILL = {"return": 79.9, "score": 80_560, "ships": 1.00, "reached": 74, "past": 0}
"""A ship that never moves and only shoots, one set of 100 games of Gunhed: experiments/2026-12-26-gunhed-color/results.md. The one thing here that is typed from another page; the agents alone are counted from their games (facts.json, "alone")."""
WIDER = 0.11
"""Added after the results: how far this run's own pairs lie apart, about, in place of the plan's 5.5%."""


def load(name):
    with open(os.path.join(HERE, "analysis", name), encoding="utf-8") as f:
        return json.load(f)


def rate(game, rows):
    """Ships lost a minute, as the game's mark counts them: Gunbird's in stage 1, Gunhed's in all of the play."""
    ships, frames = (("ships_stage1",), "frames_stage1") if game == "gunbird" else (("ships_before", "ships_at", "ships_after"), "frames")
    return sum(r[k] for r in rows for k in ships) / (sum(r[frames] for r in rows) / shared.FPS[game] / 60)


def priced(level, alone, spread):
    """`shared.factor` of `shared.price` with another distance between two agents that are trained alike."""
    kept, shared.SPREAD = shared.SPREAD, spread
    try:
        return shared.factor(shared.price(level, alone), 40 * M)
    finally:
        shared.SPREAD = kept


def band(rows, of, rng):
    xs = sorted(of([rows[rng.randrange(len(rows))] for _ in rows]) for _ in range(DRAWS))
    return xs[int(.025 * DRAWS)], xs[int(.975 * DRAWS) - 1]


def measure(facts, curves):
    with open(os.path.join(HERE, "analysis", "games.csv"), encoding="utf-8") as f:
        rows = [{k: v if k in ("game", "run", "mark") else float(v) for k, v in r.items()} for r in csv.DictReader(f)]
    metrics, rng = {}, random.Random(0)

    def put(name, value, unit, n, ci=None):
        metrics[name] = {"value": round(value, 4), "unit": unit, "n": n, **({"ci": {"low": round(ci[0], 4), "high": round(ci[1], 4), "level": .95}} if ci else {})}

    for g in shared.MARKS:
        for run, who in RUNS.items():
            for mark, own in OWN.items():
                x, key = [r for r in rows if (r["game"], r["run"], r["mark"]) == (g, run, mark)], "[%s, %s, %s]" % (g, who, own)
                said = facts["read"][g][mark]["ships"][list(RUNS).index(run)]
                if len(x) != 100 or abs(rate(g, x) - said) > .002:
                    raise SystemExit("%s: the table says %.4f and the run said %.4f" % (key, rate(g, x), said))
                mean, count = (lambda k: lambda q: st.mean(r[k] for r in q)), (lambda k: sum(r[k] > 0 for r in x))  # noqa: B023
                put("ships_per_min" + key, rate(g, x), "lost ships a minute of play", 100, band(x, lambda q, g=g: rate(g, q), rng))
                for name, k, unit in (("return", "return", "reward of a game"), ("score", "score", "points a game"), ("bombs", "bombs_used", "a game")):
                    put(name + key, mean(k)(x), unit, 100, band(x, mean(k), rng))
                for name, k in ((("reached_mini_boss", "minis_reached"), ("past_mini_boss", "minis_passed")) if g == "gunhed" else (("reached_boss", "bosses_reached"),)) + (("past_stage_1", "clears"), ("cut_off", "truncated")):
                    put(name + key, count(k), "games", 100)
    metrics.update(facts["look"]["metrics"])
    for run, who in RUNS.items():
        points = [p["angles"] for p in curves["both"][run] if p.get("angles")]
        for w, name in (("cross", "gunbird against gunhed"), ("0", "two halves of gunbird"), ("1", "two halves of gunhed")):
            xs = [p["all/" + w] for p in points if p.get("all/" + w) is not None]
            put("gradient_cosine[%s, %s]" % (who, name), st.mean(xs), "cosine", len(xs))
        put("gradient_cosine_each_step[%s]" % who, st.mean(p["turn"] for p in curves["both"][run]), "cosine, the parts as they are used", len(curves["both"][run]))
    return metrics


def page(m, f, res):
    row = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    v = lambda k, g, a, own="40M": m["%s[%s, agent %d, %s]" % (k, g, a, own)]  # noqa: E731
    both = lambda k, g, own="40M": tuple(v(k, g, a, own)["value"] for a in (1, 2))  # noqa: E731
    fmt = lambda x: "%.4g" % x if isinstance(x, float) else str(x)  # noqa: E731
    luck = lambda x, d=2: "%.*f (%.*f to %.*f)" % (d, x["value"], d, x["ci"]["low"], d, x["ci"]["high"])  # noqa: E731
    gb, gh, marks = both("ships_per_min", "gunbird"), both("ships_per_min", "gunhed"), shared.MARKS
    alone = {g: marks[g]["alone"][40] for g in marks}
    stored, only = f["alone"], (lambda g, mark, k: tuple(x[k] for x in f["alone"][g][mark]))
    bird80, hed80 = only("gunbird", "80M", "ships"), only("gunhed", "80M", "ships")
    logs = {"gunbird": shared.stored()["gunbird"], "gunhed": f["gunhed_alone_80M"]}
    wide = {g: [priced(p["level"], logs[g], WIDER) for p in f["read"][g]["80M"]["price"]] for g in marks}
    own = {g: [priced(next(x["ships"] for x in log if x["to"] == 40 * M), logs[g], shared.SPREAD) for log in logs[g]] for g in marks}
    apart = {g: 100 * abs(x[0] - x[1]) / st.mean(x) for g, x in (("gunbird", gb), ("gunhed", gh))}
    worse, better = 100 * (sum(gb) / sum(alone["gunbird"]) - 1), 100 * (1 - sum(gh) / sum(alone["gunhed"]))
    price = {g: [shared.price(p["level"], f["gunhed_alone_80M"]) if g == "gunhed" else p for p in f["read"][g]["80M"]["price"]] for g in marks}
    factor = {g: [shared.factor(p, 40 * M) for p in price[g]] for g in marks}
    times = lambda x: "%.2f to %.2f" % (x["from"], x["to"])  # noqa: E731
    past, reached = both("past_mini_boss", "gunhed"), both("reached_mini_boss", "gunhed")
    # The words below hold for these numbers only: whoever changes the numbers has to read them again.
    assert shared.read("gunbird", gb) == shared.UNCLEAR and shared.read("gunhed", gh) == shared.NONE and max(gh) < min(alone["gunhed"]) and min(gb) > max(alone["gunbird"])
    assert past == (8, 0) and reached == (52, 16) and min(gh) > STILL["ships"] and min(gh) > max(hed80) and min(gb) > max(bird80)
    assert v("ships_per_min", "gunhed", 1)["ci"]["low"] < STILL["ships"] and v("ships_per_min", "gunhed", 2)["ci"]["low"] > STILL["ships"] and v("ships_per_min", "gunhed", 1)["ci"]["low"] < max(hed80)
    assert all(abs(x - y) < .006 for g in marks for own_m in (20, 40) for x, y in zip(only(g, "%dM" % own_m, "ships"), marks[g]["alone"][own_m])), "the stored games aren't those of the marks"
    assert only("gunhed", "40M", "past") == (0, 0) and only("gunhed", "60M", "past") == (1, 6) and only("gunbird", "40M", "past_stage_1") == (0, 0)
    assert all(9 <= round(x) <= 10 for x in apart.values()) and [(x["from"], x["to"]) for x in wide["gunbird"]] == [(1.0, 2.0), (1.11, 2.0)] and wide["gunhed"][0]["from"] is None
    cos = lambda what: [m["gradient_cosine[agent %d, %s]" % (a, what)]["value"] for a in (1, 2)]  # noqa: E731
    step = [m["gradient_cosine_each_step[agent %d]" % a]["value"] for a in (1, 2)]
    halves = [*cos("two halves of gunbird"), *cos("two halves of gunhed")]
    assert max(map(abs, cos("gunbird against gunhed"))) < .01 < min(halves) and min(step) > .02
    speed, status, seen, look = f["speed"], f["status"], f["pause_live"]["put_off"], f["look"]
    assert look["passed"] and look["commits"][0]["sha"] == TRAINED and not look["commits"][0]["dirty"] and look["inputs"] == res["inputs"] and not any(x["value"] for x in look["metrics"].values())
    L = ["# two-games - what does it cost to train one network on Gunbird and Gunhed together?: results", "",
        "**By the plan's marks, sharing one network cost nothing readable in Gunhed. In Gunbird the reading is \"%s\". Both Gunbird agents were worse than both agents that learned it alone, by %.0f%% on average (no mark; agent 1 only just).** Two agents give a lead, not a finding." % (shared.UNCLEAR, worse), "",
        "Ships lost a minute in 100 test games, after 40M frames of that game. Lower is better.", "",
        row("Game", "Both games, agents 1 and 2", "Alone, 40M", "The plan's reading"), "|---|---|---|---|",
        row("Gunbird, stage 1", "%.2f, %.2f" % gb, "%.2f, %.2f" % alone["gunbird"], "**Some loss or a split, size not readable**"), row("Gunhed", "%.2f, %.2f" % gh, "%.2f, %.2f" % alone["gunhed"], "**No loss**"), "",
        "**\"Not readable\" doesn't mean a small loss.** In Gunbird this reading fits a true loss of 10 to 21% best: by the plan's table 68 to 82% of such runs read so, and 13% with no loss. A loss as large as from half the frames would have been called heavy only 28% of the time, so it isn't ruled out.", "",
        "Two limits belong beside these numbers:", "",
        "- **The shared network had twice as many updates for each frame of a game.** So this is the cost of this way of training together, not of sharing alone. Beside agents alone with as many updates (80M frames, so twice the practice of the game too) Gunbird is clearly behind: %.2f and %.2f there, in stage 1. Gunhed's were %.2f and %.2f, and agent 1 is within luck of the second. No mark reads this." % (*bird80, *hed80),
        "- **Ships lost a minute is a weak measure in Gunhed.** A ship that never moves and only shoots loses %.2f a minute: about as many as agent 1 and fewer than agent 2. (That number comes from one set of 100 games and has no range.) Alone, the measure also hardly moves from 8M to 28M frames. \"No loss\" says that they are no worse than the agents alone, not that they play well." % STILL["ships"], "",
        "Experiment `%s`, two agents (seeds 1 and 2) from scratch to 80M frames each, 40M of each game, trained on 2026-12-27 and 28 at research `%s`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py)." % (res["experiment"], TRAINED[:8]), "",
        "![Ships lost a minute in both games, in the test games and in training](figures/answer.png)", "",
        "## The marks", "", row("Game", "No loss: both at most", "Heavy loss: both at least", "Gain: both at most", "Agent 1", "Agent 2"), "|---|---|---|---|---|---|"]
    L += [row(g.capitalize(), "%.2f" % marks[g]["none"], "%.2f" % marks[g]["heavy"], "%.2f" % marks[g]["gain"], *(luck(v("ships_per_min", g, a)) for a in (1, 2))) for g in marks]
    L += ["", "The ranges are 95%, for luck in the test games alone. How much luck lies in a training run, two agents can't show.", "",
        "- **Gunbird:** agent 1 is within the \"no loss\" mark, agent 2 is between the marks, so no reading fits. That both are worse than both agents alone is no mark, and agent 1's gap is within luck.",
        "- **Gunhed:** both agents are better than both agents alone, by %.0f%% on average (no mark). The plan's \"gain\" needs both at %.2f or less, so it isn't one." % (better, marks["gunhed"]["gain"]),
        "- **Half way,** at 20M frames a game, the plan reads no mark: Gunbird %.2f and %.2f (alone %.2f and %.2f), Gunhed %.2f and %.2f (alone %.2f and %.2f)." % (*both("ships_per_min", "gunbird", "20M"), *marks["gunbird"]["alone"][20], *both("ships_per_min", "gunhed", "20M"), *marks["gunhed"]["alone"][20]), "",
        "## The price in frames", "", "How many frames the agents alone needed to be as good, read from the training logs. The range holds the 5.5% by which two agents trained alike differ. The factor is 40M over those frames: above 1, sharing cost frames.", "",
        row("Game", "Agent", "As good as after", "Factor"), "|---|---|---|---|"]
    L += [row(g.capitalize(), a + 1, shared.words(price[g][a]), times(factor[g][a])) for g in marks for a in (0, 1)]
    L += ["", "- **The ranges are the plan's and probably too narrow** (added after the results): this run's own pairs differ by %.0f%% in Gunbird and %.0f%% in Gunhed, not by 5.5%%. With 11%%, Gunbird's are %s and %s; Gunhed's are at most %.2f with an open lower end, and %s." % (apart["gunbird"], apart["gunhed"], *map(times, wide["gunbird"]), wide["gunhed"][0]["to"], times(wide["gunhed"][1])),
        "- **What \"no loss\" looks like here** (added after the results): an agent that learned alone, priced the same way, gets %s and %s in Gunbird, and %s and %s in Gunhed. So Gunbird's price leans to a loss, and Gunhed's shows no difference." % (*map(times, own["gunbird"]), *map(times, own["gunhed"])),
        "- **For the budget** the plan takes the upper end: Gunbird needed up to %.0f times the frames." % max(x["to"] for x in factor["gunbird"]),
        "- **Gunhed's price says little.** The logs alone are nearly level for long stretches, so a small difference in ships moves it by many frames. It uses `2026-12-27-gunhed-longer`'s log to 80M frames, as planned. With the log to 40M that the run had, it said \"%s\" and \"%s\"." % tuple(p["words"] for p in f["read"]["gunhed"]["80M"]["price"]), "",
        "## How far they get", "", row("Gunhed, of 100 test games", "Reach the first mini-boss", "Get past it", "Return", "Score"), "|---|---|---|---|---|"]
    L += [row("Both games, agent %d" % a, v("reached_mini_boss", "gunhed", a)["value"], "**%d**" % past[a - 1], luck(v("return", "gunhed", a), 1), "{:,.0f}".format(v("score", "gunhed", a)["value"])) for a in (1, 2)]
    L += [row("Alone, 40M, agent %d" % (k + 1), t["reached"], t["past"], "%.1f" % t["return"], "{:,.0f}".format(t["score"])) for k, t in enumerate(stored["gunhed"]["40M"])]
    L += [row("A ship that never moves", STILL["reached"], STILL["past"], STILL["return"], "{:,.0f}".format(STILL["score"])), "",
        "- **Agent 1 got past the first mini-boss in 8 of 100 games, agent 2 in none.** Alone, none did by 40M frames; at 60M they did in %d and %d games, at 80M in %d and %d. So 8 isn't more than one agent alone has shown, though it came at fewer frames of the game. One agent of two; no mark reads it." % (*only("gunhed", "60M", "past"), *only("gunhed", "80M", "past")),
        "- **The ship that never moves is ahead** on return and score, and reaches the mini-boss more often.",
        "- **Gunbird:** they reach the first boss in %d and %d of 100 games and get past stage 1 in none, like the agents alone at 40M. Alone at 80M frames, those got past it in %d and %d games." % (*both("reached_boss", "gunbird"), *only("gunbird", "80M", "past_stage_1")), "",
        "## Do the games pull against each other?", "",
        "**They don't pull against each other, but they don't pull together either.** Between the games the cosine is about 0 (%.3f and %.3f). Two halves of one game agree a little more (%.2f to %.2f), so by the plan's rule the wider angle counts: a step for one game does about nothing for the other. It shows mainly in the critic's parts. For the policy's parts even the yardstick is too near 0 to tell. The parts as they are used at every step agree a little, by %.3f and %.3f." % (*cos("gunbird against gunhed"), min(halves), max(halves), *step),
        "", "![Agreement between the games' gradients and between two halves of one game](figures/both-agreement.png)", "",
        "## What the plan expected, and what follows", "",
        "- **Expected:** a loss in at least one game. Gunbird leans that way, but its size isn't readable. The plan called this the likeliest answer.",
        "- **What follows,** by the plan's table (its last row): go on planning with the price's range, with its upper end for the budget. A third game may follow. Two more agents only if a decision hangs on the size.", "",
        "## What this can't say", "",
        "- **Anything about a loss or gain under about 15%%,** and in Gunbird not even that a loss of 21%% isn't there (above). Gunbird's %.0f%% and Gunhed's %.0f%% are both under it." % (worse, better),
        "- **What the loss in Gunbird would come from:** the shared weights, the shared optimizer, the smaller half batches, one critic output for two ranges of return, the lower learning rate at equal frames of a game, or too small a network.",
        "- **What happens with more games,** or with games that are less alike.", "",
        "## Verdicts", "", "| Claim | Verdict | Evidence |", "|---|---|---|", "", "No claim is under test.", "", "## Metrics", "", "| Metric | Value | Unit | n | CI |", "|---|---|---|---|---|"]
    L += ["| %s | %s | %s | %d | %s |" % (k, fmt(x["value"]), x["unit"], x["n"], "[%s, %s] at 0.95" % (fmt(x["ci"]["low"]), fmt(x["ci"]["high"])) if "ci" in x else "") for k, x in m.items()]
    L += ["", "## Checks", "", *f["checks"],
        "- **On the real games** (`--stage look`, on the Mac, at the commit that trained, run after the training): passed. %d differences to the single-game code in %d new games of both; %d in the pay of %s stored Gunbird credits (%s steps); in Gunhed no step paid otherwise than the rule, and none paid on ground covered before." % (look["control"]["differences"], look["control"]["games"], look["stored"]["different"], "{:,}".format(look["stored"]["credits"]), "{:,}".format(look["stored"]["steps"])),
        "- **The pause with a made-up watcher, on the PC's card:** passed. **With the PC's own watcher and a real full screen it hasn't passed:** Zoey put that test off on %s. Seen live that day: both runs left the card 2 seconds after the watcher said busy. Never seen live: their return after 5 idle minutes." % seen["when"],
        "- **games.csv against the run's own reading:** `analysis/reading.py` stops if the ships lost a minute differ.", "",
        "## Deviations from the plan", "",
        "- **The live test of the pause was put off,** and the training began without it. The training's own records say so.",
        "- **The checks on the real games ran at the trained commit only after the training,** with the result above. Before it they had passed at an earlier commit, `c91521eb`, without stored Gunbird games. Between the two the training code gained only measurements. The full smoke ran at `c3e32bfd`, whose only difference to the trained code is the gate for the pause test.",
        "- **The time:** the training took %.1f hours, against 6.4 planned at the single-game speed. The speed test had said %.1f, at 81%% of that speed." % (status["worked_min"] / 60, speed["arms"]["four"]["hours"]),
        "- **results.json is marked exploratory,** since the training isn't repeated (plan.md, \"Tolerances\"). Its `inputs` are those of the commit that trained. `env` lists the Mac's packages, where the test games ran; the PC's come from the same requirements.txt.", "",
        "## Figures", "", "Gunbird's distance: the older games held another measure (where their ships were lost, on average), so the grey points are counted anew as new ground.", "", "Every graph of the live page, with its axes. The agents that learned one game alone are grey.", ""]
    for g in ("gunbird", "gunhed"):
        G = g.capitalize()
        L += ["![%s](figures/%s-%s.png)\n" % (t, g, n) for n, t in (("tests", G + ": the test games"), ("newest", G + ": the newest test games by shot level"), ("training", G + ": the training"), ("pay-and-hands", G + ": what a game earns, and shooting, bombs and power-ups"))]
    L += ["![The run itself: agreement at every step, learning rate, bonus, speed](figures/both-run.png)", "",
        "## Reproduce", "", "```sh", "python3 experiments/%s/analysis/reading.py" % res["experiment"], "uv run --with matplotlib==3.10.3 experiments/%s/analysis/figures.py" % res["experiment"], "```", "",
        "That writes this page, results.json and the figures again from the numbers kept beside them, in seconds. The training isn't repeated. The checks are `./run.sh --smoke`, about 9 minutes on the Mac, and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs> --stored <stored Gunbird games>`, about %.0f minutes, with the plan's tolerances: `single_game_differences` 0 and `reward_differences` 0. `reward_differences` counts Gunhed's steps and the stored Gunbird credits together." % (look["wall_clock_s"] / 60), "",
        "## Notes", "",
        "- **Training:** no fault, no pause, no restart. Peak on the card %.1f GB. No downloads." % status["gpu_peak_gb"],
        "- **Test games:** 800, none cut off at 10 minutes.",
        "- **Worth running next:** two more agents if Gunbird's size matters; Gunbird alone with 8 games a run would show whether the smaller half batches cost as much without a second game.", ""]
    return "\n".join(L)


def main():
    facts, curves = load("facts.json"), load("curves.json")
    m = measure(facts, curves)
    if any(x["value"] for k, x in m.items() if k.startswith("cut_off")) or facts["pauses"] or any(facts["deaths"].values()) or set(facts["frames"].values()) != {80_003_072}:
        raise SystemExit("the notes on the run don't hold")
    s, spd = facts["status"], facts["speed"]
    began, wall = datetime.datetime.fromtimestamp(s["t"] - 60 * s["worked_min"], datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), round(60 * s["worked_min"], 1)
    sha = TRAINED
    res = {"schema": 1, "experiment": os.path.basename(HERE), "date": "2026-12-28", "commits": [{"repo": "research", "sha": sha, "dirty": False}, {"repo": "game-transformer-harness", "sha": HARNESS, "dirty": False}], "inputs": spd["inputs"], "exploratory": True, "tests": [], "verdicts": {},
        "metrics": m, "seeds": [1, 2], "wall_clock_s": wall, "invocations": [{"start": began, "wall_s": wall, "sha": sha, "dirty": False}], "env": {**facts["env"], "gpu": "NVIDIA GeForce RTX 3080 (the training, on TheaterPC; the rest of env is the Mac's)"},
        "reading": {g: {"at": "40M frames of the game", "ships_per_min": r["80M"]["ships"], "alone": r["80M"]["alone"], "reading": r["80M"]["reading"]} for g, r in facts["read"].items()}}
    for name, x in (("results.json", json.dumps(res, indent=2) + "\n"), ("results.md", page(m, facts, res))):
        with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(x)
    print(json.dumps(res["reading"]))


if __name__ == "__main__":
    main()
