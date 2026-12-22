"""The smoke: every step on the made-up game, and, where the ROM is, the whole sequence of the full run on Gunhed with small limits,
on seeds that no set uses."""

import dataclasses
import hashlib
import json
import os
import struct
from unittest import mock

import numpy as np
import zstandard

import extras
import gunhed
from bosshealth import pipeline, report, toy
from bosshealth.memory import View
from bosshealth.recordings import ram_hash
from bosshealth.search import learn, search
from bosshealth.store import LimitReached, Store

BARS = dataclasses.replace(gunhed.BARS, kills_sooner=3, wins_emptied=2, losses_not_emptied=3, pixel_losses_below=3)
"""Two held-out wins give 4 states."""
FIRST = toy.Boss(View(2, "le", 2), (0x60,), 90, turrets=(0x70, 0x78, 0x80), leave_at=452)
SECOND = toy.Boss(View(2, "be", 2), (0x90,), 60)
NO_NUMBER = toy.Boss(View(1, "", 1), ())


def data(bosses, wins, stages, folder):
    recs = {r.id: r for r in toy.recordings(bosses, wins, stages)}
    # One that no longer replays: RAM differs at its first check.
    recs["broken"] = dataclasses.replace(recs["loss0"], id="broken", checks={60: b"otherram"}, start=recs["loss1"].start)
    recs["other"] = toy.record(toy.ToyMachine(bosses), "idle", 7, 1, "other", most=120)[0]
    names = [n for n in recs if n.startswith("win")]
    held = (*names[-2:], "loss0", "loss1", "loss2")

    def load(name):
        if name in held and not os.path.exists(os.path.join(folder, "readout.json")):
            raise AssertionError("smoke: %s was opened before the readout was frozen" % name)
        return recs[name]

    two = {"second_search": tuple(names[:2]), "second_test": tuple(names[2:4]), "older": tuple(names[:1])} if stages > 1 else {}
    return pipeline.Data(load, tuple(names[:-2]), held[:2], held[2:], agents=("loss0", "loss1", "loss0", "broken"), **two)


class _Full:
    """Limits that are reached at the first item made."""

    def check(self):
        raise LimitReached("on purpose")


def need(ok, what):
    if not ok:
        raise AssertionError("smoke: " + what)


def run(folder, whole_run, metrics, run_):
    print("the made-up game with a health number, stopped and resumed", flush=True)
    bosses = (FIRST, SECOND)
    found, straight_ = os.path.join(folder, "found"), os.path.join(folder, "straight")
    d = data(bosses, 6, 2, found)
    stops, stop_after = 0, 7
    while True:
        # Each round is a new process's view: nothing but the store carries over.
        try:
            r = pipeline.run(Store(found, stop_after=stop_after), toy.ToyMachine(bosses), toy.GAME, toy.PROTO, BARS, d, print if not stops else lambda s: None)
            break
        except InterruptedError:
            stops, stop_after = stops + 1, stop_after * 3
    d = data(bosses, 6, 2, straight_)
    straight = pipeline.run(Store(straight_), toy.ToyMachine(bosses), toy.GAME, toy.PROTO, BARS, d, print)
    full = Store(straight_, _Full())
    broken = pipeline.run(full, toy.ToyMachine(bosses), toy.GAME, toy.PROTO, BARS, dataclasses.replace(d, agents=("other",)), lambda s: None)
    need(broken["failed"] and "LimitReached" in broken["failed"][0][1] and broken["later"] is None and broken["outcome"] == r["outcome"], "a limit in a reported step must end the reported steps only: %s" % broken["failed"])
    broken = pipeline.run(Store(straight_), toy.ToyMachine(bosses), toy.GAME, toy.PROTO, BARS, dataclasses.replace(d, agents=("absent",)), lambda s: None)
    need(broken["failed"] and broken["agents"] is None and broken["outcome"] == r["outcome"] and broken["later"], "a failure in a reported step must leave the rest")
    report.sections(broken, toy.GAME, toy.PROTO)
    need(stops >= 2, "the run was never stopped")
    need(json.dumps(r, sort_keys=True) == json.dumps(straight, sort_keys=True), "a resumed run gives another result than one in one go")
    need(not r["failed"], "a reported step failed: %s" % r["failed"])
    need(sorted(p["core"] for p in r["parts"]) == [False, False, False, True], "the core and three turrets: %s" % r["parts"])
    need(r["n"]["left_without_shots"] == 6, "the turrets didn't leave the held-out wins played without shots")
    need(r["outcome"] == "found", "the made-up health wasn't found: %s" % r["measures"])
    need(r["n"]["dropped"] > 0, "no window was dropped")
    need(any(c.get("one_without_shots") == toy.PROTO.cap for c in r["held"]["changes"]), "no game ran into its frame cap")
    need(r["later"]["parts"] and r["later"]["measures"]["kills_sooner"] > 0, "the second boss's own health wasn't found")
    need(len(r["agents"]["left_out"]) == 2 and r["agents"]["fights"], "the agents' games")

    print("the made-up game without a health number: the picture test", flush=True)
    d = data((NO_NUMBER,), 5, 1, os.path.join(folder, "none"))
    p = pipeline.run(Store(os.path.join(folder, "none")), toy.ToyMachine((NO_NUMBER,)), toy.GAME, toy.PROTO, BARS, d, print)
    need(p["outcome"] == "not found" and p["picture"]["measures"], "the picture test didn't run")
    need(p["picture"]["measures"]["pixel_rate_without_shots"] < 0.05, "the made-up flashes come without shots")
    need(len(p["search"]["passes"]) == 2, "the wider pass didn't run")
    report.sections(p, toy.GAME, toy.PROTO)

    notes = ["A smoke on a made-up game: these numbers say nothing about Gunhed."]
    own = made_up_sections(r)
    if gunhed.missing():
        notes.append("Without the real game: %s not on this machine." % ", ".join(gunhed.missing()))
    else:
        line, own = real(folder, whole_run, metrics, run_)
        notes.append(line)
    return r, p, toy.GAME, toy.PROTO, notes, own


