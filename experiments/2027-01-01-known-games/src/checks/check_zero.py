"""Stage 0 (`boss.zero`) without the real game: its players on the made-up game, in the pool's own processes; the blind twin's draws; the parked ships' buttons, on the made-up game's table and on
Strikers 1945's; the four readings on made-up numbers, on both sides of each mark."""

import json
import math
import os
import random
import tempfile

KIND = "hand-worked, planted fault"
WHAT = "a blind twin picks each action as often as it was told, to within the luck of its draws, and never one that it was told 0 of; a stored network played twice with one seed gives the same game, and with another seed another; a game's row counts its decisions, those without a direction and the shot's presses as counted by hand; stage 0 cut off after some games goes on with the rest and plays none twice; a parked ship steers 12 decisions and then only taps the shot, in Strikers 1945's own table left and right are the joypad's; random play has eight times a player's games, each hundred on the others' starts with draws of its own; sees at once, habit helps, neither and starts worse on both sides of 5%, 10% and 6 of 8; the ranges from drawing players and games again exclude 0 for a clear difference and hold it for none, are the seed's, and are wider with one hundred of random play; a player short of a game gives no reading"


def spec_of():
    from boss import env, settings

    return env.Spec.of("toy-back", settings.TOY_PROTOCOL)


def net_for(spec, tmp, seed):
    """A made-up stored network that fits the made-up game: `start.given`'s dict of its file."""
    import numpy as np
    import torch
    from boss import env, model, progress
    from gthrun import resume

    hwc = (*spec.settings["obs_size"], 1 if spec.settings["grayscale"] else 3)
    make = lambda: model.make_policy(hwc, tuple(env.allowed(spec)), spec.game)  # noqa: E731
    torch.manual_seed(seed)
    policy = make()
    pictures = np.random.default_rng(1).integers(0, 255, (7, *hwc), dtype=np.uint8)
    probe, path = os.path.join(tmp, "probe.npy"), os.path.join(tmp, "net-%d.pt" % seed)
    np.save(probe, pictures)
    state, answers, _ = model.reference(policy, make, model.probe_batch(pictures, 4), torch.device("cpu"))
    resume.save_ckpt(path, {"policy": state, "ref_logits": answers, "snapshot_id": "made-up-%d" % seed})
    return {"key": "made-up", "path": path, "sha256": progress.sha256(path), "snapshot_id": "made-up-%d" % seed, "probe": probe, "probe_sha256": progress.sha256(probe), "sort": "made up"}


def draws():
    from boss import zero

    odds = [0.5, 0.0, 0.3, 0.2]
    got = [a for a, _ in zip(zero.drawn(odds, 5), range(20000))]
    share = [got.count(a) / len(got) for a in range(4)]
    assert share[1] == 0 and all(abs(s - p) <= 4 * math.sqrt(p * (1 - p) / len(got)) for s, p in zip(share, odds)), share  # 4 standard errors
    assert got == [a for a, _ in zip(zero.drawn(odds, 5), range(20000))] and got[:50] != [a for a, _ in zip(zero.drawn(odds, 6), range(50))], "the draws aren't the seed's"
    assert zero.odds_of([{"actions": {"0": 3, "2": 1}}, {"actions": {"2": 2, "3": 2}}], 4) == [0.375, 0.0, 0.375, 0.25]
    return 4


def buttons():
    from boss import env, settings, zero

    toy, n = spec_of(), 0
    for spec in (toy, env.Spec.of(settings.GAME, settings.PROTOCOL)):
        ways, shot, bomb, can = env.directions(spec), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT), env.allowed(spec)
        for way in (None, "left", "right"):
            got = [a for a, _ in zip(zero.parked(spec, way), range(40))]
            held, after = got[: zero.HOLD if way else 0], got[zero.HOLD if way else 0 :]
            assert all(can[a] and not bomb[a] for a in got) and len(set(held)) <= 1 and all(ways[a] != 0 and not shot[a] for a in held), "%s: it doesn't steer to its place" % way
            assert all(ways[a] == 0 for a in after) and [bool(shot[a]) for a in after[:6]] == [True, False] * 3, "%s: it doesn't stay and tap the shot" % way
            n += 1
    from gthrl import envs

    table = envs.game_config(settings.GAME).joypad_table()
    assert table[zero.steer(spec, "left")] == 64 and table[zero.steer(spec, "right")] == 128 and table[zero.still(spec, False)] == 0, "left and right aren't the joypad's"
    assert zero.RANDOM_TIMES == 8 and zero.games_of("random") == 800 and zero.games_of("source") == zero.games_of("blind") == zero.games_of("parked") == 100
    assert set(zero.PLACES) == {"parked", "parked-left", "parked-right"} and len(zero.players()) == 8 + 8 + 1 + 3 and [k for _, k, _ in zero.players()][-8:] == ["blind"] * 8, "the twins come after their sources"
    return n + 2


