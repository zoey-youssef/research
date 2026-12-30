"""Writes ../results.json and ../results.md from games.csv, curves.json and facts.json here, and from 2026-12-28-batsugun-alone's games at 40M frames: python3 analysis/reading.py. Standard library only. The mark is src/boss/shared.py's, the
code that spoke the reading as the games were played."""

import csv
import json
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
FIRST = os.path.join(os.path.dirname(HERE), "2026-12-28-batsugun-alone")
sys.path.insert(0, os.path.join(HERE, "src"))
sys.dont_write_bytecode = True
from boss import settings, shared  # noqa: E402

GAME, FPS, DRAWS, TRAINED = "batsugunsp", 59.63, 4000, "e9a7874286f9dfe556b9ead4576c38cbbf732c51"
RUNS, NAMES = {"four-seed1": "agent 1", "four-seed2": "agent 2"}, {"40M": "40M", "79500000": "79.5M", "80M": "80M"}
BEGAN = "2026-12-30T02:44:02Z"


def table(folder):
    with open(os.path.join(folder, "analysis", "games.csv"), encoding="utf-8") as f:
        return [{k: v if k in ("run", "mark") else float(v) for k, v in r.items()} for r in csv.DictReader(f)]


def load(name):
    with open(os.path.join(HERE, "analysis", name), encoding="utf-8") as f:
        return json.load(f)


def ships(xs):
    return sum(g["ships"] for g in xs) / sum(g["frames"] for g in xs) * FPS * 60


def drawn(xs, f, seed):
    rng = random.Random(seed)
    return [f(rng.choices(xs, k=len(xs))) for _ in range(DRAWS)]


def ends(d):
    d = sorted(d)
    return d[int(0.025 * DRAWS)], d[int(0.975 * DRAWS) - 1]


def main():
    curves, facts = load("curves.json"), load("facts.json")
    games = [g for g in table(FIRST) if g["mark"] == "40M"] + table(HERE)
    of = {(r, m): [g for g in games if g["run"] == r and g["mark"] == m] for r in RUNS for m in NAMES}
    assert all(sorted(g["seed"] for g in x) == list(range(1000, 1100)) for x in of.values())
    draws = {k: drawn(x, ships, i) for i, (k, x) in enumerate(of.items())}
    level = {k: (ships(x), *ends(draws[k])) for k, x in of.items()}
    a, b = RUNS
    pair = {m: (st.fmean(level[r, m][0] for r in RUNS), *ends([(x + y) / 2 for x, y in zip(draws[a, m], draws[b, m])])) for m in NAMES}
    fewer = 1 - pair["80M"][0] / pair["40M"][0], *ends([1 - (p + q) / (x + y) for p, q, x, y in zip(draws[a, "80M"], draws[b, "80M"], draws[a, "40M"], draws[b, "40M"])])
    alone = {r: (1 - level[r, "80M"][0] / level[r, "40M"][0], *ends([1 - p / x for p, x in zip(draws[r, "80M"], draws[r, "40M"])])) for r in RUNS}
    assert all(abs(level[r, m][0] - facts["read"][m]["ships"][i]) < 1e-9 for i, r in enumerate(RUNS) for m in facts["read"]), "games.csv isn't what the run read"
    assert all(abs(level[r, "40M"][0] - w) < 0.005 for r, w in zip(RUNS, shared.WAS[GAME]))
    said = shared.reading(GAME, [level[r, "80M"][0] for r in RUNS])
    assert said == facts["read"]["80M"]["reading"] and facts["changed"] == []
    count = lambda x, k: sum(g[k] > 0 for g in x)  # noqa: E731
    metrics = {}
    for m in facts["read"]:
        for r in RUNS:
            x, at = of[r, m], "[%s, %s]" % (RUNS[r], NAMES[m])
            v = level[r, m]
            metrics["ships_per_min" + at] = {"value": v[0], "unit": "lost ships a minute of play", "n": 100, "ci": {"low": v[1], "high": v[2], "level": 0.95}}
            for name, unit in (("return", "reward of a game"), ("score", "points a game"), ("bombs", "a game")):
                mean = lambda xs, k=name: st.fmean(g[k] for g in xs)  # noqa: E731
                low, high = ends(drawn(x, mean, 9))
                metrics[name + at] = {"value": mean(x), "unit": unit, "n": 100, "ci": {"low": low, "high": high, "level": 0.95}}
            for name, k in (("reached_boss", "reached_boss"), ("past_stage_1", "stages"), ("boss_beaten", "kills"), ("cut_off", "truncated")):
                metrics[name + at] = {"value": count(x, k), "unit": "games", "n": 100}
        metrics["ships_per_min_mean[%s]" % NAMES[m]] = {"value": pair[m][0], "unit": "lost ships a minute, mean of both agents", "n": 200, "ci": {"low": pair[m][1], "high": pair[m][2], "level": 0.95}}
    metrics["fewer_ships_lost[80M against 40M]"] = {"value": fewer[0], "unit": "share, mean of both agents", "n": 400, "ci": {"low": fewer[1], "high": fewer[2], "level": 0.95}}
    for r in RUNS:
        metrics["fewer_ships_lost[%s, 80M against 40M]" % RUNS[r]] = {"value": alone[r][0], "unit": "share", "n": 200, "ci": {"low": alone[r][1], "high": alone[r][2], "level": 0.95}}
    metrics["changed_settings"] = {"value": len(facts["changed"]), "unit": "settings that shape the training and differ from batsugun-alone's", "n": 1}
    wall = 60 * facts["status"]["worked_min"]
    result = {"schema": 1, "experiment": os.path.basename(HERE), "date": "2026-12-30", "commits": [{"repo": "research", "sha": TRAINED, "dirty": False}, facts["harness"]], "inputs": facts["inputs"], "exploratory": True, "tests": [], "verdicts": {}, "metrics": metrics,
              "seeds": [1, 2], "wall_clock_s": wall, "invocations": [{"start": BEGAN, "wall_s": wall, "sha": TRAINED, "dirty": False}], "env": {**facts["env"], "gpu": "NVIDIA GeForce RTX 3080 (the training, on TheaterPC; the rest of env is the Mac's)"},
              "reading": {"at": "80M frames", "ships_per_min": [level[r, "80M"][0] for r in RUNS], "mean": pair["80M"][0], "mark": shared.MARK[GAME], "reading": said}}
    for name, text in (("results.json", json.dumps(result, indent=1) + "\n"), ("results.md", page(of, level, pair, fewer, alone, count, curves, facts, metrics, said))):
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
            f.write(text)
    print(result["reading"], fewer)


