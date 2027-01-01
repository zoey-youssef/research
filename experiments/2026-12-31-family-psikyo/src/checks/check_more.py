"""The looks added after the numbers (`boss.more`): what a range rules out, the odds of the marks at a spread, the gain over the frames and the other measures, on made-up logs and on drawn numbers."""

import copy
import math
import random

KIND = "planted fault"
WHAT = "a range rules out the sizes outside it and no other; the odds' quick range is Welch's as the marks have it, the odds answer to a planted gain and to the spread, and repeat to the bit; the gain over the frames is the question's own reading at the question's stretch and shows a planted early lead; a measure where more is better counts the better side the other way round; clears are counted by side; a log without the counters gives no row; the page says it is exploratory"


def run(smoke):
    from boss import answer, marks, more, settings, smoke as made

    M, n = settings.M, 0
    # What a range rules out.
    r = more.ruled(-0.038, 0.077)
    assert r == {"gains_out": [0.10, 0.15, 0.20], "gains_in": [0.05], "harms_out": [0.05, 0.10, 0.15, 0.20], "harms_in": []}, r
    r = more.ruled(-0.12, 0.30)
    assert r["gains_out"] == [] and r["harms_out"] == [0.15, 0.20] and r["harms_in"] == [0.05, 0.10], r
    n += 2
    # The quick range of the odds against the marks' own, on drawn numbers of unlike spreads.
    low0, step, qs = table = more.quantiles()
    rng = random.Random(3)
    for _ in range(200):
        a, b = [rng.gauss(0, rng.choice((0.01, 0.05, 0.3))) for _ in range(8)], [rng.gauss(0, 0.05) for _ in range(8)]
        df = marks.welch(a, b, marks.LEVEL)[3]
        at = (df - low0) / step
        k = min(int(at), len(qs) - 2)
        assert low0 <= df <= low0 + step * (len(qs) - 1) and abs(qs[k] + (at - k) * (qs[k + 1] - qs[k]) - marks.t_quantile(df, marks.LEVEL)) < 1e-4, df
    n += 1
    # The odds: a planted gain, the spread, and the same draws again.
    draws = 400 if smoke else 3000
    none, big, wide = more.odds(0.0, 0.04, draws, 1, None, table), more.odds(0.2, 0.04, draws, 1, None, table), more.odds(0.0, 0.12, draws, 1, None, table)
    assert abs(sum(none.values()) - 100) < 1e-9 and none[marks.NO] > 85 and none[marks.YES] + none[marks.HARM] < 8, none
    assert big[marks.YES] > 99 and more.odds(-0.2, 0.04, draws, 1, None, table)[marks.HARM] > 99, big
    assert wide[marks.NO] < 10 and wide[marks.UNCLEAR] > 80, wide
    assert more.odds(0.0, 0.04, draws, 1, None, table) == none and more.odds(0.0, 0.04, draws, 2, None, table) != none
    assert more.odds(0.0, 0.04, draws, 1, 0.12, table)[marks.NO] < none[marks.NO]
    slow = random.Random(1)  # the same draws read by `marks.welch` itself
    count = 0
    for _ in range(draws):
        new = [slow.gauss(0.0, 0.04) for _ in range(8)]
        src = [math.log(1 - 0.05) + slow.gauss(0.0, 0.04) for _ in range(8)]
        g, lo, hi, _ = marks.welch(src, new, marks.LEVEL)
        count += marks.said(g, lo, hi, sum(x < marks.mean(new) for x in src), sum(x > marks.mean(new) for x in src)) == marks.YES
    assert abs(more.odds(0.05, 0.04, draws, 1, None, table)[marks.YES] - 100.0 * count / draws) < 1e-9
    n += 6
    # The gain over the frames, on made-up logs with a gain that is there from the start.
    agents = made.agents(gain=0.1)
    got = answer.answers(agents)["faster"]
    over = more.over_frames(agents, 10 * M)
    assert [o["span"] for o in over] == [(k * M, (k + 2) * M) for k in range(9)], [o["span"] for o in over]
    last = over[-1]
    assert abs(last["gain"] - got["gain"]) < 1e-12 and last["range"] == got["range"] and last["ahead"] == got["ahead"], (last, got["gain"])
    early = copy.deepcopy(agents)  # a lead that is gone after 5M: the sources lose as many ships as they did, the agents from nothing fewer
    for a in early.values():
        for row in a["feed"]:
            if a["source"] is None and row["frames"] > 5 * M:
                row["counted"]["ships_stage1"] *= 0.9
    shrunk = more.over_frames(early, 10 * M)
    assert shrunk[0]["gain"] == over[0]["gain"] and shrunk[-1]["gain"] < over[-1]["gain"] - 0.05 and shrunk[2]["gain"] == over[2]["gain"], (shrunk[0], shrunk[-1])
    n += 3
    # The other measures.
    span = marks.QUESTIONS["faster"]
    rows = {c["what"]: c for c in more.compared(agents, span)}
    plan = rows[more.MEASURES[0][0]]
    assert abs(plan["change"] + got["gain"]) < 1e-12 and plan["better"] == got["ahead"] and plan["range"] == [-got["range"][1], -got["range"][0]], plan
    assert more.MEASURES[1][0] not in rows and more.MEASURES[6][0] not in rows, sorted(rows)  # the made-up logs don't hold the counters of the way and the boss
    rich = copy.deepcopy(agents)
    for a in rich.values():
        for row in a["feed"]:
            src = a["source"] is not None
            f = 1 + 0.01 * (a["seed"] % 10)  # the same for the two agents of a pair
            row["counted"].update({"ships_before": (10 if src else 5) * f, "frames_before": 1000, "ships_at": (5 if src else 10) * f, "frames_at": 1000, "bombs_used": 7, "clears": 1 if src and a["seed"] == 11 else 0})
            row["games"] = {"games": 10, "return": 20.0, "score": 2000.0 if src else 1000.0 * (1 + 0.01 * a["seed"])}
    rows = {c["what"]: c for c in more.compared(rich, span)}
    before, at, score = (rows[more.MEASURES[k][0]] for k in (1, 2, 4))
    assert abs(before["change"] - 1.0) < 1e-9 and before["better"] == 0 and abs(at["change"] + 0.5) < 1e-9 and at["better"] == 8, (before, at)
    assert score["change"] > 0.5 and score["better"] == 8 and more.MEASURES[6][0] not in rows, score  # every agent used as many bombs: no range, no row
    marks.rows(rich["four-seed21"]["feed"], span)[-1]["counted"]["bombs_used"] = 9
    assert {c["what"]: c for c in more.compared(rich, span)}[more.MEASURES[6][0]]["better"] is None
    cleared = more.cleared(rich, span)
    k = len(marks.rows(rich["four-seed11"]["feed"], span))
    assert cleared["sources"] == {"each": [k] + [0] * 7, "clears": k, "games": 8 * 10 * k, "agents": 1} and cleared["fresh"]["clears"] == 0 and more.cleared(agents, span) is None, cleared
    m = more.measures(rich["four-seed21"]["feed"], span)
    assert abs(m["before"] - 5 * 1.01 / (1000 / marks.FPS / 60)) < 1e-9 and abs(m["bombs"] - (7 * k + 2) / (10 * k)) < 1e-12 and m["number"] == marks.number(rich["four-seed21"]["feed"], span), m
    only = {name: {**a, "feed": [{**row, "counted": {k: v for k, v in row["counted"].items() if not k.endswith("stage2")}} for row in a["feed"]]} for name, a in agents.items()}
    assert abs(answer.beyond(agents, span) - 0.25) < 1e-9 and answer.beyond(only, span) == 0 and "no agent clears" in answer.reads(0) and "0.11%" in answer.reads(0.0011)
    n += 7
    # The whole, and its page.
    found = more.found(rich, answer.answers(rich)["faster"], draws)
    title, lines = more.page(found)
    text = "\n".join(lines)
    assert "Added after the numbers" in title and lines[0].startswith("**Exploratory") and "8M to 10M | " in text and "Stage 1 cleared" in text and "ruled out" in text, title
    assert set(found["odds"]) == {"measured", "measured, each side its own", "plan"} and abs(found["spread"]["fresh"] - more.spread(answer.numbers(rich, span)[1])) < 1e-12
    bare = more.page(more.found(agents, got, draws))[1]
    assert any("the logs don't hold the count" in x for x in bare)
    n += 3
    return "%d cases of the looks added after the numbers" % n
