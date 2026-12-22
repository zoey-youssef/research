import tempfile
from dataclasses import replace

import numpy as np

from bosshealth.fights import replay
from bosshealth.measures import changes, follow, sooner, without_shots
from bosshealth.memory import Var, View
from bosshealth.readout import DESTROYED, FIGHTING, GONE, WAITING, Tracker
from bosshealth.search import search
from bosshealth.store import Store
from bosshealth.toy import GAME, PROTO, Boss, ToyMachine, recordings

KIND = "table"
WHAT = "a part that leaves is never damage and a hit always is: on the made-up game the damage counted equals what the hits took, with turrets that roll away with any health left, hits of any size and a misleading byte beside the core, and with a boss that flies off itself; and each state change of a part"
TURRET = {"width": 1, "order": "", "offset": 0, "down": True, "kill": 0, "start": 20, "hit": 4, "marker": {"offset": 1, "value": 7}, "pays": {"points": 50, "within": 1}, "core": False}
CORE = {**TURRET, "core": True}  # it falls by 5 where that says "large"
UNPAID = {**TURRET, "pays": None}
COURSES = {
    # A part, (health, marker, score) a frame, and (state, damage, share left, left low, large falls) at the end.
    "not there yet": (TURRET, [(0, 0, 0), (3, 0, 0)], (WAITING, 0, 1.0, 0, 0)),
    "hit": (TURRET, [(20, 7, 0), (16, 7, 1), (15, 7, 2)], (FIGHTING, 5, 0.75, 0, 0)),
    "destroyed": (TURRET, [(20, 7, 0), (16, 7, 0), (12, 7, 0), (8, 7, 0), (4, 7, 0), (0, 0, 50)], (DESTROYED, 20, 0.0, 0, 0)),
    "destroyed, paid a frame later": (TURRET, [(20, 7, 0), (4, 7, 0), (0, 0, 1), (0, 0, 51)], (DESTROYED, 20, 0.0, 0, 1)),
    "destroyed by one big hit": (TURRET, [(20, 7, 0), (0, 0, 60)], (DESTROYED, 20, 0.0, 0, 1)),
    "emptied by the game": (TURRET, [(20, 7, 0), (17, 7, 0), (0, 7, 0), (0, 7, 0)], (GONE, 3, 0.0, 0, 0)),
    "emptied by the game with little left": (TURRET, [(20, 7, 0), (16, 7, 0), (12, 7, 0), (8, 7, 0), (4, 7, 0), (0, 7, 10), (0, 7, 20)], (GONE, 16, 0.0, 1, 0)),
    "left with its number standing": (TURRET, [(20, 7, 0), (17, 7, 0), (17, 0, 0)], (GONE, 3, 0.0, 0, 0)),
    "left, and its record reused": (TURRET, [(20, 7, 0), (17, 7, 0), (12, 0, 0), (9, 7, 0), (8, 7, 0)], (GONE, 3, 0.0, 0, 0)),
    "marker set late": (TURRET, [(20, 0, 0), (20, 7, 0), (18, 7, 0)], (FIGHTING, 2, 0.9, 0, 0)),
    "filled up again": (TURRET, [(20, 7, 0), (16, 7, 0), (20, 7, 0), (18, 7, 0)], (FIGHTING, 6, 0.75, 0, 0)),
    "comes back": (TURRET, [(20, 7, 0), (0, 0, 0), (0, 0, 0), (20, 7, 0), (19, 7, 0)], (FIGHTING, 1, 0.95, 0, 0)),
    "a bomb on the core": (CORE, [(20, 7, 0), (8, 7, 0), (6, 7, 0)], (FIGHTING, 14, 0.3, 0, 1)),
    "a bomb kills the core": (CORE, [(20, 7, 0), (18, 7, 0), (0, 0, 50)], (DESTROYED, 20, 0.0, 0, 1)),
    "the core flies off, emptied": (CORE, [(20, 7, 0), (15, 7, 0), (0, 0, 0), (0, 0, 0)], (GONE, 5, 0.75, 0, 1)),
    "the core flies off with little left": (CORE, [(20, 7, 0), (4, 7, 0), (0, 0, 0), (0, 0, 10)], (GONE, 16, 0.2, 1, 1)),
    "the core flies off, its number standing": (CORE, [(20, 7, 0), (15, 7, 0), (15, 0, 0), (15, 0, 0), (0, 0, 60)], (GONE, 5, 0.75, 0, 1)),
    "a byte that isn't about leaving": (CORE, [(20, 7, 0), (18, 7, 0), (18, 1, 0), (18, 1, 0), (15, 1, 0), (5, 1, 0), (0, 1, 50)], (DESTROYED, 20, 0.0, 0, 2)),
    "it changes with a hit": (CORE, [(20, 7, 0), (18, 7, 0), (16, 1, 0), (15, 1, 0)], (FIGHTING, 5, 0.75, 0, 0)),
    "it changes and comes back": (CORE, [(20, 7, 0), (18, 1, 0), (18, 7, 0), (17, 1, 0)], (FIGHTING, 3, 0.85, 0, 0)),
    "points not known, usual hit": (UNPAID, [(20, 7, 0), (16, 7, 0), (12, 7, 0), (8, 7, 0), (4, 7, 0), (0, 7, 0)], (DESTROYED, 20, 0.0, 0, 0)),
    "points not known, emptied": (UNPAID, [(20, 7, 0), (0, 7, 0)], (GONE, 0, 1.0, 0, 0)),
}
CORE_AT, SIDE = 0x60, (0x70, 0x78, 0x80)


