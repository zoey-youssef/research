"""The run from the prepared data to what the page says: the copy numbers again, the play, the table and the readings. The real run and the smoke both go through `run`."""

from __future__ import annotations

import os

import torch

from boss import env, progress
from copying import plan as recipe
from copying import prepare

from . import copies, numbers, plan, readings, sets


def prepared(data, found, stored, yardstick, at, log):
    """`copying.prepare.run`, once: the pictures kept aside, the teacher on them, and an untrained network at the yardstick. Returns the yardstick of ``plan.GAME``."""
    note = at("prepared.json")
    files = [data.file(w, plan.GAME) for w in (prepare.MARKS, prepare.TRIAL)]
    if os.path.exists(note) and all(map(os.path.exists, files)) and progress.read_json(note)["stored"] == stored:
        return progress.read_json(note)["yardstick"][plan.GAME]
    out = prepare.run(data, {plan.GAME: found}, {plan.GAME: stored}, None if yardstick is None else {plan.GAME: yardstick}, log=log)
    progress.write_json(note, out)
    return out["yardstick"][plan.GAME]


def teacher_row(folder, seeds, fps, directions, must=None):
    """The teacher's numbers from its stored games, counted by this code. ``must``: (ships, frames) that they have to come to."""
    games = numbers.games_in(folder, seeds)
    row = numbers.row(folder, games, fps, directions)
    if row is None or row["games"] != len(seeds):
        raise prepare.Refused("the teacher's stored games aren't all there")
    if must is not None and (row["ships"], row["frames"]) != tuple(must):
        raise prepare.Refused("the teacher's stored games count to %d ships in %d frames, not to %d in %d" % (row["ships"], row["frames"], *must))
    return games, row


def read(games, rows, loaded, fps, scale, unseen, the=plan):
    """The differences and the readings. ``games``: {name: {start: totals}} of every copy; ``rows``: {name: `numbers.row` or None}; ``loaded``: {name: bool}."""
    names = [c.name for c in the.COPIES]
    pair = lambda idx: tuple(names[i] for i in idx)  # noqa: E731

    def diff(idx, starts=None, need_whole=False):
        a, b = pair(idx)
        if not (loaded[a] and loaded[b]) or (need_whole and not all(len(games[n]) == scale.games for n in (a, b))):
            return None
        return readings.difference(games[a], games[b], fps, draws=scale.draws, seed=1, starts=starts)

    parked = {n: bool(rows[n]) and readings.parks(rows[n]) for n in names}
    either = lambda idx: any(parked[n] for n in pair(idx))  # noqa: E731
    ok = lambda idx: all(loaded[n] for n in pair(idx))  # noqa: E731
    d1, d2 = diff(the.PAIR), diff(the.GAP)
    one, two = readings.reading1(d1, either(the.PAIR), ok(the.PAIR)), readings.reading2(d2, either(the.GAP), ok(the.GAP))
    alike = diff(the.SPREAD, need_whole=True)
    return {
        "pair": d1, "gap": d2, "stop": diff(the.STOP), "alike": alike, "pair_unseen": diff(the.PAIR, unseen), "gap_unseen": diff(the.GAP, unseen), "stop_unseen": diff(the.STOP, unseen),
        "reading1": one, "reading2": two, "outcome": readings.outcome(one, two), "parked": parked, "note": readings.alike_note(alike),
        "hint": {k: d is not None and d["starts"] < scale.games for k, d in (("pair", d1), ("gap", d2))},
    }


def run(*, spec, stored_games, found, stored, yardstick, runs, shape, scale, work, log, the=plan, must=None, die=None, clock=None, beat=lambda: None):
    """Everything after the checks. ``spec``: the game's `boss.env.Spec`; ``stored_games``: the folder of the teacher's games; ``found``: `boss.teaching.whole` of the teacher; ``stored``: the games' fingerprint;
    ``runs``: {`Copy.run`: folder}; ``shape``: `copying.plan.Scale`; ``scale``: `plan.Scale`; ``the``: where the copies and their order come from (the smoke has its own); ``die``: {(name, start): a file} of the smoke."""
    at = lambda *p: os.path.join(work, *p)  # noqa: E731
    os.makedirs(work, exist_ok=True)
    prepare.disk_ok(work)
    data = prepare.Data({plan.GAME: spec}, {plan.GAME: stored_games}, lambda *p: at("data", *p), shape, torch.device("cpu"))
    yard = prepared(data, found, stored, yardstick, lambda *p: at("data", *p), log)
    test, seeds = data.specs[plan.GAME], list(prepare.seeds_of(shape))[: scale.games]
    fps, directions = test.about.fps, env.directions(test)
    _, teacher = teacher_row(stored_games, seeds, fps, directions, must)
    log("the teacher: %.3f ships a minute in %d stored games" % (teacher["ships_per_min"], teacher["games"]))
    nums = copies.numbers(the.COPIES, runs, data, plan.GAME, yard, shape, log)
    loaded = {n: x["loaded"] for n, x in nums.items()}

    def job_of(c, s):
        return {"spec": test, "game": plan.GAME, "copy": c, "path": nums[c.name]["path"], "shape": shape, "picture_hwc": data.hwc, "mask": data.mask, "seed": s, "trace": sets.at(at("sets"), c, s, "npz"), "die": (die or {}).get((c.name, s))}

    state, spent = sets.run(the.COPIES, {n for n, ok in loaded.items() if ok}, at("sets"), job_of, scale, log, seeds=seeds, lanes=the.LANES, extras=the.EXTRAS, clock=clock, beat=beat)
    games = {c.name: sets.have(at("sets"), c, seeds) for c in the.COPIES}
    rows = {c.name: numbers.row(at("sets", c.name), games[c.name], fps, directions) for c in the.COPIES}
    marks, own, _ = recipe.split(prepare.seeds_of(shape), shape.aside)
    out = {
        "teacher": teacher, "rows": rows, "numbers": {n: {k: v for k, v in x.items() if k != "path"} for n, x in nums.items()}, "sets": state, "spent_s": spent, "yardstick": yard, "fps": fps,
        "read": read(games, rows, loaded, fps, scale, sorted(marks + own), the), "unseen": len(marks + own), "games": scale.games,
    }
    progress.write_json(at("found.json"), out)
    return out
