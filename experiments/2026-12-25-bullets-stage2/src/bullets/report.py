"""The results: every network's scores, the readings of plan.md and the tables. The smoke does the same on made-up frames, without the game."""

from __future__ import annotations

import os

import numpy as np

from gthrun import results as RES

from . import eye, readout
from . import run as R

WAYS = ("1 to 1", "1 to 2", "2 to 2")
LAST = readout.LAYERS[4]
SHOWN = dict(zip(readout.LAYERS, ("picture", "conv 1", "conv 2", "conv 3", "256 units")))
TESTS = {"painted": "Painted bullets: the same bullet at the same places, only the background differs", "own": "The games' own frames", "own on painted": "Fitted on the games' own frames, asked about the painted ones"}
JUDGED = ("40M", "60M")
DEVIATIONS = [
    "- **The control with the situation was added after the first results were seen** (the three sections named so). It changes no mark and no reading. The first full run gave the same scores in the other tables.",
    "- A bullet counts only while its middle is on the picture, which the plan gained after the first check by eye and before any score of stage 2.",
    "- The games were played by a call of their own (`--only games`), so the time below doesn't hold their 10 minutes.",
]
AGREE = 0.95
"""So many of the pictures must be labelled as the eye sees them."""


def three(got, kind, matched=False):
    """{way: [1 + draws]}. ``matched`` concerns stage 2's frames only."""
    return {w: got[kind, w, matched] for w in WAYS}


def mean(many):
    """The mean of several networks' {layer: {key: [1 + draws]}}, on the same draws."""
    return {layer: {k: np.mean([m[layer][k] for m in many], 0) for k in many[0][layer]} for layer in many[0]}


def with_range(x):
    return "%.2f (%.2f to %.2f)" % (x[0], *readout.bounds(x))


def difference(x):
    return "%+.2f (%+.2f to %+.2f)" % (x[0], *readout.bounds(x))


def table(head, rows):
    return ["| %s |" % " | ".join(r) for r in (head, ["---"] * len(head), *rows)]


def readings(agents, untrained, kind, matched=False):
    return {name: readout.reading(three(got[LAST], kind, matched), three(untrained[LAST], kind, matched)) for name, got in agents.items()}


def answer(read):
    """What at least three of the four agents at 40M and 60M share, or "mixed"."""
    judged = [v for k, v in read.items() if k.split()[-1] in JUDGED]
    best = max(set(judged), key=judged.count) if judged else None
    return best if judged and judged.count(best) >= 3 else "mixed"


def main_table(agents, untrained, picture, kind):
    """One row per network: the three scores at the 256 units, the change of background, and the reading."""
    read, rows = readings(agents, untrained, kind), []
    for name, got in {"the picture itself": {LAST: picture}, "untrained network": untrained, **agents}.items():
        t = three(got[LAST], kind)
        rows.append([name, *(with_range(t[w]) for w in WAYS), difference(t["1 to 2"] - t["1 to 1"]), read.get(name, "")])
    return table(["Network", *WAYS, "1 to 2 less 1 to 1", "Reading"], rows)


def matched_table(agents, untrained, picture, kind):
    read, rows = readings(agents, untrained, kind, True), []
    for name, got in {"the picture itself": {LAST: picture}, "untrained network": untrained, **agents}.items():
        t = three(got[LAST], kind, True)
        rows.append([name, *(with_range(t[w]) for w in WAYS), read.get(name, "")])
    return table(["Network", *WAYS, "Reading"], rows)


def layer_table(agents, untrained, picture, kind, way):
    rows = []
    for name, got in {"untrained network": untrained, **agents}.items():
        rows.append([name, "%.2f" % picture[kind, way, False][0], *("%.2f" % got[layer][kind, way, False][0] for layer in readout.LAYERS[1:])])
    return table(["Network", *SHOWN.values()], rows)


def gain_table(agents, untrained, kind):
    rows = [[name, *(difference(got[LAST][kind, w, False] - untrained[LAST][kind, w, False]) for w in WAYS)] for name, got in agents.items()]
    return table(["Network", *WAYS], rows)


