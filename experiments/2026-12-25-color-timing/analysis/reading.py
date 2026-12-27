"""The reading at 80M frames: results.json and results.md, from games.csv, training.json and added.json here. Needs numpy (`boss.games` imports it), not torch.

    python3 analysis/reading.py                                                   writes both anew
    python3 analysis/reading.py collect <games folder> <trained folder> <shots.json> <training.json's record>
                                                                                  first makes games.csv and training.json from the Mac's stored games and the copied training logs
    python3 analysis/reading.py added <dodge's measured.json> <certainty's certainty.json>
                                                                                  first makes added.json from the two analyses that were added later (dodge/, certainty/)

The reading is `boss.games.judge`'s, the function that spoke it as the games were played; this adds ranges, the training's numbers and the shot levels. It stands outside
`src/`, so the runs' code stays what was reviewed and what trains."""

import csv
import datetime
import glob
import json
import math
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(HERE, "src"))
from boss import games as G  # noqa: E402

CSV, TRAINING = os.path.join(HERE, "games.csv"), os.path.join(HERE, "training.json")
ADDED = os.path.join(HERE, "added.json")
MARKS, STAGES = ("20M", "40M", "80M"), ("stage 1 before the boss", "stage 1 boss", "stage 2 before the boss")
WINDOWS = {15: "15_to_30_s", 30: "30_to_60_s", 60: "after_60_s"}
RUNS = ("four-seed1", "four-seed2", "two-seed1", "two-seed2")
NAMES = {"four-seed1": "4 frames, seed 1", "four-seed2": "4 frames, seed 2", "two-seed1": "2 frames, seed 1", "two-seed2": "2 frames, seed 2"}
FPS, DRAWS, SEEDS = 59.29, 4000, 100
TERMS = ("frames_before", "frames_at", "frames_after", "ships_before", "ships_at", "ships_after", "frames_stage1", "ships_stage1", "presses_before", "presses_at", "presses_after", "bombs_used", "got_p", "got_b")
COLUMNS = ("run", "mark", "bombs", "seed", "distance", "reach", "stage", "score", "frames", *TERMS)
PARTS = ("before", "at", "after")


