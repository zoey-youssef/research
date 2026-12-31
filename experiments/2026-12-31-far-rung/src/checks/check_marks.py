"""The reading (`boss.marks`) on made-up logs and numbers: for one seed a source against 4 fresh agents, which this half uses, and for two seeds a source against 8, which the second half and the family
test use; each mark on both sides of each of its conditions; the kinds apart; the range against values worked out by hand."""

import math
import random

KIND = "reference, planted fault"
WHAT = "an agent's number is the ships lost a minute in the log's stretch from 8M to 10M frames and nothing else, and a log with a missing line there gives none; each mark comes out on the right side of each of its conditions, for 1 seed a source against 4 fresh agents and for 2 against 8, with the source as the unit; Student's t against its table; the range against a hand-worked case; a split by kind is said"

M = 1_000_000


def feed(ships, until=10_002_432, line=409_600, game="batsugunsp", without=()):
    """A run's feed as the trainers write it: ``ships(frames)`` lost in each line's minute of play."""
    from boss import shared

    return [{"frames": k * line, "game": game, "counted": {"frames_before": 60 * shared.FPS[game], "ships_before": ships(k * line)}, "games": {"games": 1, "return": 5.0}} for k in range(1, until // line + 1) if k * line not in without]


def refused(f):
    try:
        f()
    except ValueError:
        return True
    return False


def run(smoke):
    from boss import marks, settings

    # The number: the last stretch alone, whatever came before; the earlier one for the page.
    log = feed(lambda f: 3.0 if 8 * M < f <= 10 * M else 5.0 if 4 * M < f <= 6 * M else 9.0)
    assert abs(marks.number(log) - 3.0) < 1e-9 and abs(marks.number(log, marks.EARLY) - 5.0) < 1e-9 and marks.SPAN == (8 * M, 10 * M) and settings.FULL.ends_at == marks.SPAN[1]
    assert log[-1]["frames"] == 9_830_400 and refused(lambda: marks.number(log[:-1])) and refused(lambda: marks.number(feed(lambda f: 3.0, without=(8_601_600,)))), "a log with a line missing gave a number"
    assert refused(lambda: marks.number(feed(lambda f: 0.0))), "no ships lost gave a number: its logarithm isn't one"
    assert abs(marks.number(feed(lambda f: 2.0 if f <= 9 * M else 4.0)) - (2 * 2.0 + 3 * 4.0) / 5) < 1e-9, "ships over minutes, of the whole stretch"  # its lines end at 8.19M and 8.60M, then 9.01M, 9.42M and 9.83M
    # Student's t.
    for df, want in ((1, 12.7062), (2, 4.3027), (3, 3.1824), (6, 2.4469), (14, 2.1448), (30, 2.0423)):
        assert abs(marks.t_quantile(df) - want) < 5e-5, (df, marks.t_quantile(df))
    assert marks.t_quantile(3) > marks.t_quantile(3.5) > marks.t_quantile(4)
    # A hand-worked case: logs 0, 0, 0.2, 0.2 against 0.3, 0.3, 0.5, 0.5: means 0.1 and 0.4, each variance of the mean (4 * 0.01 / 3) / 4, 6 degrees of freedom.
    e = math.exp
    got = marks.read([[e(0.0)], [e(0.0)], [e(0.2)], [e(0.2)]], [e(0.3), e(0.3), e(0.5), e(0.5)])
    half = 2.446912 * math.sqrt(2 * 0.04 / 3 / 4)
    assert abs(got["df"] - 6) < 1e-9 and abs(got["gain"] - (1 - e(-0.3))) < 1e-12 and abs(got["range"][0] - (1 - e(-0.3 + half))) < 1e-6 and abs(got["range"][1] - (1 - e(-0.3 - half))) < 1e-6, got
    assert got["reading"] == marks.YES and (got["ahead"], got["behind"]) == (4, 0) and abs(got["of"][0] - (1 - e(-0.4))) < 1e-12 and abs(got["kinds"]["taught"] - (1 - e(-0.4))) < 1e-12 and got["split"] is None

    cases = 0
    for seeds, fresh_n in ((1, 4), (2, 8)):
        spread = [0.02 * (k - (fresh_n - 1) / 2) for k in range(fresh_n)]  # logs around 0
        fresh = [e(x) for x in spread]

        def sources(logs, seeds=seeds):
            """Four sources at these logs; with two seeds a source they lie 0.3 apart around it, which mustn't widen the range: the source is the unit."""
            return [[e(x)] if seeds == 1 else [e(x - 0.15), e(x + 0.15)] for x in logs]

        said = lambda logs: marks.read(sources(logs), fresh)  # noqa: E731
        tight = lambda at: [at - 0.015, at - 0.005, at + 0.005, at + 0.015]  # noqa: E731
        ten, more = -math.log(0.9), math.log(1.1)  # 10% fewer ships lost, and 10% more
        for logs, want, why in (
            (tight(-ten - 0.001), marks.YES, "a gain just over 10%"), (tight(-ten + 0.001), marks.NO, "a gain just under 10%, and a range within 15%"),
            (tight(more + 0.001), marks.HARM, "just over 10% more ships lost"), (tight(more - 0.001), marks.NO, "just under 10% more"), (tight(0.0), marks.NO, "no gain, tightly"),
            ([-0.9, -0.9, 0.05, 0.05], marks.UNCLEAR, "a large gain of two sources alone: 2 ahead"), ([-0.6, -0.5, -0.4, 0.5], marks.UNCLEAR, "3 ahead, and a range that holds 0"),
            ([-0.4, -0.3, -0.2, -0.1], marks.YES, "all ahead"), ([0.4, 0.3, 0.2, 0.1], marks.HARM, "all behind"), ([-0.3, 0.3, -0.3, 0.3], marks.UNCLEAR, "wide and about none"),
            # With 4 sources, three ahead by the same and one behind have a range that holds 0 whatever the gain (t is at most 3, under the 3.18 of 3 degrees of freedom): a "yes" needs all four ahead.
            ([-0.25, -0.25, -0.25, 0.004], marks.UNCLEAR, "3 of 4 ahead, one just behind"), ([0.25, 0.25, 0.25, -0.004], marks.UNCLEAR, "3 of 4 behind, one just ahead"),
            (tight(-0.14), marks.YES, "a gain of 13%, whose range passes 15%"), ([-0.15, 0.03, -0.03, 0.15], marks.UNCLEAR, "none, with a range past 15%"),
        ):
            got = said(logs)
            assert got["reading"] == want, "%d seeds a source, %s: %s" % (seeds, why, got)
            assert got["ahead"] == sum(x < 0 for x in logs) and got["behind"] == sum(x > 0 for x in logs) and abs(got["df"] - marks.read([[e(x)] for x in logs], fresh)["df"]) < 1e-6, "the seeds, not the sources, were the unit"
            cases += 1
        # The fresh agents' own spread decides too: the same sources against agents that differ more.
        wide = [e(x * 12) for x in spread]
        assert marks.read(sources(tight(-0.2)), fresh)["reading"] == marks.YES and marks.read(sources(tight(-0.2)), wide)["reading"] == marks.UNCLEAR
        # The kinds apart.
        assert said([-0.3, -0.3, 0.1, 0.1])["split"] == "the taught sources alone are ahead" and said([0.1, 0.1, -0.3, -0.3])["split"] == "the untaught sources alone are ahead"
        assert said([-0.3, 0.1, -0.3, 0.1])["split"] is None and said([-0.3, -0.3, -0.3, 0.1])["split"] is None and said([-0.3, -0.3, 0.1, 0.1])["kinds"]["taught"] > 0.25 > 0 > said([-0.3, -0.3, 0.1, 0.1])["kinds"]["untaught"]
        # Turned over, a "yes" is a "harm", and the gain and its range turn over; and the order of the agents within a side doesn't matter.
        rng = random.Random(seeds)
        for _ in range(200):
            logs = [rng.gauss(rng.choice((-0.2, 0.0, 0.2)), 0.08) for _ in range(4)]
            a, b = said(logs), said([-x for x in logs])
            assert (a["reading"] != marks.YES or b["reading"] == marks.HARM) and (a["reading"] != marks.HARM or b["reading"] != marks.HARM) and abs((1 - a["gain"]) * (1 - b["gain"]) - 1) < 1e-9, (logs, a, b)
            assert abs((1 - a["range"][0]) * (1 - b["range"][1]) - 1) < 1e-9 and (a["ahead"], a["behind"]) == (b["behind"], b["ahead"])
            mixed = marks.read(rng.sample(sources(logs)[:2], 2) + rng.sample(sources(logs)[2:], 2), rng.sample(fresh, fresh_n))
            assert mixed["reading"] == a["reading"] and abs(mixed["gain"] - a["gain"]) < 1e-12 and abs(mixed["range"][0] - a["range"][0]) < 1e-9
            assert a["range"][0] < a["gain"] < a["range"][1]
        cases += 2
    assert refused(lambda: marks.read([[1.0]] * 3, [1.0, 2.0])) and refused(lambda: marks.read([[1.0], [1.0], [1.0], [1.0, 2.0]], [1.0, 2.0])) and refused(lambda: marks.read([[1.0]] * 4, [1.0])) and refused(lambda: marks.read([[1.0]] * 4, [1.0, 1.0]))
    return "the number of a log, 6 points of Student's t, a hand-worked range, %d cases of the marks for 1 and for 2 seeds a source" % cases
