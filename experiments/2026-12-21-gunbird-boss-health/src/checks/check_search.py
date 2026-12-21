import shutil
import tempfile

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from bosshealth.memory import View
from bosshealth.search import Moves, search
from bosshealth.store import Store
from bosshealth.toy import GAME, PROTO, Boss, ToyMachine, recordings

KIND = "Hypothesis"
WHAT = "on a made-up game the search and the change test keep exactly the real health numbers, in every width, byte order and direction, and nothing when there are none"
VIEWS = (View(1, "", 1), View(2, "le", 1), View(2, "be", 1), View(4, "be", 1), View(4, "be-swap16", 1))


def covers(part, boss, offset):
    """Whether a found number holds the low byte of the real one (a small health in a wide number is also a byte)."""
    low = offset + boss.view.bytes_[-1]
    v = View(part["width"], part["order"], 1)
    return part["offset"] + v.bytes_[-1] == low


def run(smoke):
    seen = []

    @settings(max_examples=4 if smoke else 15, deadline=None, derandomize=True, database=None, suppress_health_check=list(HealthCheck))
    @given(st.sampled_from(VIEWS), st.sampled_from((0, 1, 3)), st.booleans(), st.integers(0x30, 0x40), st.sampled_from((60, 270)))
    def one(view, parts, counts, base, health):
        if parts == 3 or view.width == 1:
            health = 60  # enough for each part to be hit in 5 windows
        boss = Boss(view, tuple(2 * base + 12 * i for i in range(parts)), health, counts)
        recs = recordings((boss,), 3, 1)[:3]
        folder = tempfile.mkdtemp()
        try:
            got, _ = search(Store(folder), ToyMachine((boss,)), GAME, PROTO, recs, 0, log=lambda s: None)
        finally:
            shutil.rmtree(folder)
        real = set(boss.offsets)
        hit = {o for o in real for p in got if covers(p, boss, o)}
        if hit != real or len(got) != len(real) or any(p["down"] == counts for p in got):
            raise AssertionError("%s: found %s" % (boss, got))
        seen.append(parts)

    # The cases every run must include, whatever Hypothesis draws.
    f = one.hypothesis.inner_test
    for case in ((VIEWS[1], 1, False, 0x30, 270), (VIEWS[2], 3, False, 0x31, 60), (VIEWS[0], 1, True, 0x33, 60), (VIEWS[4], 0, False, 0x30, 60)):
        f(*case)
    one()
    boss = Boss(VIEWS[1], (0x60,), 60)
    with tempfile.TemporaryDirectory() as d:
        try:
            got = search(Store(d), ToyMachine((boss,)), GAME, PROTO, recordings((boss,), 5, 1, moves=True)[:5], 0, log=lambda s: None)
        except Moves:
            pass
        else:
            raise AssertionError("a health at another address in every game: %s, not Moves" % got[0])
    return "%d games, %d of them with no health number, and one whose health moves, which stops the run" % (len(seen), seen.count(0))
