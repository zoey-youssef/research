"""Writes ../results.json and ../results.md from games.csv, curves.json and facts.json here. Standard library only: python3 analysis/reading.py. The marks are src/boss/shared.py's, the code that spoke the reading as the games were played; the odds are odds.py's."""

import csv
import datetime
import json
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.join(HERE, "analysis")]
sys.dont_write_bytecode = True
import odds  # noqa: E402
from boss import shared  # noqa: E402

M, DRAWS, TRAINED, HARNESS = 1_000_000, 4000, "71667958531c2169013de2615048c4e39faddeb8", "993122e25bfa6c8a2817238352a67f538c3afd50"
RUNS = {"four-seed%d" % k: "agent %d" % k for k in (1, 2, 3, 4)}
MARKS = shared.PLANS[4, 20 * M]
STILL = {"ships": shared.STILL, "return": 79.9, "score": 80_560, "reached": shared.STILL_MINI, "passed": 0}
"""The ship that never moves and holds the shot, 100 games on the same starts (2026-12-26-gunhed-color)."""

WORDS = {
    "HEAD": "**Holding the shot helps: the four agents lost 1.12 ships a minute on average at 20M frames, 23% fewer than the two that had to learn to fire (1.45). They aren't shown to be better than a ship that never moves and only shoots, which loses 1.00.** Four agents against two are a lead, not a finding.",
    "LIMITS": """- **All four lost fewer ships than both old agents,** at 10M frames and at 20M.
- **The ship that never moves is ahead of all four** in return, in score and in games that reach the first mini-boss: 74 of 100, against 25, 67, 50 and 47.
- **But it never gets past the mini-boss, and the four do, in 3, 5, 15 and 2 of 100 games** (the old agents in none). Only those 25 of 400 games speak for play beyond sitting still and shooting. It may be the bombs, which that ship never uses, and no mark rests on it.
- **Agent 2 lost the fewest ships, as few as the ship that never moves, and it is also the one that sits stillest:** 88% of its play in one small square. By the plan's marks no agent parks, but they can't see a ship that stays in one corner.
- **Luck alone reads "helps" in 3 to 6 of 100 runs,** by the plan's odds.""",
    "WHY": """**This part wasn't planned.** The 200 games of the old agents at 20M were asked for and played after the reading. What each outcome would mean was written down before them: 1.20 or less, and at least three quarters of the gain is the steady fire itself; 1.37 or more, and at most a quarter is.

- **At 20M frames the old agents with the shot held lost 1.32 and 1.42, 1.37 on average: about a quarter of the gain is the steady fire itself,** 0.08 of 0.33 ships a minute. By the rule that is "at most a quarter", only just.
- **The rest, 1.37 to 1.12 or 19% fewer, points to training with the shot held, but four agents against two can't settle that.** Agents trained alike spread by 11 to 14%, which leaves this 19% uncertain by about 10 to 12 points either way (one standard error).
- **At 10M frames it looks the same:** 1.50 with their own fire, 1.41 with the shot held, 1.19 for the new agents.
- **It can't say why training would go better:** the steady fire, or the shorter list of 18 choices in place of 36.""",
    "FREE": """The stored agents at 80M frames played the same games with the shot held for them, before any training.

- **A gain by the plan's rule: 5% and 12% fewer ships lost, from the shot being held.** For agent 1 only just. **That is no answer about learning without the button:** these agents had learned with it.
- **A ship that never moves scored more than agent 2 did,** even with the shot held for it: 80,560 points against 62,527.
- **Not better than that ship** by the plan's mark: 0.88 and 0.88, and the mark is 0.85.""",
    "FOLLOWS": """- **Expected:** a gain, most likely of 8 to 20%. It came out larger, at 23%, but two old agents fix the level it is measured from.
- **What follows,** by the plan's table for "helps, no more": a lead. Held fire speeds up learning early. **It doesn't become Gunhed's setting,** since that needs an agent clearly better than the ship that never moves.
- **Zoey can let the four go on to 40M frames** from their saved networks. The old agents lost 1.22 and 1.18 there.""",
    "CANT": """- **Anything sure about the size.** Two agents trained alike lie 3 to 27% apart in this game.
- **What held fire does after 20M frames.** Agents 1 and 2 lost as many ships at 20M as at 10M; agents 3 and 4 went on getting better.
- **Whether they play well.** A ship that only shoots does as well by this measure and reaches the mini-boss more often, though it never passes it.
- **Whether it helps in another game.** Every game would need its own setting, found by hand, and a general agent should learn to fire.""",
    "NOTES": """- **Training:** no fault and no restart. One pause of 16 seconds, to try the two buttons on the PC: the card was clear in 3 seconds and no iteration was lost. No downloads.
- **Early stop:** read at 02:42, while agents 3 and 4 were already training. The first two agents' mean was 1.12 and the stop needed 1.40, so it went on.
- **Test games:** 800 of the new agents, none cut off at 10 minutes, the shot held in every decision.""",
}


