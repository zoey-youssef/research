"""Adds to results.md what the run doesn't write itself: the short version, both sides against the agent, and what the test rules out. `python after.py <stored folder> <runs/<id> folder>`, after a full run.

Everything it adds stands between two marks, so it can run again. No mark of the plan reads any of it: it was written after the reading was known."""

import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import odds  # noqa: E402
from retriescopy import counting, data, games, train  # noqa: E402
from retriescopy.deal import NOOPS, SIDES  # noqa: E402
from retriescopy.emulator import Split  # noqa: E402

RESULTS = os.path.join(HERE, "..", "results")
SPREADS = ((0.03, 0.06, 0.1), (0.15, 0.2))
"""Between trainings alike: the plan's guesses, and the wider ones."""
NAMES = {"gunbird": "Gunbird", "gunhed": "Gunhed"}


def over(a, b):
    """Ships a minute of games ``a`` over games ``b``, with its 95% range."""
    rate = lambda g: counting.rates([x["whole"] for x in g])["ships_per_min"]
    return "%.2f (%.2f to %.2f)" % (rate(a) / rate(b), *counting.ratio_range([x["whole"] for x in a], [x["whole"] for x in b], "ships_per_min", n=20_000))


def gap(retry, plain, known, rng, n=20_000):
    """How much more the retry side loses, times the plain side, on starts that its games don't have than on those they have. ``known``: which of the test games begin like one of its games."""
    x = {w: np.array([[g["whole"]["ships"], g["whole"]["minutes"]] for g in v], float) for w, v in (("retry", retry), ("plain", plain))}
    parts = [(x[w][k], up) for w, k, up in (("retry", ~known, 1), ("plain", ~known, -1), ("retry", known, -1), ("plain", known, 1))]
    rate = lambda s: s[..., 0] / s[..., 1]
    one, many = 1.0, np.ones(n)
    for v, up in parts:
        one, many = one * rate(v.sum(0)) ** up, many * rate(v[rng.integers(len(v), size=(n, len(v)))].sum(1)) ** up
    return "%.2f (%.2f to %.2f)" % (one, *np.percentile(many, [2.5, 97.5]))


def span(values):
    v = ["%.0f" % (100 * x) for x in (min(values), max(values))]
    return "%s%%" % v[0] if v[0] == v[1] else "%s to %s%%" % tuple(v)


def put(text, name, before, block):
    """``block`` before the line that starts with ``before``, or in the place of an earlier one."""
    a, b = "<!-- after.py: %s -->" % name, "<!-- end: %s -->" % name
    block = "%s\n\n%s\n\n%s" % (a, block.strip(), b)
    if a in text:
        return re.sub(re.escape(a) + ".*?" + re.escape(b), lambda _: block, text, flags=re.S)
    if text.count("\n" + before) != 1:
        raise ValueError("results.md has no single line %r" % before)
    return text.replace("\n" + before, "\n%s\n\n%s" % (block, before))


