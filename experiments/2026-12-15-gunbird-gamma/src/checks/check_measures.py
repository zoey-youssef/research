"""plan.md, "The measures, fixed now", on made-up games with known answers and, where their file is, on two stored ones."""

import hashlib
import os

import numpy as np

KIND = "table"
WHAT = "on a made-up game worked out by hand: boss points, ships and level at the boss, the steps at level 0, the Ps a lost ship drops and the next one takes, by place, the later ships' steps and the delay to a first bomb, with a P taken by a ship too late to count, a bomb knocked out of a ship, a clear and no boss; on two games of the 2x2's 25M run, where GUNBIRD_GAMMA_STORED names their file (the game's own memory, so it isn't in the repo), the numbers of its boss-fight and power-up analyses (boss points, ships' steps, Ps taken); the RAM reader on memory written by hand; a boss held back by a bomb is counted as late"

STORED_VAR = "GUNBIRD_GAMMA_STORED"
STORED_SHA256 = "11634a4ff6cb7e1ec0ca935be9c59d6b4052a47598920b96593e3b9066021e35"
STORED = {  # 2026-12-12-gunbird-2x2: bossfight.py's score_at_boss, and powerups/analyze.py over replays of the two games
    1000: dict(clocks=[2324, 2324, 2324], boss_points=24800, ships_at_boss=3, power_at_boss=2, boss_steps_at_0=170, dropped=[("boss", 1, 1), ("boss", 1, 0)], later=[(2, 144, True), (3, 107, False)]),
    1004: dict(clocks=[1744, 2324, 2324], boss_points=24400, ships_at_boss=2, power_at_boss=1, boss_steps_at_0=250, dropped=[("late", 3, 3), ("boss", 1, 0)], later=[(3, 250, False)]),
}


def game(measures, n=600, **over):
    """``n`` steps: the boss at 200; ships hit at 100, 300 and 500 (the last), control again 21 steps after a loss; a
    point every step and two bombs a ship."""
    t = np.arange(n)
    cols = dict(boss=(t >= 200) * 1, lives=3 - (t >= 115) * 1 - (t >= 315) * 1 - (t >= 500) * 1, stage=t * 0, score=t * 10, power=np.full(n, 2), bombs=np.full(n, 2), x=np.full(n, 100), y=np.full(n, 200), playing=t * 0 + 1)
    cols["state"] = np.where(((t >= 100) & (t < 136)) | ((t >= 300) & (t < 336)) | (t >= 500), 1, measures.PLAYS)
    cols.update(over)
    return np.stack([np.broadcast_to(cols[c], n) for c in measures.COLUMNS], 1).astype(np.int64)


def item(kind, slot, start, end, x, y=200):
    return [(s, slot, kind, x, y) for s in range(start, end + 1)]


def run(smoke):
    import measures as m

    t = np.arange(600)
    power = np.where(t >= 336, 0, 2) + (t >= 400) * 1  # the ship from 336 on starts at 0 and takes a P at 400
    bombs = np.full(600, 2) - (t >= 140) * 1 + (t >= 336) * 1 - (t >= 350) * 1 - (t >= 360) * 1
    rows = game(m, power=power, bombs=bombs)
    items = np.array(
        item(m.P, 0, 103, 160, 100)  # dropped by the first ship, taken by the second
        + item(m.P, 1, 105, 399, 100)  # its other one, taken by the third: too late to count
        + item(m.P, 2, 303, 420, 2)  # dropped by the second at the boss, leaves at the side
        + item(m.B, 3, 350, 380, 110)  # knocked out of the third, so the bomb lost at 350 wasn't dropped
    )
    got = m.of_game(rows, items, [1300, 2324, 2324])
    want = {
        "boss_points": 3990, "ships_at_boss": 2, "first_ship_at_boss": False, "power_at_boss": 2, "boss_steps": 264, "boss_steps_at_0": 64, "cleared_stage1": False, "dropped": [{"where": "hard", "ps": 2, "taken": 1}, {"where": "boss", "ps": 1, "taken": 0}],
        "later": [{"ship": 3, "steps": 164, "took": True}], "bomb_delays": [4, 24],
    }
    assert got == want, (got, want)
    assert [m.where(c) for c in (0, 1199, 1200, 1599, 1600, 2325)] == ["early", "early", "hard", "hard", "late", "late"]
    cleared = m.of_game(game(m, stage=(t >= 450) * 1, boss=((t >= 200) & (t < 450)) * 1), items[:0], [1300, 2324, 9000])
    assert cleared["cleared_stage1"] and cleared["boss_points"] == 2500 and cleared["later"] == [{"ship": 3, "steps": None, "took": False}] and cleared["bomb_delays"] == [None, None], cleared
    extra = m.of_game(game(m, lives=3 - (t >= 115) * 1 + (t >= 150) * 1 - (t >= 500) * 1), items[:0], [1300, 2324, 2324])
    assert (extra["ships_at_boss"], extra["first_ship_at_boss"]) == (3, False), extra
    none = m.of_game(game(m, boss=0), items[:0], [100, 1250, 1700])
    assert (none["boss_points"], none["ships_at_boss"], none["later"], [d["where"] for d in none["dropped"]]) == (0, None, [], ["early", "hard"]), none
    whole = m.of_run([{"distance": d, "score": 100, "boss_wait": w, "measures": g} for d, w, g in ((1000, 0, got), (2000, 8, cleared), (3000, 0, none))])
    assert (whole["distance_mean"], whole["boss_points"], whole["ships_at_boss"], whole["clears"], whole["late_bosses"], whole["p_after_loss"], whole["p_after_loss_hard"], whole["p_after_loss_early"]) == (2000, (3990 + 2500) / 3, 2, 1, 1, 1 / 3, 0.5, None), whole

    reader(m)
    late(m)
    return "3 made-up games; a boss 40 frames late found; %s" % stored(m)


