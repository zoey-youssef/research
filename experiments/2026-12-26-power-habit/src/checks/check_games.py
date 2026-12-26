"""What the test games are summed up to, and the plan's marks at 20M and 80M frames (`boss.games`), on numbers worked out by hand."""

import os
import shutil
import tempfile
import types

KIND = "hand-worked"
WHAT = "ships lost a minute from games of different lengths, by part and stage; which snapshots are played; '2 wins', '4 is enough' and 'not settled' on each side of their limits, and the second reading at 160M frames"


def run(smoke):
    from boss import games, meters, progress, settings

    def game(ships, minutes, **k):
        return {"terms": {**dict.fromkeys((*meters.NAMES, "clears", "kills", "over"), 0), "frames_before": minutes * 3600, "frames_stage1": minutes * 3600, "ships_before": ships, "ships_stage1": ships, "presses_before": 120 * minutes, "bombs_used": 1}, "distance": 100, "score": 0, "return": 0.0, "stage": 0, "truncated": False, **k}

    # 3 ships in 1 minute and 3 in 5: 1 a minute over all the time, not the games' mean of 1.8.
    got = games.summary([game(3, 1), game(3, 5)], 60)
    assert got["ships_per_min"] == got["stage1_ships_per_min"] == got["by"]["before"]["ships_per_min"] == 1 and got["presses_per_s"]["before"] == 2 and got["bombs_per_game"] == 1, got
    assert got["by"]["at"]["ships_per_min"] is None and got["by"]["stage2"]["ships_per_min"] is None and got["ships"] == 6 and got["minutes_in_play"] == 6, got

    M = 1_000_000
    assert settings.FULL.tested("four-seed1", 81 * M) == ["20M", "80M"] and settings.FULL.tested("two-seed2", 170 * M) == ["20M", "40M", "80M", "160M"] and settings.FULL.tested("two-seed1", 19 * M) == []

    def judge(four, two, far=((100, 100), (100, 100))):
        return games.judge({"%s-seed%d" % (a, i + 1): {"ships_per_min": x[i], "distance": d[i]} for a, x, d in (("four", four, far[0]), ("two", two, far[1])) for i in range(2)})

    cases = [
        ((2.0, 2.4), (1.5, 1.0), None, "2 wins"),  # both at least 25% under the better 4
        ((2.0, 2.4), (1.51, 1.0), None, "not settled"),  # one just isn't
        ((2.0, 2.4), (1.5, 1.0), ((100, 110), (99, 120)), "not settled"),  # one is behind both on distance
        ((2.0, 2.4), (1.5, 1.0), ((100, 110), (101, 120)), "2 wins"),  # ahead of one is enough
        ((2.0, 2.0), (1.8, 1.8), None, "4 is enough"), ((2.0, 2.0), (1.79, 1.8), None, "not settled"), ((2.0, 2.0), (3.0, 3.0), None, "4 is enough"),
    ]
    for four, two, far, want in cases:
        assert judge(four, two, *([far] if far else [])) == want, (four, two, far, want, judge(four, two, *([far] if far else [])))
    try:
        games.judge({"four-seed1": {"ships_per_min": 1, "distance": 1}})
    except ValueError:
        pass
    else:
        raise AssertionError("judged without all four runs")
    # The second reading: only after "not settled", and then for 4.
    with tempfile.TemporaryDirectory() as folder:
        ctx = types.SimpleNamespace(path=lambda *p: os.path.join(folder, *p))

        def text(first, second, runs=settings.FULL.names):
            shutil.rmtree(folder, ignore_errors=True)
            for mark, two in (("80M", first), ("160M", second)):
                for r in runs if mark == "160M" else settings.FULL.names:
                    rate = 2.0 if r.startswith("four") else two
                    progress.write_json(ctx.path("measured", "%s-%s.json" % (r, mark)), {"games": 100, "ships_per_min": rate, "stage1_ships_per_min": rate, "by": {"before": {"ships_per_min": 1.25}, "at": {"ships_per_min": None}}, "distance": 3000, "past_stage1": 0, "bombs_per_game": 1})
            return games.told(ctx, "two-seed2", "160M", settings.FULL)

        assert "before its boss 1.25, at it none" in text(1.6, 1.6)
        assert "All four at 160M" in text(1.6, 1.6) and "still not settled, so 4, as the cheaper one" in text(1.6, 1.6) and "marks: 2 wins" in text(1.6, 1.4) and "marks: 4 is enough" in text(1.6, 1.9)
        assert "marks" not in text(1.4, 1.6) and "marks" not in text(1.6, 1.6, ["two-seed1", "two-seed2"])
        for kind, past, rate in ((games.MEASURED, 81, 1.234), (games.NO_BOMB, 1, None)):
            progress.write_json(ctx.path(kind, "two-seed1-80M.json"), {"games": 100, "past_stage1": past, "ships_per_min": rate})
        assert "past stage 1 in 1 (with bombs 81), none ships lost a minute (with bombs 1.23)" in games.told_no_bomb(ctx, "two-seed1", "80M")
    return "%d cases of the marks" % len(cases)