def metrics(agents, untrained, picture, look, extra):
    out = dict(extra)
    n = {"painted": int(look.painted.sum()) // 2, "own": int((~look.painted).sum())}
    for name, got in {"picture": {LAST: picture}, "untrained": untrained, **agents}.items():
        for kind in ("painted", "own"):
            for w in WAYS:
                x = got[LAST][kind, w, False]
                low, high = readout.bounds(x)
                out["%s_%s_%s" % (kind, w.replace(" ", ""), name.replace(" ", "-"))] = RES.metric(float(x[0]), "1", n[kind], (low, high, 0.95))
    return out


def situation_tables(agents, untrained, picture, situations):
    """Added after the first results: what the situation alone says, and the scores once frames with and without a bullet near are alike in it."""
    out = [("Added after the first results: how far the situation alone gets, without looking near the ship", table(["Known of the frame", *WAYS], [[k, *(with_range(v["own", w, 0]) for w in WAYS)] for k, v in situations.items()]))]
    for layer in (LAST, readout.LAYERS[3]):
        rows = [["the situation alone", *(with_range(situations["both, and the boss"]["own", w, 2]) for w in WAYS)], ["the picture itself", *(with_range(picture["own", w, 2]) for w in WAYS)]]
        rows += [[name, *(with_range(got[layer]["own", w, 2]) for w in WAYS)] for name, got in {"untrained network": untrained, **agents}.items()]
        out.append(("Added after the first results: the games' own frames, balanced for the situation, %s" % SHOWN[layer], table(["Network", *WAYS], rows)))
    return out


def sections(agents, untrained, picture, look, lost, situations):
    out = situation_tables(agents, untrained, picture, situations) if situations else []
    for kind in ("painted", "own"):
        out.append((TESTS[kind], [*main_table(agents, untrained, picture, kind), "", "Reading over the four agents at 40M and 60M: **%s**." % answer(readings(agents, untrained, kind))]))
        out.append((TESTS[kind].split(":")[0] + ", stage 2 weighted to be like stage 1", [*matched_table(agents, untrained, picture, kind), "", "Reading over the four agents at 40M and 60M: **%s**." % answer(readings(agents, untrained, kind, True))]))
        out.append((TESTS[kind].split(":")[0] + ", above the untrained network", gain_table(agents, untrained, kind)))
        for w in WAYS:
            out.append(("%s by layer, %s" % (TESTS[kind].split(":")[0], w), layer_table(agents, untrained, picture, kind, w)))
    out.append((TESTS["own on painted"], main_table(agents, untrained, picture, "own on painted")))
    rows = [[s, *(str(int(((look.stage == i) & (look.painted == p) & c).sum())) for p, c in ((False, look.y >= 0), (False, look.y == 1))), str(len(np.unique(look.games[(look.stage == i) & ~look.painted]))), str(int(((look.stage == i) & look.painted).sum()) // 2)] for i, s in enumerate(("stage 1", "stage 2"))]
    out.append(("The frames", table(["", "own frames", "with a bullet near", "games", "painted pairs"], rows)))
    out.append(("Shuffled labels, %s" % lost[0], table(["Test", *WAYS], [[k, *("%.2f" % lost[1][LAST][k, w, False][0] for w in WAYS)] for k in ("painted", "own")])))
    return out


def all_networks(work, stacks, look, network, names, log, chance=0.06):
    """(agents, untrained, picture, (name, shuffled)) as `run.asked` gives them. ``network``: name -> network or None. ``chance``: how far from 0.5 shuffled labels may score."""
    path = lambda name: os.path.join(work, "looks", name.replace(" ", "-") + ".npz")  # noqa: E731
    picture = R.asked(None, stacks, look, path("picture"), log, "picture", layers=readout.LAYERS[:1])["picture"]
    untrained = mean([R.asked(network("untrained-%d" % s), stacks, look, path("untrained-%d" % s), log, "untrained %d" % s) for s in R.UNTRAINED])
    agents = {}
    for name in names:
        policy = network(name)
        if policy is not None:
            agents[name] = R.asked(policy, stacks, look, path(name), log, name)
    last = name = list(agents)[-1]
    lost = R.asked(network(last), stacks, look, path(name + "-shuffled"), log, name + " shuffled", shuffled=True, layers=(LAST,))
    for kind in ("painted", "own"):
        for w in WAYS:
            if abs(lost[LAST][kind, w, False][0] - 0.5) > chance:
                raise AssertionError("shuffled labels score %.2f (%s, %s)" % (lost[LAST][kind, w, False][0], kind, w))
    return agents, untrained, picture, (last, lost)


def full(run, args, checks, log, seeds, device, wall):
    before = R.as_before(args, log)
    found = R.games(args, run.work, log)
    counts = R.save_labels(found, os.path.join(run.work, "labels.json"))
    both = eye.compare(found)
    log("by eye: %s" % both)
    seen = both["second"]
    share = seen["agree"] / seen["n"]
    if share < AGREE:
        raise AssertionError("only %.0f%% of the pictures are labelled as the eye sees them: %s" % (100 * share, seen))
    stacks, look, about = R.gather(found)
    log("frames: %s; %d asked about" % (counts, len(stacks)))
    agents, untrained, picture, lost = all_networks(run.work, stacks, look, lambda name: R.network(args, name), [" ".join(a) for a in R.AGENTS], log)
    situations = {k: look.ask(readout.products(R.situation(look, about, c)))[0] for k, c in R.SITUATIONS.items()}
    left = [situations["both, and the boss"]["own", w, 2][0] for w in ("1 to 1", "2 to 2")]
    if max(left) > 0.56:
        raise AssertionError("the balanced frames still give the situation away: %s" % left)
    extra = {"labels_as_the_eye": RES.metric(share, "1", seen["n"]), **{"own_%s_%s" % (w.replace(" ", ""), k.replace(", and the boss", "").replace(" ", "-").replace("'", "")): RES.metric(float(v["own", w, 0][0]), "1", int((~look.painted).sum()), (*readout.bounds(v["own", w, 0]), 0.95)) for k, v in situations.items() for w in WAYS}, **{"long_run_again_%s" % k: RES.metric(v, "1", 989) for k, v in before.items()}}
    checks = [*checks, "- in the run: the long run's own scores of the starting agents come out again from its stored frames: %s" % ", ".join("%s %.3f (there %.3f)" % (k, v, R.STORED[k]) for k, v in before.items()),
              "- in the run: %s" % "; ".join("of the %s set, %d of %d pictures of stage 2 are labelled as the eye saw them, and %d more have a bullet on the circle's edge" % (k, v["agree"], v["n"], v["edge"]) for k, v in both.items()),
              "- in the run: every picture that bullets are painted into, halved by this code, equals the one the agent saw",
              "- in the run: shuffled labels give 0.5 on the real frames (the last table)",
              "- in the run: once the frames are balanced, the situation alone gives no more than a guess (%.2f and %.2f)" % tuple(left)]
    finish(run, agents, untrained, picture, look, lost, extra, checks, log, seeds, device, wall, harness=True, situations=situations, deviations=DEVIATIONS)


def finish(run, agents, untrained, picture, look, lost, extra, checks, log, seeds, device, wall, harness, situations=None, deviations=()):
    other = []
    if harness:
        import subprocess

        git = lambda *a: subprocess.run(["git", "-C", os.path.join(os.path.dirname(os.path.dirname(run.runs)), "runs", "gthrl", "harness"), *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
        other = [{"repo": "game-transformer-harness", "sha": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}]
    read = {kind: readings(agents, untrained, kind) for kind in ("painted", "own")}
    run.write(verdicts={}, metrics=metrics(agents, untrained, picture, look, extra), seeds=seeds, device=device, checks=checks, expected_wall_s=wall, sections=sections(agents, untrained, picture, look, lost, situations), deviations=deviations,
              extra={"readings": read, "answer": {k: answer(v) for k, v in read.items()}, "answer_matched": {k: answer(readings(agents, untrained, k, True)) for k in read}}, other_commits=other)
    log("answers: %s" % {k: answer(v) for k, v in read.items()})


def smoke(run, checks, log, seeds, device, wall):
    """Made-up frames: a bright square that is near a mark or away from it, over noise that differs between the stages."""
    from . import game as G

    rng, games, stage, y, painted, stacks = np.random.default_rng(0), [], [], [], [], []
    for p in (False, True):
        for st in (0, 1):
            for g in range(18):
                for i in range(6):
                    label = (i + 1) % 2 if p else int(rng.random() < 0.4)
                    x = rng.integers(0, 60 + 40 * st, (G.STACK, *G.OBS), dtype=np.uint8)
                    a, b = (rng.integers(60, 70), rng.integers(40, 50)) if label else (rng.integers(0, 30), rng.integers(0, 90))
                    x[:, a : a + 12, b : b + 12] = 255
                    stacks.append(x), games.append(g), stage.append(st), y.append(float(label)), painted.append(p)
    look = readout.Look(games, stage, y, painted, np.ones(len(y)), np.ones(len(y)))
    mask = np.ones(36, bool)
    network = lambda name: G.policy_of(int(name[-1]) if name.startswith("untrained") else 10, mask)  # noqa: E731
    got = all_networks(run.work + "/fresh-%d" % os.getpid(), np.array(stacks), look, network, ["made-up 40M", "made-up 60M"], log, chance=0.2)
    finish(run, *got[:3], look, got[3], {}, checks, log, seeds, device, wall, harness=False)
