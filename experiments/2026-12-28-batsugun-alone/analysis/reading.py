"""Writes ../results.json and ../results.md from games.csv, fresh.csv, curves.json and facts.json here: python3 analysis/reading.py. Standard library only. The marks and the reading are src/boss/shared.py's, the code that spoke the reading as the games were played."""

import csv
import json
import math
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(HERE, "src"))
sys.dont_write_bytecode = True
from boss import shared  # noqa: E402

GAME, DRAWS, TRAINED = "batsugunsp", 4000, "4ff3f8f64e0ee29d64d2592df29310b6b47281c4"
LATE = (28, 30, 32, 34, 36, 38, 40)
RUNS, MARKS = {"four-seed1": "agent 1", "four-seed2": "agent 2"}, ("10M", "20M", "30M", "40M")
FPS = {"batsugunsp": 59.63, "gunbird": 59.29, "gunhed": 59.82}
BLIND_BOSS, RANDOM_BOSS = 32, 1  # of 100 games: plan.md, "The marks"
WALL, BEGAN = 12_183.0, "2026-12-28T20:02:09Z"  # the training: from its first iteration to its end, with 16 s of pause


def load(name):
    with open(os.path.join(HERE, "analysis", name), encoding="utf-8") as f:
        return [{k: v if k in ("run", "mark") else float(v) for k, v in r.items()} for r in csv.DictReader(f)] if name.endswith(".csv") else json.load(f)


def rate(pairs, fps):
    return sum(s for s, _ in pairs) / sum(n for _, n in pairs) * fps * 60


def drawn(xs, f, seed=0):
    rng = random.Random(seed)
    return sorted(f(rng.choices(xs, k=len(xs))) for _ in range(DRAWS))


def ranged(xs, f):
    d = drawn(xs, f)
    return f(xs), d[int(0.025 * DRAWS)], d[int(0.975 * DRAWS) - 1]


def spread(xs, f):
    return st.stdev(drawn(xs, f)[:: 4])


def comparisons(beside):
    """The log against the test games, for every stored network: {"game", "agent", "mark", "tests", "log", "far": how much more the network loses, "luck": one standard error of that, "logluck": the log's part of it}."""
    out = []
    for b in beside:
        f = lambda xs, fps=FPS[b["game"]]: rate(xs, fps)  # noqa: E731
        t, g = f(b["tests"]), f(b["log"])
        out.append({**b, "tests": t, "log": g, "far": t / g - 1, "luck": math.hypot(spread(b["tests"], f) / t, spread(b["log"], f) / g), "logluck": spread(b["log"], f) / g})
    return out


