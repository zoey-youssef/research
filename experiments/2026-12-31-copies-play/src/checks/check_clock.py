"""The play's clock and the order of the sets (plan.md, "Time"), with made-up processes whose games take a fixed number of looks: nothing here plays or waits."""

import os
import tempfile

KIND = "hand-worked"
WHAT = "the two lanes' order, copies 4 and 5 only when their set fits, the stop at the limit, going on after it, a game whose process dies, and a copy that failed its load check"


class Fake:
    """A process whose game is done after ``takes(copy)`` looks. `asked` lists what every one of them was handed."""

    asked, dies = [], set()

    def __init__(self):
        self.job = None

    def ask(self, job):
        Fake.asked.append((job["copy"].name, job["seed"]))
        self.job, self.left = job, job["takes"]

    def poll(self):
        self.left -= 1
        if self.left > 0:
            return None
        key = (self.job["copy"].name, self.job["seed"])
        if key in Fake.dies:
            if Fake.dies_once:
                Fake.dies.discard(key)
            return "died", None
        open(self.job["trace"], "w").close()
        return "done", {"snapshot_id": self.job["copy"].sha256, "seconds": float(self.job["takes"]), "seed": self.job["seed"]}

    def close(self):
        pass


def play(folder, plan, sets, limit, playable=None, takes=None, games=4):
    """A run with a clock that counts one second a look."""
    takes = takes or {plan.TODAY: 2, plan.SQUARES: 5}
    count = [0]

    def now():
        count[0] += 1
        return float(count[0])

    Fake.asked = []
    clock = sets.Clock(os.path.join(folder, "clock.json"), now)
    scale = plan.Scale(games=games, limit_s=limit, draws=10, tries=3, tick_s=0)

    def job_of(c, s):
        os.makedirs(os.path.join(folder, c.name), exist_ok=True)
        return {"copy": c, "seed": s, "takes": takes[c.kind], "trace": sets.at(folder, c, s, "npz")}

    names = {c.name for c in plan.COPIES} if playable is None else playable
    return sets.run(plan.COPIES, names, folder, job_of, scale, lambda _: None, seeds=list(range(1000, 1000 + games)), clock=clock, make=Fake, wait=lambda _: None)


def run(smoke):
    from plays import plan, sets

    c = [x.name for x in plan.COPIES]
    Fake.dies, Fake.dies_once = set(), True
    assert plan.LANES == ((0,), (1, 2)) and plan.EXTRAS == (3, 4) and plan.FULL.limit_s == 7200 and plan.FULL.games == 100
    assert sets.fits(100.0, 10, 5.0, 150.0) and not sets.fits(100.0, 10, 5.1, 150.0) and not sets.fits(0.0, 1, None, 150.0)

    with tempfile.TemporaryDirectory() as folder:  # time for everything
        state, spent = play(folder, plan, sets, 10_000.0)
        assert all(s["whole"] and s["begun"] for s in state.values()), state
        order = [n for n, _ in Fake.asked]
        first = lambda n: order.index(n)  # noqa: E731
        assert first(c[1]) < first(c[2]) < first(c[3]) < first(c[4]) and order.count(c[0]) == 4  # the lane's order, then copy 4 before copy 5
        assert [s for n, s in Fake.asked if n == c[0]] == [1000, 1001, 1002, 1003]  # the same order of starts in every set
        assert [s for n, s in Fake.asked if n == c[2]] == [1000, 1001, 1002, 1003]
        asked = len(Fake.asked)
        state, again = play(folder, plan, sets, 10_000.0)  # the same command once more: nothing is played
        assert Fake.asked == [] and again == spent and asked == 20

    with tempfile.TemporaryDirectory() as folder:  # the limit comes first: copies 4 and 5 don't begin, and what was finished stays
        state, spent = play(folder, plan, sets, 12.0)
        assert spent >= 12.0 and not state[c[3]]["begun"] and not state[c[4]]["begun"] and not state[c[0]]["whole"], (state, spent)
        assert state[c[1]]["whole"] and 0 < state[c[0]]["games"] < 4
        had = dict(state)
        state, spent2 = play(folder, plan, sets, 12.0)  # the clock is over: nothing more
        assert Fake.asked == [] and spent2 == spent and state == had
        state, spent3 = play(folder, plan, sets, 10_000.0)  # with time it goes on with the missing games only
        assert all(s["whole"] for s in state.values()) and spent3 > spent
        assert (c[1], 1000) not in Fake.asked and len([1 for n, _ in Fake.asked if n == c[0]]) == 4 - had[c[0]]["games"]

    with tempfile.TemporaryDirectory() as folder:  # copy 4's set fits, copy 5's doesn't: by the measured speed, 2 s a game, 8 s a set
        state, spent = play(folder, plan, sets, 22.0, takes={plan.TODAY: 2, plan.SQUARES: 3})
        assert state[c[3]]["whole"] and not state[c[4]]["begun"], (state, spent)

    with tempfile.TemporaryDirectory() as folder:  # a copy that failed its load check doesn't play, and its lane goes on with the next
        state, _ = play(folder, plan, sets, 10_000.0, playable={c[0], c[2], c[3], c[4]})
        assert not state[c[1]]["begun"] and state[c[2]]["whole"] and all(n != c[1] for n, _ in Fake.asked)

    with tempfile.TemporaryDirectory() as folder:  # a process that dies: the game is played again; one that dies every time ends the run
        Fake.dies = {(c[0], 1001)}
        state, _ = play(folder, plan, sets, 10_000.0)
        assert state[c[0]]["whole"] and Fake.asked.count((c[0], 1001)) == 2
    with tempfile.TemporaryDirectory() as folder:
        Fake.dies, Fake.dies_once = {(c[1], 1000)}, False
        try:
            play(folder, plan, sets, 10_000.0)
        except sets.Died:
            assert Fake.asked.count((c[1], 1000)) == 3
        else:
            raise AssertionError("a game that always dies went on")
        finally:
            Fake.dies, Fake.dies_once = set(), True
    return "the order of the sets, the limit, going on, the fit of copies 4 and 5, a failed load check and a dying process, on made-up processes"