def load(name):
    with open(os.path.join(HERE, "analysis", name), encoding="utf-8") as f:
        return json.load(f)


def rate(rows):
    return sum(r[k] for r in rows for k in ("ships_before", "ships_at", "ships_after")) / (sum(r["frames"] for r in rows) / shared.FPS["gunhed"] / 60)


def band(rows, of, rng):
    xs = sorted(of([rows[rng.randrange(len(rows))] for _ in rows]) for _ in range(DRAWS))
    return xs[int(.025 * DRAWS)], xs[int(.975 * DRAWS) - 1]


def key(what, who, agent, mark, held=False):
    return "%s[%sagent %d, %s%s]" % (what, "" if who == "new" else "learned to fire, ", agent, mark, ", shot held for it" if held else "")


def measure(facts):
    with open(os.path.join(HERE, "analysis", "games.csv"), encoding="utf-8") as f:
        rows = [{k: v if k in ("who", "kind", "run", "mark") else float(v or "nan") for k, v in r.items()} for r in csv.DictReader(f)]
    metrics, rng = {}, random.Random(0)

    def put(name, value, unit, n, ci=None):
        metrics[name] = {"value": round(value, 4), "unit": unit, "n": n, **({"ci": {"low": round(ci[0], 4), "high": round(ci[1], 4), "level": .95}} if ci else {})}

    mean = lambda k: lambda q: st.mean(r[k] for r in q)  # noqa: E731
    sets = {}
    for r in rows:
        sets.setdefault((r["who"], r["kind"], r["mark"], r["run"]), []).append(r)
    for (who, kind, mark, run), x in sets.items():
        name = lambda what: key(what, who, int(run[-1]), mark, kind != "normal")  # noqa: B023, E731
        if len(x) != 100:
            raise SystemExit(name("ships_per_min"))
        if who == "new":
            said = facts["read"][mark]["ships"][list(RUNS).index(run)]
            if abs(rate(x) - said) > .002 or any(r["with_shot"] != r["decisions"] for r in x):
                raise SystemExit("%s: the table says %.4f, the run %.4f; or the shot wasn't always held" % (name("ships_per_min"), rate(x), said))
        elif kind == "normal" and mark in shared.STORED and abs(rate(x) - shared.STORED[mark][int(run[-1]) - 1]) > .002:
            raise SystemExit("%s isn't the plan's" % name("ships_per_min"))
        put(name("ships_per_min"), rate(x), "lost ships a minute of play", 100, band(x, rate, rng))
        for what, unit in (("return", "reward of a game"), ("score", "points a game")):
            put(name(what), mean(what)(x), unit, 100, band(x, mean(what), rng))
        for what, k in (("reached_mini_boss", "minis_reached"), ("past_mini_boss", "minis_passed"), ("past_area_1", "clears"), ("cut_off", "truncated")):
            put(name(what), sum(r[k] > 0 for r in x), "games", 100)
    for mark in ("10M", "20M"):
        put("mean_ships_per_min[four agents, %s]" % mark, st.mean(metrics[key("ships_per_min", "new", k, mark)]["value"] for k in (1, 2, 3, 4)), "lost ships a minute of play", 4)
    metrics.update(facts["look"]["metrics"])
    return metrics


