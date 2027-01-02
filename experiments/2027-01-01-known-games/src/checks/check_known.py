"""The Gunbird test (`boss.known`) without the real game: its rule on both sides of half, its players on the made-up game in the pool's own processes, and the files it asks for."""

import json
import math
import os
import random
import tempfile

KIND = "hand-worked, planted fault"
WHAT = "what is left of the old skill is a hand-worked number, and the page's words change at half; the first sentence hangs on the comparison with networks that never played it, on both sides of its range; a stored network played twice with one seed gives the same games; a test that was cut off goes on without a game twice; a player short of a game gives no reading; a changed file or another network's is refused; parents that don't beat random play give no reading"


def rule():
    from boss import known

    keys, n = list(known.TWO), 0
    same = lambda x: dict.fromkeys(keys, x)  # noqa: E731
    # Random play loses 5 ships a minute and the parents 3: at 4 half is left.
    for theirs, share, said in ((3.999, 0.5005, known.KNOWS), (4.001, 0.4995, known.PLAYS_ONE), (3.0, 1.0, known.KNOWS), (5.0, 0.0, known.PLAYS_ONE), (6.0, -0.5, known.PLAYS_ONE), (2.0, 1.5, known.KNOWS)):
        r = known.reading(same(theirs), same(3.0), 5.0)
        assert abs(r["left"] - share) < 1e-9 and r["said"] == said and set(r["each"]) == set(keys) and all(abs(x - share) < 1e-9 for x in r["each"].values()), r
        n += 1
    # The mean is by logarithms: four at 2 and four at 8 count as 4, not as 5.
    r = known.reading({k: (2.0 if i < 4 else 8.0) for i, k in enumerate(keys)}, same(3.0), 5.0)
    assert abs(r["two"] - 4.0) < 1e-9 and abs(r["left"] - 0.5) < 1e-9, r
    for parents in (5.0, 5.5):
        r = known.reading(same(4.0), same(parents), 5.0)
        assert r["left"] is None and r["said"] == known.UNREAD
        n += 1
    for bad in (lambda: known.reading({k: 1.0 for k in keys[:7]}, same(1.0), 2.0), lambda: known.reading(same(1.0), same(None), 2.0), lambda: known.reading(same(1.0), same(1.0), None)):
        try:
            bad()
            raise AssertionError("read without all its numbers")
        except ValueError:
            n += 1
    assert (known.HALF, known.GAMES, known.games_of("random"), known.GAME) == (0.5, 100, 400, "gunbird") and len(known.players()) == 25
    return n + 1


def luck():
    """The range on made-up games: around the truth, narrower with more games, and the seed's."""
    from boss import known

    def rows(theirs, games):
        rng, out = random.Random(4), {}
        for name, kind, _ in known.players():
            rate = 5.0 if kind == "random" else theirs if name.startswith("two-") else 3.0
            out[name] = [{"ships": max(0, round(rng.gauss(rate, 1.0))), "frames": 3600} for _ in range(known.games_of(kind, games))]
        return out

    few, many = known.ranges(rows(4.0, 10), 60, 200), known.ranges(rows(4.0, 100), 60, 200)
    wide = lambda r: r["left"][1] - r["left"][0]  # noqa: E731
    assert many["left"][0] < 0.5 < many["left"][1] and wide(many) < wide(few) and many["resamples"] == 200, (few, many)
    assert known.ranges(rows(3.0, 100), 60, 100)["half"] == 1.0 and known.ranges(rows(5.0, 100), 60, 100)["half"] == 0.0
    # The made-up networks that never played Gunbird lose 3, as the parents: all of the parents' skill, and the others are a third worse.
    assert many["never_left"][0] < 1 < many["never_left"][1] and many["two_under_never"][0] < -1 / 3 < many["two_under_never"][1], many
    b = known.beside(4.0, 3.0, 4.5, 5.0)
    assert (b["never"], b["never_left"]) == (4.5, 0.25) and abs(b["two_under_never"] - 1 / 9) < 1e-12
    assert abs(b["beyond"] - 1 / 3) < 1e-12 and known.beside(4.5, 3.0, 4.5, 5.0)["beyond"] == 0 and known.beside(3.0, 3.0, 4.5, 5.0)["beyond"] == 1 and known.beside(4.0, 3.0, 3.0, 5.0)["beyond"] is None
    assert many == known.ranges(rows(4.0, 100), 60, 200)
    return 7 + words()


def words():
    """The page's first sentence on both sides of its range, and where its games ended."""
    from boss import known

    say = lambda share, ends: known.headline({"beside": {"beyond": share}, "ranges": {"beyond": ends}})  # noqa: E731
    for share, ends, start, number in ((0.0, [-0.12, 0.1], "No Gunbird skill can be seen", "about 10%"), (0.3, [0.01, 0.6], "Some Gunbird skill is left", "30%"), (-0.2, [-0.3, -0.1], "No Gunbird skill can be seen", "worse"),
                                       (None, None, "Whether any Gunbird skill", "can't be read")):
        said = say(share, ends)
        assert said.startswith(start) and number in said and said.endswith("wasn't tested."), said
    rows = known.made_up()
    far = [{**r, "reached": int(i == 0)} for i, r in enumerate(rows)]
    for games, sentence in ((rows, "All 112 games ended in stage 1"), (far, "Of 112 games 1 got past stage 1")):
        got = known.found(games, 4, 60, 50)
        assert dict(known.page(got)[1])["What the measure sees"][0].startswith(sentence) and got["groups"]["random"] == {"seconds": 60.0, "score": 1000.0}, got["groups"]
    return 6


