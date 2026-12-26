"""What the test games are summed up to (`boss.games`), on numbers worked out by hand, and which games are due."""

import os
import tempfile
import types

KIND = "hand-worked"
WHAT = "ships lost a minute from games of different lengths, by part and stage; which snapshots are played, the normal games of all before the paired ones, a mark's controls first; a snapshot that was made again is played again; the words for the chat, also where a number is missing"


def run(smoke):
    from boss import games, meters, progress, settings

    def game(ships, minutes, **k):
        return {"terms": {**dict.fromkeys((*meters.NAMES, "clears", "kills", "over"), 0), "frames_before": minutes * 3600, "frames_stage1": minutes * 3600, "ships_before": ships, "ships_stage1": ships, "presses_before": 120 * minutes, "bombs_used": 1, "ship_frames:own:%d:before" % ships: 60}, "distance": 100, "score": 0, "return": 0.0, "stage": 0, "truncated": False, **k}

    # 3 ships in 1 minute and 3 in 5: 1 a minute over all the time, not the games' mean of 1.8.
    got = games.summary([game(3, 1), game(3, 5)], 60)
    assert got["ships_per_min"] == got["stage1_ships_per_min"] == got["by"]["before"]["ships_per_min"] == 1 and got["presses_per_s"]["before"] == 2 and got["bombs_per_game"] == 1, got
    assert got["by"]["at"]["ships_per_min"] is None and got["by"]["stage2"]["ships_per_min"] is None and got["ships"] == 6 and got["minutes_in_play"] == 6 and got["lives"] == {"before": {"3": {"frames": 120, "lost": 0}}}, got

    M = 1_000_000
    full = settings.FULL
    assert full.tested("levels4-seed1", 81 * M) == ["20M", "40M", "80M"] and full.tested("free4-seed2", 39 * M) == ["20M"] and full.tested("free4-seed2", None) == []
    with tempfile.TemporaryDirectory() as folder:
        def of(name, scale, snapshots):
            scale = settings.SCALES[scale]
            c = types.SimpleNamespace(scale=scale, runs={settings.run_name(*r): r for r in scale.runs}, run_dir=lambda n: os.path.join(folder, name, "runs", n))
            for run, mark in snapshots:
                rd = os.path.join(c.run_dir(run), "snapshots")
                progress.write_json(os.path.join(rd, mark + ".json"), {"file": mark + ".pt", "snapshot_id": run + mark, "frames": int(mark[:-1]) * M + 4096})
                open(os.path.join(rd, mark + ".pt"), "w").close()
            return c

        controls = of("controls", "controls-4", [("four-seed1", "20M"), ("four-seed1", "40M"), ("four-seed2", "20M")])
        mine = of("mine", "full-4", [("levels4-seed1", "20M"), ("levels4-seed2", "20M")])
        ctx = types.SimpleNamespace(path=lambda *p: os.path.join(folder, "games", *p))
        due = lambda *a: [games.name_of(run, mark, kind) for kind, _, run, mark, _, _ in games.waiting(ctx, [controls, mine], *a)]  # noqa: E731
        normal = ["four-seed1-20M", "four-seed2-20M", "levels4-seed1-20M", "levels4-seed2-20M", "four-seed1-40M"]
        assert due() == normal + [n + k for n in normal for k in ("-same", "-strong")] and due((games.MEASURED,)) == normal, due()
        progress.write_json(ctx.path("measured", "four-seed1-20M.json"), {"snapshot_id": "four-seed120M"})
        progress.write_json(ctx.path("measured", "four-seed2-20M.json"), {"snapshot_id": "an older one"})
        assert due((games.MEASURED,)) == normal[1:], due()
    one = {"changed": 3.0, "control": 1.0}
    assert "reward 3.00 against 1.00" in games.told_paired({"run": "a", "mark": "20M", "reward": one, "critic_1s": None, "first_ship_s": one}) and "no pairs" in games.told_paired({"run": "a", "mark": "20M", "reward": one, "critic_1s": None, "first_ship_s": one})
    assert games.number(None) == "none"
    return "the sums, 5 snapshots and 15 sets of games in order"
