"""A new ship's level (`boss.shots`): who gets one, and that nothing else changes."""

import numpy as np

KIND = "hand-worked, statistics"
WHAT = "in training half of the new ships are given level 1, 2 or 3, each as often, the first ship of a game too, also after a resume, which draws other ones; writing a level changes only the level and its time; a given level is no power-up picked up, and is logged apart, also by the level that a ship began with; the other arms and the test games never give one; the points are paid as the offline term says; the test games' own savestate sets what it is told to"


def run(smoke):
    from boss import env, look, play, settings, shots, trace
    from boss import reward as R
    from boss import pay, toy

    spec = env.Spec.of("toy", settings.TOY_PROTOCOL)
    # Only the level and its time change.
    core = toy.Core(audio=False, seed=3)
    core.run_inputs([(1, 50)])
    for level in (1, 2, 3, 0):
        was = bytearray(core.memory(2))
        shots.write(core, spec.about, level)
        now = core.memory(2)
        assert now[10] == level and int.from_bytes(now[26:28], "little") == (900 if level == 3 else 0)
        assert {k for k in range(len(now)) if now[k] != was[k]} <= {10, 26, 27}

    was = bytes(core.memory(2)), bytes(core.serialize())
    shots.write(core, spec.about, None)
    assert was == (bytes(core.memory(2)), bytes(core.serialize()))

    # The shares, over many seeds; 4 standard errors.
    n = 60 if smoke else 250
    got = {arm: look.levels(spec, arm, range(n), 600) for arm in ("levels4", "levels2")}
    for x in got.values():
        ships, given = x["ships"], x["given"]
        assert ships > 2 * n and not x["wrong"], x
        assert abs(sum(given[1:]) / ships - 0.5) < 4 * (0.25 / ships) ** 0.5, x
        assert all(abs(g / ships - 1 / 6) < 4 * (5 / 36 / ships) ** 0.5 for g in given[1:]), x
    # That check fails for another share.
    other = look.levels(spec, "levels4", range(n), 600, given=0.25)
    assert abs(sum(other["given"][1:]) / other["ships"] - 0.5) > 4 * (0.25 / other["ships"]) ** 0.5, other
    for arm in ("four", "two", "points4", "points2", "free4", "free2"):
        assert look.levels(spec, arm, range(3), 600)["ships"] == 0, arm
    for arm in settings.ARMS:
        x = look.test_game(spec, arm, range(4), 600)
        assert x["new"] > 4 and not x["writes"] and not x["given"], (arm, x)

    # A run that goes on after a stop seeds its environments anew: the same share, other ships.
    e = env.make_training(spec, "levels4")

    def draws(seed, games=40):
        out = []
        for k in range(games):
            e.reset(seed=seed if k == 0 else None)  # later games of an environment aren't seeded
            over, terms, start = False, {}, None
            while not over:
                *_, over, cut, info = e.step(k % 8)
                over = over or cut
                start = start or dict(info["reward_terms"])  # a game's first 4 frames, after which its ship gets a level
                for key, v in info["reward_terms"].items():
                    terms[key] = terms.get(key, 0) + v
            out.append(tuple(terms.get(shots.GIVEN % g, 0) for g in settings.GIVEN))
            for ship, life in (("ship_frames:", "life_frames:"), ("ship_lost:", "life_lost:")):  # both count the same but for those
                a, b, first = (sum(v for key, v in t.items() if key.startswith(k)) for t, k in ((terms, ship), (terms, life), (start, ship)))
                assert a - b == first, (ship, a, b)
            assert terms[shots.NEW] <= 3 and sum(v for key, v in terms.items() if key.startswith("ship_lost:")) <= 3
        return out

    first, again, resumed = draws(1_000_003 * 1 + 0), draws(1_000_003 * 1 + 0), draws(1_000_003 * 1 + 500 * 16)
    assert first == again and first != resumed, "the draws don't follow the seed"
    assert all(20 < sum(map(sum, x)) < 100 for x in (first, resumed)), (first, resumed)

    # A given level is no pickup, and the time and the loss count for the level that the ship has.
    about, cols = spec.about, spec.about.columns
    ship = shots.Ships(about)
    row = lambda **k: [{**dict.fromkeys(cols, 0), "lives": 3, "playing": 1, "state": 17, **k}[c] for c in cols]  # noqa: E731
    ship.begin(row())
    ship.new(2)
    out = [ship.step(row(power=2), 4, "before"), ship.step(row(power=3), 4, "before"), ship.step(row(power=3, boss=1), 4, "at"), ship.step(row(power=3, state=1), 4, "at"), ship.step(row(power=3, state=65, lives=2), 4, "at"), ship.step(row(lives=2), 4, "at"), ship.step(row(lives=2), 4, "at")]
    before, at = {"life_frames:2:before": 4}, {"life_frames:2:at": 4}  # by the level it was given, whatever it picks up
    assert out == [{"ship_frames:given:2:before": 4, **before}, {"ship_frames:given:2:before": 4, **before}, {"ship_frames:given:3:at": 4, **at}, {"ship_frames:given:3:at": 4, **at}, {"ship_lost:given:3:at": 1, "life_lost:2:at": 1}, {}, {"ship_frames:own:0:at": 4}], out
    ship.new(0)
    assert ship.step(row(lives=2, power=1), 4, "at") == {"ship_frames:own:0:at": 4, "life_frames:0:at": 4} and ship.step(row(lives=2, power=1), 4, "at") == {"ship_frames:own:1:at": 4, "life_frames:0:at": 4}
    e = env.make_training(spec, "levels4")
    e.giver.share = 1.0
    e.reset(seed=5)
    _, _, _, _, info = e.step(0)
    assert info["reward_terms"][shots.NEW] == 1 and info["reward_terms"]["got_p"] == 0 and e.meters.row["power"] in settings.GIVEN
    _, _, _, _, info = e.step(0)
    assert info["reward_terms"]["got_p"] == 0 and any(k.startswith("ship_frames:given") for k in info["reward_terms"]), info

    # The points arm.
    for arm in ("points4", "points2"):
        x = look.points(spec, arm, range(4 if smoke else 20), 600)
        assert x["scoring"] > 50 and not x["different"], x
    wrong = settings.POINTS_M
    try:
        settings.POINTS_M = 401.0
        e = look.kept(spec, "points4")
        settings.POINTS_M = wrong
        look_kept, look.kept = look.kept, lambda *a: e  # an environment that pays by another m
        begin = e.begin

        def other_m(*a):
            begin(*a)
            e.scoring.scale = 401.0

        e.begin = other_m
        assert look.points(spec, "points4", range(2), 600)["different"], "another m isn't noticed"
    finally:
        settings.POINTS_M, look.kept = wrong, look_kept

    # The paired tests' change: once, on the first unit in which the ship plays.
    for start in (0, 2):
        w = play.Watched(env.base(spec), about, settings.TWO, R.weights(), env.holds(spec, "shot"), env.holds(spec, "bomb"), getattr(pay, settings.RULES), start=start, trace=trace.Trace("toy"), values=[0.0] * 9)
        w.reset(seed=1)
        over = False
        while not over:
            *_, over, cut, _ = w.step(0)
            over = over or cut
        t = {c: np.array([r[k] for r in w.trace.rows]) for k, c in enumerate(trace.COLUMNS)}
        at = np.flatnonzero(t["changed"])
        assert at.tolist() == [0] and t["power"][0] == start and len(w.trace.rows) == len(w.rows) - 1, (start, at, t["power"][:4])
        assert w.total["got_p"] == sum(max(0, b - a) for a, b, x, y in zip(t["power"], t["power"][1:], t["lives"], t["lives"][1:]) if x == y and b > a), start
    return "%d and %d ships in training, given %s and %s" % (got["levels4"]["ships"], got["levels2"]["ships"], got["levels4"]["given"], got["levels2"]["given"])
