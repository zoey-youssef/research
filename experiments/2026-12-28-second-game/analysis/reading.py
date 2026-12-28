"""Writes ../results.json and ../results.md from games.csv, curves.json and facts.json here. Standard library only: python3 analysis/reading.py. The marks and the frames saved are src/boss/shared.py's, the code that spoke the readings as the games were played."""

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

M, DRAWS, TRAINED, HARNESS = 1_000_000, 4000, "408c15a05a8577b245758957553e2c2756c7b818", "993122e25bfa6c8a2817238352a67f538c3afd50"
RUNS, PAIRS = {"four-seed1": "agent 1", "four-seed2": "agent 2"}, {"b": "gunbird", "a": "gunhed"}
WIDER = (0.11, 0.17)
"""Added after the marks: how far one agent spreads in ships lost a minute, over our own pairs at one number of frames, in place of the plan's 5.5%."""


WORDS = {
    "HEAD": "**Unclear in both directions. Neither pair is far enough from the agents that learned from nothing to say that the start helps or hurts, and in the training logs both are level with them by 20M frames.** Two agents a side show only large effects.",
    "LIMITS": """- **Gunbird:** at 8M to 10M both new agents lost fewer ships than both old ones, 8% on average. In the logs of 18M to 20M they were level, and in the test games at 20M both were a little behind (2.07 and 2.06 against 2.02 and 1.90).
- **Gunhed:** at 8M to 10M the new agents lost 4% more on average, one of them more than both old ones. In the test games at 10M both lost more than both old ones, 10% on average (1.77 and 1.54 against 1.52 and 1.48), and as much with the shot held for all. In the logs of 18M to 20M they were level. In the test games at 20M their return and score were higher (return 39.3 and 36.3 against 30.3 and 29.7), at 10M one's return was the lowest of the four.
- **Luck alone** puts both new agents ahead of both old ones in 1 of 6 runs, and behind both in another 1 of 6, for each game and each number looked at. Here are two games and several numbers.""",
    "BEGIN": """Pure chance is 3.58. **The agents that began with the other game were surer of their choices from the first frames on, and Gunbird's agent 1 in Gunhed by far the most.** It was also the worse of its pair up to 10M frames. One agent; whether the one caused the other can't be said.""",
    "FOLLOWS": """- **Expected:** a head start in at least one direction, too small or too short to be sure of. The marks show none.
- **What follows,** by the plan's table for "unclear": new games start from scratch, the simpler way. The start counts as a help only if it helps in one game and doesn't hurt in the other, and it did neither.
- **Neither default is a finding.** A third game, less alike or not, could go either way.""",
    "NOTES": """- **Training:** no fault and no restart. Pair B was paused once, for 23 seconds, to try the two pause buttons on the PC. Peak on the card 7.9 GB. No downloads.
- **Test games:** 800 normal ones and 400 with the shot held, none cut off at 10 minutes.
- **The page's shot-held line needs care:** neither side has trained with the shot held.""",
}


def load(name):
    with open(os.path.join(HERE, "analysis", name), encoding="utf-8") as f:
        return json.load(f)


def rate(game, rows):
    return sum(r[k] for r in rows for k in ("ships_before", "ships_at", "ships_after")) / (sum(r["frames"] for r in rows) / shared.FPS[game] / 60)


def band(rows, of, rng):
    xs = sorted(of([rows[rng.randrange(len(rows))] for _ in rows]) for _ in range(DRAWS))
    return xs[int(.025 * DRAWS)], xs[int(.975 * DRAWS) - 1]


def odds(effect, spread, n=40_000):
    """(helps, hurts), of 100 runs: how often the main mark says so when the new agents truly lose ``effect`` times the ships and every agent, stored or new, spreads by ``spread``."""
    rng, helps, hurts = random.Random(1), 0, 0
    for _ in range(n):
        mean, new = 1 + (rng.gauss(0, spread) + rng.gauss(0, spread)) / 2, [effect * (1 + rng.gauss(0, spread)) for _ in range(2)]
        helps, hurts = helps + (max(new) <= .85 * mean), hurts + (min(new) >= 1.15 * mean)
    return round(100 * helps / n), round(100 * hurts / n)