def main():
    games, fresh, curves, facts = load("games.csv"), load("fresh.csv"), load("curves.json"), load("facts.json")
    ships = lambda xs: rate([(g["ships"], g["frames"]) for g in xs], FPS[GAME])  # noqa: E731
    of = {(r, m): [g for g in games if g["run"] == r and g["mark"] == m] for r in RUNS for m in MARKS}
    again = {r: [g for g in fresh if g["run"] == r] for r in RUNS}
    assert all(len(x) == 100 for x in (*of.values(), *again.values()))
    told = facts["read"]["40M"]
    level = {k: ranged(x, ships) for k, x in of.items()}
    assert all(abs(level[r, m][0] - facts["read"][m]["ships"][i]) < 1e-9 for i, r in enumerate(RUNS) for m in MARKS), "games.csv isn't what the run read"
    count = lambda x, k: sum(g[k] > 0 for g in x)  # noqa: E731
    said = shared.reading(GAME, [level[r, "40M"][0] for r in RUNS], [count(of[r, "40M"], "reached_boss") for r in RUNS])
    assert said == told["reading"]
    look = facts["look"]
    assert look["commits"][0]["sha"] == TRAINED and not look["commits"][0]["dirty"] and not any(x["value"] for x in look["metrics"].values())
    mean = lambda k: lambda xs: st.fmean(g[k] for g in xs)  # noqa: E731

    metrics = {}
    for (r, m), x in of.items():
        at = "[%s, %s]" % (RUNS[r], m)
        for name, unit, v in (("ships_per_min", "lost ships a minute of play", level[r, m]), ("return", "reward of a game", ranged(x, mean("return"))), ("score", "points a game", ranged(x, mean("score"))), ("bombs", "a game", ranged(x, mean("bombs")))):
            metrics[name + at] = {"value": v[0], "unit": unit, "n": 100, "ci": {"low": v[1], "high": v[2], "level": 0.95}}
        for name, k in (("reached_boss", "reached_boss"), ("past_stage_1", "stages"), ("boss_beaten", "kills"), ("cut_off", "truncated")):
            metrics[name + at] = {"value": count(x, k), "unit": "games", "n": 100}
    for r, x in again.items():
        v = ranged(x, ships)
        metrics["ships_per_min_fresh_starts[%s, 30M]" % RUNS[r]] = {"value": v[0], "unit": "lost ships a minute of play", "n": 100, "ci": {"low": v[1], "high": v[2], "level": 0.95}}
        metrics["past_stage_1_fresh_starts[%s, 30M]" % RUNS[r]] = {"value": count(x, "stages"), "unit": "games", "n": 100}
    metrics.update(look["metrics"])

    result = {"schema": 1, "experiment": os.path.basename(HERE), "date": "2026-12-28", "commits": look["commits"], "inputs": look["inputs"], "exploratory": True, "tests": [], "verdicts": {}, "metrics": metrics, "seeds": [1, 2], "wall_clock_s": WALL,
              "invocations": [{"start": BEGAN, "wall_s": WALL, "sha": TRAINED, "dirty": False}], "env": {**look["env"], "gpu": "NVIDIA GeForce RTX 3080 (the training, on TheaterPC; the rest of env is the Mac's)"},
              "reading": {"at": "40M frames", "ships_per_min": [level[r, "40M"][0] for r in RUNS], "reached_boss": [count(of[r, "40M"], "reached_boss") for r in RUNS], "reading": said}}
    page = write(of, level, again, ships, count, curves, facts, comparisons(facts["beside"]), metrics, said, look)
    for name, text in (("results.json", json.dumps(result, indent=1) + "\n"), ("results.md", page)):
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
            f.write(text)
    print(said, result["reading"])


