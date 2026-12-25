"""What the test games are summed up to, and the plan's marks at 20M and 80M frames (`boss.games`), on numbers worked out by hand."""

KIND = "hand-worked"
WHAT = "ships lost a minute from games of different lengths, by part and stage; which snapshots are played; '2 wins', '4 is enough' and 'not settled' on each side of their limits"


def run(smoke):
    from boss import games, meters, settings

    def game(ships, minutes, **k):
        return {"terms": {**dict.fromkeys((*meters.NAMES, "clears", "kills", "over"), 0), "frames_before": minutes * 3600, "frames_stage1": minutes * 3600, "ships_before": ships, "ships_stage1": ships, "presses_before": 120 * minutes, "bombs_used": 1}, "distance": 100, "score": 0, "return": 0.0, "stage": 0, "truncated": False, **k}

    # 3 ships in 1 minute and 3 in 5: 1 a minute over all the time, not the games' mean of 1.8.
    got = games.summary([game(3, 1), game(3, 5)], 60)
    assert got["ships_per_min"] == got["stage1_ships_per_min"] == got["by"]["before"]["ships_per_min"] == 1 and got["presses_per_s"]["before"] == 2 and got["bombs_per_game"] == 1, got
    assert got["by"]["at"]["ships_per_min"] is None and got["by"]["stage2"]["ships_per_min"] is None and got["ships"] == 6 and got["minutes_in_play"] == 6, got

    M = 1_000_000
    assert games.due(settings.FULL, "four-seed1", 81 * M) == ["20M", "80M"] and games.due(settings.FULL, "two-seed2", 170 * M) == ["20M", "40M", "80M", "160M"] and games.due(settings.FULL, "two-seed1", 19 * M) == []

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
    return "%d cases of the marks" % len(cases)
