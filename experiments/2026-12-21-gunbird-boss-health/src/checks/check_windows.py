import numpy as np

import gunbird
from bosshealth import recordings
from bosshealth.fights import quiet, replay
from bosshealth.settings import Protocol

KIND = "replay"
WHAT = "on the real game: both arms start from equal memory, a state and its inputs always give the same memory, what is written to a savestate reads back, and the arms differ once shots are removed"


def run(smoke):
    if gunbird.missing():
        if not smoke:
            raise RuntimeError("not on this machine: %s" % ", ".join(gunbird.missing()))
        return "not run: no ROM here (%s)" % ", ".join(gunbird.missing())
    game, proto = gunbird.GUNBIRD, Protocol()
    m = gunbird.machine(gunbird.FOLDER)
    rec = recordings.read(gunbird.by_number()[gunbird.SEARCH[0]])
    length = round(proto.window_s * game.fps)
    # 2,325 is where the boss enters (plan.md, P5).
    at = [2325 + round(s * game.fps) for s in ((20, 60) if smoke else (10, 20, 30, 40, 50, 60, 70, 80))]
    states, live = {}, {}
    for f, mem in replay(m, rec, at[-1] + length):
        for a in at:
            if a < f <= a + length:
                live[a, f - a] = mem.tobytes()
        if f in at:
            states[f] = m.save(), mem.tobytes()
    apart = 0
    for a, (state, mem) in states.items():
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
        # A change must land where it is asked and nowhere else.
        o = game.lives.offset
        m.poke(state, [(o, b"\x02")])
        now = m.ram()
        if now[o] != 2 or np.flatnonzero(now != np.frombuffer(mem, np.uint8)).tolist() not in ([o], []):
            raise AssertionError("writing lives into the state at %d didn't change just that byte" % a)
    return "%d states; %d of them go on differently from the recording after a load (P3: counted, and still used)" % (len(at), apart)