def fights(boss, n, **k):
    """The parts found in the first 4 of ``n`` games, and each game followed."""
    recs = recordings((boss,), n, 1, **k)[:n]
    d = tempfile.TemporaryDirectory()
    s, m = Store(d.name), ToyMachine((boss,))
    parts, report = search(s, m, GAME, PROTO, recs[:4], 0, log=lambda s: None)
    kinds = {p["offset"]: p["core"] for p in parts}
    if kinds != {CORE_AT: True, **dict.fromkeys(boss.turrets, False)}:
        raise AssertionError("%s: found %s" % (boss, parts))
    return d, s, m, recs, parts, report


def followed(boss, s, m, rec, parts, tag="first"):
    """The fight, once the damage counted is what the hits took."""
    f = follow(s, m, GAME, PROTO, rec, parts, tag)[0]
    for _ in replay(m, rec, f["end"]):
        pass
    total = boss.health + len(boss.turrets) * boss.turret_health
    if round(f["damage"] * total) != m.v["dealt"]:
        raise AssertionError("%s, %s: %.1f damage counted, %d dealt" % (boss, rec.id, f["damage"] * total, m.v["dealt"]))
    return f


def run(smoke):
    for name, (part, course, want) in COURSES.items():
        t = Tracker([part], Var(2))
        for frame in course:
            t.update(np.array(frame, np.uint8))
        a = t.at[0]
        got = (a["state"], a["damage"], round(t.left(), 6), sum(d["low"] for d in t.departures()), t.large())
        if got != want:
            raise AssertionError("%s: %s, not %s" % (name, got, want))

    # Set to 1 while a misleading byte says that it left: the change is no damage, the hits before and after are.
    t = Tracker([CORE], Var(2))
    for frame in ((20, 7, 0), (18, 7, 0), (16, 1, 0)):
        t.update(np.array(frame, np.uint8))
    if t.writes("less") != [(0, bytes([15]))]:
        raise AssertionError("a part that may still be there isn't changed")
    t.update(np.array((14, 1, 0), np.uint8))
    if (t.at[0]["state"], t.at[0]["damage"]) != (FIGHTING, 5):
        raise AssertionError("changed while its marker was off: %s" % t.at[0])

    word = View(2, "le", 1)
    left = down = low = 0
    plain = Boss(word, (CORE_AT,), 96, turrets=SIDE, leave_at=440)
    soaks = Boss(word, (CORE_AT,), 96, turrets=SIDE[:1], turret_health=60, leave_at=300, soak=True)  # it passes the core test too
    for boss in (plain, replace(plain, clears=False), soaks):
        d, s, m, recs, parts, _ = fights(boss, 5)
        for rec in recs:
            f = followed(boss, s, m, rec, parts)
            left += f["states"][GONE]
            down += f["end"] - f["last"] > 16  # the last hits land after that
            q = without_shots(s, m, GAME, PROTO, rec, f, parts, "first")
            if q["hurt"] or {d["frame"] for d in q["departures"]} != {boss.leave_at} or {d["part"] for d in q["departures"]} != set(boss.turrets) or q[FIGHTING] != 1:
                raise AssertionError("%s, without shots: %s" % (boss, q))
        if boss is plain:
            # Whatever a turret has left when it goes, down to a single hit, only the hits count.
            for at in range(400, 640, 10):
                other = replace(plain, leave_at=at)
                f = followed(other, s, ToyMachine((other,)), recordings((other,), 1, 1)[0], parts, "at%d" % at)
                low += sum(d["low"] for d in f["departures"])
        d.cleanup()
    if not (left and down and low):
        raise AssertionError("the made-up fights don't test it: %d turrets left, %d bosses beaten with the ship down, %d turrets left with one hit's health" % (left, down, low))

    # Hits of 1 and 2; one search win ends with a bigger one, and a held-out fight has two, never seen before. The byte beside
    # the core changes late, as a phase number would, and qualifies until shots fired after it still hit.
    boss = Boss(word, (CORE_AT,), 150, sizes=(1, 1, 2), phase_at=790)
    big = {0: {n: 5 for n in range(110, 120)}, 4: {20: 9, 60: 14}}
    d, s, m, recs, parts, report = fights(boss, 5, big=big)
    tests = report["parts"][0]["marker_tests"]
    if parts[0]["hit"] >= 9 or parts[0]["marker"] or not any(t["offset"] == CORE_AT + 2 for t in tests):
        raise AssertionError("the core reads as %s, after trying %s" % (parts[0], tests))
    # The same with that byte as marker all the same: the next hit says that the core never left.
    fooled = [{**parts[0], "marker": {"offset": CORE_AT + 2, "value": 5}}]
    early = replace(boss, phase_at=100)
    for b, ps, tag in ((boss, parts, "first"), (early, fooled, "fooled")):
        m = ToyMachine((b,))
        rec = recs[4] if b is boss else recordings((b,), 5, 1, big=big)[4]
        f = followed(b, s, m, rec, ps, tag)
        rows = changes(s, m, GAME, PROTO, rec, f, ps, tag)
        if f["large"] < 2 or f["left_last"] or sooner(rows, PROTO) != 2 or f["departures"]:
            raise AssertionError("%s: big hits on the core: %s, %s" % (tag, {k: v for k, v in f.items() if k != "at"}, rows))
    q = without_shots(s, m, GAME, PROTO, recs[4], follow(s, m, GAME, PROTO, recs[4], parts, "first")[0], parts, "first")
    if q["hurt"] or q["departures"]:
        raise AssertionError("a core that stays: %s" % q)
    d.cleanup()

    # No shot hits it before the byte changes, so that none does after shows nothing: no marker.
    d, *_, parts, report = fights(Boss(word, (CORE_AT,), 150, sizes=(1, 1, 2), phase_at=1200, hard_at=1000), 5)
    if parts[0]["marker"] or not report["parts"][0]["marker_tests"]:
        raise AssertionError("a byte that no shot tested is the marker: %s" % parts[0])
    d.cleanup()

    # The boss itself flies off when it isn't beaten, its number emptied or left standing, after an unrelated byte has changed.
    flown = 0
    for clears in (True, False):
        boss = Boss(word, (CORE_AT,), 150, sizes=(1, 1, 2), phase_at=900, flies_at=1100, clears=clears)
        d, s, m, recs, parts, report = fights(boss, 5, big=big)
        if (parts[0]["marker"] or {"offset": None})["offset"] != (None if clears else boss.marker(CORE_AT)):
            raise AssertionError("clears=%s: the core reads as %s, %s" % (clears, parts[0], report["parts"]))
        f = followed(boss, s, m, recs[4], parts)
        q = without_shots(s, m, GAME, PROTO, recs[4], f, parts, "first")
        if f["departures"] or f["large"] < 2 or q["hurt"] or [(g["part"], g["frame"], g["left"]) for g in q["departures"]] != [(CORE_AT, boss.flies_at, boss.health)]:
            raise AssertionError("clears=%s, the boss flies off: %s, %s" % (clears, {k: v for k, v in f.items() if k != "at"}, q))
        # Shot at but not beaten: what was hit counts, the rest still stands as left.
        for at in range(60, 480, 60):
            other = replace(boss, flies_at=at)
            f = followed(other, s, ToyMachine((other,)), recordings((other,), 1, 1)[0], parts, "flies%d" % at)
            if len(f["departures"]) != 1 or f["departures"][0]["frame"] != at or round(f["left_end"] * boss.health) != f["departures"][0]["left"]:
                raise AssertionError("clears=%s, it flies off at %d: %s" % (clears, at, {k: v for k, v in f.items() if k != "at"}))
            flown += 1
        d.cleanup()
    return "%d courses; 15 fights in which %d turrets left, 24 more in which %d left with one hit's health, 15 without shots; hits never seen before, with a misleading byte as marker too; the boss flying off in 2 fights without shots and %d with" % (len(COURSES), left, low, flown)