def measure(facts):
    with open(os.path.join(HERE, "analysis", "games.csv"), encoding="utf-8") as f:
        rows = [{k: v if k in ("game", "who", "kind", "run", "mark") else float(v or "nan") for k, v in r.items()} for r in csv.DictReader(f)]
    metrics, rng = {}, random.Random(0)

    def put(name, value, unit, n, ci=None):
        metrics[name] = {"value": round(value, 4), "unit": unit, "n": n, **({"ci": {"low": round(ci[0], 4), "high": round(ci[1], 4), "level": .95}} if ci else {})}

    for pair, g in PAIRS.items():
        read = facts["pairs"][pair]["read"]
        for lv in read["20M"]["levels"]:
            for k, who in enumerate(RUNS.values()):
                put("training_ships_per_min[%s, %s, to %dM]" % (g, who, lv["to"] // M), lv["ships"][k], "lost ships a minute, in the 2M frames before", 1)
        for who in ("new", "stored"):
            for kind in ("normal", "shot held"):
                for mark in ("10M", "20M"):
                    for run, name in RUNS.items():
                        x = [r for r in rows if (r["game"], r["who"], r["kind"], r["run"], r["mark"]) == (g, who, kind, run, mark)]
                        if not x:
                            continue
                        key = "[%s, %s %s, %s%s]" % (g, "" if who == "new" else "from nothing,", name, mark, "" if kind == "normal" else ", shot held")
                        key = key.replace(",  ", ", ")
                        if len(x) != 100:
                            raise SystemExit(key)
                        if who == "new" and kind == "normal" and abs(rate(g, x) - read[mark]["ships"][list(RUNS).index(run)]) > .002:
                            raise SystemExit("%s: the table says %.4f and the run said another" % (key, rate(g, x)))
                        mean = lambda k: lambda q: st.mean(r[k] for r in q)  # noqa: E731
                        put("ships_per_min" + key, rate(g, x), "lost ships a minute of play", 100, band(x, lambda q, g=g: rate(g, q), rng))
                        for what, k, unit in (("return", "return", "reward of a game"), ("score", "score", "points a game")):
                            put(what + key, mean(k)(x), unit, 100, band(x, mean(k), rng))
                        for what, k in (("reached_mini_boss", "minis_reached"),) * (g == "gunhed") + (("past_area_1", "clears"), ("cut_off", "truncated")):
                            put(what + key, sum(r[k] > 0 for r in x), "games", 100)
    metrics.update(facts["look"]["metrics"])
    return metrics


def page(m, f, curves, res):
    row = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    fmt = lambda x: "%.4g" % x if isinstance(x, float) else str(x)  # noqa: E731
    v = lambda k, g, mark, who="", kind="": tuple(m["%s[%s, %sagent %d, %s%s]" % (k, g, who, a, mark, kind)] for a in (1, 2))  # noqa: E731
    val = lambda *a, **k: tuple(x["value"] for x in v(*a, **k))  # noqa: E731
    two = lambda x, d=2: "%.*f, %.*f" % (d, x[0], d, x[1])  # noqa: E731
    luck = lambda x: "%.2f (%.2f to %.2f)" % (x["value"], x["ci"]["low"], x["ci"]["high"])  # noqa: E731
    OLD = "from nothing, "
    read = {g: f["pairs"][p]["read"] for p, g in PAIRS.items()}
    level = {g: {x["to"] // M: x for x in read[g]["20M"]["levels"]} for g in read}
    first = {g: [[x["curve"][0]["entropy"] for x in curves[g][w].values()] for w in ("new", "stored")] for g in read}
    behind = {g: 100 * (sum(level[g][10]["ships"]) / sum(level[g][10]["alone"]) - 1) for g in read}
    bird, ten = val("ships_per_min", "gunbird", "20M"), [x["tests"][0] for x in curves["gunhed"]["new"].values()]
    # The words below hold for these numbers only: whoever changes the numbers has to read them again.
    assert all(read[g]["10M"]["reading"] == shared.UNCLEAR for g in read)
    assert f["look"]["passed"] and not any(x["value"] for x in f["look"]["metrics"].values()) and f["look"]["commits"][0]["sha"] == TRAINED and not f["look"]["commits"][0]["dirty"] and f["look"]["inputs"] == res["inputs"]
    assert f["pairs"]["a"]["stored_again"] and not any(x if isinstance(x, int) else x.get("differ", 0) for x in f["pairs"]["a"]["stored_again"])
    g10, h10, late = level["gunbird"][10], level["gunhed"][10], {g: level[g][20] for g in read}
    assert max(g10["ships"]) < min(g10["alone"]) and round(behind["gunbird"]) == -8 and round(behind["gunhed"]) == 4 and all(abs(sum(x["ships"]) / sum(x["alone"]) - 1) < .02 for x in late.values())
    assert min(val("return", "gunhed", "20M")) > max(val("return", "gunhed", "20M", OLD)) and min(val("score", "gunhed", "20M")) > max(val("score", "gunhed", "20M", OLD)) and min(bird) > max(val("ships_per_min", "gunbird", "20M", OLD))
    assert ["%.1f" % x for x in (*val("return", "gunhed", "20M"), *val("return", "gunhed", "20M", OLD))] == ["39.3", "36.3", "30.3", "29.7"] and ["%.2f" % x for x in (*bird, *val("ships_per_min", "gunbird", "20M", OLD))] == ["2.07", "2.06", "2.02", "1.90"]
    for kind in ("", ", shot held"):
        new, old = val("ships_per_min", "gunhed", "10M", "", kind), val("ships_per_min", "gunhed", "10M", OLD, kind)
        assert min(new) > max(old) and round(100 * (sum(new) / sum(old) - 1)) == 10, (new, old)
    assert val("return", "gunhed", "10M")[0] < min(val("return", "gunhed", "10M")[1], *val("return", "gunhed", "10M", OLD)) and h10["ships"][0] > max(h10["alone"]) > h10["ships"][1] and all(t["mark"] == "10M" for t in ten)
    assert [odds(.85, .055)[0], odds(.8, .055)[0]] == [30, 70]
    assert not any(x["value"] for k, x in m.items() if k.startswith("cut_off"))
    assert first["gunhed"][0][0] < 1.8 < 3 < first["gunhed"][0][1] < min(first["gunhed"][1]) and max(first["gunbird"][0]) < min(first["gunbird"][1])
    assert all(x["ships"][0] > x["ships"][1] for at, x in level["gunhed"].items() if at <= 10)
    assert [round(p["paused_s"]) for p in f["pairs"]["b"]["pauses"] if "paused_s" in p] in ([], [23]) and len(f["pairs"]["b"]["pauses"]) == 2 and not f["pairs"]["a"]["pauses"]
    assert not any(max(val("past_area_1", g, k)) for g in read for k in ("10M", "20M"))
    spare = lambda g, at: shared.words(level[g][at]["price"]["5.5%"]) + "; with twice the luck " + shared.words(level[g][at]["price"]["11%"])  # noqa: E731
    look, seen = f["look"], f["pause_live"]["put_off"]
    L = ["# second-game - does an agent that knows one shooter learn the other in fewer frames?: results", "", "@@HEAD@@", "",
        "Ships lost a minute in the training logs, from 8M to 10M frames. Lower is better.", "",
        row("Learns", "Began with the other game, agents 1 and 2", "From nothing", "Helps: both at most", "Hurts: both at least", "Reading"), "|---|---|---|---|---|---|"]
    L += [row(g.capitalize(), "**%s**" % two(level[g][10]["ships"]), two(level[g][10]["alone"]), "%.2f" % shared.MARKS[g][shared.AT][0], "%.2f" % shared.MARKS[g][shared.AT][1], "**Unclear**") for g in read]
    L += ["", "@@LIMITS@@", "",
        "Experiment `%s`, two agents a pair (seeds 1 and 2), 20M frames each, trained on 2026-12-28 at research `%s`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py)." % (res["experiment"], TRAINED[:8]), "",
        "![Ships lost a minute in both games, in training and in the test games](figures/answer.png)", "",
        "## How much two agents can show", "", "How often the main mark reads \"helps\" / \"hurts\", in 100 runs, by how far one agent spreads. The plan's column was fixed with the marks; the other two were added after them.", "",
        row("True effect on ships lost", "Spread 5.5% (the plan)", *("Spread %d%% (added later)" % (100 * s) for s in WIDER)), "|---|---|---|---|"]
    L += [row(name, *("%d / %d" % odds(e, s) for s in (.055, *WIDER))) for name, e in (("25% fewer", .75), ("20% fewer", .8), ("15% fewer", .85), ("10% fewer", .9), ("none", 1.0), ("15% more", 1.15))]
    L += ["", "- **By the plan's odds a true gain of 15% reads \"helps\" only 30 times in 100,** and one of 20% 70 times. So \"unclear\" is the likeliest answer for a true gain up to about 15%, and it doesn't show that nothing carries over.",
        "- **With the wider spreads, added after the marks,** it is the likeliest up to about 20%.",
        "- **Where the wider ones come from:** pairs that were trained alike lie 2.5 to 27% apart in Gunhed's test games, 10% on average, over 11 sets of games in four experiments (gunhed-color, gunhed-longer, two-games, two-games-taught; several sets are the same agents at other frames). That is a spread of about 9% an agent. Over both games' pairs at one number of frames it was 11 to 17%. The marks are read from training logs, where the spread may be another.", "",
        "## Every stretch", "", row("Game", "Frames", "Began with the other game", "From nothing", "As good as from nothing after"), "|---|---|---|---|---|"]
    L += [row(g.capitalize(), "%dM to %dM%s" % (at - 2, at, " (main)" if at == 10 else ""), two(level[g][at]["ships"]), two(level[g][at]["alone"]), spare(g, at)) for g in read for at in sorted(level[g])]
    none = {g: {k: shared.words(p) for k, p in level[g][10]["by_luck"].items()} for g in read}
    L += ["", "- **With no effect at all** the rule would say, at 10M frames: Gunbird %s, Gunhed %s." % (none["gunbird"]["5.5%"], none["gunhed"]["5.5%"]), "- **Gunhed's frames aren't used for planning,** as planned: its stored curve is too flat.", "",
        "## The test games", "", "100 games of each network, on the same starts. In brackets: 95%, for luck in the games alone, by drawing whole games again. The shading in the figures counts every lost ship by itself and is wider.", "",
        row("Game, frames", "Agents", "Ships lost a minute, agent 1", "Agent 2", "Return", "Score"), "|---|---|---|---|---|---|"]
    for g in read:
        for mark in ("10M", "20M"):
            for who, name in (("", "began with the other game"), (OLD, "from nothing")):
                if "ships_per_min[%s, %sagent 1, %s]" % (g, who, mark) in m:
                    L.append(row("%s, %s" % (g.capitalize(), mark), name, *map(luck, v("ships_per_min", g, mark, who)), two(val("return", g, mark, who), 1), "{:,.0f}, {:,.0f}".format(*val("score", g, mark, who))))
    held = [val("ships_per_min", "gunhed", "10M", who, ", shot held") for who in ("", OLD)]
    L += ["", "- **Gunbird has no stored test games at 10M frames.**",
        "- **Gunhed with the shot held for both sides, at 10M:** %s against %s from nothing." % tuple(map(two, held)),
        "- **What else the plan reads in Gunhed at 10M,** which decides nothing since the logs didn't say \"helps\": the new agents took %.0f%% and %.0f%% of their decisions without a direction (parking: 24%% or more), and their places spread by %.0f and %.0f points (parking: 24 or less). Left to themselves in the games with the shot held, they chose it in %.0f%% and %.0f%% of their decisions, the old ones in %.0f%% and %.0f%%." % (*(100 * t["still"] for t in ten), *(t["places"] for t in ten), *(100 * x for w in ("new", "stored") for x in f["pairs"]["a"]["chose_shot"][w])),
        "- **Gunhed's first mini-boss** was reached in %d and %d of 100 games at 20M frames, from nothing in %d and %d. A ship that never moves and only shoots reaches it in 74 and loses 1.00 ships a minute." % (*val("reached_mini_boss", "gunhed", "20M"), *val("reached_mini_boss", "gunhed", "20M", OLD)),
        "- **No agent got past stage 1 or area 1.**", "",
        "## How they begin", "", row("Entropy of the choices in the first 0.4M frames", "Began with the other game", "From nothing"), "|---|---|---|"]
    L += [row(g.capitalize(), two(first[g][0]), two(first[g][1])) for g in read]
    L += ["", "@@BEGIN@@", "", "## What the plan expected, and what follows", "", "@@FOLLOWS@@", "",
        "## What this can't say", "", "- **Anything sure about an effect under about 20%%.** The pairs' means at 8M to 10M frames lie %+.0f%% (Gunbird) and %+.0f%% (Gunhed) from the stored pairs', inside that." % (behind["gunbird"], behind["gunhed"]),
        "- **Why:** seeing, dodging, firing habits, or a start that is too sure of itself.",
        "- **Whether the first game is remembered.** It wasn't tested.",
        "- **Two games that are less alike.**",
        "- **Gunbird's stored agents were trained by older code** on an older version of the game harness. By the commit that changed it nothing of a Gunbird run differs, but no check of ours compares the two versions.", "",
        "## Verdicts", "", "| Claim | Verdict | Evidence |", "|---|---|---|", "", "No claim is under test.", "", "## Metrics", "", "| Metric | Value | Unit | n | CI |", "|---|---|---|---|---|"]
    L += ["| %s | %s | %s | %d | %s |" % (k, fmt(x["value"]), x["unit"], x["n"], "[%s, %s] at 0.95" % (fmt(x["ci"]["low"]), fmt(x["ci"]["high"])) if "ci" in x else "") for k, x in m.items()]
    hours = {p: x["status"]["worked_min"] / 60 for p, x in f["pairs"].items()}
    L += ["", "## Checks", "", *f["checks"],
        "- **On the real games** (`--stage look`, on the Mac, at the commit that trained): passed, with 0 numbers that differ from the older code and 0 steps paid otherwise than the stored rule.",
        "- **The stored Gunhed agents' games played again:** 0 of 10 went otherwise.",
        "- **The pause with a made-up watcher, on the PC's card:** passed. **With the PC's own watcher and a real full screen it hasn't been run with this code:** Zoey put that test off on %s." % seen["when"],
        "- **games.csv against the run's own reading:** `analysis/reading.py` stops if the ships lost a minute differ.", "",
        "## Deviations from the plan", "", "- **The live test of the pause was put off,** and the training began without it. The training's own records say so.",
        "- **The time:** pair B took %.1f hours and pair A %.1f, against 1.6 planned each." % (hours["b"], hours["a"]),
        "- **The whole time was about 8.2 hours, against a budget of 8:** 3.3 of training, about 0.75 of checks on the PC, 3.5 of test games on the Mac, many of them beside the training and other work, and 0.7 of checks there.",
        "- **The approval reached plan.md late:** the plan was approved on 2026-12-28 before the training, and that was written into it only with the results.",
        "- **results.json is marked exploratory,** since the training isn't repeated (plan.md, \"Tolerances\"). Its `inputs` are those of the commit that trained; the commits after it changed the pause buttons, checks and the page's copying, and no number here comes from them. `env` lists the Mac's packages, where the test games ran.", "",
        "## Figures", "", "Every graph of the live page, with its axes. The agents that learned from nothing are grey.", ""]
    for g in read:
        L += ["![%s](figures/%s-%s.png)\n" % (t, g, n) for n, t in (("tests", g.capitalize() + ": the test games"), ("newest", g.capitalize() + ": the newest test games by shot level"), ("training", g.capitalize() + ": the training"), ("pay-and-hands", g.capitalize() + ": what a game earns, and shooting, bombs and power-ups"), ("run", g.capitalize() + ": the run itself"))]
    L += ["## Reproduce", "", "```sh", "python3 experiments/%s/analysis/reading.py" % res["experiment"], "uv run --with matplotlib==3.10.3 experiments/%s/analysis/figures.py" % res["experiment"], "```", "",
        "That writes this page, results.json and the figures again from the numbers kept beside them, in seconds. The training isn't repeated. The checks are `./run.sh --smoke`, about 10 minutes on the Mac, and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`, about %.0f minutes, with the plan's tolerances: `single_game_differences` 0 and `reward_differences` 0." % max(1, look["wall_clock_s"] / 60), "",
        "## Notes", "", "@@NOTES@@", ""]
    return "\n".join(WORDS[x.strip("@")] if x.startswith("@@") else x for x in L)


def main():
    facts, curves = load("facts.json"), load("curves.json")
    m = measure(facts)
    b, a = (facts["pairs"][p] for p in "ba")
    runs = []
    for x in (b, a):
        t = datetime.datetime.fromtimestamp(x["status"]["t"] - 60 * x["status"]["worked_min"], datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        runs.append({"start": t, "wall_s": round(60 * x["status"]["worked_min"], 1), "sha": TRAINED, "dirty": False})
    assert b["speed"]["inputs"] == a["speed"]["inputs"]
    res = {"schema": 1, "experiment": os.path.basename(HERE), "date": "2026-12-28", "commits": [{"repo": "research", "sha": TRAINED, "dirty": False}, {"repo": "game-transformer-harness", "sha": HARNESS, "dirty": False}], "inputs": b["speed"]["inputs"], "exploratory": True, "tests": [], "verdicts": {},
        "metrics": m, "seeds": [1, 2], "wall_clock_s": round(sum(x["wall_s"] for x in runs), 1), "invocations": runs, "env": {**facts["env"], "gpu": "NVIDIA GeForce RTX 3080 (the training, on TheaterPC; the rest of env is the Mac's)"},
        "reading": {g: {"at": "8M to 10M frames, training logs", **{k: next(x[k] for x in facts["pairs"][p]["read"]["10M"]["levels"] if x["to"] == shared.AT) for k in ("ships", "alone")}, "reading": facts["pairs"][p]["read"]["10M"]["reading"]} for p, g in PAIRS.items()}}
    for name, x in (("results.json", json.dumps(res, indent=2) + "\n"), ("results.md", page(m, facts, curves, res))):
        with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(x)
    print(json.dumps(res["reading"]))


if __name__ == "__main__":
    main()