def page(m, f, curves, res):
    row = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    fmt = lambda x: "%.4g" % x if isinstance(x, float) else str(x)  # noqa: E731
    val = lambda what, who, mark, held=False: [m[key(what, who, a, mark, held)]["value"] for a in ((1, 2, 3, 4) if who == "new" else (1, 2))]  # noqa: E731
    many = lambda xs, form="%.2f": ", ".join(form % x for x in xs)  # noqa: E731
    points = lambda xs: ", ".join("{:,.0f}".format(x) for x in xs)  # noqa: E731
    luck = lambda x: "%.2f (%.2f to %.2f)" % (x["value"], x["ci"]["low"], x["ci"]["high"])  # noqa: E731
    r20, r10, ships = f["read"]["20M"], f["read"]["10M"], {("old", "20M", 1): val("ships_per_min", "old", "20M", True), **{(w, k, h): val("ships_per_min", w, k, h) for w, k, h in (("new", "10M", 0), ("new", "20M", 0), ("old", "10M", 0), ("old", "20M", 0), ("old", "80M", 0), ("old", "10M", 1), ("old", "80M", 1))}}
    avg = {k: st.mean(x) for k, x in ships.items()}
    less = lambda a, b: round(100 * (1 - a / b))  # noqa: E731
    new, old, held, held20, late, late_held = ships["new", "20M", 0], ships["old", "20M", 0], ships["old", "10M", 1], ships["old", "20M", 1], ships["old", "80M", 0], ships["old", "80M", 1]
    plan = odds.DESIGNS["four agents to 20M frames, their mean against the marks"]
    chance = {g: [odds.odds(spread=s, gain=g, **plan) for s in (.114, .14)] for g in (0.0, .15, .25)}
    # The words above and below hold for these numbers only: whoever changes the numbers has to read them again.
    assert r20["reading"] == shared.HELPS == shared.reading(new, MARKS) and not r20["beats_still"] and not r20["parks"] and r10["parks"] and not f["stop"]["stop"]
    assert "%.2f %.2f" % (avg["new", "20M", 0], avg["old", "20M", 0]) == "1.12 1.45" and less(avg["new", "20M", 0], avg["old", "20M", 0]) == 23
    assert max(new) < min(old) and max(ships["new", "10M", 0]) < min(ships["old", "10M", 0])
    assert max(val("return", "new", "20M")) < STILL["return"] and max(val("score", "new", "20M")) < STILL["score"] and max(val("reached_mini_boss", "new", "20M")) < STILL["reached"] and sum(x < 1.005 for x in new) == 1 and new[1] < 1.005
    assert [round(100 * x["helps"]) for x in chance[0.0]] == [3, 6]
    assert round(100 * r20["most_used"][1]) == 88 and max(x for k, x in enumerate(r20["most_used"]) if k != 1) < .5
    assert "%.2f %.2f %.2f" % (avg["old", "10M", 0], avg["old", "10M", 1], avg["new", "10M", 0]) == "1.50 1.41 1.19"
    gap, fire = avg["old", "20M", 0] - avg["new", "20M", 0], avg["old", "20M", 0] - avg["old", "20M", 1]
    assert many(held20) == "1.32, 1.42" and 1.37 <= avg["old", "20M", 1] < 1.375 and "%.2f %.2f" % (fire, gap) == "0.08 0.33" and .2 < fire / gap <= .25 and less(avg["new", "20M", 0], avg["old", "20M", 1]) == 19
    assert [round(100 * x * (1 / 4 + 1 / 2) ** .5) for x in (.11, .14)] == [10, 12]
    assert [round(x) for x in val("past_mini_boss", "new", "20M")] == [3, 5, 15, 2] and not any(val("past_mini_boss", "old", "20M")) and [round(x) for x in val("reached_mini_boss", "new", "20M")] == [25, 67, 50, 47] and min(new) == new[1]
    was = [x["tests"][-1] for x in curves["stored"].values()]
    assert [x["mark"] for x in was] == ["20M"] * 2 and not shared.parks([(x["still"], x["places"]) for x in was]) and max(r20["most_used"]) == r20["most_used"][1] and min(p for _, p in r20["parked"]) == r20["parked"][1][1] and max(x for x, _ in r20["parked"]) == r20["parked"][1][0]
    assert [less(a, b) for a, b in zip(late_held, late)] == [5, 12] and many(late_held) == "0.88, 0.88" and round(val("score", "old", "80M", True)[1]) == 62_527
    ten = ships["new", "10M", 0]
    assert all(abs(a / b - 1) < .01 for a, b in zip(new[:2], ten[:2])) and all(a < b - .05 for a, b in zip(new[2:], ten[2:]))
    assert "%.2f" % st.mean(f["stop"]["ships"]) == "1.12" and len(f["pauses"]) == 2 and round(f["pauses"][1]["paused_s"]) == 16 and not any(f["deaths"].values())
    assert not any(x["value"] for k, x in m.items() if k.startswith(("cut_off", "past_area_1")))
    assert f["look"]["passed"] and not any(x["value"] for x in f["look"]["metrics"].values()) and f["look"]["commits"][0]["sha"] == TRAINED and not f["look"]["commits"][0]["dirty"] and f["look"]["inputs"] == res["inputs"]
    L = ["# gunhed-auto-fire - does an agent whose shot is always held play Gunhed better?: results", "", "@@HEAD@@", "",
        "Ships lost a minute in 100 test games of each agent at 20M frames. Lower is better.", "",
        row("Shot always held, agents 1 to 4", "Their mean", "Had to learn to fire", "Never moves, only shoots", "Helps: mean at most", "Not worth it: at least", "Reading"), "|---|---|---|---|---|---|---|",
        row(many(new), "**%.2f**" % avg["new", "20M", 0], many(old), "%.2f" % STILL["ships"], "%.2f" % MARKS.helps, "%.2f" % MARKS.not_worth, "**Helps**; not shown to be better than a ship that only shoots"), "", "@@LIMITS@@", "",
        "Experiment `%s`, four agents (seeds 1 to 4), 20M frames each, trained on 2026-12-29 at research `%s`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py)." % (res["experiment"], TRAINED[:8]), "",
        "**The two that had to learn to fire weren't trained beside these four:** they come from an earlier experiment, 2026-12-26-gunhed-color, with the same settings and the same starts of the test games. The new code gives bit for bit the old numbers when the agent fires by itself (`single_game_differences` 0). With seeds 1 and 2 alone on both sides the gain is %.0f%%, so the two extra agents don't make it." % (100 * (1 - st.mean(new[:2]) / avg["old", "20M", 0])), "",
        "![Ships lost a minute, how sure the agents are, and how far they get](figures/answer.png)", "",
        "## The test games", "", "100 games of each network, on the same starts. In brackets: 95%, for luck in the games alone, by drawing whole games again. The shading in the figures counts every lost ship by itself and is wider.", "",
        row("Agent, frames", "Ships lost a minute", "Return", "Score", "Reach the first mini-boss", "Pass it"), "|---|---|---|---|---|---|"]
    for who, name in (("new", "Shot held"), ("old", "Had to learn to fire")):
        for mark in ("10M", "20M"):
            for a in (1, 2, 3, 4) if who == "new" else (1, 2):
                g = lambda what: m[key(what, who, a, mark)]  # noqa: B023, E731
                L.append(row("%s, agent %d, %s" % (name, a, mark), luck(g("ships_per_min")), "%.1f" % g("return")["value"], "{:,.0f}".format(g("score")["value"]), "%.0f" % g("reached_mini_boss")["value"], "%.0f" % g("past_mini_boss")["value"]))
    L += [row("Never moves, only shoots", "%.2f" % STILL["ships"], STILL["return"], "{:,.0f}".format(STILL["score"]), STILL["reached"], STILL["passed"]), "",
        "- **No agent got past area 1.**", "- **Random play that holds the shot** loses 1.85 ships a minute.", "",
        "## Do they park?", "", row("At 20M frames", "Agent 1", "Agent 2", "Agent 3", "Agent 4", "The old agents", "Parking"), "|---|---|---|---|---|---|---|",
        row("Decisions without a direction", *("%.0f%%" % (100 * s) for s, _ in r20["parked"]), many([100 * x["still"] for x in was], "%.0f%%"), "24% or more"), row("Spread of their places, points", *("%.0f" % p for _, p in r20["parked"]), many([x["places"] for x in was], "%.0f"), "24 or less"),
        row("Play in the most used square", *("%.0f%%" % (100 * x) for x in r20["most_used"]), many([100 * x["most_used"] for x in was], "%.0f%%"), "no mark"), "",
        "At 10M frames agent 1 took %.0f%% of its decisions without a direction, which is over the mark. The mark counts at 20M, where it took %.0f%%." % (100 * r10["parked"][0][0], 100 * r20["parked"][0][0]), "",
        "## Where the gain comes from", "", row("Ships lost a minute", "10M frames", "20M", "80M"), "|---|---|---|---|",
        row("Shot held in training and in the test games", "%s (mean %.2f)" % (many(ten), avg["new", "10M", 0]), "%s (mean %.2f)" % (many(new), avg["new", "20M", 0]), "-"),
        row("Had to learn to fire, the shot held for them in the test games", "%s (mean %.2f)" % (many(held), avg["old", "10M", 1]), "%s (mean %.2f)" % (many(held20), avg["old", "20M", 1]), many(late_held)),
        row("Had to learn to fire, own fire", "%s (mean %.2f)" % (many(ships["old", "10M", 0]), avg["old", "10M", 0]), "%s (mean %.2f)" % (many(old), avg["old", "20M", 0]), many(late)), "", "@@WHY@@", "",
        "## The free check, before the training", "", "@@FREE@@", "",
        "## How much four agents can show", "", "How often the plan's mark reads \"helps\", in 100 runs, by how far one agent spreads among those trained alike.", "", row("True effect on ships lost", "Spread 11%", "Spread 14%"), "|---|---|---|"]
    L += [row("none" if not g else "%.0f%% fewer" % (100 * g), *("%.0f" % (100 * x["helps"]) for x in xs)) for g, xs in chance.items()]
    L += ["", "## What the plan expected, and what follows", "", "@@FOLLOWS@@", "", "## What this can't say", "", "@@CANT@@", "",
        "## Verdicts", "", "| Claim | Verdict | Evidence |", "|---|---|---|", "", "No claim is under test.", "", "## Metrics", "", "| Metric | Value | Unit | n | CI |", "|---|---|---|---|---|"]
    L += ["| %s | %s | %s | %d | %s |" % (k, fmt(x["value"]), x["unit"], x["n"], "[%s, %s] at 0.95" % (fmt(x["ci"]["low"]), fmt(x["ci"]["high"])) if "ci" in x else "") for k, x in m.items()]
    L += ["", "## Checks", "", *f["checks"],
        "- **On the real games** (`--stage look`, on the Mac, at the commit that trained): passed, with 0 numbers that differ from the older code when the agent fires by itself, 0 steps paid otherwise than the stored rule, and 0 decisions without the shot when it is held.",
        "- **The pause with a made-up watcher, on the PC's card:** passed. **With the PC's own watcher and a real full screen it hasn't been run with this code:** Zoey put that test off on %s." % f["pause_live"]["put_off"]["when"],
        "- **games.csv against the run's own reading, and against the plan's numbers of the old agents:** `analysis/reading.py` stops if the ships lost a minute differ.", "",
        "## Deviations from the plan", "", "- **The live test of the pause was put off,** as the plan says, and the training began without it. The training's own records say so.",
        "- **The whole time was about 7.3 hours, against a budget of 6:** %.1f of training, 0.6 of checks on the PC, 1.7 of test games on the Mac, most of them beside the training, 0.7 for the free check, 0.7 of checks on the Mac, and 0.3 for the unplanned games. The plan's own upper estimates already add up to 7.2." % (f["status"]["worked_min"] / 60),
        "- **200 games weren't planned:** the old agents' at 20M frames with the shot held. They are named as such, and the reading was there before them.",
        "- **results.json is marked exploratory,** since the training isn't repeated (plan.md, \"Tolerances\"). Its `inputs` are those of the commit that trained. `env` lists the Mac's packages, where the test games ran.", "",
        "## Figures", "", "Every graph of the live page, with its axes. The agents that had to learn to fire are grey.", ""]
    L += ["![%s](figures/%s.png)\n" % (t, n) for n, t in (("tests", "The test games"), ("newest", "The newest test games by shot level"), ("training", "The training"), ("pay-and-hands", "What a game earns, and shooting, bombs and power-ups"), ("run", "The run itself"))]
    L += ["## Reproduce", "", "```sh", "python3 experiments/%s/analysis/reading.py" % res["experiment"], "uv run --with matplotlib==3.10.3 experiments/%s/analysis/figures.py" % res["experiment"], "```", "",
        "That writes this page, results.json and the figures again from the numbers kept beside them, in seconds. The training isn't repeated. The checks are `./run.sh --smoke`, about 16 minutes on the Mac, and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`, about %.0f minutes, with the plan's tolerances: `single_game_differences` 0, `reward_differences` 0 and `unheld_decisions` 0." % (f["look"]["wall_clock_s"] / 60), "",
        "The look passed at the commit that trained. Main has since moved to a newer version of the game harness (`lib/gthrl/check.sh`: 664eaab2, with the same emulator cores, in place of 993122e2); with that one only the smoke has been run.", "",
        "## Notes", "", "@@NOTES@@", ""]
    return "\n".join(WORDS[x.strip("@")] if x.startswith("@@") else x for x in L)