def write(of, level, again, ships, count, curves, facts, beside, metrics, said, look):
    a, b = RUNS
    n2 = lambda v: "%.2f" % v  # noqa: E731
    band = lambda v: "%.2f (%.2f to %.2f)" % v  # noqa: E731
    line = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    stretch = {r: {s["to"] // 10**6: s for s in curves[r]["stretches"]} for r in RUNS}

    def cleared(r, to, since=None):
        x = [q for q in curves[r]["lines"] if (to - 2 if since is None else since) * 10**6 < q["frames"] <= to * 10**6]
        return 100 * sum(q["kills"] for q in x) / sum(q["games"] for q in x)

    learns, doesnt = shared.MARKS[GAME]
    v = [level[r, "40M"][0] for r in RUNS]
    boss = [count(of[r, "40M"], "reached_boss") for r in RUNS]
    past = [count(of[r, "40M"], "stages") for r in RUNS]
    assert all(count(x, "stages") == count(x, "kills") for x in of.values()), "a boss left by itself"
    every = [c for c in beside if c["game"] == "gunbird"]
    beside = [c for c in beside if "stronger" not in c["agent"]]  # their training wasn't the game of the tests
    by = {g: [c for c in beside if c["game"] == g] for g in FPS}
    assert max(by[GAME], key=lambda c: abs(c["far"]))["mark"] == 30 and max(by["gunhed"], key=lambda c: abs(c["far"]))["mark"] == 80
    both = {r: ranged(of[r, "30M"] + again[r], ships) for r in RUNS}
    near = {c["agent"][-1]: c for c in by[GAME] if c["mark"] == 30}
    pairs = (("as Batsugun", "as Batsugun's: a decision every 4 frames"), ("2 frames", "a decision every 2 frames"), ("stronger shots", "as Batsugun's, but in training half of the new ships had a stronger shot"))
    gun = lambda kind, m, k: [c[k] for c in every if kind in c["agent"] and c["mark"] == m]  # noqa: E731
    x = [math.log(q) for q in (1.27, 1.23, 1.03, 1.28, 1.19, 1.21)]  # the plan's P10 agent by agent, without Gunbird's third pair (1.40 and 1.21)
    six = math.exp(st.fmean(x)), learns * math.exp(st.fmean(x) + 2.015 * st.stdev(x) * math.sqrt(7 / 6))  # 2.015: 95% of Student's t with 5 degrees of freedom
    log = lambda r: near[r[-1]]["log"]  # noqa: E731
    anew = {r: ships(again[r]) / log(r) - 1 for r in RUNS}
    luck = math.hypot(spread(again[a], ships) / ships(again[a]), near["1"]["logluck"])
    out = [
        "# batsugun-alone - can our agent learn Batsugun Special Version from nothing?: results", "",
        "**By the plan's marks: %s.** After 40M frames the two agents lose %s and %s ships a minute in 100 test games each. \"It learns\" needs both at most %.2f, \"it doesn't\" both over %.2f." % (said, n2(v[0]), n2(v[1]), learns, doesnt), "",
        "**Beside the marks, both are clearly better than any ship we found that doesn't look:** they reach the first boss in %d and %d of 100 games and pass stage 1 in %d and %d, each time by beating the boss. The second number is probably a good draw: in training it was %.0f. The best blind ship reaches the boss in %d and never passes the stage; no random or blind game of ours ever did. Two agents give a lead, not a finding." % (*boss, *past, cleared(b, 40), BLIND_BOSS), "",
        "![Ships lost a minute, in the test games and in training](figures/answer.png)", "",
        "Experiment `2026-12-28-batsugun-alone`, two agents (seeds 1 and 2) from nothing to 40M frames each, trained on 2026-12-28 at research `%s`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py)." % TRAINED[:8], "",
        "## The marks", "",
        line("", "It learns", "It doesn't", "Agent 1", "Agent 2"), line(*["---"] * 5),
        line("Ships lost a minute", "both at most %.2f" % learns, "both over %.2f" % doesnt, band(level[a, "40M"]), band(level[b, "40M"])),
        line("Reaches the first boss, of 100 games", "both at least %d" % shared.REACHED, "", *boss), "",
        "The ranges are 95%%, for luck in the test games alone. The best blind ship loses %.2f, random play %.2f. So the agents lose %.2f and %.2f times as many as the blind ship; the mark is 0.70." % (shared.BASE[GAME], shared.REFS[GAME]["random"]["ships"], v[0] / shared.BASE[GAME], v[1] / shared.BASE[GAME]), "",
        "- **The plan expected this:** for agents at 0.7 to 0.9 times the blind ship, \"unclear\" is the answer in 72 to 93% of cases.",
        "- **The early stop didn't fire:** from 18M to 20M frames they lost %.2f and %.2f in training; both over %.2f would have stopped them." % (stretch[a][20]["ships"], stretch[b][20]["ships"], shared.STOP[GAME]), "",
        "**What follows, by the plan:** Batsugun still joins the three games, and this pair is the comparison at 40M frames. The three-game network is only called better or worse than it, never \"has learned Batsugun\".", "",
        "## On the way", "",
        line("Frames", "Ships lost a minute, tests", "In training, the 2M frames before", "Reaches the boss", "Passes stage 1", "Return", "Score"), line(*["---"] * 7)]
    for m in MARKS:
        k = int(m[:-1])
        pair = lambda f, how="%s": " and ".join(how % f(r) for r in RUNS)  # noqa: E731
        out.append(line(m, pair(lambda r: level[r, m][0], "%.2f"), pair(lambda r: stretch[r][k]["ships"], "%.2f") if k in stretch[a] else "", pair(lambda r: count(of[r, m], "reached_boss")), pair(lambda r: count(of[r, m], "stages")), pair(lambda r: st.fmean(g["return"] for g in of[r, m]), "%.1f"), pair(lambda r: format(round(st.fmean(g["score"] for g in of[r, m])), ","))))
    out += [
        *(line(name, n2(x["ships"]), "", n, 0, "%.1f" % x["return"], format(x["score"], ",")) for name, n, x in (("Best blind ship", BLIND_BOSS, shared.REFS[GAME]["blind"]), ("Random play", RANDOM_BOSS, shared.REFS[GAME]["random"]))), "",
        "**Whether more frames would help is open.** The test games were better at 40M frames than at 30M, for both agents, but agent 1's network at 30M was a weak one (below). In training nearly all of the gain came before about 33M frames, and from 32M on it was about level:", "",
        line("In training, the 2M frames to", *("%dM" % k for k in LATE)), line(*["---"] * (1 + len(LATE))),
        *(line("Ships lost a minute, " + RUNS[r], *(n2(stretch[r][k]["ships"]) for k in LATE)) for r in RUNS),
        *(line("First boss beaten, of 100 games, " + RUNS[r], *("%.0f" % cleared(r, k) for k in LATE)) for r in RUNS), "",
        "8M frames are too few to call it a standstill.", "",
        "**Agent 2's %d stage passes at 40M are probably a good draw.** In the training just before it passed the stage in %.0f of 100 games; agent 1's %d fit its %.0f." % (past[1], cleared(b, 40), past[0], cleared(a, 40)), "",
        "![The test games](figures/tests.png)", "",
        "![The training](figures/training.png)", "",
        "## The first boss, beside Gunbird", "",
        "Of 100 test games, how many reach the first boss and how many beat it and pass stage 1. The first Gunbird pair was trained with Batsugun's settings, so **it is the one to compare with**.", "",
        line("Frames", "Batsugun: reach", "Batsugun: pass", "Gunbird, same settings: reach", "Gunbird, same settings: pass"), line(*["---"] * 5)]
    two = lambda x: "%d and %d" % tuple(x) if x else "not tested"  # noqa: E731
    for m in (20, 40, 80):
        mine = [two(count(of[r, "%dM" % m], k) for r in RUNS) for k in ("reached_boss", "stages")] if m <= 40 else ["not trained"] * 2
        out.append(line("%dM" % m, *mine, two(gun("as Batsugun", m, "reached")), two(gun("as Batsugun", m, "clears"))))
    out += ["", "Gunbird's two other pairs were trained otherwise and stand beside it:", "", line("Gunbird pair", "Settings", "Pass at 20M", "at 40M", "at 80M"), line(*["---"] * 5)]
    out += [line(k + 1, what, *(two(gun(kind, m, "clears")) for m in (20, 40, 80))) for k, (kind, what) in enumerate(pairs)]
    assert all(c["clears"] == 0 and c["reached"] >= 98 for c in every if c["mark"] <= 40)
    out += ["",
        "**Batsugun's agents beat their first boss much earlier than Gunbird's did.** That is shown. Gunbird's agents reach theirs in 98 to 100 of 100 games at 20M and 40M frames, more often than Batsugun's, so they fail in the fight itself. It doesn't show that Batsugun's agents learn better: the bosses, the bombs and the way there differ, and we haven't measured which fight is harder.", "",
        "## Why the test games stood still from 20M to 30M frames", "",
        "Asked after the results, outside the marks. Training fell from %.2f and %.2f ships a minute to %.2f and %.2f, while the test games went from %.2f and %.2f to %.2f and %.2f." % (*(stretch[r][20]["ships"] for r in RUNS), *(stretch[r][30]["ships"] for r in RUNS), *(level[r, "20M"][0] for r in RUNS), *(level[r, "30M"][0] for r in RUNS)), "",
        "**For agent 1, because a test plays one saved network, and its network at 30M was a weak one.** The games' luck isn't the reason there. Agent 2's smaller gap can still be luck. A general gap between training and tests there isn't.", "",
        "**Shown:**", "",
        "- **The two are played alike.** Both play whole games from the first stage, with the same random wait of up to 30 frames before the first move, the same 25% of repeated buttons, and buttons drawn by chance from the network's odds. A lost ship ends no game in either. The one difference is the longest game, 10 minutes in the tests and 80 in training, and no test game was cut. A sameness check on loading found the network's outputs equal to within 0.00001.",
        "- **There is no general gap.** For %d stored networks we set the test games against the log around the same frames. Gunbird's third pair is left out, as its training had stronger shots than its tests:" % len(beside), "",
        line("Game", "Networks", "Tests against the log, on average", "Spread", "Spread from luck alone"), line(*["---"] * 5)]
    for g, name in ((GAME, "Batsugun"), ("gunbird", "Gunbird"), ("gunhed", "Gunhed")):
        x = by[g]
        out.append(line(name, len(x), "%+.1f%%" % (100 * st.fmean(c["far"] for c in x)), "%.1f%%" % (100 * st.stdev(c["far"] for c in x)), "%.1f%%" % (100 * math.sqrt(st.fmean(c["luck"] ** 2 for c in x)))))
    out += ["",
        "- **It is agent 1's network, not its 100 games.** We played both 30M networks again on 100 starts these agents had not been tested on. There agent 1's lost %.1f%% more ships than in the training around it, about %.0f times the luck of that comparison:" % (100 * anew[a], anew[a] / luck), "",
        line("Network at 30M", "Training around it", "The test games", "Fresh starts", "Both together"), line(*["---"] * 5)]
    for r in RUNS:
        out.append(line(RUNS[r], n2(near[r[-1]]["log"]), n2(level[r, "30M"][0]), n2(ships(again[r])), band(both[r])))
    out += ["",
        "- **The boss tells the same:** agent 1's network at 30M passed stage 1 in %d of these 200 games, while the training around it did in %.0f of 100. Agent 2's did in %d of 200, its training in %.0f of 100." % (count(of[a, "30M"] + again[a], "stages"), cleared(a, 31, 29), count(of[b, "30M"] + again[b], "stages"), cleared(b, 31, 29)),
        "- **One other network lies clearly further off than luck explains:** Gunhed's agent 1 at 80M frames, %.0f%% better in the tests than in its log. Without it and agent 1's network at 30M the spread in Gunhed and Batsugun is what luck gives. Gunbird is borderline." % (-100 * min(c["far"] for c in by["gunhed"])), "",
        "**A guess:** the network swings from update to update, and the log, an average over the networks of about 240 updates, hides that. We save too seldom to see it. Why agent 1's was weak at just that moment we can't say.", "",
        "**How far 100 games can tell:** their luck is 2 to 3% in ships lost a minute, so 5% between two networks can be chance. For passing stage 1 it is wide: 8 and 7 of 100 at 20M frames can't be told from 14.", "",
        "**What it means for this reading:** little. At 40M frames tests and training agree in ships lost, %.2f and %.2f against %.2f and %.2f, and both read \"unclear\". For later marks, testing two or three networks saved close together would be safer than one." % (*v, *facts["read"]["40M"]["training"]), "",
        "## What this can't say", "",
        "- **That they learned Batsugun, or that they can't.** By the plan neither is shown.",
        "- **Whether they dodge.** Beating the boss without looking has never happened in our games, but fewer ships lost can also come from a good place and well-used bombs.",
        "- **Whether more frames would help.** In training both agents were about level from 32M frames on (above).",
        "- **Whether a better blind ship exists** than the one that sets the marks.", "",
        "## Verdicts", "", line("Claim", "Verdict", "Evidence"), line(*["---"] * 3), "", "No claim is under test.", "",
        "## Metrics", "", line("Metric", "Value", "Unit", "n", "CI"), line(*["---"] * 5)]
    for name, m in metrics.items():
        out.append(line(name, "%.4g" % m["value"], m["unit"], m["n"], "[%.4g, %.4g] at %s" % (m["ci"]["low"], m["ci"]["high"], m["ci"]["level"]) if "ci" in m else ""))
    status = facts["status"]
    out += ["", "## Checks", "",
        "- **The smoke** passed on the Mac and on the PC at the commit that trained.",
        "- **On the real games** (`--stage look`, on the Mac, at that commit): passed. 0 differences to the code and harness that trained Gunbird's and Gunhed's agents, in 48 games; 0 Batsugun steps paid otherwise than the rule, worked out a second time; 0 reads that differ from the harness's own, over all 14 stages.",
        "- **On the PC's card:** the pause with a made-up watcher, then the save, load and resume, bit for bit, and the speed test at 1,652 decisions a second, 92% of two Gunbird runs.",
        "- **Both buttons, pressed on the PC in the first minutes:** after the pause button both runs were off the card in 3 seconds. After the other both trained again within 12 seconds, with 0 iterations lost.",
        "- **The pause with the PC's own watcher hasn't passed.** Zoey put that test off on 2026-12-27. Leaving the card was seen live that day; the return after 5 idle minutes never was.",
        "- **games.csv against the run's own reading:** `analysis/reading.py` stops if the ships lost a minute or the reading differ.", "",
        "## Deviations from the plan", "",
        "- **The live test of the pause was put off,** and the training began without it. The training's own records say so.",
        "- **Added after the results:** 200 games of the two 30M networks on starts 1100 to 1199. No mark reads them.",
        "- **The early stop's mark rested on eight agents of other games, two of which had stronger shots in training.** It should have rested on six. Those lost %.2f times as many ships in the logs at 20M as in the tests at 40M, not 1.22; the mark by the plan's rule would then be %.2f, not 2.80. It changes nothing here: the agents were at %.2f and %.2f." % (*six, stretch[a][20]["ships"], stretch[b][20]["ships"]),
        "- **results.json is marked exploratory,** since the training isn't repeated (plan.md, \"Tolerances\"). Its `inputs` are those of the commit that trained. After it only a comment in run.sh changed. `env` lists the Mac's packages, where the test games ran; the PC's come from the same requirements.txt.", "",
        "## Figures", "", "- [answer.png](figures/answer.png), [tests.png](figures/tests.png) and [training.png](figures/training.png), above.", "",
        "## Reproduce", "", "```sh", "python3 experiments/2026-12-28-batsugun-alone/analysis/reading.py", "uv run --with matplotlib==3.10.3 experiments/2026-12-28-batsugun-alone/analysis/figures.py", "```", "",
        "That writes this page, results.json and the figures again from the numbers kept beside them, in about a minute. The training isn't repeated. The checks are `./run.sh --smoke`, about 15 minutes on the Mac, and `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs> --old-harness <a built checkout of the harness at 993122e2>`, about 10 minutes, with the plan's tolerances: `single_game_differences` 0, `reward_differences` 0 and `entry_differences` 0.", "",
        "## Notes", "",
        "- **Training:** 3.4 hours for both agents, no fault, one pause (16 seconds, the test of the buttons). Peak on the card %.1f GB." % status["gpu_peak_gb"],
        "- **Test games:** 800, none cut off at 10 minutes.",
        "- **Downloads:** the harness's new version, a few MB.", ""]
    return "\n".join(out)


if __name__ == "__main__":
    main()
