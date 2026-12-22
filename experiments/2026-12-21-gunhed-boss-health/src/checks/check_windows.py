import numpy as np

import extras
import gunhed as g
from bosshealth.fights import quiet, replay
from bosshealth.settings import Protocol

KIND = "replay"
WHAT = "on the real game: the savestate holds the work RAM, both arms start from equal memory, a state and its inputs always give the same memory, a written value reads back alone, the arms differ once shots are removed, a boss that left isn't beaten, also from a savestate, a lost ship is seen and ends the fight, and the invincible ship survives what kills it otherwise"
SEED = 300
"""Not in any set."""


def run(smoke):
    if g.missing():
        if not smoke:
            raise RuntimeError("not on this machine: %s" % ", ".join(g.missing()))
        return "not run: no ROM here (%s)" % ", ".join(g.missing())
    game, proto = g.GUNHED, Protocol()
    m = g.machine(g.FOLDER)
    rec, facts = g.play(m, "sweeper", SEED)[g.BOSS]
    if facts["result"] != "killed":
        raise AssertionError("seed %d: %s" % (SEED, facts))
    length = round(proto.window_s * game.fps)
    entrance = facts["fight"] - facts["approach"]
    at = [entrance + round(s * game.fps) for s in ((2, 12) if smoke else (0, 2, 5, 8, 12, 15, 20, 25))]
    states, live = {}, {}
    for f, mem in replay(m, rec, at[-1] + length):
        for a in at:
            if a < f <= a + length:
                live[a, f - a] = mem.tobytes()
        if f in at:
            states[f] = m.save(), mem.tobytes()
    apart = 0
    for a, (state, mem) in states.items():
        if state.count(mem[: g.SIZE]) != 1:
            raise AssertionError("the savestate at %d doesn't hold the work RAM exactly once" % a)
        masks = rec.masks[a : a + length]
        courses = []
        for arm in (masks, masks, quiet(game, masks)):
            m.load(state)
            if m.ram().tobytes() != mem:
                raise AssertionError("memory after loading the state at %d differs from memory when it was saved" % a)
            course = []
            for k in arm:
                m.run(k)
                course.append(m.ram().tobytes())
            courses.append(course)
        if courses[0] != courses[1]:
            raise AssertionError("two plays of the state at %d with the same inputs differ" % a)
        if courses[0] == courses[2]:
            raise AssertionError("removing the shots at %d changed nothing" % a)
        apart += any(c != live[a, i] for i, c in enumerate(courses[0], 1))
        o = g.BOMBS
        m.poke(state, [(o, b"\x02")])
        now = m.ram()
        if now[o] != 2 or np.flatnonzero(now != np.frombuffer(mem, np.uint8)).tolist() not in ([o], []):
            raise AssertionError("writing the bombs into the state at %d didn't change just that byte" % a)
    # A boss that leaves stays one that left in a savestate made while it does.
    m.load(rec.start)
    while not m.watch.left:
        m.run(g.HOLD)
    state, want = m.save(), m.ram().tobytes()
    m.load(rec.start)
    m.load(state)
    if m.ram().tobytes() != want or not m.watch.left:
        raise AssertionError("the savestate forgets that the boss leaves")
    while m.work()[g.PHASE]:
        m.run(g.HOLD)
    if m.watch.bosses:
        raise AssertionError("a boss that left counts as beaten")
    # The same random play, invincible and not.
    ends = []
    for how in ({}, {"mortal_after": 0}):
        got = g.play(m, "random", 310, **how).get(g.BOSS)
        ends.append(got and got[1]["result"])
    if ends[1] == "lost" and len(got[0].masks) != got[1]["end"] - got[1]["approach"] - 300:
        raise AssertionError("a lost fight isn't cut 300 frames before GAME OVER: %d frames, %s" % (len(got[0].masks), got[1]))
    lost = extras.ship_lost(m, rec, g.wanderer(0))
    if not lost["fight_ends"] or not lost["hit"] or not 1 < lost["hit"] < lost["fight_ends"] or lost["lives"] != 4:
        raise AssertionError("a lost ship, with others left, should send the game back to a checkpoint: %s" % lost)
    if ends[1] != "lost" or ends[0] not in ("killed", "left"):
        raise AssertionError("seed 310 invincible and not: %s" % ends)
    return "%d states; %d of them go on differently from the game after a load (counted, and still used)" % (len(at), apart)
