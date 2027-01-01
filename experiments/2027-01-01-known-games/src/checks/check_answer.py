"""From logs to answers (`boss.answer`) on made-up logs of the sixteen agents: what the job on the PC decides at each pass's end, the readings with their metrics and page, and the gathering of the logs out
of the pairs' state folders."""

import copy
import json
import os
import tempfile

KIND = "planted fault"
WHAT = "after the first pass a look that reads neither goes on, an early yes is noted and goes on (with the parking rule's words when under 6 source agents move), an early harm stops, agents from nothing that aren't learning stop, and so does a run that began otherwise; after 10M comes the break, with the plan's advice for each reading; at 20M and at a later end nothing is decided; logs that don't reach a stretch give no reading of it and none of the other is lost; the logs gathered from state folders, and stored for the repository, give the same answers; the whole game's columns by hand, and rows without them; a yes with a rider doesn't lead to the pair's sentence; new games inside a piece are counted per agent and those at a mark aren't; fifteen agents, or a pair with two sources, give nothing"


def run(smoke):
    from boss import answer, marks, progress, settings, smoke as made

    M, n = settings.M, 0
    first, second, last = settings.PASSES
    # After the first pass.
    for gain, code, stops, notes in ((0.0, 0, False, False), (0.03, 0, False, False), (0.2, 0, False, True), (-0.2, answer.STOP_EXIT, True, False)):
        got = answer.decide(made.agents(gain=gain, until=first + settings.PER), first)
        assert got[0] == code and bool(got[1]["stop"]) is stops and bool(got[1]["note"]) is notes, (gain, got[0], got[1]["stop"], got[1]["note"])
        assert not stops or got[1]["stop"].startswith("an early harm") and got[1]["early"]["early"] == marks.HARM
        assert not notes or got[1]["note"].startswith("an early yes, which stops nothing") and got[1]["early"]["early"] == marks.YES
        n += 1
    flat = made.agents(gain=0.2, until=first + settings.PER)
    for k, a in enumerate(flat.values()):  # nobody loses fewer ships at 3M to 5M than in the first 0.4M
        for r in a["feed"]:
            r["counted"]["ships_stage1"] = (4.0 if a["source"] is None else 3.0) * (1 + 0.01 * (k % 5))
    got = answer.decide(flat, first)
    assert got[0] == answer.STOP_EXIT and got[1]["stop"].startswith("the agents from nothing aren't learning") and got[1]["learning"]["learning"] is False, "the game check doesn't stop the chain, or the early yes hid it"
    for spoil, word in ((lambda b: b.update(carried_differences=1), "began otherwise"), (lambda b: b.update(carry="encoder"), "began otherwise"), (lambda b: b.update({"from": "another"}), "began otherwise")):
        odd = made.agents(until=first + settings.PER)
        spoil(odd["four-seed11"]["began"])
        got = answer.decide(odd, first)
        assert got[0] == answer.STOP_EXIT and word in got[1]["stop"], got
        n += 1
    fresh_odd = made.agents(until=first + settings.PER)
    fresh_odd["four-seed21"]["began"].update(source="A1")
    assert answer.decide(fresh_odd, first)[0] == answer.STOP_EXIT, "a run from nothing that began from a file went on"
    # After 10M: the break, with the advice of the plan's table for every reading.
    seen = set()
    for gain in (0.2, 0.0, -0.2, 0.07):
        agents = made.agents(gain=gain, until=second + settings.PER)
        if gain == 0.07:  # a wide spread: unclear
            for k, a in enumerate(agents.values()):
                for r in a["feed"]:
                    r["counted"]["ships_stage1"] *= 1 + 0.5 * (k % 3)
        code, got = answer.decide(agents, second)
        reading = got["faster"]["reading"]
        seen.add(reading)
        assert code == answer.BREAK_EXIT and got["stop"] is None and "The advice, fixed before any number: %s." % marks.ADVICE[reading] in got["note"] and "By the plan's marks: %s." % reading in got["note"], got["note"]
        both = answer.answers(agents)
        assert both["lasts"] is None and both["pair"] is None and both["faster"]["reading"] == reading and both["advice"] == "go on", "logs to 10M read the second question, or lost the first"
    assert seen == {marks.YES, marks.NO, marks.HARM, marks.UNCLEAR}, seen
    # At 20M and at a later end the job decides nothing; 0 is "go on", and the two stops differ from every exit code of the training.
    whole = made.agents()
    assert answer.decide(whole, last)[0] == 0 == answer.decide(whole, 40 * M)[0] and len({answer.STOP_EXIT, answer.BREAK_EXIT, 0, settings.STOPPED_EXIT, settings.GPU_MEMORY_EXIT, settings.MEASURE_EXIT, settings.LOOK_EXIT, settings.BEGIN_EXIT, settings.TIME_EXIT, settings.SILENT_EXIT}) == 10
    # The readings, their metrics and their page.
    got = answer.answers(whole)
    assert (got["faster"]["reading"], got["lasts"]["reading"], got["pair"]) == (marks.YES, marks.YES, "Knowing Gunbird helps, and the help lasts.") and abs(got["faster"]["gain"] - 0.2) < 0.01 and abs(got["lasts"]["gain"] - 0.1) < 0.01
    m = answer.metrics(whole, got)
    assert m["gain_from_logs"]["value"] == got["faster"]["gain"] and m["lasting_gain_from_logs"]["value"] == got["lasts"]["gain"] and m["carried_differences"] == {"value": 0.0, "unit": m["carried_differences"]["unit"], "n": 8}
    assert "7.78M to 9.83M" in m["gain_from_logs"]["unit"] and "17.61M to 19.66M" in m["lasting_gain_from_logs"]["unit"] and len([k for k in m if k.startswith("ships_per_min[")]) == 32
    lead, sections = answer.page(whole, got, answer.look(whole))
    text = "\n".join(lead + [x for _, rows in sections for x in rows])
    for words in ("8.19M to 9.83M", "18.02M to 19.66M", "four-seed11 at 1.80", "New games inside a piece", "four-seed12 1", "four-seed11 0", "The look after the first pass", "The game check", "By kind", "Parking", "how long a game lasts", "differ by", "the row at 4.0% is the nearest one",
                  "The range in frames", "By the sources' seed in Gunbird", "Ships a minute, whole game", "First bosses reached a game", "Return a game", "Score a game", "on the real game that isn't shown", "Together: knowing Gunbird helps"):
        assert words in text, "the page lacks %r" % words
    assert "Zoey decides" not in text and "Zoey decides" in "\n".join(answer.page(*(lambda a: (a, answer.answers(a)))(made.agents(until=second + settings.PER)))[0]), "the advice belongs to the page between 10M and 20M"
    # The whole game beside the number: 1 ship a minute in stage 1's minute and 1 in stage 2's third of a minute; 2 bosses, 40 of return and 52,000 points over 4 games a row.
    w = got["faster"]["whole"]["four-seed21"]
    assert abs(w["ships"] - (got["faster"]["numbers"]["four-seed21"] + 1.0) / (4 / 3)) < 1e-9 and (w["bosses"], w["return"], w["score"]) == (0.5, 10.0, 13000.0), w
    bare = answer.question({n: {**a, "feed": [{k: v for k, v in r.items() if k != "games"} for r in a["feed"]]} for n, a in made.agents().items()}, "faster")["whole"]["four-seed21"]
    assert bare["return"] is None and bare["score"] is None and bare["bosses"] is None and bare["ships"] == w["ships"], "rows without the games' sums broke the page"
    assert 0 < got["faster"]["spread"] < 0.04 and got["faster"]["range_frames"][0] > 0 and abs(got["faster"]["by_seed"]["1"] - 0.2) < 0.02 and answer.lose(-0.31) == "lose 31% more ships" and answer.lose(0.2) == "lose 20% fewer ships"
    # The parking rule at the look, and the harm's words there.
    parked = made.agents(gain=0.2, until=first + settings.PER)
    for name in ("four-seed11", "four-seed12", "four-seed13"):
        for r in parked[name]["feed"]:
            r["no_direction_share"] = 0.5
    seen = answer.look(parked)
    assert seen["moving"] == 5 and "perhaps only by parking" in seen["note"] and seen["stop"] is None and "parking" not in answer.look(made.agents(gain=0.2, until=first + settings.PER))["note"]
    harm = answer.look(made.agents(gain=-0.2, until=first + settings.PER))
    assert "lose 21% more ships" in harm["stop"] and "is flattered" in harm["stop"] and "-" not in harm["stop"].split("(")[0], harm["stop"]
    spoilt = made.agents(until=first + settings.PER)
    spoilt["four-seed11"] = {**spoilt["four-seed11"], "source": None}
    for end in settings.PASSES[:2]:  # a start that isn't the plan's stops at every end, with the words that the job and the chain refuse to go on after
        code, found = answer.decide(spoilt if end == settings.PASSES[0] else {**made.agents(), "four-seed11": {**made.agents()["four-seed11"], "source": None}}, end)
        assert code == answer.STOP_EXIT and found["stop"].startswith(answer.BEGAN + ": "), (end, code, found)
    # A yes with a rider doesn't lead to the pair's sentence.
    riders = made.agents()
    for name, a in riders.items():
        if a["source"] and a["source"][0] in "CD":  # two kinds help and two don't: not shown for Gunbird training in general
            for r in a["feed"]:
                r["counted"]["ships_stage1"] /= 0.82 if r["frames"] <= 10 * M else 0.92
        elif a["source"]:
            for r in a["feed"]:
                r["counted"]["ships_stage1"] *= 0.6
    both = answer.answers(riders)
    assert both["faster"]["reading"] == marks.YES and both["faster"]["general"] is False, (both["faster"]["reading"], both["faster"]["general"], both["faster"]["kinds_range"])
    told = "\n".join(answer.page(riders, both)[0])
    assert "leads only to the way back" in told and "Knowing Gunbird helps, and the help lasts" not in told
    still = made.agents()
    for name in list(still)[:6:2] + list(still)[6:7]:  # three source agents and nobody else... the first, third and fifth runs are sources, the seventh too
        if still[name]["source"]:
            for r in still[name]["feed"]:
                r["no_direction_share"] = 0.5
    parks = answer.answers(still)["faster"]
    assert parks["parks"] is (parks["moving"] < 6) and parks["moving"] == 8 - sum(1 for a in still.values() if a["source"] and a["feed"][0]["no_direction_share"] == 0.5)
    assert answer.restarts(whole) == {name: (1 if k // 2 % 2 else 0) for k, name in enumerate(whole)}, "a start at a mark was counted, or one inside a piece wasn't"
    # Stored for the repository: the same answers from a tenth of the bytes, and none of a machine's words.
    kept = answer.stored(whole)
    again = answer.answers(json.loads(json.dumps(kept)))
    assert again["faster"] == got["faster"] and again["lasts"] == got["lasts"] and answer.metrics(kept, again) == m and all(set(r) <= {*answer.ROW_KEEPS, "counted", "games"} for a in kept.values() for r in a["feed"])
    # Out of state folders, as on the PC and as the chain copies them.
    with tempfile.TemporaryDirectory() as tmp:
        state_of = lambda pair: os.path.join(tmp, "state-" + pair)  # noqa: E731
        for name, a in whole.items():
            folder = os.path.join(state_of(a["pair"]), "runs", name)
            os.makedirs(folder)
            for r in a["feed"]:
                progress.append(os.path.join(folder, "feed.jsonl"), r)
            for r in a["resumes"]:
                progress.append(os.path.join(folder, "resumes.jsonl"), r)
            progress.write_json(os.path.join(folder, "started.json"), a["began"])
        found = answer.gather(state_of)
        assert answer.answers(found)["faster"]["gain"] == got["faster"]["gain"] and all(found[k]["drift"] == [] and found[k]["resumes"] == whole[k]["resumes"] for k in whole)
        os.remove(os.path.join(state_of("pair8"), "runs", "four-seed28", "feed.jsonl"))
        try:
            answer.gather(state_of)
            raise AssertionError("gathered without a run's log")
        except answer.NotYet:
            pass
    # Not the plan's sixteen.
    short, twice = copy.deepcopy(whole), copy.deepcopy(whole)
    del short["four-seed28"]
    twice["four-seed21"]["source"] = "A1"
    for bad in (short, twice):
        try:
            answer.answers(bad)
            raise AssertionError("read without the plan's sixteen agents")
        except ValueError:
            n += 1
    return "%d cases of what the job decides and of the readings from the logs" % (n + 14)
