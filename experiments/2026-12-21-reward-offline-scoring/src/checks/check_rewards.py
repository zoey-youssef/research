"""Every candidate on hand-worked steps, `current` against gthrl's class, and the clock against
gthrl's."""

import importlib.util
import sys
import types

import numpy as np

from checks.tables import GAME, table
from scoring import candidates, steps

KIND = "hand-worked, reference"
WHAT = "candidate rewards, the scroll clock, credits and progress"

# Row by row: the stage moves 4 frames, scores 200, loses a ship while scoring, meets the boss,
# whose health falls by half, clears the stage while scoring, and loses the last two ships.
ROWS = [
    {}, {"scroll0": 4}, {"scroll0": 8, "score": 200}, {"scroll0": 12, "score": 300, "lives": 2}, {"boss": 1, "boss_health": 800},
    {"boss_health": 400, "score": 400}, {"stage": 1, "boss": 0, "boss_health": 0, "score": 500, "scroll0": 0}, {"scroll0": 4, "lives": 1}, {"scroll0": 4}, {"lives": 0},
]
BY_STEP = {
    "current": [0, 1, -1, 0, 1, 2, -1, 0, -1],
    "first": [0, 0.002, -0.999, 0, 0.001, 1.001, -1, 0, -1],
    "score": [0, 200, 100, 0, 100, 100, 0, 0, 0],
    "alive": [1] * 9,
    "out-0": [0.004, 0.004, 0.004, 0, 0, 1.004, 0.004, 0, -0.5],
    "out-0.1": [0.004, 0.004, -0.096, 0, 0, 1.004, -0.096, 0, -0.6],
    "out-0.25": [0.004, 0.004, -0.246, 0, 0, 1.004, -0.246, 0, -0.75],
    "out-0.5": [0.004, 0.004, -0.496, 0, 0, 1.004, -0.496, 0, -1.0],
    "out-1": [0.004, 0.004, -0.996, 0, 0, 1.004, -0.996, 0, -1.5],
    "out+sign-0.01": [0.004, 0.014, -0.086, 0, 0.01, 1.014, -0.096, 0, -0.6],
    "out+sign-0.05": [0.004, 0.054, -0.046, 0, 0.05, 1.054, -0.096, 0, -0.6],
    "out+boss": [0.004, 0.004, -0.096, 0, 0.5, 1.004, -0.096, 0, -0.6],
    "out+rnd": [0.004, 0.004, -0.096, 0, 0, 1.004, -0.096, 0, -0.4],
}


def run(smoke):
    t = table(ROWS)
    clocks = steps.clock(t)
    assert clocks.tolist() == [0, 4, 8, 12, 12, 12, 16, 20, 20, 20]
    (credit,) = steps.credits(t, GAME.ships)
    assert (credit.first, credit.last, credit.ended, credit.whole) == (0, 9, True, True)
    assert steps.progress(t, credit, clocks) == {"distance": (12 + 20 + 20) / 3, "reach": 20}
    assert steps.progress(t, credit, clocks, 4) == {"distance": 8.0, "reach": 8}
    assert steps.first_boss(t, credit) == 4 and steps.place(clocks, credit, 9) == 3
    assert steps.stage_position(t, clocks, GAME.ships).tolist() == [0, 4, 8, 12, 12, 12, 0, 4, 4, 4]

    bonus = np.zeros(10)
    bonus[9] = 1.0
    count = candidates.counts(t, credit, clocks, health=GAME.health, bonuses={"rnd": bonus})
    weights = candidates.weights()
    weights["out+rnd"]["rnd"] = 0.2
    assert set(weights) == {*BY_STEP, "out+sound"}
    for name, want in BY_STEP.items():
        got = sum(candidates.terms(weights[name], count).values())
        assert np.allclose(got, want, atol=1e-12), (name, got.tolist(), want)
    assert candidates.terms(weights["out+sound"], count) is None
    w = candidates.bonus_weight("rnd", weights["out-0.1"], [count, count])
    assert np.isclose(w * bonus.sum(), 0.25 * candidates.size(candidates.terms(weights["out-0.1"], count)))

    against_gthrl()
    clock_against_gthrl()
    joining()
    return "%d candidates, 9 steps each; 500 random steps against ScoreRiseReward and ShipClock" % len(BY_STEP)


