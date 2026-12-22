import numpy as np

import gunhed as g

KIND = "table"
WHAT = "the adapter tells a killed boss from one that left, whichever way the game shows it, also across a savestate, reads the score's decimal digits, and keeps mini-bosses apart"
BOSS, MINI, OTHER = (1, 134), (1, 45), (7, 99)


def ram(foe, phase, flags=3, points=0, ship=3, mode=0):
    m = np.zeros(g.SIZE, np.uint8)
    m[g.AREA], m[g.FOE] = foe
    m[g.PHASE], m[g.FLAGS], m[g.SHIP], m[g.MODE] = phase, flags, ship, mode
    m[g.SCORE : g.SCORE + 4] = np.frombuffer(bytes.fromhex("%08d" % points), np.uint8)
    return m


def course(foe, frames):
    return [ram(foe, *f) for f in frames]


KILLED = [(0,), (2,), (5, 3, 90), (5, 3, 110), (6, 3, 110), (7, 3, 50110), (8, 3, 50110), (0, 0, 50110)]
LEFT_HURT = [(5, 3, 90), (5, 67, 90), (6, 67, 90), (7, 67, 90), (8, 67, 90), (0, 0, 90)]
LEFT_UNSHOT = [(5, 3, 90), (5, 67, 100090), (5, 3, 100090), (6, 3, 100090), (7, 3, 150090), (8, 3, 150090), (0, 0, 150090)]
RESTART = [(5, 3, 90), (5, 3, 95), (0, 0, 95), (2, 3, 95), (5, 3, 95), (6, 3, 95), (7, 3, 50095)]
CASES = {
    # A foe, its frames, and at the end: bosses beaten, minis beaten, the score at every frame.
    "killed": (BOSS, KILLED, (1, 0), [0, 0, 90, 110, 110, 50110, 50110, 50110]),
    "left after damage": (BOSS, LEFT_HURT, (0, 0), [90] * 6),
    "left unshot": (BOSS, LEFT_UNSHOT, (0, 0), [90] * 6 + [150090]),
    "restarted, then killed": (BOSS, RESTART, (1, 0), [90, 95, 95, 95, 95, 95, 50095]),
    "a mini-boss killed": (MINI, KILLED, (0, 1), [0, 0, 90, 110, 110, 50110, 50110, 50110]),
    "a fight that isn't listed": (OTHER, KILLED, (0, 0), [0, 0, 90, 110, 110, 50110, 50110, 50110]),
}


def run(smoke):
    n = 0
    for name, (foe, frames, want, scores) in CASES.items():
        for cut in range(len(frames) + 1):  # a savestate at any frame changes nothing
            w = g.Watch()
            for i, mem in enumerate(course(foe, frames)):
                if i == cut:
                    w = g.Watch(w.kept())
                w.step(mem)
                full = np.concatenate([mem, np.frombuffer(w.extra(mem), np.uint8)])
                up = 5 <= frames[i][0] <= 8
                got = (g.GUNHED.boss.read(full), full[g.V_MINI], g.GUNHED.score.read(full))
                if got != (up and foe == BOSS, up and foe == MINI, scores[i]):
                    raise AssertionError("%s, frame %d: boss, mini-boss and score read %s" % (name, i, got))
                n += 1
            if (w.bosses, w.minis) != want:
                raise AssertionError("%s: beaten %s, not %s" % (name, (w.bosses, w.minis), want))
    # A second area's boss counts from one, also after a first that left.
    w = g.Watch()
    for mem in course(BOSS, LEFT_HURT) + course((2, 164), KILLED[:4]):
        w.step(mem)
    if w.bosses != 1:
        raise AssertionError("the second boss is number %d" % w.bosses)
    for mem in course((2, 164), KILLED[4:]):
        w.step(mem)
    if w.bosses != 2:
        raise AssertionError("a boss killed after one that left doesn't count: %d" % w.bosses)
    for ship, mode, plays, ships in ((3, 0, 1, 1), (0, 0, 0, 1), (3, 0x40, 0, 0), (0, 0x40, 0, 0)):
        mem = ram(BOSS, 5, ship=ship, mode=mode)
        full = np.concatenate([mem, np.frombuffer(g.Watch().extra(mem), np.uint8)])
        if (g.GUNHED.ship.read(full), g.GUNHED.lives.read(full)) != (plays, ships):
            raise AssertionError("ship %d, mode %d: %s" % (ship, mode, (g.GUNHED.ship.read(full), g.GUNHED.lives.read(full))))
    full = np.arange(g.SIZE + g.EXTRA.size, dtype=np.uint32).astype(np.uint8)
    if any(len(v.all(full)) != v.count(g.SIZE) for v in g.GUNHED.views):
        raise AssertionError("the adapter's own numbers are searched")
    return "%d frames in %d courses" % (n, len(CASES))