def page(of, level, pair, fewer, alone, count, curves, facts, metrics, said):
    a, b = RUNS
    band = lambda v: "%.2f (%.2f to %.2f)" % v  # noqa: E731
    line = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    both = lambda f, how: " and ".join(how % f(r) for r in RUNS)  # noqa: E731
    stretch = {r: {s["to"] // 10**6: s["ships"] for s in curves[r]["stretches"]} for r in RUNS}

    def cleared(r, to):
        x = [q for q in curves[r]["lines"] if (to - 2) * 10**6 < q["frames"] <= to * 10**6]
        return 100 * sum(q["kills"] for q in x) / sum(q["games"] for q in x)

    log = 100 * (1 - sum(stretch[r][80] for r in RUNS) / sum(stretch[r][40] for r in RUNS))
    late = range(40, 81, 4)
    speed, status = facts["speed"], facts["status"]
    out = [
        "# batsugun-longer - do 40M more frames make Batsugun's two agents better?: results", "",
        "**Yes, and by the plan's mark %s.** At 80M frames they lose %s ships a minute in 100 test games each, a mean of **%.2f**. The mark was under %.2f, which is what the same agents lost at 40M." % (said, both(lambda r: level[r, "80M"][0], "%.2f"), pair["80M"][0], shared.MARK[GAME]), "",
        "- **That is %.0f%% fewer ships lost** (%.0f to %.0f%%, for luck in the test games alone)." % tuple(100 * x for x in fewer),
        "- **Agent 1's gain is clear, agent 2's hardly is in the test games alone:** %d%% (%d to %d%%) and %d%% (%d to %d%%). In training agent 2 gained %.0f%%." % (*(round(100 * x) for x in (*alone[a], *alone[b])), 100 * (1 - stretch[b][80] / stretch[b][40])),
        "- **The first boss falls more often:** they pass stage 1 in %s of 100 games, against %s at 40M." % (both(lambda r: count(of[r, "80M"], "stages"), "%d"), both(lambda r: count(of[r, "40M"], "stages"), "%d")),
        "- **Half a million frames earlier they were as good:** a mean of %.2f." % pair["79500000"][0],
        "- **Two agents give a lead, not a finding.**", "",
        "![Ships lost a minute, in training and in the test games](figures/answer.png)", "",
        "Experiment `2026-12-29-batsugun-longer`, trained in the night to 2026-12-30 at research `%s`, exploratory. Plan: [plan.md](plan.md). Machine-readable results: [results.json](results.json). Written by [analysis/reading.py](analysis/reading.py)." % TRAINED[:8], "",
        "## The mark", "",
        line("Ships lost a minute", "Agent 1", "Agent 2", "Mean"), line(*["---"] * 4)]
    out += [line("At %s frames" % n, band(level[a, m]), band(level[b, m]), ("**%s**" if m == "80M" else "%s") % band(pair[m])) for m, n in NAMES.items()]
    out += ["",
        "- The ranges are 95%, for luck in the test games alone. Another pair of agents could differ by more.",
        "- The rows at 40M are [batsugun-alone's](../2026-12-28-batsugun-alone/results.md), on the same 100 starts.", "",
        "## Beside the mark", "",
        line("Frames", "Reaches the first boss, of 100", "Passes stage 1, of 100", "Return", "Score"), line(*["---"] * 5)]
    out += [line(n, both(lambda r: count(of[r, m], "reached_boss"), "%d"), both(lambda r: count(of[r, m], "stages"), "%d"), both(lambda r: st.fmean(g["return"] for g in of[r, m]), "%.1f"), both(lambda r: st.fmean(g["score"] for g in of[r, m]), "%.0f")) for m, n in NAMES.items()]
    out += ["",
        "**In training the gain is alike:** %.0f%% fewer ships lost from 40M to 80M, and nearly the same for both agents:" % log, "",
        line("In training, the 2M frames to", *("%dM" % k for k in late)), line(*["---"] * (1 + len(late))),
        *(line("Ships lost a minute, " + RUNS[r], *("%.2f" % stretch[r][k] for k in late)) for r in RUNS),
        *(line("First boss beaten, of 100 games, " + RUNS[r], *("%.0f" % cleared(r, k) for k in late)) for r in RUNS), "",
        "- **The level stretch from 32M to 40M frames wasn't the end.** I had expected only a small gain from it.",
        "- **Agent 2's small gain in the tests** has two sides: its network at 40M did better in the tests than in the training before it (%.2f against %.2f), and the one at 80M did worse (%.2f against %.2f). A saved network can lie some percent off its training, as the plan says (P4)." % (level[b, "40M"][0], stretch[b][40], level[b, "80M"][0], stretch[b][80]),
        "- **Whether more than 80M frames would help is open.** The learning rate fell to its end at 80M, and the last 10M frames still show a gain.", "",
        "![The training](figures/training.png)", "",
        "The dotted line is where this run begins. The jump in bombs there comes from the count: all games began anew, so bombs were used before any game had ended.", "",
        "## What this can't say", "",
        "- **Whether better teachers make a better student.** The three-game run doesn't compare that.",
        "- **What made them better:** more frames, or the lower learning rate that came with them.",
        "- **Whether they dodge.** Fewer ships lost can also come from a good place and well-used bombs.", "",
        "## Verdicts", "", line("Claim", "Verdict", "Evidence"), line(*["---"] * 3), "", "No claim is under test.", "",
        "## Metrics", "", line("Metric", "Value", "Unit", "n", "CI"), line(*["---"] * 5)]
    for name, m in metrics.items():
        out.append(line(name, "%.4g" % m["value"], m["unit"], m["n"], "[%.4g, %.4g] at %s" % (m["ci"]["low"], m["ci"]["high"], m["ci"]["level"]) if "ci" in m else ""))
    out += ["", "## Checks", "",
        "- **The same training:** 0 settings that shape it differ from batsugun-alone's, compared file against file.",
        "- **The start:** both stored states had the SHA-256 written in the code, and loaded exactly. The old folder's files have the same hashes after the run.",
        "- **The smoke** passed on the Mac (14 minutes): a start from stored states, a kill, a pause, a damaged state, the time limit. It ran without run.sh's own set-up, to save the Mac's disk; the PC's jobs ran through run.sh.",
        "- **On the PC's card:** the pause with a made-up watcher passed. In the speed test one agent was killed on purpose and went on exactly. Its speed, %.0f decisions a second, is %.0f%% of the first 40M frames'." % (speed["decisions_per_s"], 100 * speed["decisions_per_s"] / settings.TODAY),
        "- **Both pause buttons, pressed in the first minutes:** the runs were off the card in 3 seconds, and went on from the same iteration.",
        "- **The pause with the PC's own watcher hasn't passed.** That test was put off on 2026-12-27.",
        "- **games.csv against the run's own reading:** `analysis/reading.py` stops if they differ.", "",
        "## Deviations from the plan", "",
        "- **The 80M networks were tested first,** then those at 79.5M. The first try to test them stopped after 4 seconds, before a game was played: a file was missing in the folder made for it.",
        "- **results.json is marked exploratory,** since the training isn't repeated (plan.md, \"Tolerances\"). `env` lists the Mac's packages, where the test games ran.", "",
        "## Figures", "", "- [answer.png](figures/answer.png) and [training.png](figures/training.png), above.", "",
        "## Reproduce", "", "```sh", "python3 experiments/2026-12-29-batsugun-longer/analysis/reading.py", "uv run --with matplotlib==3.10.3 experiments/2026-12-29-batsugun-longer/analysis/figures.py", "```", "",
        "That writes this page, results.json and the figures again from the numbers kept beside them, in about a minute. The training isn't repeated. The check of its settings is part of `./run.sh --smoke`, about 14 minutes on the Mac, with the plan's tolerance: `changed_settings` 0.", "",
        "## Notes", "",
        "- **Training:** %.1f hours for both agents side by side. No fault and no alarm. One pause of 16 seconds, the test of the buttons. Peak on the card %.1f GB." % (status["worked_min"] / 60, status["gpu_peak_gb"]),
        "- **The PC's time:** about %.0f of 300 minutes, with every check." % (facts["hours"]["before_min"] + status["worked_min"]),
        "- **Test games:** 400, none cut off at 10 minutes.",
        "- **Downloads:** none.", ""]
    assert not any(count(of[r, m], "truncated") for r in RUNS for m in NAMES)
    return "\n".join(out)


if __name__ == "__main__":
    main()