def random_rows(rng, n):
    """A game's worth of changes; the boss and the scenes come and go."""
    rows, lives, score, stage, scroll = [{}], 3, 0, 0, 0
    boss = playing = 1
    for _ in range(n):
        u = rng.random(6)
        score += int(u[0] < 0.4) * 100
        stage += int(u[1] < 0.05)
        lives -= int(u[2] < 0.1 and lives > 0 and playing)
        scroll += int(u[3] < 0.7)
        boss, playing = int(u[4] < 0.3), int(u[5] < 0.9)
        rows.append({"lives": lives, "score": score, "stage": stage, "scroll0": scroll, "boss": boss, "playing": playing})
        if not lives:
            break
    return rows


def against_gthrl():
    if importlib.util.find_spec("gtharness") is None:
        stand_in()
    from gthrl.rewards import ScoreRiseReward

    config = types.SimpleNamespace(reward_weights={"stage_clear": 1.0, "life_loss": -1.0, "score": 1.0}, ram_names=["lives", "stage", "score", "playing", "game_over"])
    reward = ScoreRiseReward(config, score_rise=1.0, life_loss=-1.0, stage_bonus=1.0)
    rng = np.random.default_rng(0)
    for _ in range(50):
        t = table(random_rows(rng, 40))
        whole = steps.Credit(0, len(t) - 1, False, False)
        ours = sum(candidates.terms(candidates.weights()["current"], candidates.counts(t, whole, steps.clock(t))).values())
        rows = [dict(zip(("lives", "stage", "score", "playing"), r), game_over=int(r[0] == 0)) for r in zip(*(t[c].tolist() for c in ("lives", "stage", "score", "playing")))]
        assert ours.tolist() == [reward(a, b) for a, b in zip(rows, rows[1:])]


def stand_in():
    """The part of the harness's `gtharness.rewards` that ScoreRiseReward builds on, for a machine
    without the harness (CI). The full run compares with the real one on every game."""

    class GameReward:
        def __init__(self, config):
            self._terms = ["stage_clear", "life_loss", "score"]

        def terms(self, a, b):
            down = b["lives"] + 1 == a["lives"] and not a["game_over"]
            return {"stage_clear": max(0, b["stage"] - a["stage"]), "life_loss": int((down or (a["game_over"], b["game_over"]) == (0, 1)) and a["playing"] == 1), "score": b["score"] - a["score"] if b["score"] >= a["score"] else b["score"]}

        def __call__(self, a, b):
            return float(sum(self.weights[k] * v for k, v in self.terms(a, b).items()))

    package, rewards = types.ModuleType("gtharness"), types.ModuleType("gtharness.rewards")
    rewards.GameReward = GameReward
    package.rewards = rewards
    sys.modules.update({"gtharness": package, "gtharness.rewards": rewards})


def clock_against_gthrl():
    """The table's clock and ships are `gthrl.distance.ShipClock`'s, fed only the frames of steps
    on which the stage moved."""
    from gthrl.distance import ShipClock

    rng = np.random.default_rng(1)
    for _ in range(50):
        rows = random_rows(rng, 60)
        t = table(rows)
        clocks = steps.clock(t)
        s = ShipClock(3, playing=1, boss=0, lives=3, stage=0, frames=0)
        for i in range(1, len(t)):
            moved = t["scroll0"][i] != t["scroll0"][i - 1]
            s.advance(4 if moved else 0, playing=t["playing"][i], boss=t["boss"][i], lives=t["lives"][i], stage=t["stage"][i])
        credit = steps.Credit(0, len(t) - 1, True, True)
        got = s.summary()
        assert got["ships"] == steps.ship_clocks(t, credit, clocks) and got["clock"] == clocks[-1]
        assert np.isclose(got["distance"], steps.progress(t, credit, clocks)["distance"])


def joining():
    """Two recordings that follow one another become one; others stay apart."""
    a = table(ROWS[:5])
    b = table(ROWS[5:], start=a.rows[-1])
    b.rows[:] = table(ROWS).rows[5:]
    (one,) = steps.join([a, b])
    assert np.array_equal(one.rows, table(ROWS).rows) and len(steps.join([a, a])) == 2
