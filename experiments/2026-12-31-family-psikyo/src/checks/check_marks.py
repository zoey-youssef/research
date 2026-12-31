"""The readings (`boss.marks`) on made-up logs and numbers: an agent's number of stage 1 over each stretch; each mark on both sides of each of its conditions, with eight sources against eight agents from
nothing; the look, the game check, the parking rule and its field, the kinds' range, the entropy mark, the frames saved and the advice after 10M; the range against values worked out by hand."""

import math
import random

KIND = "reference, hand-worked, planted fault"
WHAT = "an agent's number is the ships lost a minute in stage 1 over the rows of a stretch and nothing else, and a log with a missing row there gives none; yes, harm, no and unclear on both sides of each condition (5%, the range and 0, 6 of 8, within 10%), a result that meets yes and no reads yes; the look's marks (10%, the 99% range, 7 of 8); the game check on both sides; the parking rule at 0.24 and 6 of 8, and the share of decisions without a direction read off the game's own action table; the kinds' range and the headline; the entropy mark at 2.0; the frames saved, middle to middle, at both borders (the same curve 0, there from the first stretch over 8M); every reading at 10M advises going on; Welch's range by hand"

M = 1_000_000
ROW = 409_600


def feed(ships, until=20_004_864, game="s1945", without=(), other=7.0, still=lambda f: 0.1):
    """A run's feed as the trainers write it: ``ships(frames)`` lost in stage 1 in each row's minute of play there, ``other`` in a minute of every later stage."""
    from boss import marks

    return [{"frames": k * ROW, "game": game, "no_direction_share": still(k * ROW), "entropy": 3.0, "counted": {"frames_stage1": 60 * marks.FPS, "ships_stage1": ships(k * ROW), "frames_stage2": 60 * marks.FPS, "ships_stage2": other, "frames_before": 30 * marks.FPS, "ships_before": 1.0}, "games": {"games": 1, "return": 5.0}} for k in range(1, until // ROW + 1) if k * ROW not in without]


def refused(f):
    try:
        f()
    except ValueError:
        return True
    return False


def numbers():
    from boss import marks, settings
    from gthrl import strikers

    assert marks.ROW == ROW == settings.FULL.feed_every * settings.PER and marks.FPS == strikers.FPS == 59.29 and marks.STAGE == 1
    assert (marks.FIRST, marks.LOOK, marks.FASTER, marks.LASTS) == ((0, ROW), (3 * M, 5 * M), (8 * M, 10 * M), (18 * M, 20 * M)) and marks.QUESTIONS == {"faster": marks.FASTER, "lasts": marks.LASTS}
    assert [marks.covers(s) for s in (marks.FIRST, marks.LOOK, marks.FASTER, marks.LASTS)] == [(0, 409_600), (2_867_200, 4_915_200), (7_782_400, 9_830_400), (17_612_800, 19_660_800)], "the frames that the stretches hold"
    assert all(-(-end // settings.PER) * settings.PER >= marks.covers(span)[1] for end, span in zip(settings.PASSES, (marks.LOOK, marks.FASTER, marks.LASTS))), "a pass ends before its stretch's last row"
    # Each stretch alone, whatever came before or after; stage 1 alone, whatever the other stages lose.
    log = feed(lambda f: 1.0 if f <= ROW else 5.0 if 3 * M < f <= 5 * M else 3.0 if 8 * M < f <= 10 * M else 2.0 if 18 * M < f <= 20 * M else 9.0)
    assert [round(marks.number(log, s), 9) for s in (marks.FIRST, marks.LOOK, marks.FASTER, marks.LASTS)] == [1.0, 5.0, 3.0, 2.0]
    assert marks.number(feed(lambda f: 3.0, other=70.0), marks.FASTER) == marks.number(feed(lambda f: 3.0, other=0.0), marks.FASTER), "the later stages' ships are in the number"
    assert abs(marks.number(feed(lambda f: 2.0 if f <= 9 * M else 4.0), marks.FASTER) - (2 * 2.0 + 3 * 4.0) / 5) < 1e-9, "ships over minutes, of the whole stretch"  # its rows end at 8.19M and 8.60M, then 9.01M, 9.42M and 9.83M
    short = feed(lambda f: 3.0, until=10_002_432)
    assert short[-1]["frames"] == 9_830_400 and abs(marks.number(short, marks.FASTER) - 3.0) < 1e-9 and refused(lambda: marks.number(short, marks.LASTS)) and refused(lambda: marks.number(short[:-1], marks.FASTER))
    assert refused(lambda: marks.number(feed(lambda f: 3.0, without=(8_601_600,)), marks.FASTER)) and refused(lambda: marks.number(log + [log[23]], marks.FASTER)), "a log with a row missing or twice gave a number"
    assert refused(lambda: marks.number(feed(lambda f: 0.0), marks.FASTER)), "no ships lost gave a number: its logarithm isn't one"
    assert abs(marks.share(feed(lambda f: 3.0, still=lambda f: 0.5 if f <= 9 * M else 0.0), marks.FASTER) - 0.2) < 1e-12
    two = [{"frames": r["frames"], "by_game": {"s1945": r, "gunbird": {**r, "counted": {}}}} for r in feed(lambda f: 3.0)]
    assert abs(marks.number(two, marks.FASTER) - 3.0) < 1e-9, "a log of several games"
    return 12


def students():
    from boss import marks

    for df, want in ((1, 12.7062), (2, 4.3027), (3, 3.1824), (6, 2.4469), (14, 2.1448), (30, 2.0423)):
        assert abs(marks.t_quantile(df, 0.95) - want) < 5e-5, (df, marks.t_quantile(df, 0.95))
    for df, want in ((6, 3.7074), (14, 2.9768)):
        assert abs(marks.t_quantile(df, 0.99) - want) < 5e-5, (df, marks.t_quantile(df, 0.99))
    assert marks.t_quantile(3, 0.95) > marks.t_quantile(3.5, 0.95) > marks.t_quantile(4, 0.95)


def sides(logs, fresh=None):
    """({source: e to its logarithm}, [the fresh agents' numbers]): the sources in the plan's order, the fresh agents at 0 unless given."""
    from boss import settings

    return dict(zip(settings.SOURCES, map(math.exp, logs))), [math.exp(x) for x in (fresh or [0.0] * 8)]


def reads():
    from boss import marks, settings

    e, n = math.exp, 0
    # By hand: the sources' logarithms -0.4 and -0.2, four each, against 0.1 and -0.1, four each: means -0.3 and 0, each variance of the mean (8 * 0.01 / 7) / 8, 14 degrees of freedom.
    got = marks.read(*sides([-0.4, -0.2] * 4, [0.1, -0.1] * 4))
    half = 2.144787 * math.sqrt(2 * 0.01 / 7)
    assert abs(got["df"] - 14) < 1e-9 and abs(got["gain"] - (1 - e(-0.3))) < 1e-12 and abs(got["range"][0] - (1 - e(-0.3 + half))) < 1e-6 and abs(got["range"][1] - (1 - e(-0.3 - half))) < 1e-6, got
    assert (got["reading"], got["short"], got["ahead"], got["behind"], got["headline"]) == (marks.YES, "ahead", 8, 0, "yes") and abs(got["of"]["A1"] - (1 - e(-0.4))) < 1e-12 and abs(got["of"]["B2"] - (1 - e(-0.2))) < 1e-12
    # The kinds: A is A1 and A2, the first and the fifth of the order, both at -0.4 here, as C's two; B's and D's are at -0.2.
    assert sorted(got["kinds"]) == ["A", "B", "C", "D"] and all(abs(got["kinds"][k] - (1 - e(x))) < 1e-12 for k, x in (("A", -0.4), ("B", -0.2), ("C", -0.4), ("D", -0.2))) and got["general"] is True
    # By hand again: the four kinds' means -0.4, -0.2, -0.4, -0.2 against the eight fresh agents: variances of the means (4 * 0.01 / 3) / 4 and (8 * 0.01 / 7) / 8.
    va, vb = 0.01 / 3, 0.01 / 7
    khalf = marks.t_quantile((va + vb) ** 2 / (va**2 / 3 + vb**2 / 7), 0.95) * math.sqrt(va + vb)
    assert abs(got["kinds_range"][0] - (1 - e(-0.3 + khalf))) < 1e-9 and abs(got["kinds_range"][1] - (1 - e(-0.3 - khalf))) < 1e-9 and got["kinds_range"][0] < got["range"][0], "the kinds' range is the wider one"
    # A source exactly at the fresh mean is neither ahead nor behind.
    at = marks.read({k: 1.0 if k == "A1" else 0.8 for k in settings.SOURCES}, [1.0] * 8)  # the fresh agents' mean is exactly 1, and they don't differ: the range is the sources' alone
    assert (at["ahead"], at["behind"]) == (7, 0) and abs(at["df"] - 7) < 1e-9

    def said(logs, fresh=None, **k):
        return marks.read(*sides(logs, fresh), **k)

    spread = [0.01, -0.01] * 4  # a narrow range around the mean
    of = lambda mean, by=spread: [mean + x for x in by]  # noqa: E731
    lg = lambda gain: math.log(1 - gain)  # noqa: E731  the logarithm that gives a gain
    # Yes: the gain on both sides of 5%.
    assert said(of(lg(0.0501)), spread)["reading"] == marks.YES and said(of(lg(0.0499)), spread)["reading"] == marks.NO
    # Yes: the range and 0. A wide spread with the same gain is unclear.
    wide = [0.5, -0.5] * 4
    assert said(of(lg(0.2)), wide)["range"][0] < 0 and said(of(lg(0.2)), wide)["reading"] == marks.UNCLEAR
    # Yes: 6 of 8 ahead, against 5 with a range that excludes 0 all the same.
    six, five = [-0.3] * 6 + [0.02, 0.02], [-0.4] * 5 + [0.02, 0.02, 0.02]
    for logs, ahead, want in ((six, 6, marks.YES), (five, 5, marks.UNCLEAR)):
        got = marks.read(dict(zip(settings.SOURCES, map(e, logs))), [e(x) for x in ([0.001, -0.001] * 4)])
        assert (got["ahead"], got["reading"]) == (ahead, want) and got["range"][0] > 0 and got["gain"] > 0.05, got
    # Harm, mirrored: 5% more ships, the range, 6 of 8 behind.
    assert said(of(math.log(1.0501)), spread)["reading"] == marks.HARM and said(of(math.log(1.0499)), spread)["reading"] == marks.NO and said(of(math.log(1.3)), wide)["reading"] == marks.UNCLEAR
    for logs, behind, want in (([-x for x in six], 6, marks.HARM), ([-x for x in five], 5, marks.UNCLEAR)):
        got = marks.read(dict(zip(settings.SOURCES, map(e, logs))), [e(x) for x in ([0.001, -0.001] * 4)])
        assert (got["behind"], got["reading"], got["short"]) == (behind, want, marks.SHORT[want]) and got["range"][1] < 0, got
    # No: the whole range within 10% either way, on both sides of each end.
    mid = [0.06, -0.06] * 4  # a range of about 7% either way
    r = said(of(0.0, mid), mid)
    assert r["reading"] == marks.NO and r["short"] == "level" and -0.10 < r["range"][0] < 0 < r["range"][1] < 0.10
    for shift in (0.04, -0.04):  # one end past 10%, the gain itself still under 5%
        r = said(of(shift, mid), mid)
        assert r["reading"] == marks.UNCLEAR and abs(r["gain"]) < 0.05 and (r["range"][0] < -0.10 or r["range"][1] > 0.10), r
    # A result that meets yes and no reads yes: a gain of 6% with a range inside 10%.
    r = said(of(lg(0.06)), spread)
    assert r["reading"] == marks.YES and 0 < r["range"][0] and r["range"][1] < 0.10
    # The kinds' range and the headline: two kinds far ahead and two level. Eight numbers exclude 0, four kinds' means don't.
    split = dict(zip(settings.SOURCES, map(e, [-0.5 if k[0] in "AB" else 0.02 for k in settings.SOURCES])))
    r = marks.read(split, [e(x) for x in spread])
    assert r["ahead"] == 4 and r["reading"] == marks.UNCLEAR  # 4 of 8: no yes, whatever the range
    lean = dict(zip(settings.SOURCES, map(e, [-0.6 if k[0] in "AB" else -0.02 + (0.001 if k[1] == "1" else -0.001) for k in settings.SOURCES])))
    r = marks.read(lean, [e(x) for x in spread])
    assert r["reading"] == marks.YES and r["general"] is False and r["kinds_range"][0] < 0 < r["kinds_range"][1] and r["headline"] == "yes for these eight networks; not shown for Gunbird training in general", r
    assert r["kinds"]["A"] > 0.4 > 0.05 > r["kinds"]["C"] > 0 and marks.headline(marks.HARM, False, False).startswith("harm for these eight networks") and marks.headline(marks.NO, False, False) == "no"
    # The parking rule: a yes stands with 6 of the 8 source agents under 0.24, and not with 5; 0.24 itself is not under it.
    yes = of(lg(0.2))
    still = lambda n, at=0.5: dict(zip(settings.SOURCES, [at] * n + [0.1] * (8 - n)))  # noqa: E731
    for n, parks in ((2, False), (3, True)):
        r = said(yes, spread, still=still(n))
        assert (r["reading"], r["moving"], r["parks"]) == (marks.YES, 8 - n, parks) and (r["headline"] == "helps, perhaps only by parking") == parks, r
    assert said(yes, spread, still=still(3, 0.24))["parks"] is True and said(yes, spread, still=still(3, 0.2399))["parks"] is False and said(yes, spread)["parks"] is False and said(yes, spread)["moving"] is None
    assert said(of(math.log(1.3)), spread, still=still(8))["headline"] == "harm", "the parking rule is for a yes"
    # What isn't eight sources by name against eight agents is refused.
    for bad in (lambda: marks.read({k: 1.0 for k in settings.SOURCES[:7]}, [1.0] * 8), lambda: marks.read({**{k: 1.0 for k in settings.SOURCES[:7]}, "E1": 1.0}, [1.0] * 8), lambda: marks.read({k: 1.0 for k in settings.SOURCES}, [1.0] * 7), lambda: marks.read({k: 1.0 for k in settings.SOURCES}, [1.0] * 8)):
        assert refused(bad)
        n += 1
    # At random, against the rule written out again.
    rng = random.Random(5)
    for _ in range(300):
        logs, fresh = [rng.gauss(rng.choice((-0.2, -0.06, 0.0, 0.06, 0.2)), rng.choice((0.02, 0.1))) for _ in range(8)], [rng.gauss(0, rng.choice((0.02, 0.1))) for _ in range(8)]
        r = said(logs, fresh)
        want = marks.YES if r["gain"] >= 0.05 and r["range"][0] > 0 and r["ahead"] >= 6 else marks.HARM if r["gain"] <= -0.05 and r["range"][1] < 0 and r["behind"] >= 6 else marks.NO if r["range"][0] >= -0.10 and r["range"][1] <= 0.10 else marks.UNCLEAR
        assert r["reading"] == want and r["range"][0] < r["gain"] < r["range"][1] and r["ahead"] + r["behind"] == 8
        n += 1
    return n + 30


def looks():
    from boss import marks, settings

    e = math.exp
    lg = lambda gain: math.log(1 - gain)  # noqa: E731
    spread = [0.01, -0.01] * 4
    early = lambda logs, fresh=spread: marks.early(dict(zip(settings.SOURCES, map(e, logs))), [e(x) for x in fresh])  # noqa: E731
    assert early([lg(0.1001) + x for x in spread])["early"] == marks.YES and early([lg(0.0999) + x for x in spread])["early"] is None, "the look's 10%"
    assert early([math.log(1.1001) + x for x in spread])["early"] == marks.HARM and early([math.log(1.0999) + x for x in spread])["early"] is None
    # 7 of 8, against 6 with the same gain and a 99% range that excludes 0.
    for logs, ahead, want in (([-0.4] * 7 + [0.02], 7, marks.YES), ([-0.5] * 6 + [0.02, 0.02], 6, None)):
        got = early(logs, [0.001, -0.001] * 4)
        assert (got["ahead"], got["early"]) == (ahead, want) and got["range"][0] > 0 and got["gain"] > 0.10, got
    # The 99% range: a spread at which the 95% range excludes 0 and the 99% one doesn't.
    mid = [0.085, -0.085] * 4
    src, new = dict(zip(settings.SOURCES, map(e, [-0.12 + x for x in mid]))), [e(x) for x in mid]  # a gain of 11%, half-widths of 0.097 and 0.135
    assert marks.read(src, new)["range"][0] > 0 > marks.early(src, new)["range"][0] and marks.read(src, new)["reading"] == marks.YES and marks.early(src, new)["early"] is None, "the look reads the 95% range"
    # The game check: fewer ships on average at 3M to 5M than in the agents' own first 0.4M, or it stops.
    assert marks.learning([3.0] * 8, [2.9] * 8)["learning"] is True and marks.learning([3.0] * 8, [3.0] * 8)["learning"] is False and marks.learning([3.0] * 8, [3.1] * 8)["learning"] is False
    got = marks.learning([2.0, 4.0] * 4, [1.0, 7.9] * 4)  # by the means of logarithms: 2.83 against 2.81
    assert got["learning"] is True and abs(got["first"] - 8**0.5) < 1e-9 and abs(got["later"] - 7.9**0.5) < 1e-9
    assert refused(lambda: marks.learning([3.0] * 7, [2.0] * 8))
    # The entropy mark, and the advice after 10M.
    assert marks.sure(1.999) and not marks.sure(2.0) and marks.SURE == 2.0
    assert marks.ADVICE == {marks.YES: "go on", marks.HARM: "go on", marks.UNCLEAR: "go on", marks.NO: "go on"}, "the advice isn't the plan's table"
    return 16


def saved():
    from boss import marks

    # Agents from nothing whose logarithm falls along a line, and sources that are where those are so many frames later.
    lost = lambda f: math.exp(1.4 - f / (10 * M))  # noqa: E731
    line = lambda ahead: marks.mean_curve([marks.curve(feed(lambda f: lost(f + ahead)), 10 * M)])  # noqa: E731
    fresh = line(0)
    level = dict(fresh)[10 * M]  # the agents from nothing over 8M to 10M
    assert [to for to, _ in fresh] == [k * M for k in range(2, 11)] and marks.curve(feed(lambda f: lost(f)), 10 * M)[-1][1] == marks.number(feed(lambda f: lost(f)), marks.FASTER)
    half = 250_000  # the log's rows come every 0.41M frames, so a stretch moved by 1M isn't the same rows moved: each border is tried a little to both sides
    for ahead in (1 * M, 2 * M, 3 * M, 5 * M):
        assert marks.frames_saved(line(ahead + half), level, 9 * M) == ("frames", ahead), (ahead, marks.frames_saved(line(ahead + half), level, 9 * M))
        assert marks.frames_saved(line(ahead - half), level, 9 * M) == ("frames", ahead - M), (ahead, marks.frames_saved(line(ahead - half), level, 9 * M))
    # Both borders: the agents from nothing against themselves are 0 frames ahead, and a side that is there from its first stretch is "over 8M".
    assert marks.frames_saved(fresh, level, 9 * M) == ("frames", 0), "the same curve is ahead of itself, or never there"
    assert marks.frames_saved(line(8 * M + half), level, 9 * M) == ("over", 8 * M) == marks.frames_saved(line(30 * M), level, 9 * M) and marks.frames_saved(line(8 * M - half), level, 9 * M) == ("frames", 7 * M)
    assert marks.frames_saved(line(-1 * M), level, 9 * M) == ("none", 0) == marks.frames_saved(line(-300_000), level, 9 * M), "a side that is behind is never there"
    assert marks.frames_saved(line(300_000), level, 9 * M) == ("frames", 0), "a small gain reads never there"
    # The second question's stretch, with logs to 20M.
    long = lambda ahead: marks.mean_curve([marks.curve(feed(lambda f: lost(f + ahead)), 20 * M)])  # noqa: E731
    assert marks.frames_saved(long(4 * M + half), dict(long(0))[20 * M], 19 * M) == ("frames", 4 * M) and marks.frames_saved(long(40 * M), dict(long(0))[20 * M], 19 * M) == ("over", 18 * M)
    # A gain as frames by the curve's own slope: the line falls by 0.1 in a million frames.
    for gain in (0.05, 0.10, -0.10):
        assert abs(marks.in_frames(gain, fresh, 9 * M) / (-math.log(1 - gain) * 10 * M) - 1) < 0.02, (gain, marks.in_frames(gain, fresh, 9 * M))
    assert marks.in_frames(0.05, [(to, 1.0) for to, _ in fresh], 9 * M) is None and marks.in_frames(0.05, fresh[-1:], 9 * M) is None
    return 14


def field():
    """The share of decisions without a direction, off the action table that the game is played by."""
    from boss import context, env, settings
    from gthrl import envs

    for game in (settings.GAME, "gunbird"):
        spec = env.Spec.of(game, settings.PROTOCOL)
        config, ways, can = envs.game_config(game), env.directions(spec), env.allowed(spec)
        shot, none = env.holds(spec, settings.SHOT_SLOT), [d == 0 for d in ways]
        only_shot = [a for a in range(config.n_actions) if can[a] and shot[a] and config.decode(a)[0] == 0 and not env.holds(spec, settings.BOMB_SLOT)[a]]
        steers = [a for a in range(config.n_actions) if can[a] and config.decode(a)[0] != 0]
        assert len(only_shot) == 1 and all(none[a] for a in only_shot) and not any(none[a] for a in steers) and sum(none[a] for a in range(config.n_actions) if can[a]) == 4 and len(steers) == 32, "%s: 4 of the 36 actions hold no direction" % game
        share = lambda actions: sum(none[a] for a in actions) / len(actions)  # noqa: E731
        assert share(only_shot * 9) == 1.0 and share(steers) == 0.0 and share(only_shot * 3 + steers[:9]) == 0.25
    ctx = context.Context({"scale": "smoke-far", "spec": dict(game="toy-back", protocol=settings.TOY_PROTOCOL), "device": "cpu", "state": "nowhere", "ram_cap_gb": 1.0, "silence_s": 1.0})
    assert ctx.undirected == [d == 0 for d in env.directions(ctx.spec)] and any(ctx.undirected) and not all(ctx.undirected)
    return 2


def run(smoke):
    n = numbers()
    students()
    n += reads() + looks() + saved() + field()
    return "%d cases of the numbers and the marks" % n
