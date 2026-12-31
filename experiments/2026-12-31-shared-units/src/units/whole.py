"""The run in plan.md's steps: the premise and the files, the pictures and every network's outputs, the instrument test, both measures, the readings. The real run and the smoke both go through `run`; every
step's results are kept as it ends, and the same call goes on from there."""

from __future__ import annotations

import dataclasses
import os

import numpy as np

from boss import env, progress
from copying import prepare, teachers

from . import across, channels, data, instrument, measure, passes, plan


@dataclasses.dataclass
class Setup:
    """``games``: in their order; ``specs``: {game: its `boss.env.Spec`}; ``folders``: {game: its teacher's stored games}; ``stored``: {game: their fingerprint}; ``teachers``: {game: `boss.teaching.whole`'s};
    ``networks``: [(a `plan.Network`, `boss.teaching.whole`'s of it)]; ``untrained``: first weights; ``scale``: `plan.Scale`."""

    games: tuple
    specs: dict
    folders: dict
    stored: dict
    teachers: dict
    networks: list
    untrained: tuple
    scale: plan.Scale


def untrained_name(k):
    return "untrained-%d" % k


def kept(path, make):
    """What ``make()`` gives, from the file ``path`` if a run before this one left it."""
    if os.path.exists(path):
        return progress.read_json(path)
    out = make()
    progress.write_json(path, out)
    return out


