"""The smoke: every step on the made-up game, and, where the ROM is, half a minute of a real fight through the steps that touch the emulator."""

import dataclasses
import json
import os

import gunbird
from bosshealth import picture, pipeline, report, toy
from bosshealth.measures import changes, follow, without_shots
from bosshealth.measures import windows as measure_windows
from bosshealth.memory import View
from bosshealth.recordings import read
from bosshealth.settings import Protocol
from bosshealth.search import candidates, collect, fight_of, frames, learn, test_all
from bosshealth.store import LimitReached, Store

BARS = dataclasses.replace(gunbird.BARS, kills_sooner=3, wins_emptied=2)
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


def run(folder):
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

    notes = ["A smoke on a made-up game: these numbers say nothing about Gunbird."]
    if gunbird.missing():
        notes.append("Without the real game: %s not on this machine." % ", ".join(gunbird.missing()))
    else:
        notes.append(real(folder))
    d = gunbird.data() if not gunbird.missing() else None
    if d:
        for name in (*d.agents, *d.older):
            d.load(name)
        notes.append("%d agent and %d older recordings read." % (len(d.agents), len(d.older)))
    return r, p, toy.GAME, toy.PROTO, notes


def real(folder):
    """The pieces that touch the emulator, on the start of one search recording: a minute of its fight, so not won."""
    game, proto = gunbird.GUNBIRD, dataclasses.replace(Protocol(), cap=300, core_frames=1)
    m, store = gunbird.machine(gunbird.FOLDER), Store(os.path.join(folder, "real"))
    whole = read(gunbird.by_number()[gunbird.SEARCH[0]], gunbird.SEARCH[0])
    rec = dataclasses.replace(whole, masks=whole.masks[: 2325 + frames(game, 30)])
    fight = fight_of(store, m, game, rec, 0)
    need(fight and fight["entrance"] == 2325 and not fight["won"], "the first boss's fight: %s" % fight)
    # Won as far as `collect` can tell: only the search's own steps look at it.
    store.json("fights/" + rec.key, None)
    with open(os.path.join(store.folder, "fights", rec.key + ".json"), "w", encoding="utf-8") as f:
        json.dump([{**fight, "won": True}], f)
    loose = dataclasses.replace(proto, min_windows=1, min_fights=1, turret_tests=20, test_passes=1)
    fights = collect(store, m, game, loose, [rec], 0, False)
    fit, windows = candidates(game, loose, fights, False)
    _, tried, *_ = test_all(store, m, game, loose, fights, fit, loose.turret_frames, loose.core_frames)
    # The score stands in for a part, whatever the tests said: these steps must run to their end.
    v = game.score
    stand_in = [{"width": v.width, "order": v.order, "offset": v.offset, "down": False, "kill": 10**6, "core": True, "pays": None}]
    learned, _ = learn(store, m, game, loose, fights, stand_in, lambda s: None)
    f = follow(store, m, game, loose, rec, learned, "real")[0]
    changes(store, m, game, loose, rec, f, learned, "real")
    measure_windows(store, m, game, loose, rec, f, learned, "real")
    without_shots(store, m, game, loose, rec, f, learned, "real")
    rows = picture.of_fight(store, m, game, rec, {**fight, "last": fight["entrance"] + 200})
    line = "The real game, 30 s of one fight: %d windows, %d numbers fit, %d tested; every step on the emulator ran (%d frames of picture)." % (windows, len(fit), len(tried), len(rows))
    print(line, flush=True)
    return line