def collect(games, trained, shots, record):
    rows = []
    for folder in sorted(glob.glob(os.path.join(games, "games", "*-seed?-*"))):
        run, mark = os.path.basename(folder).replace("-no-bomb", "").rsplit("-", 1)
        dead = folder.endswith("-no-bomb")
        files = glob.glob(os.path.join(folder, "*.json"))
        if len(files) != SEEDS:
            raise SystemExit("%s has %d games" % (os.path.basename(folder), len(files)))
        for path in files:
            with open(path, encoding="utf-8") as f:
                g = json.load(f)
            if g["truncated"]:
                raise SystemExit("a game was cut short: %s" % os.path.basename(path))
            rows.append([run, mark, "dead" if dead else "yes", g["seed"], round(g["distance"], 2), g["reach"], g["stage"], round(g["score"]), g["frames"], *(g["terms"][k] for k in TERMS)])
    rows.sort(key=lambda r: (RUNS.index(r[0]), int(r[1][:-1]), r[2] == "dead", r[3]))
    with open(CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        w.writerows(rows)
    with open(record, encoding="utf-8") as f:
        out = json.load(f)
    with open(shots, encoding="utf-8") as f:
        out["shot_level"] = json.load(f)
    out["runs"] = {}
    for run in RUNS:
        with open(os.path.join(trained, "runs", run, "feed.jsonl"), encoding="utf-8") as f:
            feed = [json.loads(x) for x in f]
        with open(os.path.join(trained, "runs", run, "snapshots", "80M.json"), encoding="utf-8") as f:
            snap = json.load(f)
        done = [r for r in feed if r["frames"] <= snap["frames"]]
        late = [r for r in done if r["frames"] > 70e6]
        mean = lambda k: round(sum(r[k] * r["of"] for r in late) / sum(r["of"] for r in late), 3)  # noqa: E731
        out["runs"][run] = {"frames": snap["frames"], "snapshot_id": snap["snapshot_id"], "hours": round((done[-1]["t"] - done[0]["t"]) * snap["frames"] / (done[-1]["frames"] - done[0]["frames"]) / 3600, 2), "entropy_move_shot_70_to_80M": mean("entropy_move_shot"), "entropy_bomb_70_to_80M": mean("entropy_bomb")}
    with open(TRAINING, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(out, indent=1) + "\n")


def add(measured, certainty):
    """What results.md says of the later analyses, by player: [value, low, high] for luck in the games, `bounds` if every threat with an unclear end had hit, or none."""
    with open(measured, encoding="utf-8") as f:
        d = json.load(f)
    with open(certainty, encoding="utf-8") as f:
        sure = json.load(f)
    out = {"dodging": {}, "certainty": sure}
    for name in (*("%s-%s" % (q, k) for k in MARKS for q in RUNS), "human", "random"):
        x = d[name]
        lost = {k: sum(x[p]["ships_lost"][k] for p in ("before", "boss", "stage2")) for k in x["boss"]["ships_lost"]}
        out["dodging"][name] = {"games": x["games"], "shot_down": x["enemies"]["shot_down"], "enemies": x["enemies"]["down"] + x["enemies"]["left"], "shot_power_at_the_boss": x["shot_power_at_the_boss"]["mean"], "ships_lost": lost}
        for w in x["boss"]["windows"]:
            if w["from_s"] in WINDOWS and w["enough"]:
                out["dodging"][name][WINDOWS[w["from_s"]]] = {"games": w["games"], "threats": w["threats"], "dodged": w["dodged"], "bounds": [w["if_all_hit"][0], w["if_none_hit"][0]]}
    with open(ADDED, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(out, indent=1) + "\n")


def rate(rows, parts=PARTS):
    return G.rate(sum(r["ships_" + p] for r in rows for p in parts), sum(r["frames_" + p] for r in rows for p in parts), FPS)


def ranges(rows, of, rng):
    """95% of the values over redrawn games."""
    xs = sorted(of([rows[rng.randrange(len(rows))] for _ in rows]) for _ in range(DRAWS))
    return xs[int(0.025 * DRAWS)], xs[int(0.975 * DRAWS) - 1]


def ratio_of(rows):
    """The 2-frame runs' mean of ships lost a minute over the 4-frame runs'."""
    s = {r: rate(rows[r]) for r in RUNS}
    return st.mean(s[r] for r in RUNS[2:]) / st.mean(s[r] for r in RUNS[:2])


def main():
    with open(CSV, encoding="utf-8") as f:
        table = [{k: (v if k in ("run", "mark", "bombs") else float(v)) for k, v in r.items()} for r in csv.DictReader(f)]
    with open(TRAINING, encoding="utf-8") as f:
        t = json.load(f)
    with open(ADDED, encoding="utf-8") as f:
        added = json.load(f)
    sets = {}
    for r in table:
        sets.setdefault((r["run"], r["mark"], r["bombs"]), []).append(r)
    rng, metrics = random.Random(0), {}

    def metric(name, value, unit, n, ci=None):
        metrics[name] = {"value": round(value, 4), "unit": unit, "n": n, **({"ci": {"low": round(ci[0], 4), "high": round(ci[1], 4), "level": 0.95}} if ci else {})}

    for (run, mark, bombs), g in sets.items():
        key = "[%s, %s%s]" % (run, mark, ", dead bomb button" if bombs == "dead" else "")
        mean = lambda x: st.mean(r["distance"] for r in x)  # noqa: E731
        metric("ships_per_min" + key, rate(g), "lost ships a minute of play", len(g), ranges(g, rate, rng))
        metric("distance" + key, mean(g), "mean place at which a game's ships were lost, in frames of scrolling", len(g), ranges(g, mean, rng))
        metric("farthest" + key, st.mean(r["reach"] for r in g), "mean place at the game's end, in frames of scrolling", len(g))
        metric("ships_per_min_stage1" + key, rate(g, ("stage1",)), "lost ships a minute of play", len(g))
        metric("presses_per_s" + key, sum(r["presses_" + p] for r in g for p in PARTS) / (sum(r["frames_" + p] for r in g for p in PARTS) / FPS), "new shot presses chosen a second of play", len(g))
        metric("past_stage1" + key, sum(r["stage"] > 0 for r in g), "games", len(g))
        metric("bombs" + key, st.mean(r["bombs_used"] for r in g), "a game", len(g))
        for p in ("before", "at"):
            metric("ships_per_min_%s_the_boss%s" % (p, key), rate(g, (p,)), "lost ships a minute of play", len(g))
    at80 = {r: sets[r, "80M", "yes"] for r in RUNS}
    ratio, reading = ratio_of(at80), G.judge({r: {"ships_per_min": rate(g), "distance": st.mean(x["distance"] for x in g)} for r, g in at80.items()})
    draws = sorted(ratio_of({r: [g[rng.randrange(len(g))] for _ in g] for r, g in at80.items()}) for _ in range(DRAWS))
    metric("ships_ratio_2_to_4", ratio, "the 2-frame runs' mean over the 4-frame runs'", 400, (draws[int(0.025 * DRAWS)], draws[int(0.975 * DRAWS) - 1]))
    for run, x in t["shot_level"].items():
        metric("shot_level_before_the_boss[%s, 80M]" % run, x["level before"], "0 to 3, mean over the time in play", x["n"])
        metric("shot_level_at_the_boss_entrance[%s, 80M]" % run, x["at entrance"], "0 to 3", x["n"])
    for run, x in t["runs"].items():
        metric("hours_to_80M[%s]" % run, x["hours"], "h, two runs side by side", 1)
        metric("entropy_move_shot_70_to_80M[%s]" % run, x["entropy_move_shot_70_to_80M"], "nats", 1)
    for name, x in added["dodging"].items():
        who = {"human": "Zoey", "random": "random play"}.get(name) or "%s, %s" % tuple(name.rsplit("-", 1))
        for k in WINDOWS.values():
            if k in x:
                metric("dodged_%s_at_the_boss[%s]" % (k, who), x[k]["dodged"][0], "share of the threats whose end is clear", x[k]["threats"], x[k]["dodged"][1:])
        metric("shot_down_before_the_boss[%s]" % who, x["shot_down"][0], "share of the enemies shot down before they leave", x["enemies"], x["shot_down"][1:])
    for q in RUNS:
        for k in STAGES:
            x = added["certainty"][q + "-80M"][k]
            metric("entropy_move_shot[%s, 80M, %s]" % (q, k), x["move_shot"][0], "nats; n is games", x["games"], x["move_shot"][1:])

    res = {k: t[k] for k in ("schema", "experiment", "date", "commits", "inputs", "exploratory", "tests", "verdicts")}
    res.update(metrics=metrics, seeds=t["seeds"], wall_clock_s=t["wall_clock_s"], env=t["env"], invocations=t["invocations"], reading={"at": "80M", "mark": reading, "test_games_inputs": t["test_games_inputs"]})
    text = page(sets, metrics, reading, t, res, added)  # before either file is opened: it may stop
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(res, indent=2) + "\n")
    with open(os.path.join(HERE, "results.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(reading, metrics["ships_ratio_2_to_4"])


def later(added, row):
    """The part of results.md on what was added after the reading: dodging, and how sure the agents are."""
    d, c = added["dodging"], {q: added["certainty"][q + "-80M"] for q in RUNS}
    pc = lambda x: "%d%%" % (100 * x + 0.5)  # noqa: E731

    def cell(x, k):
        return "%s (%s to %s)" % (pc(x[k]["dodged"][0]), *map(pc, x[k]["bounds"])) if k in x else "too few games"

    def rises(k, a, b):
        """The runs whose share is higher at mark b whatever became of the threats with an unclear end."""
        them = [q for q in RUNS if d["%s-%s" % (q, a)][k]["bounds"][1] < d["%s-%s" % (q, b)][k]["bounds"][0]]
        return "%d of 4" % len(them) + (" (%s)" % "; ".join(NAMES[q] for q in them) if 0 < len(them) < 4 else "")

    late = {q: [100 * d["%s-%s" % (q, k)]["after_60_s"]["dodged"][0] for k in ("40M", "80M")] for q in RUNS}
    up = sorted((b - a, q) for q, (a, b) in late.items())
    lost = {k: sum(d["%s-%s" % (q, a)]["ships_lost"][k] for q in RUNS for a in MARKS) for k in d["human"]["ships_lost"]}
    # The words below hold for these numbers only: whoever changes the numbers has to read them again.
    gap = {q: x["stage 2 less stage 1, same games"] for q, x in c.items()}
    sure = [q for q in RUNS if gap[q]["all"]["move_shot"][2] < 0]
    unsure = [q for q in RUNS if q not in sure]
    trained = {q: x["training_minutes"]["stage 2"] for q, x in c.items()}
    early = {q: c[q]["stage 2 by seconds"] for q in RUNS}
    ratio = {k: {q: x[STAGES[2]]["critic_rmse"][0] / x[k]["critic_rmse"][0] for q, x in c.items()} for k in STAGES[:2]}
    assert up[0][0] < 7 and up[1][0] > 8, "three of the four improve, the fourth less"
    assert len(sure) == 2 and all(gap[q]["all"]["move_shot"][1] > 0 for q in unsure), "two are surer, two less sure"
    assert all(gap[q]["before the boss"]["move_shot"][1] < 0 < gap[q]["before the boss"]["move_shot"][2] for q in unsure), "the other two are level with the way through stage 1"
    assert min(trained[q] for q in sure) > max(trained[q] for q in unsure), "the two sure ones trained there most"
    assert all([x["from"] for x in early[q]] == [0, 10, 20, 40] and sorted(x["move_shot"][0] for x in early[q]) == [x["move_shot"][0] for x in early[q]] for q in sure), "surest at first, then less and less"
    assert all(x["move_shot"][0] < c[q][k]["move_shot"][0] for q in sure for x in early[q] for k in STAGES[:2]), "still surer than in stage 1 later on"
    assert max(c[q]["stage 2"]["ships_per_min"] for q in sure) < min(c[q]["stage 2"]["ships_per_min"] for q in unsure), "the sure ones don't lose more ships"
    assert min(ratio[STAGES[0]].values()) > 2 and sum(x < 1.7 for x in ratio[STAGES[1]].values()) == 3, "the critic: far worse than on the way, little worse than at the boss in three of four"
    both = lambda f, them: " and ".join(f(q) for q in them)  # noqa: E731

    L = ["", "## Added later: dodging and clearing the screen", "",
        "Measured from the same stored games after the reading, and used by no mark. A threat is a bullet that would hit within about half a second if the ship stood still. In brackets: the share if every threat whose end can't be told had hit, and if none had. Definitions and limits: [analysis/dodge/README.md](analysis/dodge/README.md).", "",
        row("Player", "Frames", "Dodged at the boss, 30 to 60 s in", "After 60 s", "Enemies shot down before the boss"), "|---|---|---|---|---|"]
    for q in RUNS:
        L += [row(NAMES[q], k, cell(d["%s-%s" % (q, k)], "30_to_60_s"), cell(d["%s-%s" % (q, k)], "after_60_s"), pc(d["%s-%s" % (q, k)]["shot_down"][0])) for k in MARKS]
    L += [row(n, "", cell(d[k], "30_to_60_s"), cell(d[k], "after_60_s"), pc(d[k]["shot_down"][0])) for n, k in (("Zoey, %d recordings" % d["human"]["games"], "human"), ("random play", "random"))]
    L += ["",
        "- **The window of 30 to 60 s was chosen after seeing the numbers.** From 15 to 30 s these agents dodge %s to %s already at 20M frames, and Zoey %s." % (*(pc(f(d[q + "-20M"]["15_to_30_s"]["dodged"][0] for q in RUNS)) for f in (min, max)), pc(d["human"]["15_to_30_s"]["dodged"][0])),
        "- **30 to 60 s in:** from 20M to 40M frames the share rises whatever became of the unclear threats in %s, from 40M to 80M in %s." % (rises("30_to_60_s", "20M", "40M"), rises("30_to_60_s", "40M", "80M")),
        "- **After 60 s,** three of the four agents improve from 40M to 80M by %s points, the fourth (%s) by %.0f. The rise holds whatever became of the unclear threats in %s. Only games that last so long count, and they are other games at each mark." % ("%.0f to %.0f" % (up[1][0], up[3][0]), NAMES[up[0][1]], up[0][0], rises("after_60_s", "40M", "80M")),
        "- **These counts** allow for the unclear threats only; luck in the games is not included.",
        "- **Not a fair race with Zoey:** they bring a mean shot level of %.1f to the boss, the agents at 80M %.1f to %.1f." % (d["human"]["shot_power_at_the_boss"], *(f(d[q + "-80M"]["shot_power_at_the_boss"] for q in RUNS) for f in (min, max))),
        "- **Random play** has only %d threats in that window." % d["random"]["30_to_60_s"]["threats"],
        "- **Ships lost** in the agents' %s games: %s to a threat, %d to a bullet at the edge of being one, %d flown into a harmless bullet, %d unclear." % ("{:,}".format(sum(d["%s-%s" % (q, k)]["games"] for q in RUNS for k in MARKS)), "{:,}".format(lost["threat"]), lost["at the edge"], lost["flown into"], lost["unclear"]),
        "", "## Added later: how sure the agents are where they've rarely been", "",
        "The entropy of move and shot at 80M frames; lower is surer, and %.2f is pure chance. The reading, fixed before the numbers: the idea has a case if the agents are at least as sure in stage 2 as in stage 1, although they've been there far less. It has little if they're clearly less sure there. Details: [analysis/certainty/README.md](analysis/certainty/README.md)." % math.log(18), "",
        row("Agent", "Stage 1, before the boss", "Stage 1, at the boss", "Stage 2, before its boss", "Stage 2 less stage 1, same games", "Games in stage 2", "Trained in stage 2", "Ships lost a minute in stage 2"), "|---|---|---|---|---|---|---|---|"]
    for q, x in c.items():
        L.append(row(NAMES[q], *("%.2f" % (x[k]["move_shot"][0] + 1e-9) for k in STAGES), "%+.2f (%+.2f to %+.2f)" % tuple(gap[q]["all"]["move_shot"]), x["stage 2"]["games"], "%.0f of %s min" % (x["training_minutes"]["stage 2"], "{:,.0f}".format(sum(x["training_minutes"].values()))), "%.1f (%d ships)" % (x["stage 2"]["ships_per_min"], x["stage 2"]["ships_lost"])))
    L += ["",
        "- **What the fixed reading gives:** at least as sure in 2 of the 4 agents (%s), clearly less sure in the other 2. The last two are about as sure as on the way through stage 1, and less sure than at its boss." % both(NAMES.get, sure),
        "- **This doesn't show that agents are sure where they've rarely been.** The two sure ones are the two that practised there the most: %s minutes in training, the other two %s." % (both(lambda q: "%.0f" % trained[q], sure), both(lambda q: "%.0f" % trained[q], unsure)),
        "- **And they are surest where every visit begins:** entropy %s in the first 10 seconds of stage 2, %s from 10 to 20 s, %s from 20 to 40 s. Being sure of an opening they have practised fits these numbers at least as well. Four agents can't decide between the two." % tuple(both(lambda q: "%.2f" % early[q][n]["move_shot"][0], sure) for n in range(3)),
        "- **What remains:** later in stage 2 the two are still surer than in stage 1, and even %.0f of %s minutes is little practice. Few games get that far." % (max(trained.values()), "{:,.0f}".format(sum(c[max(trained, key=trained.get)]["training_minutes"].values()))),
        "- **No sign of harm, but weak evidence:** the two sure agents lose fewer ships a minute in stage 2 than the other two, who lost only %s ships there." % both(lambda q: "%d" % c[q]["stage 2"]["ships_lost"], unsure),
        "- **The critic's error** in stage 2 is %.1f to %.1f times that on the way through stage 1, but only %.1f to %.1f times that at its boss in three of the four agents, and %.1f times in the fourth (4 games)." % (*(f(ratio[STAGES[0]].values()) for f in (min, max)), *(sorted(ratio[STAGES[1]].values())[n] for n in (0, 2, 3))),
        "- **Limits:** one agent per row, and 4 to 27 games in stage 2. The two stages are compared within the games that got there. The columns for stage 1 are over all games; those that get past the boss are surer at it than the rest."]
    return L


def page(sets, m, reading, t, res, added):
    v = lambda name, run, mark="80M", dead=False: m["%s[%s, %s%s]" % (name, run, mark, ", dead bomb button" if dead else "")]["value"]  # noqa: E731

    def with_range(run, mark="80M"):
        x = m["ships_per_min[%s, %s]" % (run, mark)]
        return "%.2f (%.2f to %.2f)" % (x["value"], x["ci"]["low"], x["ci"]["high"])

    row = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    pair = lambda f, arm: " and ".join(f("%s-seed%d" % (arm, i)) for i in (1, 2))  # noqa: E731
    r = m["ships_ratio_2_to_4"]
    bar = 0.75 * min(v("ships_per_min", q) for q in RUNS[:2])
    hours = {a: st.mean(t["runs"]["%s-seed%d" % (a, i)]["hours"] for i in (1, 2)) for a in ("four", "two")}
    say = {"4 is enough": "**At 80M frames 4 frames is enough by the plan's marks: in two training runs of each kind, with settings made for 4 frames, the 2-frame agents didn't lose fewer ships.**", "2 wins": "**At 80M frames 2 frames wins.**", "not settled": "**At 80M frames it isn't settled.**"}[reading]
    fmt = lambda x: "%.4g" % x if isinstance(x, float) else str(x)  # noqa: E731
    L = ["# color-timing - in full colour, does a Gunbird agent that decides every 2 frames beat one that decides every 4?: results", "", say, "",
        "Experiment `%s`, trained from 2026-12-25 to %s at research `%s` (code id `inputs.src` `%s`), exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by `analysis/reading.py` from [games.csv](games.csv), [training.json](training.json) and [added.json](added.json)." % (res["experiment"], res["date"], res["commits"][0]["sha"][:12], res["inputs"]["src"][:12]), "",
        "## Reading at 80M frames", "",
        "100 full games per agent, on the same 100 seeds. The ranges are 95%, for luck in the games alone.", "",
        row("Agent", "Ships lost a minute", "Mean distance", "Past stage 1", "Bombs a game", "Side figure: farthest point", "Side figure: shot level before the boss"), "|---|---|---|---|---|---|---|"]
    L += [row(NAMES[q], with_range(q), "{:,.0f}".format(v("distance", q)), "%d of 100" % v("past_stage1", q), "%.1f" % v("bombs", q), "{:,.0f}".format(v("farthest", q)), "%.2f" % v("shot_level_before_the_boss", q)) for q in RUNS]
    L += ["",
        "- **Mean distance** is the mean place at which a game's ships were lost, in frames of scrolling. It isn't how far the game got: that is the farthest point.",
        "- **The two side figures** decide nothing. The shot level goes from 0 to 3; it was added after the games.",
        "- **By the plan's marks: %s.** The 2-frame agents' mean is %.2f times the 4-frame agents' (%.2f to %.2f); from 0.90 on, 4 is enough." % (reading, r["value"], r["ci"]["low"], r["ci"]["high"]),
        "- **\"2 wins\" was far off.** It needed both 2-frame agents at %.2f or less, and neither behind both 4-frame agents on distance. They are at %s, and both are behind on mean distance." % (bar, pair(lambda q: "%.2f" % v("ships_per_min", q), "two")),
        "- **What it can't show:** there are two training runs per kind, and luck in training is in none of the ranges. A small difference in either direction could be missed. It says nothing about more than 80M frames.",
        "- **In all of stage 1** the kinds are as close: %s ships lost a minute with 4 frames, %s with 2." % tuple(pair(lambda q: "%.2f" % v("ships_per_min_stage1", q), a) for a in ("four", "two")),
        "- **By part of stage 1,** ships lost a minute before the boss: %s with 4 frames, %s with 2. At the boss: %s with 4 frames, %s with 2. The two 4-frame agents differ more from each other before the boss than the kinds do." % tuple(pair(lambda q, n=n: "%.2f" % v(n, q), a) for n in ("ships_per_min_before_the_boss", "ships_per_min_at_the_boss") for a in ("four", "two")),
        "", "### What was equal, and what wasn't", "",
        "- **Equal:** the frames trained, the 100 seeds, the test code, the reward, the look ahead in seconds. Every game ran to its end.",
        "- **Not equal: the settings were made for 4 frames.** Bonus, learning rate and clip come from our earlier runs, which all decided every 4 frames. The 2-frame runs got them unchanged, and the rest converted; nothing was tuned for them.",
        "- **Not equal: sticky buttons swallow more of the 2-frame agents' presses.** They swallow a press that lasts one decision in 6% of cases, against 0.4% with 4 frames (plan.md, \"Shot button\"). And the 2-frame agents press anew more often: " + "%s times a second in the test games, against %s." % tuple(pair(lambda q: "%.1f" % v("presses_per_s", q), a) for a in ("two", "four")),
        "- **The randomness of move and shot** differs between agents more than between kinds, from 70M to 80M: %s with 4 frames, %s with 2." % tuple(pair(lambda q: "%.2f" % t["runs"][q]["entropy_move_shot_70_to_80M"], a) for a in ("four", "two")),
        "- **So this shows** that 2 frames didn't help with settings made for 4. It doesn't show that 2 frames can't help.", "",
        "### At equal hours", "",
        "The 4-frame pair took %.1f h to 80M frames, the 2-frame pair %.1f h. At equal hours the partner of 4 frames at 80M is 2 frames at 40M. A side figure: the marks compare at equal frames." % (hours["four"], hours["two"]), "",
        row("Agent", "Ships lost a minute", "Mean distance", "Past stage 1"), "|---|---|---|---|"]
    L += [row("%s, at %s" % (NAMES[q], k), with_range(q, k), "{:,.0f}".format(v("distance", q, k)), "%d of 100" % v("past_stage1", q, k)) for q, k in zip(RUNS, ("80M", "80M", "40M", "40M"))]
    L += ["", "### With a dead bomb button", "", "The same agents and seeds; only the bomb button is let go before the game gets it. A side figure that no mark uses. It doesn't show how an agent would play that had learned without bombs.", "",
        row("Agent", "Past stage 1: normal / dead button", "Ships lost a minute: normal / dead button"), "|---|---|---|"]
    L += [row(NAMES[q], "%d / %d" % (v("past_stage1", q), v("past_stage1", q, dead=True)), "%.2f / %.2f" % (v("ships_per_min", q), v("ships_per_min", q, dead=True))) for q in RUNS]
    L += ["", "### The mark at 20M frames", "", "Every run was expected at a mean distance of 1,900 or more: %s. All passed." % ", ".join("%s {:,.0f}".format(v("distance", q, "20M")) % NAMES[q] for q in RUNS)] if all(v("distance", q, "20M") >= 1900 for q in RUNS) else ["", "A run missed the mark at 20M frames."]
    L += later(added, row)
    L += ["", "## Verdicts", "", "| Claim | Verdict | Evidence |", "|---|---|---|", "", "No claim is under test.", "", "## Metrics", "", "| Metric | Value | Unit | n | CI |", "|---|---|---|---|---|"]
    for k, x in m.items():
        L.append("| %s | %s | %s | %d | %s |" % (k, fmt(x["value"]), x["unit"], x["n"], "[%s, %s] at 0.95" % (fmt(x["ci"]["low"]), fmt(x["ci"]["high"])) if "ci" in x else ""))
    L += ["", "## Checks", "", *t["checks"], "", "## Deviations from the plan", "", *("- " + x for x in t["deviations"]), "- **Dodging, clearing the screen and certainty by place** aren't in the plan. They were added after the reading, from the stored games and snapshots, and no mark uses them.", "", "## Figures", "", "- none", "", "## Reproduce", "",
        "```sh", "python3 experiments/%s/analysis/reading.py" % res["experiment"], "```", "",
        "That writes this page and results.json again from the numbers kept beside it, in seconds. The training isn't repeated (plan.md, \"Tolerances\"). The checks on real frames are: `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`, about 2.5 minutes, with `same_game_differences` 0 and `blink_misses` 0.", "",
        "## Notes", "", *("- " + x for x in t["notes"]), ""]
    return "\n".join(L)


if __name__ == "__main__":
    if sys.argv[1:2] == ["collect"]:
        collect(*sys.argv[2:6])
    if sys.argv[1:2] == ["added"]:
        add(*sys.argv[2:4])
    main()
