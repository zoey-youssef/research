import tempfile

import numpy as np

from bosshealth.fights import replay
from bosshealth.measures import follow, without_shots
from bosshealth.memory import View
from bosshealth.readout import DESTROYED, FIGHTING, GONE, WAITING, Tracker
from bosshealth.search import search
from bosshealth.store import Store
from bosshealth.toy import GAME, PROTO, Boss, ToyMachine, recordings

KIND = "table"
WHAT = "a part that leaves is never damage: turrets that roll away, their number emptied or left standing, on the made-up game (damage equals the hits that landed), and each state change of a part"
PART = {"width": 1, "order": "", "offset": 0, "down": True, "kill": 0, "start": 20, "hit": 4, "marker": {"offset": 1, "value": 7}, "core": True}
COURSES = {
    # (health, marker) a frame: (state, damage, share left) at the end.
    "not there yet": ([(0, 0), (3, 0)], (WAITING, 0, 1.0)),
    "hit": ([(20, 7), (16, 7), (15, 7)], (FIGHTING, 5, 0.75)),
    "destroyed": ([(20, 7)] + [(20 - 4 * i, 7) for i in range(1, 5)] + [(0, 0)], (DESTROYED, 20, 0.0)),
    "emptied by the game": ([(20, 7), (17, 7), (0, 7)], (GONE, 3, 0.0)),
    "left with its number standing": ([(20, 7), (17, 7), (17, 0)], (GONE, 3, 0.0)),
    "left, and its record reused": ([(20, 7), (17, 0), (9, 7), (8, 7)], (GONE, 3, 0.0)),
    "marker set late": ([(20, 0), (20, 7), (18, 7)], (FIGHTING, 2, 0.9)),
    "filled up again": ([(20, 7), (16, 7), (20, 7), (18, 7)], (FIGHTING, 6, 0.75)),
    "comes back": ([(20, 7), (0, 0), (20, 7), (19, 7)], (FIGHTING, 1, 0.95)),
}


def run(smoke):
    for name, (course, want) in COURSES.items():
        t = Tracker([PART])
        for frame in course:
            t.update(np.array(frame, np.uint8))
        got = (t.at[0]["state"], t.at[0]["damage"], round(t.left(), 6))
        if got != want:
            raise AssertionError("%s: %s, not %s" % (name, got, want))

    left, down = 0, 0
    for clears, soak in ((True, False), (False, False), (True, True)):
        # The last turret is still alive when they roll away. One that soaks up shots passes the core test too.
        turrets, most, leave = ((0x70,), 60, 300) if soak else ((0x70, 0x78, 0x80), 12, 440)
        boss = Boss(View(2, "le", 1), (0x60,), 96, turrets=turrets, turret_health=most, leave_at=leave, clears=clears, soak=soak)
        recs = recordings((boss,), 5, 1)
        with tempfile.TemporaryDirectory() as d:
            s, m = Store(d), ToyMachine((boss,))
            parts, _ = search(s, m, GAME, PROTO, recs[:4], 0, PROTO.core_frames, log=lambda s: None)
            kinds = {p["offset"]: p["core"] for p in parts}
            if kinds != {0x60: True, **dict.fromkeys(turrets, False)}:
                raise AssertionError("clears=%s, soak=%s: found %s" % (clears, soak, parts))
            for rec in recs[:5]:
                f = follow(s, m, GAME, PROTO, rec, parts, "first")[0]
                for n, _ in replay(m, rec, f["end"]):
                    pass
                hits, total = m.v["dealt"], boss.health + len(turrets) * most
                if round(f["damage"] * total) != hits:
                    raise AssertionError("clears=%s, %s: %.1f damage counted, %d hits landed" % (clears, rec.id, f["damage"] * total, hits))
                left += f["states"][GONE]
                down += f["end"] - f["last"] > 16  # the last hits land after that
                q = without_shots(s, m, GAME, PROTO, rec, f, parts, "first")
                if q["damage"] or q[GONE] != len(turrets) or q[FIGHTING] != 1:
                    raise AssertionError("clears=%s, without shots: %s" % (clears, q))
    if not left or not down:
        raise AssertionError("the made-up fights don't test it: %d turrets left, %d bosses beaten with the ship down" % (left, down))
    return "%d courses; 15 fights with shots, in which %d turrets left, and 15 without, in which all 35 did" % (len(COURSES), left)