def plays():
    """The players on the made-up game, by the stage's own pool."""
    from boss import env, progress, zero

    spec = spec_of()
    with tempfile.TemporaryDirectory() as tmp:
        nets = {k: net_for(spec, tmp, 3 + (i % 2)) for i, k in enumerate(zero.settings.SOURCES)}
        job = {"player": "A1", "kind": "source", "needs": "A1", "game": 0, "spec": spec, "sources": None, "net": nets["A1"], "odds": None}
        a, b, c = zero.one(job), zero.one(job), zero.one({**job, "game": 1})
        cut = lambda r: {k: v for k, v in r.items() if k != "seconds"}  # noqa: E731
        assert cut(a) == cut(b) and a["actions"] != c["actions"], "a stored network played twice with one seed doesn't give the same game"
        ways, shot = env.directions(spec), env.holds(spec, zero.settings.SHOT_SLOT)
        assert a["decisions"] == sum(a["actions"].values()) > 0 and a["undirected"] == sum(c for x, c in a["actions"].items() if ways[int(x)] == 0) and 0 < a["shot_anew"] <= sum(c for x, c in a["actions"].items() if shot[int(x)])
        still = zero.one({**job, "player": "parked", "kind": "parked", "needs": None})
        assert still["undirected"] == still["decisions"] and still["shot_anew"] == (still["decisions"] + 1) // 2, "a parked ship's row isn't counted as by hand: %s" % still
        # Cut off after the first games, then to its end: nothing twice, and the twins' odds are their sources'.
        folder, said = os.path.join(tmp, "zero"), []
        os.makedirs(folder)
        for row in (a, c):
            progress.append(os.path.join(folder, zero.LOG), row)
        got = zero.run(folder, spec, None, games=2, processes=2, nets=nets, log=said.append)
        rows = progress.read_jsonl(os.path.join(folder, zero.LOG))
        assert len(rows) == 2 * (len(zero.players()) - 1) + 2 * zero.RANDOM_TIMES == len({(r["player"], r["game"]) for r in rows}) and [cut(r) for r in rows[:2]] == [cut(a), cut(c)], "a game was played twice, or a kept one again"
        rand = sorted((r for r in rows if r["player"] == "random"), key=lambda r: r["game"])
        assert [r["seed"] for r in rand] == [zero.SEED, zero.SEED + 1] * zero.RANDOM_TIMES and len({json.dumps(r["actions"], sort_keys=True) for r in rand[::2]}) > 1, "random play's hundreds aren't on the others' starts, or all draw alike"
        assert all(r["seed"] == zero.SEED + r["game"] for r in rows if r["player"] != "random") and got["random_games"] == 2 * zero.RANDOM_TIMES
        mine = [r for r in rows if r["player"] == "A1"]
        twin = [r for r in rows if r["player"] == zero.twin("A1")]
        assert set(x for r in twin for x in r["actions"]) <= set(x for r in mine for x in r["actions"]), "a twin picked an action that its source never did"
        assert got["games"] == 2 and set(got["players"]) == {n for n, _, _ in zero.players()} and got["players"]["parked"]["no_direction_share"] == 1.0 and said
        assert zero.run(folder, spec, None, games=2, processes=2, nets=nets, log=said.append)["players"] == got["players"] and len(progress.read_jsonl(os.path.join(folder, zero.LOG))) == len(rows), "a finished stage played again"
        try:
            zero.found(rows[:-1], 2)
            raise AssertionError("a player short of a game gave a reading")
        except ValueError:
            pass
    return len(rows)


