"""The results page on made-up runs: <the experiment's Python> analysis/check_reading.py. Each agent's folder is written as the chain copies it; collect.py's reading of a folder and reading.py's page and
results.json are made from them in a temporary folder, for a clear gain, for none, and with the stored fresh agents counting or not. A few seconds."""

import json
import math
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import collect  # noqa: E402
import reading  # noqa: E402

from boss import marks, progress, settings, shared, start  # noqa: E402


def folder(at, ships, source=None, seed=1):
    """A run's copied folder whose agent loses ``ships`` a minute from 8M frames on, and twice that before."""
    fps = shared.FPS[settings.GAME]
    rows = [{"frames": k * 409_600, "of": 50, "entropy": 3.0 - k / 20, "entropy_move_shot": 2.0, "entropy_bomb": 0.5, "commonest_action": 0.1, "lr": 2.5e-4, "explained_variance": 0.5,
             "counted": {"frames_before": 54 * fps, "frames_at": 6 * fps, "ships_before": ships * (1 if k * 409_600 > 8_000_000 else 2), "ships_at": 0, "bosses_reached": 1, "kills": 0, "bombs_used": 3, "points": 30000}, "games": {"games": 4, "return": 40.0, "score": 1000}} for k in range(1, 25)]
    os.makedirs(at)
    progress.append(os.path.join(at, "feed.jsonl"), *rows)
    progress.append(os.path.join(at, "drift.jsonl"), *({"iteration": 1, "frames": m, "mark": m, "drift": 0.01 * i, "length": 1.0} for i, m in enumerate(settings.FULL.drift, 1)))
    net = start.SOURCES.get(source)
    progress.write_json(os.path.join(at, "started.json"), {"from": net and net.snapshot_id, "source": source, "carry": "encoder" if net else None, "carried_differences": 0 if net else None})


def case(tmp, name, sources, fresh, stored, counts):
    """(results.json, results.md) of four sources and the fresh agents that lose so many ships a minute."""
    at, curves = os.path.join(tmp, name), {}
    os.makedirs(at)
    pairs = [("taught", sources[:2]), ("untaught", sources[2:]), ("fresh", fresh[:2])] + ([] if counts else [("again", fresh[2:])])
    for pair, ships in pairs:
        about = settings.PAIRS[pair]
        for (_, seed), run, x in zip(about.runs, settings.SCALES["full-" + pair].names, ships):
            folder(os.path.join(at, pair, run), x, about.start_of(run), seed)
            curves["%s seed %d" % (pair, seed)] = {"pair": pair, "kind": collect.KINDS[pair], "seed": seed, "source": about.start_of(run), **collect.agent(os.path.join(at, pair, run), run)}
    for seed, x in zip((1, 2), stored):
        folder(os.path.join(at, "stored", str(seed)), x)
        curves["stored seed %d" % seed] = {"pair": "stored", "kind": "fresh", "seed": seed, "source": None, **collect.agent(os.path.join(at, "stored", str(seed)), "x")}
    facts = {
        "control": {"counts": counts, "control_differences": 0 if counts else 2, "fields": 150, "rows": 4, "differ": [] if counts else ["four-seed1, iteration 50: pg_loss", "four-seed1, iteration 100: pg_loss"], "surroundings": [], "course": []},
        "status": {p: {"t": 1798700000.0 + 3600 * i, "stage": "done", "pair": p, "worked_min": 51.0} for i, (p, _) in enumerate(pairs)}, "speed": {p: {"decisions_per_s": 1600.0} for p in ("taught", "fresh")}, "changed": [],
        "inputs": {"src": "0" * 40, "run.sh": "0" * 40, "requirements.txt": "0" * 40}, "env": {"os": "made up", "packages": []}, "commits": [{"repo": "research", "sha": "a" * 40, "dirty": False}],
    }
    for f, x in (("curves.json", curves), ("facts.json", facts)):
        with open(os.path.join(at, f), "w", encoding="utf-8") as out:
            json.dump(x, out)
    result = reading.main(at, at)
    with open(os.path.join(at, "results.md"), encoding="utf-8") as f:
        return result, f.read(), at


