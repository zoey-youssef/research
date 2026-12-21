import tempfile

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from bosshealth.memory import View
from bosshealth.search import gaps, search
from bosshealth.store import Store
from bosshealth.toy import GAME, PROTO, Boss, ToyMachine, recordings

KIND = "Hypothesis"
WHAT = "on a made-up game the search keeps exactly the real health numbers, tells core from turret, and keeps nothing when there are none: in every width, byte order and direction, filled in late, in 13 parts, and with an address that moves"
VIEWS = (View(1, "", 1), View(2, "le", 1), View(2, "be", 1), View(4, "be", 1), View(4, "be-swap16", 1))


def low(offset, view):
    """Where a number's low byte is: a small health in a wide number is also a byte."""
    return offset + view.bytes_[-1]


def find(boss, wins=3, **k):
    with tempfile.TemporaryDirectory() as d:
        return search(Store(d), ToyMachine((boss,)), GAME, PROTO, recordings((boss,), wins, 1, **k)[:wins], 0, PROTO.core_frames, log=lambda s: None)


def expect(boss, wins=3):
    got, report = find(boss, wins)
    real = {**{low(o, boss.view): True for o in boss.offsets}, **{low(o, boss.view): False for o in boss.turrets}}
    have = {low(p["offset"], View(p["width"], p["order"], 1)): p["core"] for p in got}
    if have != real or len(got) != len(real):
        raise AssertionError("%s: found %s, not %s; %s" % (boss, have, real, [p["untested"] for p in report["passes"]]))
    for p in got:
        core = p["core"]
        if p["down"] == (core and boss.counts) or p["start"] != (boss.health if core else boss.turret_health) or p["hit"] != 1:
            raise AssertionError("%s: read as %s" % (boss, p))


def run(smoke):
    seen = []

    @settings(max_examples=4 if smoke else 15, deadline=None, derandomize=True, database=None, suppress_health_check=list(HealthCheck))
    @given(st.sampled_from(VIEWS), st.sampled_from((0, 1, 3)), st.booleans(), st.integers(0x30, 0x40), st.sampled_from((60, 270)), st.sampled_from((0, 60, 110, 160)))
    def one(view, parts, counts, base, health, filled):
        if parts == 3 or view.width == 1:
            health = 60
        expect(Boss(view, tuple(2 * base + 12 * i for i in range(parts)), health, counts, filled))
        seen.append(parts)

    # The cases every run must include, whatever Hypothesis draws. 110 frames: after the first savestate of every fight.
    f = one.hypothesis.inner_test
    for case in ((VIEWS[1], 1, False, 0x30, 270, 0), (VIEWS[2], 3, False, 0x31, 60, 0), (VIEWS[0], 1, True, 0x33, 60, 110), (VIEWS[1], 1, False, 0x30, 60, 160), (VIEWS[4], 0, False, 0x30, 60, 0)):
        f(*case)
    one()

    many = tuple(0x70 + 8 * i for i in range(12))
    expect(Boss(VIEWS[1], (0x60,), 230, turrets=many, turret_health=8), 5)
    parts = [{"offset": o} for o in many if o != many[5]] + [{"offset": 0x33}]
    if gaps(parts) != {"spacing": 8, "missing": [many[5]]}:
        raise AssertionError("the gap in a table of parts: %s" % gaps(parts))

    got, report = find(Boss(VIEWS[1], (0x60,), 60), 5, moves=True)
    if got or len({o for _, o in report["moves"]}) < 3:
        raise AssertionError("a health at another address in every game: found %s, moves %s" % (got, report["moves"]))
    return "%d games, %d of them with no health number; one with 13 parts; one whose health moves, reported as such" % (len(seen) + 2, seen.count(0))
