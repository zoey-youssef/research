"""plan.md's "Distance": `gthrl.distance.ShipClock` against a count of every single frame."""

from hypothesis import assume, given, settings
from hypothesis import strategies as st

KIND = "Hypothesis"
WHAT = "on random timelines of ships, bosses and scenes, each ship's clock and the game's mean equal a frame-by-frame count; a boss fight made longer never changes a game's distance; a clock that runs on through bosses, or that forgets the ships still left, fails; a boss byte that rises twice in a stage or at different clocks is reported"

STEP = 4


def timelines():
    """Lists of observations: (playing, boss, a ship lost), 4 frames apart."""
    piece = st.one_of(
        st.tuples(st.just("play"), st.integers(1, 12)), st.tuples(st.just("boss"), st.integers(1, 12)), st.tuples(st.just("scene"), st.integers(1, 6)), st.tuples(st.just("lose"), st.just(1)),
        st.tuples(st.just("lose in a fight"), st.just(1)),
    )
    return st.lists(piece, min_size=1, max_size=14)


def observe(pieces, stretch=1):
    out = []
    for kind, n in pieces:
        for _ in range(n * stretch if kind == "boss" else n):
            out.append((kind != "scene", kind in ("boss", "lose in a fight"), kind.startswith("lose")))
    return out


def counted(observations, first, ships=3):
    """The definition in plan.md, frame by frame: (each ship's clock, the mean)."""
    frames = [(True, False, False)] * first
    for playing, boss, lost in observations:
        frames += [(playing, boss, False)] * (STEP - 1) + [(playing, boss, lost)]
    scores = [sum(p and not b for p, b, _ in frames[: i + 1]) for i, f in enumerate(frames) if f[2]]
    scores += [sum(p and not b for p, b, _ in frames)] * (ships - len(scores))
    return scores, sum(scores) / ships


def clocked(observations, first, cls, ships=3):
    lives = ships
    c = cls(ships, frames=first, playing=True, boss=False, lives=lives, stage=0)
    for playing, boss, lost in observations:
        lives -= lost
        c.advance(STEP, playing=playing, boss=boss, lives=lives, stage=0)
    s = c.summary()
    return s["ships"], s["distance"]


def agree(cls, examples):
    n = [0]

    @settings(derandomize=True, max_examples=examples, database=None, deadline=None)
    @given(timelines(), st.integers(0, 30))
    def prop(pieces, first):
        assume(sum(k.startswith("lose") for k, _ in pieces) <= 3)
        assert clocked(observe(pieces), first, cls) == counted(observe(pieces), first)
        assert clocked(observe(pieces, stretch=5), first, cls) == clocked(observe(pieces), first, cls)
        n[0] += 1

    prop()
    return n[0]


def run(smoke):
    from gthrl.distance import ShipClock

    import baselines

    n = agree(ShipClock, 150 if smoke else 1000)

    class Survival(ShipClock):
        def advance(self, frames, *, playing, boss, lives, stage):
            super().advance(frames, playing=playing, boss=False, lives=lives, stage=stage)

    class LostOnly(ShipClock):
        def summary(self):
            s = super().summary()
            return dict(s, distance=sum(self.lost) / max(len(self.lost), 1))

    for wrong in (Survival, LostOnly):
        try:
            agree(wrong, 150)
        except AssertionError:
            continue
        raise AssertionError("the planted mistake %s wasn't found" % wrong.__name__)

    game = lambda *bosses: {"seed": 0, "bosses": [{"stage": s, "clock": c} for s, c in bosses]}  # noqa: E731
    fine = [game((0, 2325), (1, 5000)), game((0, 2328)), game(), game((0, 2329), (1, 6100))]
    assert baselines.boss_problems(fine, 4) == [], baselines.boss_problems(fine, 4)
    for bad, word in ((fine + [game((0, 2330))], "apart"), (fine + [game((0, 2326), (1, 5000), (1, 5200))], "more than one"), ([game()], "no game")):
        got = baselines.boss_problems(bad, 4)
        assert len(got) == 1 and word in got[0], got
    return "%d timelines; both planted mistakes found; 3 wrong boss bytes reported" % n