def made_up_sections(r):
    """results.md's sections of our own, from made-up facts."""
    told = {"rec": "made-up", "frames": 5503, "left": True, "parts": 3, "had": 3, "lives": 1, "bombs": 2, "points": 3}
    facts = {"unshot": [told], "stopped": [{"rec": "made-up", "frames": None, "left": False, "parts": 2, "had": 3}], "briefly": [told], "ship": {"rec": "made-up", "hit": 5, "fight_ends": 9, "lives": 1}}
    small = {
        "halts": [{"area": 1, "foe": 45, "mini": True, "took": [100, None], "to_next": [7, None], "results": ["killed", "unfinished"]}],
        "alone": [{"area": 1, "foe": 45, "mini": True, **told}],
        "readout": [{**f, "follows": True} for f in r["held"]["fights"]], "search": r["search"], "parts": r["parts"],
    }  # fmt: skip
    extras.sections(r, toy.PROTO, {**facts, "ship": None}, {}, None, 0, 0.0)
    extras.sections(r, toy.PROTO, None, {}, None, None, 0.0)  # each step that is only reported may fail
    return extras.sections(r, toy.PROTO, facts, {"search": [(0, "sweeper", "used")]}, small, 1, 60.0)


def real(folder, whole_run, metrics, run_):
    """main.py's whole sequence on Gunhed, on small sets of seeds from 300 on. The search runs with small limits, and the score then stands
    in for the readout: what the search finds isn't looked at here.

    What stays replaced, and why. The numbers in `SETS`, `LATER`, `LAST_AREA` and `LONG`, and the limits in what `protocol` returns: for time.
    What the search returns (it runs, on the real game): with these limits it finds nothing, and the steps after it need a readout.
    So the held-out change tests never write here: the score differs in every game, the stand-in never joins a fight, and each changed
    game is a plain replay. The reviewer of 3cea307 covered that gap with main.full on seeds 300 and up, with fewer games and a smaller
    search but the search's own readout: every changed game wrote to memory, and nothing failed.
    The folder of the user's recordings: theirs stay shut, so one made here is read in their place. `Limits` isn't used: check_store has it."""

    def small_search(store, machine, game, proto, recs, stage, log, later=False):
        _, report_ = search(store, machine, game, proto, recs, stage, lambda s: None, later)
        won = [pipeline.fight_of(store, machine, game, r, stage) for r in recs]
        v = game.score
        stand_in = [{"width": v.width, "order": v.order, "offset": v.offset, "down": False, "kill": 10**7, "core": True, "pays": None}]
        parts, report_["parts"] = learn(store, machine, game, proto, [{"rec": r, "fight": f} for r, f in zip(recs, won)], stand_in, lambda s: None)
        return parts, report_

    protocol = gunhed.protocol

    def small_protocol(fights):
        return dataclasses.replace(protocol(fights), cap=200, turret_tests=3, core_tests=1, core_frames=1, core_frames_later=1)

    def broken(*args, **kwargs):
        raise KeyError("on purpose")

    store, theirs = Store(os.path.join(folder, "real")), os.path.join(folder, "recordings")
    as_the_users(theirs)
    sets = {"search": (300, 303, ("sweeper",) * 2), "win": (310, 320, ("sweeper", "random")), "loss": (330, 340, ("random",) * 2)}
    with mock.patch.dict(gunhed.SETS, sets), mock.patch.multiple(extras, LATER=(("sweeper", 300),), LAST_AREA=2, LONG=6500), mock.patch.object(gunhed, "protocol", small_protocol), mock.patch.dict(os.environ, GUNHED_RECORDINGS=theirs), mock.patch.object(pipeline, "search", small_search), mock.patch.object(extras, "search", small_search):
        r, proto, own = whole_run(run_, store, lambda s: None)
        # Again from the store, with every step that is only reported broken.
        with mock.patch.multiple(extras, look=broken, leaving=broken, areas=broken, minis=broken):
            without, _, own_without = whole_run(run_, store, lambda s: None)
    need(without["outcome"] == r["outcome"] and without["measures"] == r["measures"] and len(without["failed"]) == 4, "a broken reported step changes the outcome: %s" % without["failed"])
    report.sections(without, gunhed.GUNHED, proto)
    need([s[0] for s in own_without] == [s[0] for s in own[:4]], "the sections without the reported steps")
    need(proto.at in ((1 / 6, 1 / 3), (1 / 3, 2 / 3)), "the changes at %s" % (proto.at,))
    need(metrics(r), "no metrics")
    need([f["rec"] for f in r["later"]["older"] if f["rec"].startswith("user/")] == ["user/made-here"], "the recording in the user's format wasn't read: %s" % r["later"]["left_out"])
    need(own[3][0] == "How Area 1's boss leaves" and "No ship was lost" not in "".join(own[3][1]), "no ship was lost")
    need(not r["failed"], "a reported step failed on the real game: %s" % r["failed"])
    need(r["n"]["states"] == 4 and r["n"]["windows"] and r["picture"]["fights"] and r["later"]["second"], "the real game's steps: %s" % r["n"])
    report.sections(r, gunhed.GUNHED, proto)
    line = "Gunhed itself, with small limits: %d games played, %d windows; every step of the full run ran, with a stand-in for what the search finds, so the held-out change tests wrote nothing." % (len(own[2][1]) - 4, r["n"]["windows"])
    print(line, flush=True)
    return line, own