def main():
    f, curves = load("facts.json"), load("curves.json")
    m, wall = measure(f), round(60 * f["status"]["worked_min"], 1)
    begun = datetime.datetime.fromtimestamp(f["pauses"][0]["t"] - 78, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")  # the log: started 00:31:56, paused 00:33:14
    res = {"schema": 1, "experiment": os.path.basename(HERE), "date": "2026-12-29", "commits": [{"repo": "research", "sha": TRAINED, "dirty": False}, {"repo": "game-transformer-harness", "sha": HARNESS, "dirty": False}], "inputs": f["speed"]["inputs"], "exploratory": True, "tests": [], "verdicts": {},
        "metrics": m, "seeds": [1, 2, 3, 4], "wall_clock_s": wall, "invocations": [{"start": begun, "wall_s": wall, "sha": TRAINED, "dirty": False}], "env": {**f["env"], "gpu": "NVIDIA GeForce RTX 3080 (the training, on TheaterPC; the rest of env is the Mac's)"},
        "reading": {"at": "20M frames, 100 test games of each agent", **{k: f["read"]["20M"][k] for k in ("ships", "stored_ships", "reading", "beats_still", "parks")}}}
    for name, x in (("results.json", json.dumps(res, indent=2) + "\n"), ("results.md", page(m, f, curves, res))):
        with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as out:
            out.write(x)
    print(json.dumps(res["reading"]))


if __name__ == "__main__":
    main()
