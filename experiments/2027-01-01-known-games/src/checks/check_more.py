"""The looks added after the numbers (`boss.more`): what a range rules out, the odds of the marks at a spread, the gain over the frames and the other measures, on made-up logs and on drawn numbers."""

import copy
import math
import random

KIND = "planted fault"
WHAT = "a range rules out the sizes outside it and no other; the odds' quick range is Welch's as the marks have it, the odds answer to a planted gain and to the spread, and repeat to the bit; the gain over the frames is the question's own reading at the question's stretch and shows a planted early lead; a measure where more is better counts the better side the other way round; the way and the boss are read a game and a ship; clears are read by agent, with an exact rank test that is right on worked cases; the part of the gain that is cleared games is the ships lost a game; a log without the counters gives no row; the page says it is exploratory"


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
    name = {key: what for what, key, _ in more.MEASURES}
    plan = rows[name["number"]]
    assert abs(plan["change"] + got["gain"]) < 1e-12 and plan["better"] == got["ahead"] and plan["range"] == [-got["range"][1], -got["range"][0]], plan
    assert name["way"] not in rows and name["bombs"] not in rows and more.named(agents, span) is None, sorted(rows)  # the made-up logs don't hold the counters of the way and the boss
    rich = copy.deepcopy(agents)
    for a in rich.values():
        for row in a["feed"]:
            src = a["source"] is not None
            f = 1 + 0.01 * (a["seed"] % 10)  # the same for the two agents of a pair
            row["counted"].update({"ships_before": (10 if src else 5) * f, "frames_before": 1000, "ships_at": 5 if src else 10, "frames_at": 1000 * f, "bombs_used": 7, "clears": 0})
            row["games"] = {"games": 10, "return": 20.0, "score": 2000.0 if src else 1000.0 * (1 + 0.01 * a["seed"])}
    k = len(marks.rows(rich["four-seed11"]["feed"], span))
    for who, clears in (("four-seed11", 0), ("four-seed12", 3), ("four-seed13", 4), ("four-seed14", 5), ("four-seed15", 6), ("four-seed16", 7), ("four-seed17", 8), ("four-seed18", 9), ("four-seed22", 2), ("four-seed23", 1)):
        marks.rows(rich[who]["feed"], span)[0]["counted"]["clears"] = clears
    rows = {c["what"]: c for c in more.compared(rich, span)}
    way, boss, score = (rows[name[key]] for key in ("way", "boss", "score"))
    assert abs(way["change"] - 1.0) < 1e-9 and way["better"] == 0 and abs(boss["change"] - 1.0) < 1e-9 and boss["better"] == 8, (way, boss)  # twice the ships on the way; half the ships at the boss in as many frames
    assert score["change"] > 0.5 and score["better"] == 8 and name["bombs"] not in rows, score  # every agent used as many bombs: no range, no row
    marks.rows(rich["four-seed21"]["feed"], span)[-1]["counted"]["bombs_used"] = 9
    assert {c["what"]: c for c in more.compared(rich, span)}[name["bombs"]]["better"] is None
    m = more.measures(rich["four-seed21"]["feed"], span)
    assert abs(m["way"] - 5 * 1.01 / 10) < 1e-9 and abs(m["boss"] - 1000 * 1.01 / 10) < 1e-9 and abs(m["bombs"] - (7 * k + 2) / (10 * k)) < 1e-12 and m["number"] == marks.number(rich["four-seed21"]["feed"], span), m
    # The three named measures: clears by agent with the rank test, the way, the boss, and the part of the gain that is cleared games.
    nm = more.named(rich, span)
    c = nm["clears"]
    assert c["counts"] == {"sources": [42, 80 * k], "fresh": [3, 80 * k]} and c["above"] == 7 and abs(c["sources"][1] - 3 / (10 * k)) < 1e-12 and c["fresh"][1] == 2 / (10 * k), c
    assert abs(c["p"] - more.p_rank(c["sources"], c["fresh"])) < 1e-12 and 0 < c["p"] < 0.05 and c["follows"] is not None, c
    assert abs(nm["way"]["change"] - 1.0) < 1e-9 and nm["way"]["p"] < 1e-6 and nm["boss"]["better"] == 8 and abs(nm["bent"]["gain"] - got["gain"]) < 1e-12, nm
    ships = lambda who: marks.mean([math.log(more.measures(rich[x]["feed"], span)["ships"]) for x in who])  # noqa: E731
    by, fresh = answer.sides(rich)
    assert abs(nm["bent"]["ships"] - (1 - math.exp(ships(list(by.values())) - ships(fresh)))) < 1e-12
    # The two tests against worked cases: two groups apart, the same group twice, and ties.
    assert abs(more.p_rank([5, 6, 7, 8], [1, 2, 3, 4]) - 2 / 70) < 1e-12 and more.p_rank([1, 2, 3, 4], [1, 2, 3, 4]) == 1.0 and abs(more.p_rank([0, 0, 0, 1], [0, 0, 0, 0]) - 1.0) < 1e-12
    assert abs(more.p_rank([1, 3, 5, 9], [2, 4, 6, 7]) - more.p_rank([2, 4, 6, 7], [1, 3, 5, 9])) < 1e-12
    assert abs(more.p_welch([1.0, 2.0, 3.0, 4.0], [1.0, 2.0, 3.0, 4.0]) - 1.0) < 1e-9 and abs(more.p_welch([1.0, 2.0, 3.0], [2.0, 3.0, 4.0]) - 0.28786) < 1e-4  # t = -1.2247, 4 degrees of freedom
    a0, b0 = [0.1, 0.3, 0.2, 0.5, 0.4, 0.35, 0.15, 0.45], [0.6, 0.9, 0.7, 0.55, 0.8, 0.75, 0.65, 0.95]
    g0, lo0, hi0, _ = marks.welch(a0, b0, 0.95)
    assert more.p_welch(a0, b0) < 0.05 and (hi0 < 0 or lo0 > 0)  # p under 0.05 where the 95% range excludes no difference
    lines = more.named_lines(nm, True) + more.named_lines(nm, False)
    sp = nm["split"]
    assert abs(sp["sources"]["frames_before"] - 100) < 1e-9 and abs(sp["fresh"]["ships_at"] - 1.0) < 1e-9 and abs(sp["sources"]["ships_before"] - marks.mean([1.0 * (1 + 0.01 * (x % 10)) for x in range(11, 19)])) < 1e-9, sp
    assert nm["together"] is not None and -1 <= nm["together"] <= 1 and any("All of the three" in x and "stage 1 cleared and in ships lost on the way and in frames at the boss for each ship" in x for x in lines), nm["together"]
    assert "5.0% of the games cleared" not in answer.reads(0.01, 0.01) and "1.0% of the games cleared stage 1" in answer.reads(0.01, 0.01) and "not nearly all" in answer.reads(0.0126, 0.075) and "nearly every game" in answer.reads(0.0011, None)
    assert answer.clearing(agents, span) is None and abs(answer.clearing(rich, span) - 45 / (160 * k)) < 1e-12
    assert any("42 times in %d games" % (80 * k) in x for x in lines) and any("one finding, not two" in x for x in lines) and any("named these three before" in x for x in lines) and any("found after the numbers" in x for x in lines)
    only = {name_: {**a, "feed": [{**row, "counted": {k_: v for k_, v in row["counted"].items() if not k_.endswith("stage2")}} for row in a["feed"]]} for name_, a in agents.items()}
    assert abs(answer.beyond(agents, span) - 0.25) < 1e-9 and answer.beyond(only, span) == 0 and "no agent clears" in answer.reads(0) and "0.11%" in answer.reads(0.0011)
    assert more.end_of(agents) % M == 0 and more.end_of(agents) >= max(a["feed"][-1]["frames"] for a in agents.values()) > more.end_of(agents) - M
    assert "no frames are saved" in answer.frames_words({"kind": "frames", "frames": 0, "side": "sources"}) and "2M frames ahead" in answer.frames_words({"kind": "frames", "frames": 2 * M, "side": "sources"})
    n += 18
    # The whole, and its page; and the section of the second question's stretch.
    found = more.found(rich, answer.answers(rich)["faster"], draws)
    title, lines = more.page(found)
    text = "\n".join(lines)
    assert "Added after the numbers" in title and lines[0].startswith("**Exploratory") and "8M to 10M | " in text and "Stage 1 cleared" in text and "ruled out" in text and "at each side's own spread" in text, title
    assert set(found["odds"]) == {"measured", "measured, each side its own", "plan"} and abs(found["spread"]["fresh"] - more.spread(answer.numbers(rich, span)[1])) < 1e-12
    bare = more.page(more.found(agents, got, draws))[1]
    lasts = answer.answers(agents)["lasts"]
    none = more.named_page(agents, lasts)
    assert any("the logs don't hold the counts" in x for x in bare) and any("the logs don't hold the counts" in x for x in none[1]) and any("What the range rules out at 18M to 20M" in x for x in none[1])
    later = more.named_page(rich, answer.answers(rich)["lasts"])
    assert later[0].startswith("Named before its numbers") and any("named these three before" in x for x in later[1]) and any("ruled out" in x for x in later[1]), later[0]
    b = nm["bent"]
    assert abs((1 - b["gain"]) - (1 - b["ships"]) * (1 - b["rest"])) < 1e-12 and any("with as many lost a game on both sides" in x for x in later[1]), b
    n += 6
    return "%d cases of the looks added after the numbers" % n