def run(setup, work, log, *, force=None, die=None, processes=2, only_instrument=False):
    """Returns what the page is written from. ``force``: a ranking to read with whatever the instrument test says (the smoke's, to go through the readings); ``die``: {game: a file}, the smoke's planted deaths; ``only_instrument``: stop after the
    instrument test, whatever it says (the rehearsal's)."""
    at = lambda *p: os.path.join(work, *p)  # noqa: E731
    os.makedirs(at("networks"), exist_ok=True)
    prepare.disk_ok(work)
    scale, games = setup.scale, list(setup.games)
    specs = {g: teachers.spec_of(setup.specs[g]) for g in games}
    env.alike(list(specs.values()))
    one = specs[games[0]]
    mask, hwc = env.allowed(one), (*one.settings["obs_size"], 1 if one.settings["grayscale"] else 3)

    # 1. The premise and the files.
    every, premise = range(plan.START, plan.START + scale.stored), {}
    for g in games:
        if prepare.fingerprint(setup.folders[g], every) != setup.stored[g]:
            raise passes.Refused("%s: the stored games aren't those of the plan" % g)
        premise[g] = passes.premise(setup.folders[g], every)
        log("%s: in all %d stored games the ship count falls as often as the totals say, %d times" % (g, *premise[g]))
    for n, found in setup.networks:
        if found is None or found["sha256"] != n.sha256:
            raise passes.Refused("%s: its file isn't there, or is another than the plan's" % n.name)

    # 2. The pictures, and every network's outputs on them.
    nets = [{"name": n.name, "kind": passes.STORED, "path": f["path"], "probe": f["probe"]} for n, f in setup.networks]
    nets += [{"name": untrained_name(k), "kind": passes.UNTRAINED, "seed": k} for k in setup.untrained]
    nets += [{"name": data.teacher_name(g), "kind": passes.STORED, "path": setup.teachers[g]["path"], "probe": setup.teachers[g]["probe"]} for g in games]
    seeds = list(range(plan.START, plan.START + scale.games))
    jobs = [{"spec": specs[g], "game": g, "number": i, "folder": setup.folders[g], "seeds": seeds, "scale": scale, "networks": nets, "hwc": hwc, "mask": mask, "out": at("passes", g), "die": (die or {}).get(g)} for i, g in enumerate(games)]
    took = passes.all_games(jobs, log, processes=processes)
    stored = {g: data.Stored(at("passes", g)) for g in games}
    policies = {n["name"]: passes.load(n, hwc, mask) for n in nets}
    heads = {name: passes.head(p, mask) for name, p in policies.items()}
    own_games = {n.name: [g for g in games if g in n.games] for n, _ in setup.networks}
    for name, _ in own_games.items():
        gap = channels.same(policies[name], stored, name, scale.batch)
        if not gap <= 1e-4:
            raise passes.Refused("%s: the kept pictures give another last layer than the one stored, by %.3g" % (name, gap))

    # 3. The instrument test. It can end the run.
    def tested(ranking):
        halves = {name: {g: h for g, h in data.halves(name, heads[name], stored).items() if g in mine} for name, mine in own_games.items()}
        return instrument.test(stored, {g: heads[data.teacher_name(g)] for g in games}, halves, ranking)

    tests = {r: instrument.judged(kept(at("instrument-%s.json" % r.replace(" ", "-")), lambda r=r: tested(r))) for r in (plan.ACTIVITY, plan.OWN)}  # the numbers are kept, the verdict never
    for r, t in tests.items():
        log("the instrument test, ranking by %s: %s" % (r, "passed" if t["passed"] else "FAILED: " + "; ".join(t["why"])))
    chosen = instrument.choose(tests)
    out = {"games": games, "premise": premise, "passes": took, "instrument": tests, "ranking": chosen, "stopped": chosen is None, "units": int(heads[untrained_name(setup.untrained[0])][0].shape[1])}
    if only_instrument:
        return out
    if chosen is None and force is None:
        log("neither ranking passes the instrument test: the run stops here, with no reading of any network")
        progress.write_json(at("found.json"), out)
        return out
    chosen = chosen or force
    out["read_with"] = chosen

    # 4. Both measures, a network at a time.
    last = lambda name: {g: stored[g].of(name)["last"] for g in games}  # noqa: E731
    made = data.made_up(stored, {g: heads[data.teacher_name(g)] for g in games})[0]
    floor_names = [untrained_name(k) for k in setup.untrained] + ["made-up"]
    floor_scores = {name: across.scores(made if name == "made-up" else last(name), stored, scale.fit_steps) for name in floor_names}
    floors = [across.areas(floor_scores[name], stored, scale.draws) for name in floor_names]
    out["floors"] = {name: {instrument.name(a, b) if a != b else b: f[a, b][0] for a, b in f} for name, f in zip(floor_names, floors)}

    def measured(name, mine):
        sides = data.sides(name, heads[name], stored)
        got = {"switching": {r: instrument.switching(sides, r) for r in (plan.ACTIVITY, plan.OWN)}, "firing": {g: int(s.fires.sum()) for g, s in sides.items()}}
        if mine is not None:
            got["channels"] = channels.index(policies[name], stored, name, mask, scale.batch)
            got["across"] = across.reading(across.areas(across.scores(last(name), stored, scale.fit_steps), stored, scale.draws), floors, mine)
            got["value"] = across.value(stored, name)
        return got

    untrained = {}
    for k in setup.untrained:
        untrained[untrained_name(k)] = kept(at("networks", untrained_name(k) + ".json"), lambda k=k: measured(untrained_name(k), None))
        log("%s: measured" % untrained_name(k))
    out["untrained"], out["networks"] = untrained, {}
    for n, _ in setup.networks:
        got = kept(at("networks", n.name + ".json"), lambda n=n: measured(n.name, own_games[n.name]))
        got["kind"], got["games"] = n.kind, own_games[n.name]
        got["off"] = {r: instrument.read(got["switching"][r], [u["switching"][r] for u in untrained.values()], own_games[n.name]) for r in (plan.ACTIVITY, plan.OWN)}
        got["like_share"] = {p: measure.share_like(tests[chosen]["known"][p], x["index"]) for p, x in got["switching"][chosen].items()}
        out["networks"][n.name] = got
        log("%s: switching off reads %s, reading across %s" % (n.name, got["off"][chosen]["reading"], got["across"]["reading"]))

    # 5. The readings.
    out["kinds"] = {}
    for kind in dict.fromkeys(n.kind for n, _ in setup.networks):
        of = [x for x in out["networks"].values() if x["kind"] == kind]
        off, read = measure.of_kind([x["off"][chosen]["reading"] for x in of]), measure.of_kind([x["across"]["reading"] for x in of])
        out["kinds"][kind] = {"off": off, "across": read, "words": measure.together(off, read)}
    progress.write_json(at("found.json"), jsonable(out))
    return jsonable(out)


def jsonable(x):
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    if isinstance(x, np.generic):
        return x.item()
    return x