def main():
    with tempfile.TemporaryDirectory() as tmp:
        r, page, at = case(tmp, "gain", (2.3, 2.4, 2.35, 2.45), (3.0, 3.1, 2.9, 3.05), (2.9, 3.05), True)
        want = marks.read([[2.3], [2.4], [2.35], [2.45]], [3.0, 3.1, 2.9, 3.05])  # the fresh pair and the stored one
        assert r["reading"]["reading"] == "yes" == want["reading"] and abs(r["metrics"]["gain"]["value"] - want["gain"]) < 1e-9 and r["reading"]["stored_fresh_agents_count"] is True
        assert r["reading"]["fresh"] == ["fresh seed 3", "fresh seed 4", "stored seed 1", "stored seed 2"] and r["reading"]["sources"] == ["taught seed 5", "taught seed 6", "untaught seed 7", "untaught seed 8"], r["reading"]
        assert abs(r["metrics"]["ships_per_min[taught seed 5]"]["value"] - 2.3) < 1e-9 and abs(r["metrics"]["gain[4M to 6M]"]["value"] - want["gain"]) < 1e-9, "the earlier stretch has twice the ships on both sides: the same gain"
        assert (r["metrics"]["carried_differences"]["value"], r["metrics"]["control_differences"]["value"], r["metrics"]["changed_settings"]["value"]) == (0, 0, 0) and r["exploratory"] is True and r["verdicts"] == {}
        assert "By the plan's marks: yes" in page and "The stored fresh agents count" in page and "tolerance carried_differences: 0" in page and "| taught seed 5 | taught-1 | 2.30 |" in page and "0.050" in page, page[:1500]
        assert r["seeds"] == [1, 2, 3, 4, 5, 6, 7, 8] and r["wall_clock_s"] == 3 * 51 * 60 and "None of the agents was stopped on its way" in page
        # An agent that was paused is named on the page.
        progress.append(os.path.join(at, "taught", "four-seed5", "resumes.jsonl"), {"t": 1.0, "iteration": 77, "lost": 0, "exact": True, "cause": "pause"})
        assert collect.agent(os.path.join(at, "taught", "four-seed5"), "x")["resumes"][0]["iteration"] == 77
        curves = reading.load(at, "curves.json")
        curves["taught seed 5"]["resumes"] = collect.agent(os.path.join(at, "taught", "four-seed5"), "x")["resumes"]
        with open(os.path.join(at, "curves.json"), "w", encoding="utf-8") as f:
            json.dump(curves, f)
        reading.main(at, at)
        with open(os.path.join(at, "results.md"), encoding="utf-8") as f:
            assert "taught seed 5 at iteration 77 (pause)" in f.read()
        # Without the stored agents: the pair "again" is read in their place, and they are shown as not read.
        r, page, _ = case(tmp, "again", (3.0, 2.9, 3.1, 3.05), (3.0, 3.1, 2.9, 3.05), (1.0, 1.0), False)
        assert r["reading"]["fresh"] == ["again seed 9", "again seed 10", "fresh seed 3", "fresh seed 4"] and r["reading"]["reading"] == "no" and r["metrics"]["control_differences"]["value"] == 2, r["reading"]
        assert "don't count" in page and "stored seed 1 (not read)" in page and "By the plan's marks: no" in page
        r, page, _ = case(tmp, "split", (2.0, 2.0, 3.3, 3.3), (3.0, 3.1, 2.9, 3.05), (2.9, 3.05), True)
        assert r["reading"]["reading"] == "unclear" and r["reading"]["split"] == "the taught sources alone are ahead" and "The taught sources alone are ahead" in page and "expected answer" in page
        r, page, _ = case(tmp, "harm", (3.9, 3.8, 4.0, 3.95), (3.0, 3.1, 2.9, 3.05), (2.9, 3.05), True)
        assert r["reading"]["reading"] == "harm" and r["metrics"]["sources_ahead"]["value"] == 0 and math.isfinite(r["metrics"]["gain"]["ci"]["low"])
        # A log that stops short of 10M frames gives no number, and so no page.
        os.makedirs(os.path.join(tmp, "short"))
        progress.append(os.path.join(tmp, "short", "feed.jsonl"), *progress.read_jsonl(os.path.join(at, "taught", "four-seed5", "feed.jsonl"))[:-1])
        try:
            collect.agent(os.path.join(tmp, "short"), "x")
            raise AssertionError("a log that stops short gave a number")
        except ValueError:
            pass
        # A "no" whose range leaves out 0, on either side, is said in words, with when the words were written; one whose range holds 0 isn't. The side numbers are each agent's own.
        r, page, _ = case(tmp, "small gain", (2.80, 2.78, 2.82, 2.79), (3.0, 3.02), (2.98, 3.01), True)
        assert r["reading"]["reading"] == "no" and r["reading"]["range_excludes_0"] is True and r["reading"]["ahead"] == 4 and "The range doesn't include 0.** A gain is likely there" in page and "written after the numbers were seen" in page, page[:900]
        assert "no, which means no gain of 15% or more.** That much is ruled out" in page and "The sources lost 7% fewer ships a minute than agents from nothing" in page and "side of harm" not in page
        assert abs(r["beside"]["side"]["taught seed 5"]["ships_per_min_before_boss"] - 2.80 / 0.9) < 1e-9 and r["beside"]["side"]["taught seed 5"]["game_overs"] == 20 and abs(r["beside"]["side"]["fresh seed 3"]["points_per_min"] - 30000) < 1e-6
        assert abs(r["beside"]["spread"]["fresh"] - reading.spread([3.0, 3.02, 2.98, 3.01])) < 1e-12 and all(abs(x["gain"] - r["metrics"]["gain"]["value"]) < 1e-9 for x in r["beside"]["by_line"]) and len(r["beside"]["by_line"]) == 24
        assert set(r["beside"]["head_start_frames"].values()) == {0}, "made-up agents halve their losses at 8M: the sources are under the fresh level only over the stretch that is read"
        r, page, _ = case(tmp, "small harm", (3.0, 3.02, 2.98, 3.01), (2.80, 2.78), (2.82, 2.79), True)
        assert r["reading"]["reading"] == "no" and r["reading"]["range_excludes_0"] is True and "on the side of harm.** The sources are likely behind" in page and "A gain is likely there" not in page and "lost 7% more ships" in page
        assert set(r["beside"]["head_start_frames"].values()) == {None} and "0 of 4 sources reach the fresh agents' final level" in page
        r, page, _ = case(tmp, "none at all", (3.0, 2.9, 3.1, 3.05), (3.0, 3.1, 2.9, 3.05), (2.9, 3.05), True)
        assert r["reading"]["reading"] == "no" and r["reading"]["range_excludes_0"] is False and "The range doesn't include 0" not in page and "started 45 minutes after" not in page and "Four pairs were trained" not in page
        # The late pair's notes and the pair count come with the pair "again" only.
        _, page, _ = case(tmp, "again too", (2.80, 2.78, 2.82, 2.79), (3.0, 3.02, 2.98, 3.01), (1.0, 1.0), False)
        assert "started 45 minutes after" in page and "Four pairs were trained, not the plan's three" in page and "failing, which is why two more agents were trained" in page
        # How far the control repeats the stored run: counted from the first iteration, and a later row that agrees again doesn't count.
        row = lambda i, x=0.0: {"iteration": i, "t": float(i), "sps": 1.0 + i, "sps_recent": 2.0, "entropy": 3.0 - i / 100 + x, "counted": {"kills": i}}  # noqa: E731
        old = [row(i) for i in range(1, 9)]
        assert collect.same_until([{**row(i), "t": 99.0, "sps": 7.0, "sps_recent": 9.0} for i in range(1, 7)], old) == 6, "the clock's fields count"
        assert collect.same_until([row(1), row(2), row(3, 1e-9), row(4)], old) == 2 and collect.same_until([row(1, 1.0), row(2)], old) == 0 and collect.same_until([row(2), row(3)], old) == 0
        assert collect.same_until([row(1), {**row(2), "counted": {"kills": 3}}], old) == 1 and collect.same_until([row(i) for i in range(1, 11)], old) == 8
        if "--figures" in sys.argv:
            import figures

            figures.main(at, at)
            assert all(os.path.getsize(os.path.join(at, "figures", f)) > 5000 for f in ("answer.png", "training.png"))
    print("the page and results.json for a gain, none, harm and a split by kind; the stored fresh agents read only when the control counts them")


if __name__ == "__main__":
    sys.path[:0] = [os.path.join(os.path.dirname(HERE), "src"), os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "lib")]
    main()
