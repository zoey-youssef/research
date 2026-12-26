"""Zoey's and the agents' recordings, replayed and read every 2 frames with the word that `now` needs, and the savestates that the tricks start from."""

from __future__ import annotations

import json
import os
import re
import time

import numpy as np

from boss import pay
from scoring import cores, steps
from scoring import game as G

import pays

GAME = G.GUNBIRD
HALF = GAME.frameskip // 2
STEERS = 17
"""The ship's state while it can be steered."""
LAST_STAGE = 7
"""Stages count from 0 here, as in memory; the attract mode and the menus show other numbers."""


MADE_BY = "20261225T212132Z"
"""The first full run's start. Recordings made later aren't read: the folders still grew after it, and a later run must ask about the same games."""


def in_time(path):
    made = re.search(r"\d{8}T\d{6}Z", os.path.basename(path))
    return made is None or made[0] <= MADE_BY


def jobs(where, folder):
    out = []

    def add(kind, path, state_from=()):
        name = "%s-%s" % (kind, os.path.basename(path)[: -len(".gthrec")])
        out.append({"id": name, "kind": kind, "path": path, "out": os.path.join(folder, name + ".npz"), "states": os.path.join(folder, "states"), "from": state_from, "data": where["data"], "old": where["data_old"], "roms": where["roms"], "games_dir": where["games_dir"], "tables": where["tables"]})

    inside = lambda d: [os.path.join(d, n) for n in sorted(os.listdir(d)) if n.endswith(".gthrec") and in_time(n)] if os.path.isdir(d) else []  # noqa: E731
    for p in inside(where["marion"]):
        add("human", p, ("new", "stage", "boss"))
    for p in inside(where["early"]):
        if os.path.basename(p) < "gunbird-20261222":  # the two later ones are tests of other things, without stored tables
            add("early", p, ("stage", "boss"))
    for p in inside(where["as_agent"]):
        add("as-agent", p)
    for p in inside(where["agents_2x2"]):
        add("2x2", p)
    for d in sorted(os.listdir(where["stored"])):
        for p in inside(os.path.join(where["stored"], d, "recordings")):
            add("long-" + d, p)
    return [j for j in out if len(cores.unzstd(os.path.join(j["path"], "inputs.bin"))) > 8 + 3 * 60]


def harness(job, data="data"):
    w = {"core": os.path.join(job[data], "cores", "fbneo_libretro.dylib"), "system": os.path.join(job[data], "system"), "rom": os.path.join(job["roms"], "gunbird.zip"), "games": job["games_dir"]}
    return cores.Harness(GAME, w)


def halves(ends):
    """The step ends with the middle of every step between them: row 0, then two rows per step."""
    out = [int(ends[0])]
    for a, b in zip(ends[:-1], ends[1:]):
        out += [int(a) + HALF, int(b)]
    return out


def coarse(table, words):
    """The table of a decision every 4 frames from one read every 2: every second row."""
    held = table.buttons[1::2] | table.buttons[2::2]
    t = steps.Table(table.columns, table.rows[::2], np.concatenate([table.frames[:1], table.frames[1::2] + table.frames[2::2]]), np.concatenate([table.buttons[:1], held]), table.start)
    return t, words[::2]


def play(job):
    t0, h = time.time(), harness(job)
    rec = cores.Recording(job["path"], GAME.frameskip)
    stored = os.path.join(job["tables"], job["id"].replace("2x2-", "agent-") + ".npz")
    ended = None
    if not os.path.exists(stored):
        from gtharness.errors import ConfigError

        try:
            ended = h.check(rec)
        except ConfigError:  # recorded with the emulator core of before 2026-12-22; it must be one of the two
            h = harness(job, "old")
            ended = h.check(rec)
    core, rows, words, passed, held, points = h.core(), [], [], [], [], []
    os.makedirs(job["states"], exist_ok=True)
    try:
        core.unserialize(rec.start)
        start, begin, was = GAME.read(core.memory(G.SYSTEM_RAM)), 0, None
        waiting = None  # the stage whose first steerable row is still to come
        for k, end in enumerate(halves(rec.ends)):
            masks = rec.masks[begin:end].tolist()
            if masks:
                core.run_inputs([(m, 1) for m in masks])
            m = core.memory(G.SYSTEM_RAM)
            row = GAME.read(m)
            rows.append(row)
            words.append(pay.ended_word(GAME, m))
            passed.append(end - begin)
            held.append(int(np.bitwise_or.reduce(rec.masks[begin:end])) if masks else 0)
            begin = end
            if k % 2:
                continue
            now = dict(zip(GAME.columns, row))
            in_play = now["playing"] and now["lives"] and now["stage"] <= LAST_STAGE
            place = None
            if was is None and "new" in job["from"] and in_play and now["stage"] == 0 and now["score"] == 0:
                place = "new"
            if was is not None and now["stage"] != was["stage"]:
                waiting = now["stage"] if now["stage"] == was["stage"] + 1 else None
            if waiting is not None and in_play and now["state"] == STEERS and now["stage"] == waiting:
                waiting, place = None, "stage"
            if was is not None and in_play and now["boss"] and not was["boss"] and now["stage"] == was["stage"]:
                place = "boss"
            if place in job["from"]:
                name = "%s-%d-%s-%d.state" % (place, now["stage"], job["id"], k // 2)
                with open(os.path.join(job["states"], name), "wb") as f:
                    f.write(bytes(core.serialize()))
                points.append({"file": name, "place": place, "stage": now["stage"], "game": job["id"], "row": k // 2, "lives": now["lives"], "bombs": now["bombs"]})
            was = now
        if ended is not None and bytes(core.memory(G.SYSTEM_RAM)) != ended:
            raise ValueError("%s: reading it changed the game" % job["id"])
    finally:
        core.close()
    table, words = steps.Table(GAME.columns, rows, passed, held, start), np.array(words)
    if ended is None:
        want, got = steps.Table.load(stored), coarse(table, words)[0]
        if not np.array_equal(want.rows, got.rows) or not np.array_equal(want.frames, got.frames):
            raise ValueError("%s isn't its stored table" % job["id"])
    with open(job["out"] + ".points.json", "w", encoding="utf-8") as f:
        json.dump(points, f)
    pays.save(job["out"], table, words)
    return job["id"], len(rows), round(time.time() - t0, 1)


def credits(table):
    """The credits in play: `scoring.steps.credits` from the first row that is in a stage, since a recording may begin with the menus."""
    out = []
    for c in steps.credits(table, GAME.ships):
        good = np.flatnonzero((table["playing"][c.first : c.last + 1] > 0) & (table["stage"][c.first : c.last + 1] <= LAST_STAGE))
        if len(good) < 2:
            continue
        first = c.first + int(good[0])
        later = np.flatnonzero(table["stage"][first : c.last + 1] > LAST_STAGE)
        last = c.last if not len(later) else first + int(later[0]) - 1
        if last > first:
            out.append(steps.Credit(first, last, c.ended and last == c.last, c.whole and first == c.first))
    return out