def stored(m):
    """The two stored games, or why they weren't checked. A file that is named must be there and be the right one."""
    path = os.environ.get(STORED_VAR)
    if not path:
        return "the 2 stored games SKIPPED (%s is unset)" % STORED_VAR
    with open(path, "rb") as f:
        got = hashlib.sha256(f.read()).hexdigest()
    assert got == STORED_SHA256, "%s has SHA-256 %s" % (STORED_VAR, got)
    d = np.load(path)
    for seed, want in STORED.items():
        got = m.of_game(d["rows%d" % seed].astype(np.int64), d["items%d" % seed].astype(np.int64), want["clocks"])
        assert all(got[k] == want[k] for k in ("boss_points", "ships_at_boss", "power_at_boss", "boss_steps_at_0")), (seed, got)
        assert [tuple(x.values()) for x in got["dropped"]] == want["dropped"] and got["first_ship_at_boss"] == (seed == 1000) and [tuple(x.values()) for x in got["later"]] == want["later"], (seed, got)
    return "2 stored games as analysed before"


def reader(m):
    ram = np.zeros(0x8000, "<i2")
    put = lambda o, v: ram.__setitem__(o // 2, v)  # noqa: E731
    for o, v in {0x274: 1, 0x27C: 0x0300, 0x328: 2, 0x26C: 0, 0x2F4: 1, 0x2F6: -2, 0x32E: 3, 0x32C: 1, 0x2D8: 55, 0x2DC: 200, 0x326: 17}.items():
        put(o, v)
    ram[m.ITEMS : m.ITEMS + m.WORDS * m.SLOTS].reshape(m.SLOTS, m.WORDS)[:, 18] = -1
    slot = ram[m.ITEMS + 4 * m.WORDS :]
    slot[[0, 2, 16, 17, 18]] = [70, 90, m.P >> 16, np.uint16(m.P & 0xFFFF).astype(np.int16), 0]
    row, items = m.read_gunbird(ram.tobytes())
    assert dict(zip(m.COLUMNS, row)) == dict(boss=1, lives=2, stage=0, score=0x1FFFE, power=3, bombs=1, x=55, y=200, state=17, playing=1) and items == [(4, m.P, 70, 90)], (row, items)
    put(0x274, 2)
    assert m.read_gunbird(ram.tobytes())[1] == [], "items read while nobody plays"


def late(m):
    """`Watch`'s count of the frames the stage stood still before the boss."""
    import gymnasium as gym

    class Clock(gym.Env):
        observation_space = action_space = gym.spaces.Discrete(2)

        class config:
            reset_inputs = [((), 100)]

        def __init__(self, still):
            self.still = still

        def memory(self, _):
            return b""

        def reset(self, **kw):
            self.frame = 112
            return 0, {"episode_frame": self.frame}

        def step(self, a):
            self.frame += 4
            return 0, 0.0, False, False, {"episode_frame": self.frame}

        def summary(self):
            return {"ships": [1], "bosses": [{"stage": 0, "clock": 48 - self.still}] if self.frame >= 152 else []}

    for still in (0, 40):
        env = m.Watch(Clock(still), lambda _: ((int(env.env.frame >= 152), 3, 0, 0, 0, 2, 0, 0, 17, 1), []))
        env.reset()
        assert env.summary()["boss_wait"] == 0
        for _ in range(20):
            env.step(0)

        assert env.summary()["boss_wait"] == still, (still, env.summary()["boss_wait"])