def main():
    stored, run = sys.argv[1], sys.argv[2]
    with open(RESULTS + ".json", encoding="utf-8") as f:
        r = json.load(f)
    if r["reading"] != odds.marks.NO_USE or len(r["seeds"]) != 1:
        sys.exit("these words are for a test that ended with %r after round one, not %r" % (odds.marks.NO_USE, r["reading"]))
    v = lambda name: r["metrics"][name]["value"]
    rng = np.random.default_rng(4)
    starts = odds.setup.TEST_SEEDS
    test = {g: {w: games.load(run, g, w, starts) for w in ("retry-1", "plain-1", games.AGENT)} for g in NAMES}
    against = {g: [over(x["retry-1"], x[games.AGENT]), over(x["plain-1"], x[games.AGENT]), over(x["retry-1"] + x["plain-1"], x[games.AGENT])] for g, x in test.items()}
    seen = np.isin(starts, games.known_starts(starts)[0])
    part = lambda g, k: over(*([x for x, y in zip(test[g][w], k) if y] for w in ("retry-1", "plain-1")))
    hint = "\n".join("| %s | %s | %s | %s |" % (NAMES[g], part(g, seen), part(g, ~seen), gap(x["retry-1"], x["plain-1"], seen, rng)) for g, x in test.items())
    nets = {(g, s): data.read(train.net_path(run, g, s, 1) + ".json") for g in NAMES for s in SIDES}
    left = lambda s: set({"retry": odds.setup.RETRY_SEEDS, "plain": odds.setup.PLAIN_SEEDS}[s]) - {int(n.rsplit("-", 1)[1]) for n in nets["gunbird", s]["aside_games"]}
    waits = lambda seeds: len({Split(int(s)).below(NOOPS) for s in seeds})
    learned = {s: (nets["gunbird", s]["learning_games"], waits(left(s))) for s in SIDES}
    late = "; ".join("%s side %.3f at update %d, %.3f at the end" % (s, nets["gunbird", s]["lowest_error"]["error"], nets["gunbird", s]["lowest_error"]["update"], nets["gunbird", s]["played"]["error"]) for s in SIDES)
    base = odds.stored(stored)
    ends = {t: [span([odds.odds(base, (t, t), (1.0, 1.0), s, rng).get("stopped after round one", 0) for s in some]) for some in SPREADS] for t in (1.0, 0.9, 0.8, 0.7)}

    short = """**Learning from its own games with retries didn't make the agent better in either game. The plan's reading is "no use for copying", and the test ended after round one, as its rule says.**

- **Retry side against plain side, ships lost a minute:** Gunbird %.2f against %.2f, Gunhed %.2f against %.2f. Lower is better.
- **Neither side came out better than the agent it started from** (%.2f and %.2f).
- **No sign of hiding:** at the same places the retry side earned %.2f times the plain side's points in Gunbird and %.2f times in Gunhed.
- **Very unlikely now, by a simulation that guesses how much trainings differ:** a gain of 20%% or more in both games, for this way of learning. The test had one agent a game and one training a side.
- **Still open:** a small gain, other ways of learning from retries than copying their buttons, and retries from more varied games. The retry side learned from %d games, the plain side from %d, with equally many decisions.""" % (
        v("gunbird_retry_1_ships_per_min"), v("gunbird_plain_1_ships_per_min"), v("gunhed_retry_1_ships_per_min"), v("gunhed_plain_1_ships_per_min"),
        v("gunbird_agent_ships_per_min"), v("gunhed_agent_ships_per_min"), v("gunbird_points_same_places_times"), v("gunhed_points_same_places_times"),
        learned["retry"][0], learned["plain"][0],
    )
    rows = "\n".join("| %s | %s | %s | %s |" % (NAMES[g], *against[g]) for g in NAMES)
    odd = "\n".join("| %s | %s | %s |" % ("None" if t == 1 else "%.0f%% fewer ships lost" % (100 * (1 - t)), *ends[t]) for t in ends)
    means = """## What it means

Written after the reading was known. No mark reads any of it.

**What training on costs by itself.** Ships a minute, times those of the agent that both sides started from:

| | Retry side | Plain side | Both together |
|---|---|---|---|
%s

- **The agent itself lost the fewest ships in both games.** The plain side's games hold nothing it doesn't already do, so its number is the price of training on: by these games about 3 and 5%%. Its ranges include 1, so the price could also be zero.
- **In Gunhed the retry side lost more ships than the agent,** by more than luck between games explains, and so do both sides together. The other ranges include 1. No range covers luck between trainings.
- **A gain had to pay that price first.** "Improve" also asks for fewer ships than the agent. Retries that really save about 5%% would only bring the retry side back to about the agent's level.
- **Retry side over plain side is the effect of the retries only if training on costs both the same.** One training a side can't show that.
- **Longer training didn't help in Gunbird.** The button error on the games kept aside was lowest at the first look: %s.

**The retry side learned from less varied games, and that may be why copying didn't help.** It had %d games whose starts wait in %d different ways, the plain side %d games with %d (without the games kept aside). Both had equally many decisions. Ships a minute, retry side over plain side, on test games that begin like a game with retries and on the others:

| | Starts the games with retries have | Other starts | Other over known |
|---|---|---|---|
%s

- **A hint only.** On known starts the two sides are level, on the others the retry side does worse. But both ranges in the last column include 1.
- **It limits what this test says about retries.** They may teach something that didn't show because the games were too few and too alike. The test can't tell that from retries that teach nothing.

**What the test rules out.** How often it would end like this, after round one, for a true effect that is the same in both games:

| True effect of the retries | Trainings alike differ by 3 to 10%% (the plan's guess) | By 15 to 20%% |
|---|---|---|
%s

- **A gain of 20%% or more in both games is very unlikely.**
- **A gain of about 10%% is unlikely, but not ruled out.** Smaller ones are more open still. With no effect at all the test ends this early only in about one of four cases, so "no use" is a reading by the plan's rule, not proof of no effect.
- **The wider column** is there because agents trained alike from fresh weights turned out to differ by 5 to 27%% (`2026-12-27-two-games-taught`). Whether that holds for networks that train on from the same weights is open: here each side was trained only once a game.

**What the plan expected:** "no use" at about 45%% and "unclear" at 35%%, because most decisions in these games are the agent's own, unselected. That is how it came out.

**What it doesn't test:**

- **Other ways of learning from retries:** only the tries that live most often, as places to start practice from, or with rewards instead of copied buttons.
- **Retries from more games with more different starts.**
- **Other agents, or fresh weights.** This was one agent a game, with 40 games with retries each.""" % (rows, late, *learned["retry"], *learned["plain"], hint, odd)
    path = RESULTS + ".md"
    with open(path, encoding="utf-8") as f:
        text = f.read()
    text = put(text, "short", "Experiment `", short)
    text = put(text, "means", "## The test games", means)
    text = put(text, "stop", "## Figures", "- **The run was stopped once and resumed.** In the first step the Mac's free disk fell to the plan's limit of 4.5 GB, and the run ended itself after 26 minutes, before any training. `--resume` went on after room was made. The list of invocations shows that first part with 0 seconds, so the true wall clock is about 26 minutes longer than recorded.")
    text = put(text, "again", "## Notes", """- **Run it on commit 8b3b099d, not on today's main.** The experiment pins the code in `experiments/2026-12-26-gunhed-color/src`, and refuses to start since main corrected how that code counts Gunhed's power-ups (cff70270). In a clean checkout: `git checkout --detach 8b3b099d && git checkout main -- experiments/2026-12-28-retries-copy && git commit -m rerun`, then `run.sh`.
- **The correction changes nothing here.** The smoke was run on 8b3b099d and, with the pin moved, on the newer code: every metric, network and test game was the same. The pin itself stays, so that these results still belong to the code that made them.
- **This page:** the run writes everything but the parts between `after.py` marks. For those, after the run and from the repository's root: `runs/2026-12-28-retries-copy/.venv/bin/python -I -B experiments/2026-12-28-retries-copy/analysis/after.py <the --stored folder> runs/2026-12-28-retries-copy`. Its words fit only this reading, and it refuses another one.
- **The 6.5 hours are for two rounds.** This run ended after one and took about 3.6 hours.
- **Not run a second time, by decision.** The numbers were counted again from the raw records of all 900 test games, and the playback check is exact. A second run would be a new training a side, about 3 to 7 hours, because the graphics card isn't exact to the bit. With Gunhed at %.2f it could go on to round two and turn "no use" into "unclear". Both keep these games out of the training pile, so nothing that follows would change.""" % v("gunhed_ships_times"))
    text = text.replace("## Deviations from the plan\n\n- none\n", "## Deviations from the plan\n")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(rows, hint, odd, sep="\n\n")


if __name__ == "__main__":
    main()
