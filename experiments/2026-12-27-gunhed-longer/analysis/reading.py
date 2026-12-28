"""The reading at 80M frames: results.json and results.md, from games.csv and training.json here and gunhed-color's games.csv (the 40M games). Standard library only.

    python3 analysis/reading.py                                                                                        writes both anew
    python3 analysis/reading.py collect <test games folder> <trained folder> <the smoke's results folder> <measured-4.json> <the look's results.json>    first makes games.csv and training.json

The reading is `boss.longer.compare`'s, the function that spoke it as the games were played."""

import csv
import datetime
import glob
import json
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(HERE, "src"))
sys.dont_write_bytecode = True
from boss import longer, reading  # noqa: E402

COLOR = os.path.join(os.path.dirname(HERE), "2026-12-26-gunhed-color", "analysis", "games.csv")
TABLE, TRAINING = (os.path.join(HERE, "analysis", n) for n in ("games.csv", "training.json"))
RUNS, NEW, FPS, DRAWS, M = {"four-seed1": "Agent 1", "four-seed2": "Agent 2"}, ("60M", "80M"), 59.82, 4000, 1_000_000
MARKS = ("40M", *NEW)
TRAINED = "b129e011456dca83d4347016187735c1e51c7b96"
TERMS = ("minis_reached", "minis_passed", "bosses_reached", "clears", "ships_before", "ships_at", "ships_after", "frames_mini", "bombs_used")
COLUMNS = ("run", "mark", "seed", "return", "score", "distance", "frames", "truncated", *TERMS)
KEPT = ("ships_per_min", "reached_mini", "past_mini", "reached_boss", "past_stage1", "share_mini", "truncated", "games")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def collect(games, trained, smoke, speed, look):
    table, measured = [], {}
    for run in RUNS:
        for mark in NEW:
            files = sorted(glob.glob(os.path.join(games, "games", "%s-%s" % (run, mark), "*.json")))
            if len(files) != 100:
                raise SystemExit("%s-%s has %d games" % (run, mark, len(files)))
            for g in map(load, files):
                table.append([run, mark, g["seed"], round(g["return"], 3), g["score"], g["distance"], g["frames"], int(g["truncated"]), *(g["terms"][k] for k in TERMS)])
        for mark in MARKS:
            s = load(os.path.join(games, "measured", "%s-%s.json" % (run, mark)))
            ps = s["strength"]["ps"]["before"]
            measured["%s, %s" % (run, mark)] = {**{k: s[k] for k in KEPT}, "level_before": s["strength"]["level_before"], "lost_at": s["strength"]["lost_at"], "first_kept_s": s["strength"]["bombs"]["first_kept_s"], "power_ups": [ps["taken"], ps["appeared"]]}
    with open(TABLE, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        w.writerows(table)
    feeds = []
    for run in RUNS:
        with open(os.path.join(trained, "runs", run, "feed.jsonl"), encoding="utf-8") as f:
            feeds.append([json.loads(x) for x in f])
    status, looked, sped = load(os.path.join(trained, "status.json")), load(os.path.join(smoke, "results.json")), load(speed)
    (sped["live_pause_test"].get("put_off") or {}).pop("words", None)  # a private message: not for a public page
    with open(os.path.join(smoke, "results.md"), encoding="utf-8") as f:
        checks = [x.rstrip("\n") for x in f if x.startswith("- checks.")]
    by = lambda f, n: {str(e // M): {k: round(v, 3) for k, v in longer.stretch(f, e - n, e).items()} for e in range(n, 80 * M + 1, n)}  # noqa: E731
    out = {
        "ended": round(status["t"]), "worked_min": status["worked_min"], "gpu_peak_gb": status["gpu_peak_gb"], "speed": {k: sped[k] for k in ("arms", "gpu_peak_gb", "peak_private_gb", "minutes", "live_pause_test")}, "trained_inputs": sped["inputs"],
        "games_about": load(os.path.join(games, "measured", "four-seed1-80M.json"))["about"], "smoke": {k: looked[k] for k in ("commits", "env")}, "checks": checks, "look": {k: load(look)[k] for k in ("commits", "metrics")},
        "compared": longer.compare(feeds), "by_8M": {r: by(f, 8 * M) for r, f in zip(RUNS, feeds)}, "by_4M": {r: by(f, 4 * M) for r, f in zip(RUNS, feeds)}, "measured": measured, "corner": load(os.path.join(games, "corner.json")), "gems": load(os.path.join(games, "gems.json")),
    }
    with open(TRAINING, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(out, indent=1) + "\n")


def rate(rows):
    return sum(r["ships_before"] + r["ships_at"] + r.get("ships_after", 0) for r in rows) / (sum(r["frames"] for r in rows) / FPS / 60)


def ranges(rows, of, rng):
    """95% of the values over redrawn games."""
    xs = sorted(of([rows[rng.randrange(len(rows))] for _ in rows]) for _ in range(DRAWS))
    return xs[int(0.025 * DRAWS)], xs[int(0.975 * DRAWS) - 1]


def table(path):
    with open(path, encoding="utf-8") as f:
        return [{k: v if k in ("run", "mark") else float(v) for k, v in r.items()} for r in csv.DictReader(f)]


def measure(t):
    """(the metrics of results.json, the games by (run, mark))."""
    rng, metrics, rows = random.Random(0), {}, [r for r in table(COLOR) if r["mark"] == "40M"] + table(TABLE)
    sets = {(q, m): [r for r in rows if (r["run"], r["mark"]) == (q, m)] for q in RUNS for m in MARKS}

    def metric(name, value, unit, n, ci=None):
        metrics[name] = {"value": round(value, 4), "unit": unit, "n": n, **({"ci": {"low": round(ci[0], 4), "high": round(ci[1], 4), "level": 0.95}} if ci else {})}

    c = t["compared"]
    for k, (q, name) in enumerate(RUNS.items()):
        for what, unit in (("ships", "lost ships a minute of play, training log"), ("return", "reward of a game, training log")):
            for when, at in (("early", "32M to 40M"), ("late", "72M to 80M")):
                metric("%s[%s, %s]" % ({"ships": "training_ships_per_min", "return": "training_return"}[what], name.lower(), at), c[when][k][what], unit, c[when][k]["games"])
            metric("%s_ratio[%s]" % ({"ships": "training_ships_per_min", "return": "training_return"}[what], name.lower()), c[what][k], "72M to 80M over 32M to 40M", c["late"][k]["games"])
    for (q, m), g in sets.items():
        key, s = "[%s, %s]" % (RUNS[q].lower(), m), t["measured"]["%s, %s" % (q, m)]
        mean = lambda k: lambda x: st.mean(r[k] for r in x)  # noqa: E731
        count = lambda k: sum(r[k] > 0 for r in g)  # noqa: E731
        if len(g) != 100 or (count("minis_reached"), count("minis_passed"), count("bosses_reached"), count("truncated")) != (s["reached_mini"], s["past_mini"], s["reached_boss"], s["truncated"]) or abs(rate(g) - s["ships_per_min"]) > 0.002:
            raise SystemExit("%s: the table and the games' own summary differ" % key)
        for n, k in (("past_mini_boss", "past_mini"), ("reached_mini_boss", "reached_mini"), ("reached_area1_boss", "reached_boss"), ("past_area1_boss", "past_stage1"), ("cut_off", "truncated")):
            metric(n + key, s[k], "games", 100)
        for n, k, unit in (("test_return", "return", "reward of a game"), ("score", "score", "points a game"), ("new_ground", "distance", "frames of scrolling a game"), ("bombs", "bombs_used", "a game")):
            metric(n + key, mean(k)(g), unit, 100, ranges(g, mean(k), rng))
        metric("ships_per_min" + key, rate(g), "lost ships a minute of play", 100, ranges(g, rate, rng))
        metric("shot_level_before_the_mini_boss" + key, s["level_before"], "0 to 6", 100)
        metric("play_at_mini_boss" + key, s["share_mini"], "share of the play", 100)
    for name, x in t["corner"].items():
        q, m = name.rsplit("-", 1)
        if m[:3] in MARKS:
            metric("corner[%s, %s]" % (RUNS[q].lower(), m), x, "share of the play", 200 if "+" in m else 100)
    for name, x in t["gems"].items():
        q, m = name.rsplit("-", 1)
        for k in ("own", "still"):
            metric("gems_met_%s[%s, %s]" % (k, RUNS[q].lower(), m), x[k], "share of the gems", x["gems"])
        metric("gems_difference[%s, %s]" % (RUNS[q].lower(), m), x["difference"][0], "share of the gems, own path less staying put", x["games"], x["difference"][1:])
    said = [int(x.split(" changed settings")[0].rsplit(" ", 1)[1]) for x in t["checks"] if " changed settings" in x]
    metric("changed_settings", *said, "settings that shape the training and differ from gunhed-color's", 1)
    for k in ("gunbird_reward_differences", "pay_on_covered_ground"):
        metrics[k] = t["look"]["metrics"][k]
    return metrics, sets


def page(m, t, lost, res):
    row = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    v = lambda k, q, mark="80M": m["%s[%s, %s]" % (k, RUNS[q].lower(), mark)]["value"]  # noqa: E731
    both = lambda k, mark="80M": tuple(v(k, q, mark) for q in RUNS)  # noqa: E731
    big, one, two, fmt = "{:,.0f}".format, "{:.1f}".format, "{:.2f}".format, lambda x: "%.4g" % x if isinstance(x, float) else str(x)

    def band(k, q, mark, f):
        x = m["%s[%s, %s]" % (k, RUNS[q].lower(), mark)]
        return "%s (%s to %s)" % (f(x["value"]), f(x["ci"]["low"]), f(x["ci"]["high"]))

    c, r, still, eight = t["compared"], reading.RANDOMS[4], reading.STILL, t["by_8M"]
    gems = {q: [100 * x["difference"][0] for n, x in t["gems"].items() if n in (q + "-60M", q + "-80M")] for q in RUNS}
    g1, a60, a80, a40 = st.mean(gems["four-seed1"]), *(lost["four-seed1-" + k] for k in ("60M", "80M", "40M"))
    low, high = (lambda k, q, mark: m["%s[%s, %s]" % (k, RUNS[q].lower(), mark)]["ci"]["low"]), (lambda k, q, mark: m["%s[%s, %s]" % (k, RUNS[q].lower(), mark)]["ci"]["high"])
    one1, two2 = RUNS
    # The words below hold for these numbers only: whoever changes the numbers has to read them again.
    assert c["reading"] == longer.LEARNING and max(both("past_mini_boss")) < 10 and g1 < 8 and gems[two2][0] < 0 and v("corner", one1, "60M+80M") > 0.5
    assert max(eight[one1][k]["return"] for k in ("64", "72", "80")) - min(eight[one1][k]["return"] for k in ("64", "72", "80")) < 1.5 and eight[two2]["80"]["return"] == max(x["return"] for x in eight[two2].values())
    assert low("test_return", one1, "80M") < still["return"] < high("test_return", one1, "80M") + 0.1 and high("ships_per_min", one1, "80M") < still["ships"] and high("ships_per_min", one1, "80M") < low("ships_per_min", one1, "60M")
    assert high("test_return", two2, "80M") < still["return"] and low("test_return", two2, "80M") < high("test_return", two2, "40M") and high("score", two2, "80M") < low("score", two2, "40M") and high("ships_per_min", two2, "80M") < low("ships_per_min", two2, "40M")
    third = [lost["four-seed2-" + k]["without"][2]["corner_minutes"] for k in MARKS]
    assert all(lost["four-seed1-" + k]["difference"][2] < 0 < lost["four-seed2-" + k]["difference"][1] and all(x["difference"][0] < 0 for x in lost["four-seed1-" + k]["without"]) for k in MARKS)
    assert not any(x["truncated"] for x in t["measured"].values())
    past = "%d and %d" % both("past_mini_boss")
    L = ["# gunhed-longer - are the two Gunhed agents still learning between 40M and 80M frames, with nothing changed?: results", "",
        "**By the plan's mark the reading is \"still learning\": in the training log both agents were clearly better at 72M to 80M frames than at 32M to 40M. Agent 1's log has been level since about 56M. In the test games neither gets past the first mini-boss often enough: %s of 100 games, against a mark of 10. Two agents, and one saved network of each in the test games: a lead, not a finding.**" % past, "",
        "| | What it decides, by the plan | What it says |", "|---|---|---|",
        row("**The training log**", "Whether they are still learning. \"The training log decides.\"", "**Still learning:** ships lost a minute %.2f and %.2f times those of 32M to 40M, return %.2f and %.2f times" % (*c["ships"], *c["return"])),
        row("**The test games**", "Three questions beside it, which \"don't change the reading\": past the mini-boss, gems, the corner", "**No, three times.** Past the mini-boss in %s of 100 games" % past), "",
        "**The one to beat is still a ship that never moves and only shoots (\"the still ship\").** It reaches the first mini-boss in 74 of 100 games and passes it in 0. It earns %.1f a game and loses %.2f ships a minute. At 80M frames Agent 1 is about level with it, and Agent 2 is behind. Agent 2's test return is also the same as at 40M within luck." % (still["return"], still["ships"]), "",
        "Experiment `%s`, two agents (seeds 1 and 2), trained on from 40M to 80M frames on 2026-12-27 at research `%s` (the tag `gunhed-longer-trained`), exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by `analysis/reading.py` from [games.csv](analysis/games.csv), [training.json](analysis/training.json) and [corner_lost.json](analysis/corner_lost.json); the 40M games are [gunhed-color's](../2026-12-26-gunhed-color/results.md)." % (res["experiment"], TRAINED[:12]), "",
        "## Are they still learning?", "", "Means over 8M frames of the training's own games.", "",
        row("Measure", "Agent", "32M to 40M", "72M to 80M", "Change", "Mark for clearly better"), "|---|---|---|---|---|---|"]
    for k, name, f, mark in (("ships", "Ships lost a minute", two, "at most 0.95 times"), ("return", "Return of a game", one, "at least 1.15 times")):
        L += [row(name, n, f(c["early"][i][k]), f(c["late"][i][k]), "%.3f times" % c[k][i], mark) for i, n in enumerate(RUNS.values())]
    L += ["", "**The reading is \"still learning\", as both measures are clearly better in both agents.** What has to stand beside it. The first two points were seen after the results; no mark reads them:", "",
        "- **Agent 1's log has been level since about 56M frames** (table below). Shorter level stretches came before and ended: Agent 1's from 16M to 24M, Agent 2's from 48M to 56M. This one is 24M frames long.",
        "- **Agent 2's last stretch is its best,** a return of %.1f after %.1f. One good stretch can be luck." % (eight[two2]["80"]["return"], eight[two2]["72"]["return"]),
        "- **All practice games began anew at 40M frames.** What that does by itself can't be separated from the training.", "",
        row("Up to", *("%s: %s" % (n, k) for n in RUNS.values() for k in ("return", "ships lost a minute", "games"))), "|---" * 7 + "|"]
    L += [row(k + "M", *(f(eight[q][k][x]) for q in RUNS for x, f in (("return", one), ("ships", two), ("games", str)))) for k in eight[one1]]
    L += ["", "## The test games", "", "100 games of each snapshot, on the same 100 seeds. Ranges are 95%, for luck in the games alone. One snapshot is one network, which can be a lucky or an unlucky one.", "",
        row("Player", "Frames", "At the mini-boss", "Past it", "Return", "Score", "New ground", "Ships lost a minute"), "|---|---|---|---|---|---|---|---|"]
    L += [row(RUNS[q], k, v("reached_mini_boss", q, k), v("past_mini_boss", q, k), band("test_return", q, k, one), band("score", q, k, big), band("new_ground", q, k, big), band("ships_per_min", q, k, two)) for q in RUNS for k in MARKS]
    L += [row("Still ship", "–", 74, 0, still["return"], big(still["score"]), big(still["distance"]), two(still["ships"])), row("Random play", "–", 5, 0, r["return"], big(r["score"]), big(r["distance"]), two(r["ships"])), "",
        "- **They get to the mini-boss far more often than at 40M frames** (%d and %d games, from %d and %d), **but hardly past it.** Area 1's boss was never reached." % (*both("reached_mini_boss"), *both("reached_mini_boss", "40M")),
        "- **Agent 1's network at 80M did better here than the one at 60M:** it lost fewer ships by more than luck in the games explains (%.2f, then %.2f). Its log shows no gain over those frames, so this may be the one network. Against the still ship its return is the same within luck, and it loses fewer ships." % (v("ships_per_min", one1, "60M"), v("ships_per_min", one1)),
        "- **Agent 2 looks weaker here than in the training log.** It loses fewer ships than at 40M, but its return is the same within luck (%.1f, then %.1f) and its score fell from %s to %s. The training log has %.1f for its last 8M frames. The 10-minute limit hardly explains it: no test game reached it. One network against many may. Which of the two is closer to the truth isn't settled. The reading stays the log's, as planned." % (v("test_return", two2, "40M"), v("test_return", two2), big(v("score", two2, "40M")), big(v("score", two2)), c["late"][1]["return"]), "",
        "## The three questions beside it", "", "| Question | Mark | Agent 1 | Agent 2 | Met |", "|---|---|---|---|---|",
        row("Past the first mini-boss at 80M?", "at least 10 of 100 games, in both", v("past_mini_boss", one1), v("past_mini_boss", two2), "**no**"),
        row("Do they go for gems?", "at least 8 points above staying put, in both", "%.1f points (%.1f at 60M, %.1f at 80M)" % (g1, *sorted(gems[one1])), "%.1f points at 80M" % gems[two2][0], "**no**"),
        row("Does Agent 1 leave the corner?", "under 50% of its play, 60M and 80M together", "%.0f%%" % (100 * v("corner", one1, "60M+80M")), "%.0f%% (no mark)" % (100 * v("corner", two2, "60M+80M")), "**no**"), "",
        "- **Gems:** Agent 1's difference at 80M lay between 4 and 12 points, so its 60M games were counted too and the mean decides, as planned. Agent 2 meets fewer gems than a ship that stays put would.",
        "- **What staying put means:** a ship is imagined that stays where the agent's ship was when a gem appeared.", "",
        "## The corner: a guess, and a count beside it", "",
        "**This wasn't in the plan and no mark reads it.** The guess was that Agent 1 got level with the still ship by playing more like one: sitting in the bottom right corner and shooting. The count takes all play before the first mini-boss in the test games. \"Same mix\" compares the corner and the rest of the picture over the same mix of stretches of the area.", "",
        row("Agent", "Frames", "Play in the corner, minutes", "Elsewhere, minutes", "Ships lost a minute in the corner", "Elsewhere", "Same mix: corner less elsewhere"), "|---|---|---|---|---|---|---|"]
    L += [row(RUNS[q], k, *(one(x) for x in z["minutes"]), *(two(x) for x in z["per_min"]), "%+.2f (%+.2f to %+.2f)" % tuple(z["difference"])) for q in RUNS for k in MARKS for z in [lost["%s-%s" % (q, k)]]]
    L += ["", "- **Whether the corner is safer in itself can't be told.** Over the same mix of stretches Agent 1 loses fewer ships there than elsewhere. Agent 2 loses more, but that comes from one stretch of the area, the third of six, where it was in the corner for only %.0f to %.0f minutes. Without it the difference is %s at 40M, %s at 60M and %s at 80M." % (min(third), max(third), *("%+.2f (%+.2f to %+.2f)" % tuple(lost["four-seed2-" + k]["without"][2]["difference"]) for k in MARKS)),
        "- **Agent 1's sign holds without any one stretch,** though at 80M without the fourth the range touches 0 (%+.2f, %+.2f to %+.2f). The table's ranges are for luck in the games only and don't show how much one stretch weighs." % tuple(lost["four-seed1-80M"]["without"][3]["difference"]),
        "- **Agent 1 got better inside the corner:** %.2f ships lost a minute there at 40M frames, %.2f at 60M and %.2f at 80M. Its share of play there hardly changed from 40M to 60M (%.0f%% and %.0f%%). So sitting there more isn't what brought that gain." % (a40["per_min"][0], a60["per_min"][0], a80["per_min"][0], 100 * v("corner", one1, "40M"), 100 * v("corner", one1, "60M")),
        "- **Still only a guess:** whether it plays like a still ship within the corner. A test would play Agent 1's games again with the ship held where it is once it has reached the corner. If it does as well, its moves there add nothing. That needs new games and wasn't run.", "",
        "## What the plan expected", "",
        "- About 50% \"still learning\", 35% split, 15% flat: **it is \"still learning\".**",
        "- \"More slowly\": **it depends on the measure, which the plan didn't fix.** Per doubling of the training Agent 1 gained about as much as before in the log, and more in the test games (table). Within these 40M frames its log rose until about 56M and then stayed level. Agent 2 gives no clear answer either.",
        "- About 10% that both get past the mini-boss often enough: **neither did.**", "",
        row("Ships lost a minute, times the earlier value", "Agent 1", "Agent 2"), "|---|---|---|",
        row("Test games, 20M to 40M (the plan's)", "0.85", "0.80"), row("Test games, 40M to 80M", *(two(v("ships_per_min", q) / v("ships_per_min", q, "40M")) for q in RUNS)),
        row("Log, 16M-24M to 32M-40M", *("%.3f (return %.2f)" % tuple(eight[q]["40"][k] / eight[q]["24"][k] for k in ("ships", "return")) for q in RUNS)), row("Log, 32M-40M to 72M-80M", *("%.3f (return %.2f)" % (x, y) for x, y in zip(c["ships"], c["return"]))), "",
        "## What follows", "", "**The plan's proposal for this reading is to go on to 160M frames, as a new decision for Zoey,** at about 6.3 hours of the PC. It hasn't been started. Against it speak Agent 1's level log since about 56M, Agent 2's test return, which is the same within luck as at 40M while its score fell, and that more frames alone haven't got either agent past the mini-boss often enough.", "",
        "## What this can't say", "",
        "- **Two agents are a lead, not a finding.** The ranges cover luck in the test games, not luck in the training.", "- Whether more time beats a change to the setup: none is compared here.", "- Anything past 80M frames.", "- How the still ship would do on other games' luck: its numbers are from one set of 100 games.", "",
        "## Verdicts", "", "| Claim | Verdict | Evidence |", "|---|---|---|", "", "No claim is under test.", "", "## Metrics", "", "| Metric | Value | Unit | n | CI |", "|---|---|---|---|---|"]
    for k, x in m.items():
        L.append("| %s | %s | %s | %d | %s |" % (k, fmt(x["value"]), x["unit"], x["n"], "[%s, %s] at 0.95" % (fmt(x["ci"]["low"]), fmt(x["ci"]["high"])) if "ci" in x else ""))
    sp = t["speed"]
    L += ["", "## Checks", "", *t["checks"], "- **The start on the PC:** both agents loaded exactly at 40,001,536 frames, with nothing lost, and went on with the next iteration.",
        "- **The pause, with a made-up watcher on the PC's card:** passed. **With the PC's own watcher and a real full screen it hasn't passed:** Zoey put that test off on 2026-12-27. Seen live that day: both runs left the card 2 seconds after the watcher said busy. Never seen live: their return after 5 idle minutes. The run's own records say the same.",
        "- **On real games** (`--stage look`, run after the training on the code of `%s`): %d differences to `power-habit`'s pay in stored and new Gunbird games, and %d steps paid on covered ground in Gunhed." % (t["look"]["commits"][0]["sha"][:8], *(t["look"]["metrics"][k]["value"] for k in ("gunbird_reward_differences", "pay_on_covered_ground"))),
        "- **Gems:** the 300 games were played again from their stored decisions, and each ended as stored.", "- **games.csv against the games' own summaries:** `analysis/reading.py` stops if the counts or the ships lost a minute differ.", "",
        "## Deviations from the plan", "",
        "- **The live test of the pause was put off,** and the training began without it. The check before the training got one exception for that, which must name who put it off, when, in which words and what had been seen.",
        "- **The wall clock went past the plan's 360 minutes,** to 7 h 21 min from the pause check at 15:38 to the last count at 22:59. About half an hour of it was another experiment's checks on the PC. The Mac was busy with other work (a load of 36 on its cores), so the four sets of test games took 47, 96, 99 and 24 minutes instead of 12 to 18. That changes when the games end, not how. The supervisor had no objection.",
        "- **Trained on another commit than the branch's.** The training ran at `%s`, tagged `gunhed-longer-trained`; its twin on the branch is `cd4ebf2d`. The test games were played on the twin under its name before a rebase, `694b0d31`. They differ in three things: the code of the test games, the checks, and the corrected reading of items (each item's place has a second byte). The trainer reads no items: only the test games and their notes do." % TRAINED[:8],
        "- **The checks on real games ran with this experiment's code only after the training.** Before it, they had run on gunhed-color's code, from which it was copied.",
        "- **The count of lost ships in the corner** was added after the results. `analysis/corner_lost.py` has no check in `src/checks`; a reviewer's rerun gave the same numbers.",
        "- **results.json is marked exploratory,** since the training isn't repeated (plan.md, \"Tolerances\"). Its `inputs` are those of the commit that trained. `env` lists the Mac's packages, where the test games ran; the PC's come from the same requirements.txt.", "", "## Figures", "", "- none (the live page has the curves)", "",
        "## Reproduce", "", "```sh", "python3 experiments/%s/analysis/reading.py" % res["experiment"], "```", "",
        "That writes this page and results.json again from the numbers kept beside it, in seconds. The training isn't repeated. The checks are `./run.sh --smoke`, about 8 to 11 minutes on the Mac, and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`, 3 to 5 minutes, with the plan's tolerances: `changed_settings` 0, `gunbird_reward_differences` 0 and `pay_on_covered_ground` 0.", "",
        "## Notes", "",
        "- **Training:** %.1f hours for the pair, one pause of a minute before it began (a try of the buttons) and none while it trained, no fault. Peak on the card %.1f GB. No downloads." % (t["worked_min"] / 60, t["gpu_peak_gb"]),
        "- **Speed test before it:** %s frames a second for the pair, over only %.0f seconds side by side." % (big(sp["arms"]["four"]["frames_per_s"]), sp["arms"]["four"]["seconds"]), ""]
    return "\n".join(L)


def main():
    t, lost = load(TRAINING), load(os.path.join(HERE, "analysis", "corner_lost.json"))
    metrics, _ = measure(t)
    began = datetime.datetime.fromtimestamp(t["ended"] - 60 * t["worked_min"], datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    wall = round(60 * t["worked_min"], 1)
    res = {"schema": 1, "experiment": os.path.basename(HERE), "date": "2026-12-27", "commits": [{"repo": "research", "sha": TRAINED, "dirty": False}, next(c for c in t["smoke"]["commits"] if c["repo"] != "research")], "inputs": t["trained_inputs"], "exploratory": True, "tests": [], "verdicts": {}, "metrics": metrics, "seeds": [1, 2], "wall_clock_s": wall,
           "env": {**t["smoke"]["env"], "gpu": "NVIDIA GeForce RTX 3080 (the training, on TheaterPC; the rest of env is the Mac's)"}, "invocations": [{"start": began, "wall_s": wall, "sha": TRAINED, "dirty": False}],
           "reading": {"at": "80M", **{k: t["compared"][k] for k in ("reading", "ships", "return")}, "past_mini_boss_met": False, "gems_met": False, "corner_left": False}}
    for name, x in (("results.json", json.dumps(res, indent=2) + "\n"), ("results.md", page(metrics, t, lost, res))):
        with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(x)
    print(res["reading"])


if __name__ == "__main__":
    if sys.argv[1:2] == ["collect"]:
        collect(*sys.argv[2:7])
    main()