def as_the_users(folder):
    """A recording in the harness's format, made here from a boss fight of seed 300, without the machine's own numbers or bits."""
    machine = gunhed.machine(gunhed.FOLDER)
    rec, _ = gunhed.play(machine, "sweeper", 300)[gunhed.BOSS]
    out = os.path.join(folder, "gunhed-made-here.gthrec")
    os.makedirs(out)
    start, masks = rec.start[: machine._size], rec.masks & gunhed.BUTTONS
    machine.load(start)
    checks = b""
    for n, mask in enumerate(masks, 1):
        machine.run(mask)
        if n % 60 == 0:
            checks += struct.pack("<QQ", n, 0) + ram_hash(machine.work())
    rows = np.zeros((len(masks), 3), np.uint8)
    rows[:, 0], rows[:, 1] = masks & 255, masks >> 8
    for name, data_ in (("start.state", start), ("inputs.bin", b"GTHINPUT" + rows.tobytes()), ("checks.bin", b"GTHCHECK" + struct.pack("<I", 0) + checks)):
        with open(os.path.join(out, name), "wb") as f:
            f.write(zstandard.compress(data_))
    meta = 'frames = %d\n[start]\nsha1 = "%s"\n[content]\nsha1 = "%s"\n[core.lock.artifacts]\nhere = "%s"\n' % (len(masks), hashlib.sha1(start).hexdigest(), gunhed.ROM_SHA1, gunhed.CORE_SHA256)
    for name, text in (("meta.toml", meta), ("game.toml", "")):
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            f.write(text)
