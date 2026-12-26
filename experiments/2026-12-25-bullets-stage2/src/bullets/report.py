"""The results: every network's scores, the readings of plan.md and the tables. The smoke does the same on made-up games, without the game itself."""

from __future__ import annotations

import os
import shutil

import numpy as np

from gthrun import results as RES

from . import eye, readout
from . import run as R

WAYS = ("1 to 1", "1 to 2", "2 to 2")
LAST = readout.LAYERS[4]
SHOWN = dict(zip(readout.LAYERS, ("picture", "conv 1", "conv 2", "conv 3", "256 units")))
TESTS = {"painted": "Painted bullets: the same kind of bullet in both stages; the scene behind it differs (background, enemies, ship's place)", "own": "The games' own frames", "own on painted": "Fitted on the games' own frames, asked about the painted ones"}
JUDGED = ("40M", "60M")
GROUPS = {"starting agents": ("start",), "agents at 20M": ("20M",), "agents at 40M and 60M": JUDGED, "agents at 80M": ("80M",)}
AVERAGED = {"painted": ("painted", 0, "Painted bullets"), "painted weighted": ("painted", 1, "Painted bullets, stage 2 weighted to be like stage 1"), "own balanced": ("own", 2, "Games' own frames, balanced")}
"""The tests whose averages over agents are given: the kind and the weights of `readout.Look.ask`, and a name for the tables."""
DEVIATIONS = [
    "**The control with the situation was added after the first results were seen** (the three sections named so). It changes no mark and no reading. The first full run gave the same scores in the other tables.",
    "**The averages over agents, and what is counted of the scenes and of the bullets, were added to the run's code after a review.** They change no score, no mark and no reading. The comparison of 80M with the starting agents was chosen after its scores were known.",
    "The plan says of the painted bullets that only what is behind them differs. That holds within a pair of pictures. Between the stages the whole scene differs: background, enemies, shots, other bullets and the ship's place.",
    "A bullet counts only while its middle is on the picture, which the plan gained after the first check by eye and before any score of stage 2.",
    "The games were played by a call of their own (`--only games`), so the time below doesn't hold their 10 minutes. That was at an earlier commit, whose code for playing is the same.",
    "80M arrived in time and is in the tables; by the plan it doesn't count towards the answer.",
    "The 200 and 80 pictures checked by eye come from the games of this run, not from games set apart. No label was fitted to them; the first set led to the change above, and the second was drawn after it.",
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
    plain = readings(agents, untrained, kind)
    changed = ["%s (from \"%s\" to \"%s\")" % (n, plain[n], read[n]) for n in read if read[n] != plain[n]]
    return [*table(["Network", *WAYS, "Reading"], rows), "", "Readings that the weighting changes: %s." % (", ".join(changed) or "none")]


def layer_table(agents, untrained, picture, kind, way):
    rows = []
    for name, got in {"untrained network": untrained, **agents}.items():
        rows.append([name, "%.2f" % picture[kind, way, False][0], *("%.2f" % got[layer][kind, way, False][0] for layer in readout.LAYERS[1:])])
    return table(["Network", *SHOWN.values()], rows)


def gain_table(agents, untrained, kind):
    rows = [[name, *(difference(got[LAST][kind, w, False] - untrained[LAST][kind, w, False]) for w in WAYS)] for name, got in agents.items()]
    return table(["Network", *WAYS], rows)


def averages(agents, untrained, layer=LAST):
    """{test: {group: {number: [1 + draws]}}}: the scores averaged over the agents of a group, the losses from "1 to 1" (also less the untrained network's), and how far the scores lie above the untrained network's."""
    groups = {g: mean([agents[n] for n in agents if n.split()[-1] in marks]) for g, marks in GROUPS.items() if any(n.split()[-1] in marks for n in agents)}
    out = {}
    for test, (kind, weights, _) in AVERAGED.items():
        base = three(untrained[layer], kind, weights)
        for group, got in {**groups, "untrained": untrained}.items():
            t = three(got[layer], kind, weights)
            row = dict(t)
            for w in WAYS[1:]:
                row["loss " + w] = t[w] - t["1 to 1"]
                if group != "untrained":
                    row["loss %s beyond untrained" % w] = row["loss " + w] - (base[w] - base["1 to 1"])
            if group != "untrained":
                row.update({"%s above untrained" % w: t[w] - base[w] for w in WAYS})
            out.setdefault(test, {})[group] = row
    return out


def late_less_start(means):
    """{test: {number: [1 + draws]}}: the agents at 80M less the starting ones; {} without both."""
    late, start = "agents at 80M", "starting agents"
    return {t: {k: g[late][k] - g[start][k] for k in ("1 to 1", "1 to 2", "2 to 2", "loss 1 to 2")} for t, g in means.items() if late in g and start in g}


def average_sections(agents, untrained):
    out = []
    for layer in (LAST, readout.LAYERS[3]):
        means = averages(agents, untrained, layer)
        name = lambda t: AVERAGED[t][2]  # noqa: E731
        out.append(("Averages over agents, %s" % SHOWN[layer], table(["Test", "Networks", *WAYS], [[name(t), g, *(with_range(v[w]) for w in WAYS)] for t, groups in means.items() for g, v in groups.items()])))
        lost = [k % w for w in WAYS[1:] for k in ("loss %s", "loss %s beyond untrained")]
        out.append(("Averages over agents, %s: change from 1 to 1" % SHOWN[layer], table(["Test", "Networks", *("%s less 1 to 1%s" % (k.split("loss ")[1][:6], k[11:]) for k in lost)], [[name(t), g, *(difference(v[k]) if k in v else "" for k in lost)] for t, groups in means.items() for g, v in groups.items()])))
        out.append(("Averages over agents, %s: above the untrained network" % SHOWN[layer], table(["Test", "Networks", *WAYS], [[name(t), g, *(difference(v[w + " above untrained"]) for w in WAYS)] for t, groups in means.items() for g, v in groups.items() if g != "untrained"])))
        less = late_less_start(means)
        if less:
            out.append(("Averages over agents, %s: agents at 80M less the starting agents" % SHOWN[layer], table(["Test", *WAYS, "1 to 2 less 1 to 1"], [[name(t), *map(difference, v.values())] for t, v in less.items()])))
    return out


def as_numbers(tree):
    """The scores in nested dicts as [value, low, high]."""
    return {k: as_numbers(v) for k, v in tree.items()} if isinstance(tree, dict) else [float(tree[0]), *readout.bounds(tree)]


def scenes(look, about):
    """{stage: {name: number}}: how the pictures that bullets are painted into differ between the stages, and what the number of bullets says of the games' own frames (scores over all of a stage's frames together)."""
    out = {}
    for st in (0, 1):
        pairs = about[look.painted & (look.stage == st)][::2]
        own = ~look.painted & (look.stage == st)
        y, n, w = look.y[own], about[own][:, 6], look.balance[own][look.y[own] == 0]
        out["stage %d" % (st + 1)] = {
            "painted: ship's place across, mean": pairs[:, 3].mean(), "painted: ship's place down, mean": pairs[:, 4].mean(), "painted: share with the boss": pairs[:, 1].mean(), "painted: other bullets, mean": pairs[:, 6].mean(),
            "own: score of the number of bullets": readout.score(y, n), "own: the same, without the near bullet itself": readout.score(y, n - y), "own: the same as the first, among frames with a bullet": readout.score(y[n > 0], n[n > 0]),
            "own: share without any bullet, of frames without a near one": (n[y == 0] == 0).mean(), "own: frames without a near bullet": len(w), "own: as many as these count for once balanced": w.sum() ** 2 / (w**2).sum()}
    return {k: {n: float(x) for n, x in v.items()} for k, v in out.items()}


def scene_table(found):
    return table(["", *found], [[n, *("%.0f" % v[n] if v[n] >= 10 else "%.2f" % v[n] for v in found.values())] for n in found["stage 1"]])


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


def sections(agents, untrained, picture, look, lost, situations, scene):
    out = [*average_sections(agents, untrained), ("Added after the review: the scenes, and what the number of bullets says", scene_table(scene)), *situation_tables(agents, untrained, picture, situations)]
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


def situations_of(look, about):
    """What the situation alone scores: {what is known: `readout.Look.ask`'s scores}."""
    return {k: look.ask(readout.products(R.situation(look, about, c)))[0] for k, c in R.SITUATIONS.items()}


def full(run, args, checks, log, seeds, device, wall):
    if not args.resume:  # a fresh run fits everything again; the games stay
        shutil.rmtree(os.path.join(run.work, "looks"), ignore_errors=True)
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
    situations = situations_of(look, about)
    left = [situations["both, and the boss"]["own", w, 2] for w in ("1 to 1", "2 to 2")]
    if max(v[0] for v in left) > 0.56:
        raise AssertionError("the balanced frames still give the situation away: %s" % [v[0] for v in left])
    extra = {"labels_as_the_eye": RES.metric(share, "1", seen["n"]), **{"own_%s_%s" % (w.replace(" ", ""), k.replace(", and the boss", "").replace(" ", "-").replace("'", "")): RES.metric(float(v["own", w, 0][0]), "1", int((~look.painted).sum()), (*readout.bounds(v["own", w, 0]), 0.95)) for k, v in situations.items() for w in WAYS}, **{"long_run_again_%s" % k: RES.metric(v, "1", 989) for k, v in before.items()}}
    checks = [*checks, "- in the run: the long run's own scores of the starting agents come out again from its stored frames: %s" % ", ".join("%s %.3f (there %.3f)" % (k, v, R.STORED[k]) for k, v in before.items()),
              "- in the run: %s" % "; ".join("of the %s set, %d of %d pictures of stage 2 are labelled as the eye saw them, and %d more have a bullet on the circle's edge" % (k, v["agree"], v["n"], v["edge"]) for k, v in both.items()),
              "- in the run: every picture that bullets are painted into, halved by this code, equals the one the agent saw",
              "- in the run: shuffled labels give 0.5 on the real frames (the last table)",
              "- in the run: once the frames are balanced, the situation alone scores %s in stage 1 and %s in stage 2; the run stops above 0.56. A range that leaves out 0.5 means that the balance is rough" % tuple(map(with_range, left))]
    finish(run, agents, untrained, picture, look, lost, extra, checks, log, seeds, device, wall, harness=True, situations=situations, scene=scenes(look, about), deviations=DEVIATIONS)


def finish(run, agents, untrained, picture, look, lost, extra, checks, log, seeds, device, wall, harness, situations, scene, deviations=()):
    other = []
    if harness:
        import subprocess

        git = lambda *a: subprocess.run(["git", "-C", os.path.join(os.path.dirname(os.path.dirname(run.runs)), "runs", "gthrl", "harness"), *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
        other = [{"repo": "game-transformer-harness", "sha": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}]
    read = {kind: readings(agents, untrained, kind) for kind in ("painted", "own")}
    means = averages(agents, untrained)
    run.write(verdicts={}, metrics=metrics(agents, untrained, picture, look, extra), seeds=seeds, device=device, checks=checks, expected_wall_s=wall, sections=sections(agents, untrained, picture, look, lost, situations, scene), deviations=deviations,
              extra={"readings": read, "answer": {k: answer(v) for k, v in read.items()}, "answer_matched": {k: answer(readings(agents, untrained, k, True)) for k in read},
                     "averages": as_numbers(means), "averages_80M_less_start": as_numbers(late_less_start(means)), "scenes": scene}, other_commits=other)
    log("answers: %s" % {k: answer(v) for k, v in read.items()})


def smoke(run, checks, log, seeds, device, wall):
    """Made-up games, as `play.frames` gives them: a bright square that is near a mark or away from it, over noise that differs between the stages. From `run.gather` on, all is the full run's code."""
    from . import game as G

    rng, found = np.random.default_rng(0), {}

    def made(st, label):
        x = rng.integers(0, 60 + 40 * st, (G.STACK, *G.OBS), dtype=np.uint8)
        a, b = (rng.integers(60, 70), rng.integers(40, 50)) if label else (rng.integers(0, 30), rng.integers(0, 90))
        x[:, a : a + 12, b : b + 12] = 255
        return x

    def row(st, near):
        """`play.COLUMNS`."""
        return [st, rng.random() < 0.5, 2, rng.integers(20, 200), rng.integers(100, 300), rng.uniform(12, 46) if near else rng.uniform(80, 200), rng.integers(1, 6)]

    for g in range(18):
        own = [(st, rng.random() < 0.4) for st in (0, 1) for _ in range(6)]
        pairs = [st for st in (0, 1) for _ in range(3)]
        found[g] = {"stacks": np.array([made(*o) for o in own]), "about": np.array([row(*o) for o in own], float), "near": np.array([made(st, True) for st in pairs]), "far": np.array([made(st, False) for st in pairs]), "pair_about": np.array([row(st, False) for st in pairs], float)}
    R.save_labels(found, os.path.join(run.work, "labels.json"))
    stacks, look, about = R.gather(found)
    if len(stacks) != 18 * (12 + 12) or not (look.y[~look.painted] == (about[~look.painted][:, 5] < G.NEAR)).all():
        raise AssertionError("the made-up frames didn't come through as they were made")
    mask = np.ones(36, bool)
    network = lambda name: G.policy_of(int(name[-1]) if name.startswith("untrained") else 10, mask)  # noqa: E731
    got = all_networks(run.work + "/fresh-%d" % os.getpid(), stacks, look, network, ["made-up start", "made-up 40M", "made-up 60M", "made-up 80M"], log, chance=0.2)
    finish(run, *got[:3], look, got[3], {}, checks, log, seeds, device, wall, harness=False, situations=situations_of(look, about), scene=scenes(look, about))
