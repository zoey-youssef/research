"""The smoke: every step on the made-up game, and, where the ROM is, two real windows and one changed game."""

import dataclasses
import json
import os

import gunbird
from bosshealth import pipeline, report, toy
from bosshealth.change import Script, frames_to_clear
from bosshealth.fights import quiet, window_all
from bosshealth.measures import cut
from bosshealth.memory import View
from bosshealth.recordings import read
from bosshealth.settings import Bars, Protocol
from bosshealth.store import Store

BARS = Bars(kills_sooner=3, wins_emptied=2)
"""Two held-out wins give 4 states."""
FIRST = toy.Boss(View(2, "le", 2), (0x60,), 60)
SECOND = toy.Boss(View(2, "be", 2), (0x90,), 60)
NO_NUMBER = toy.Boss(View(1, "", 1), ())


def data(bosses, wins, stages):
    recs = {r.id: r for r in toy.recordings(bosses, wins, stages)}
    # One that no longer replays: RAM differs at its first check.
    recs["broken"] = dataclasses.replace(recs["loss0"], id="broken", checks={60: b"otherram"}, start=recs["loss1"].start)
    names = [n for n in recs if n.startswith("win")]
    two = {"second_search": tuple(names[:2]), "second_test": tuple(names[2:4]), "older": tuple(names[:1])} if stages > 1 else {}
    return pipeline.Data(recs.__getitem__, tuple(names[:3]), tuple(names[3:5]), ("loss0", "loss1", "loss2"), agents=("loss0", "loss1", "loss0", "broken"), **two)


def need(ok, what):
    if not ok:
        raise AssertionError("smoke: " + what)


def run(folder):
    print("the made-up game with a health number, stopped and resumed", flush=True)
    bosses = (FIRST, SECOND)
    d = data(bosses, 5, 2)
    stops, stop_after = 0, 7
    while True:
        # Each round is a new process's view: nothing but the store carries over.
        try:
            r = pipeline.run(Store(os.path.join(folder, "found"), stop_after=stop_after), toy.ToyMachine(bosses), toy.GAME, toy.PROTO, BARS, d, print if not stops else lambda s: None)
            break
        except InterruptedError:
            stops, stop_after = stops + 1, stop_after * 3
    straight = pipeline.run(Store(os.path.join(folder, "straight")), toy.ToyMachine(bosses), toy.GAME, toy.PROTO, BARS, d, lambda s: None)
    need(stops >= 2, "the run was never stopped")
    need(json.dumps(r, sort_keys=True) == json.dumps(straight, sort_keys=True), "a resumed run gives another result than one in one go")
    need(r["outcome"] == "found", "the made-up health wasn't found: %s" % r["measures"])
    need(r["n"]["dropped"] > 0, "no window was dropped")
    need(any(c.get("one_without_shots") == toy.PROTO.cap for c in r["held"]["changes"]), "no game ran into its frame cap")
    need(r["later"]["parts"] and r["later"]["measures"]["kills_sooner"] > 0, "the second boss's own health wasn't found")
    need(len(r["agents"]["left_out"]) == 2 and r["agents"]["fights"], "the agents' games")

    print("the made-up game without a health number: the picture test", flush=True)
    d = data((NO_NUMBER,), 5, 1)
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
    game, proto = gunbird.GUNBIRD, Protocol()
    m, store = gunbird.machine(gunbird.FOLDER), Store(os.path.join(folder, "real"))
    rec = read(gunbird.by_number()[gunbird.SEARCH[0]], gunbird.SEARCH[0])
    at = [2325 + round(s * game.fps) for s in (40, 60)]
    cut(store, m, game, rec, at)
    length, skip = round(proto.window_s * game.fps), round(proto.skip_s * game.fps)
    fell = 0
    for f in at:
        state, masks = store.state("%s-%d" % (rec.key, f)), rec.masks[f : f + length]
        got = [window_all(m, game, state, arm, skip) for arm in (masks, quiet(game, masks))]
        fell += sum(int((a & ~b).sum()) for a, b in zip(got[0][0], got[1][0])) if None not in got else 0
    # The score stands in for a health: the changed game must run to its end or its cap.
    v = game.score
    write = (v.offset, View(v.width, v.order, 1).encode(1000))
    fight = {"entrance": 2325, "end": len(rec.masks)}
    n = frames_to_clear(m, game, state, [write], Script(game, rec, fight, at[1]), 1500)
    line = "The real game: %d numbers fall only with shots in two windows; one changed game ran %d frames." % (fell, n)
    print(line, flush=True)
    return line