def reads():
    from boss import settings, zero

    keys, n = list(settings.SOURCES), 0
    same = lambda x: dict.fromkeys(keys, x)  # noqa: E731
    some = lambda k, x, rest: {key: (x if i < k else rest) for i, key in enumerate(keys)}  # noqa: E731
    r = zero.readings(same(1.0), same(1.0), 1.0)
    assert (r["sees"], r["habit"], r["neither"], r["starts_worse"]) == (False, False, True, False) and zero.words(r) == "neither"
    # Sees at once: the sources' mean 5% under their twins', and 6 of 8 under their own.
    for src, twins, want in ((same(0.9499), same(1.0), True), (same(0.9501), same(1.0), False), (some(6, 0.8, 1.01), same(1.0), True), (some(5, 0.7, 1.01), same(1.0), False)):
        r = zero.readings(src, twins, 0.96)  # random play under both: no habit
        assert r["sees"] is want and not r["habit"] and r["neither"] is (not want), r
        n += 1
    # Habit helps: the twins' mean 5% under random play, and 6 of 8 under it.
    for twins, want in ((same(0.9499), True), (same(0.9501), False), (some(6, 0.8, 1.01), True), (some(5, 0.7, 1.01), False)):
        r = zero.readings(same(1.5), twins, 1.0)
        assert r["habit"] is want and not r["sees"], r
        n += 1
    both = zero.readings(same(0.8), same(0.9), 1.0)
    assert both["sees"] and both["habit"] and not both["neither"] and zero.words(both) == "sees at once and habit helps"
    # Starts worse: the sources' mean 10% over random play, and 6 of 8 over it.
    for src, want in ((same(1.1001), True), (same(1.0999), False), (some(6, 1.3, 0.99), True), (some(5, 1.5, 0.99), False)):
        r = zero.readings(src, same(1.0), 1.0)
        assert r["starts_worse"] is want, r
        n += 1
    assert zero.words(zero.readings(same(1.2), same(1.0), 1.0)) == "neither and starts worse"
    for bad in (lambda: zero.readings(some(7, 1.0, 0.0), same(1.0), 1.0), lambda: zero.readings({k: 1.0 for k in keys[:7]}, same(1.0), 1.0), lambda: zero.readings(same(1.0), same(1.0), None)):
        try:
            bad()
            raise AssertionError("read without all its numbers")
        except ValueError:
            n += 1
    assert zero.number([{"ships": 3, "frames": 60 * 59.29}, {"ships": 1, "frames": 60 * 59.29}]) == 2.0 and zero.number([{"ships": 0, "frames": 100}]) is None and (zero.UNDER, zero.OVER, zero.OF, zero.GAMES) == (0.05, 0.10, 6, 100)
    return n + 4


def luck():
    """The ranges from drawing the players and their games again, on made-up games."""
    from boss import settings, zero

    rng = random.Random(3)

    def rows(ships):
        """Every player's games: ``ships(kind)`` lost on average in a game of a minute in stage 1."""
        out = {}
        for name, kind, _ in zero.players():
            out[name] = [{"ships": max(0, round(rng.gauss(ships(kind), 1.0))), "frames": 60 * 59.29} for _ in range(zero.games_of(kind, 40))]
        return out

    far = zero.ranges(rows(lambda kind: {"source": 3.0, "blind": 4.0}.get(kind, 5.0)), resamples=300)
    assert far["resamples"] == 300 and far["source_under_twin"][0] > 0.15 and far["twin_under_random"][0] > 0.1 and far["source_over_random"][1] < -0.3, far
    assert far["luck"]["sees"] == 1.0 == far["luck"]["habit"] and far["luck"]["starts_worse"] == 0.0
    same = zero.ranges(rows(lambda kind: 4.0), resamples=300)
    assert all(same[k][0] < 0 < same[k][1] and same[k][1] - same[k][0] < 0.25 for k in zero.RANGED) and same["luck"]["starts_worse"] < 0.05 and same["luck"]["sees"] < 0.3, same
    made = rows(lambda kind: 4.0)
    assert zero.ranges(made, resamples=50) == zero.ranges(made, resamples=50), "the resamples aren't the seed's"
    # With one hundred of random play in place of eight, its luck alone widens the two ranges that are read against it.
    few = {**made, "random": made["random"][:40]}
    wide = lambda r, k: r[k][1] - r[k][0]  # noqa: E731
    assert wide(zero.ranges(few, resamples=300), "twin_under_random") > wide(zero.ranges(made, resamples=300), "twin_under_random")
    none = zero.ranges({name: [{"ships": 0, "frames": 100}] for name in made}, resamples=5)
    assert none["resamples"] == 0 and none["luck"] is None and len(settings.SOURCES) == 8
    return 6


def run(smoke):
    return "%d cases of the draws, %d of the parked ships' buttons, %d games on the made-up game, %d cases of the readings, %d of their ranges" % (draws(), buttons(), plays(), reads(), luck())