def plays():
    from boss import known, progress, zero
    from checks.check_zero import net_for, spec_of

    spec = spec_of()
    with tempfile.TemporaryDirectory() as tmp:
        made = {need: net_for(spec, tmp, 3 + i % 3) for i, (_, _, need) in enumerate(known.players()) if need}
        folder, said, cut = os.path.join(tmp, "known"), [], lambda r: {k: v for k, v in r.items() if k != "seconds"}
        job = {"player": "two-A1", "kind": "source", "needs": "two-A1", "game": 0, "games": 2, "spec": spec, "sources": None, "net": made["two-A1"], "odds": None}
        first, again = zero.one(job), zero.one(job)
        assert cut(first) == cut(again), "a stored network played twice with one seed doesn't give the same game"
        os.makedirs(folder)
        progress.append(os.path.join(folder, zero.LOG), first)
        try:
            got = known.run(folder, spec, made, games=2, processes=2, resamples=20, log=said.append)
        except ValueError as e:  # a made-up network that lost no ship in its two games has no number; the games are what is checked here
            assert "each above 0" in str(e), e
            got = None
        rows = progress.read_jsonl(os.path.join(folder, zero.LOG))
        assert len(rows) == 2 * 24 + 2 * known.RANDOM_TIMES == len({(r["player"], r["game"]) for r in rows}) and cut(rows[0]) == cut(first), "a game was played twice, or a kept one again"
        rand = sorted((r for r in rows if r["player"] == "random"), key=lambda r: r["game"])
        assert [r["seed"] for r in rand] == [zero.SEED, zero.SEED + 1] * known.RANDOM_TIMES and len({json.dumps(r["actions"], sort_keys=True) for r in rand}) > 2, "random play's hundreds aren't on the others' starts, or all draw alike"
        assert said and (got is None or set(got["players"]) == {n for n, _, _ in known.players()})
        # The reading off the rows, with ships and frames that are made up, and a game short.
        loss = {"random": 5}
        put = [{**r, "ships": loss.get(r["player"], 4 if r["player"].startswith("two-") else 3), "frames": 3600} for r in rows]
        full = known.found(put, 2, 60, 20)
        assert abs(full["reading"]["left"] - 0.5) < 1e-9 and math.isclose(full["players"]["random"]["number"], 5.0) and full["ranges"]["left"] is not None and abs(full["beside"]["never_left"] - 1) < 1e-9
        for short in (put[:-1], put + put[:1]):
            try:
                known.found(short, 2, 60, 20)
                raise AssertionError("a player with a game too few or twice gave a reading")
            except ValueError:
                pass
    back = known.unpack(known.pack(rows))
    key = lambda r: (r["player"], r["game"])  # noqa: E731
    assert sorted(({c: r[c] for c in (*known.COLUMNS, "kind")} for r in rows), key=key) == sorted(back, key=key) and known.found(known.unpack(known.pack(put)), 2, 60, 20) == full, "the stored games aren't the played ones"
    return len(rows)


def files():
    """The folder's networks: every one is there and the one that is named."""
    from boss import known, progress, settings, start

    came = {"four-seed%d" % pair.seeds[0]: pair.source for pair in settings.PAIRS.values()}  # 2026-12-31-family-psikyo's pairs
    assert sorted(known.TWO) == sorted(start.SOURCES) and {n.run: k for k, n in known.TWO.items()} == came and len({n.sha256 for n in known.TWO.values()}) == 8, "a network isn't beside the one it came from"
    alone = {"four-seed%d" % pair.seeds[1] for pair in settings.PAIRS.values()}  # the runs from nothing
    assert {n.run for n in known.NEVER.values()} == alone and {n.sort for n in known.NEVER.values()} == {known.ALONE} and len({n.sha256 for n in (*known.NEVER.values(), *known.TWO.values())}) == 16
    with tempfile.TemporaryDirectory() as tmp:
        made = {}
        for i, key in enumerate(("one", "other")):
            os.makedirs(os.path.join(tmp, key))
            for name in ("net.pt", "probe.npy"):
                with open(os.path.join(tmp, key, name), "wb") as f:
                    f.write(b"%d %s" % (i, name.encode()))
            sha = lambda name, key=key: progress.sha256(os.path.join(tmp, key, name))  # noqa: E731
            made[key] = start.Net("made up", key, known.LEARNT_BOTH, "net.pt", key, sha("net.pt"), sha("probe.npy"))
        assert start.given(tmp, "one", made)["sort"] == known.LEARNT_BOTH
        os.replace(os.path.join(tmp, "other", "net.pt"), os.path.join(tmp, "one", "net.pt"))
        for bad in (lambda: start.given(tmp, "one", made), lambda: known.nets(tmp)):
            try:
                bad()
                raise AssertionError("another network's file, or none, was taken")
            except start.Refused:
                pass
    return 3


def run(smoke):
    return "%d cases of the rule, %d of its range, %d games on the made-up game, %d of the files" % (rule(), luck(), plays(), files())
