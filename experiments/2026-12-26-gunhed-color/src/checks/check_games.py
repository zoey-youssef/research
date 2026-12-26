"""What the test games are summed up to (`boss.games`), on numbers worked out by hand, and which games are due."""

import os
import tempfile
import types

KIND = "hand-worked"
WHAT = "ships lost a minute from games of different lengths, by part and stage; the games that reach and pass the mini-boss and area 1's boss, the share of play there and the games cut off; which snapshots are played, the normal games of all before those without looking; a snapshot that was made again is played again"


def videos(games, progress, settings):
    """The median game of each snapshot from 20M on is asked for, once; a video that fails is asked for again and stops nothing."""
    with tempfile.TemporaryDirectory() as folder:
        about = types.SimpleNamespace(backend="harness")
        ctx = types.SimpleNamespace(path=lambda *p: os.path.join(folder, *p), scale=settings.SCALES["full-4"], spec=None)
        for run, mark, id in (("four-seed1", 10, "a"), ("four-seed1", 20, "b"), ("four-seed2", 40, "c")):
            name = "%s-%dM" % (run, mark)
            progress.write_json(ctx.path("measured", name + ".json"), {"run": run, "arm": "four", "mark": "%dM" % mark, "frames": mark * 1_000_000 + 4096, "games": 4, "snapshot_id": id, "t": mark})
            for k, far in enumerate((900, 100, 300, 300)):  # the middle: 300, of the lower seed
                progress.write_json(ctx.path("games", name, "%d.json" % (1000 + k)), {"seed": 1000 + k, "distance": far, "score": k, "frames": 8})
        asked, said = [], []

        def how(ctx, job):
            asked.append((os.path.basename(job["out"]), job["seed"], job["ended"]["distance"]))
            if len(asked) == 1:
                raise RuntimeError("broken")
            open(job["out"], "w").close()

        was, games.test_spec = games.test_spec, lambda ctx: about
        try:
            os.makedirs(ctx.path("videos"))
            for _ in range(3):
                games.film_all(ctx, log=said.append, how=how)
        finally:
            games.test_spec = was
        one, two = ("four-seed1-20M.mp4", 1002, 300), ("four-seed2-40M.mp4", 1002, 300)
        assert asked == [one, two, one] and "no video: RuntimeError: broken" in said[0], (asked, said)
    return 2


def run(smoke):
    from boss import games, meters, progress, settings

    def game(ships, minutes, **k):
        return {"terms": {**dict.fromkeys((*meters.NAMES, "clears", "over", "scroll", "scroll_again"), 0), "frames_before": minutes * 3600, "frames_stage1": minutes * 3600, "ships_before": ships, "ships_stage1": ships, "presses_before": 120 * minutes, "bombs_used": 1, "ship_frames:own:%d:before" % ships: 60}, "distance": 100, "score": 0, "return": 0.0, "stage": 0, "truncated": False, **k}

    # 3 ships in 1 minute and 3 in 5: 1 a minute over all the time, not the games' mean of 1.8.
    got = games.summary([game(3, 1), game(3, 5)], 60)
    assert got["ships_per_min"] == got["stage1_ships_per_min"] == got["by"]["before"]["ships_per_min"] == 1 and got["presses_per_s"]["before"] == 2 and got["bombs_per_game"] == 1, got
    assert got["by"]["at"]["ships_per_min"] is None and got["by"]["stage2"]["ships_per_min"] is None and got["ships"] == 6 and got["minutes_in_play"] == 6 and got["lives"] == {"before": {"3": {"frames": 120, "lost": 0}}}, got

    # The mini-boss: one of three games comes there and hides until it is cut off, one gets past it.
    at = lambda **k: {"terms": {**game(1, 1)["terms"], **k}}  # noqa: E731
    got = games.summary([game(1, 1), {**game(1, 1), **at(minis_reached=1, frames_mini=1800), "truncated": True, "distance": 400}, {**game(1, 1), **at(minis_reached=1, minis_passed=1, bosses_reached=1, frames_mini=360, scroll_again=30), "distance": 1000}], 60)
    assert (got["reached_mini"], got["past_mini"], got["truncated"], got["share_mini"], got["distance"], got["distance_median"], got["distance_again"]) == (2, 1, 1, 0.2, 500, 400, 10), got

    # Area 1's boss: one game stands at it, one gets past it, one never comes there.
    got = games.summary([game(1, 1), {**game(1, 1), **at(bosses_reached=1)}, {**game(1, 1), **at(bosses_reached=2), "stage": 1}], 60)
    assert (got["reached_boss"], got["past_stage1"]) == (2, 1), got

    M = 1_000_000
    full = settings.SCALES["full-4"]
    assert full.tested("four-seed1", 41 * M) == ["10M", "20M", "40M"] and full.tested("four-seed2", 19 * M) == ["10M"] and full.tested("four-seed2", None) == [] and settings.SCALES["full-2"].names == ["two-seed1", "two-seed2"]
    with tempfile.TemporaryDirectory() as folder:
        of = types.SimpleNamespace(scale=full, runs={settings.run_name(*r): r for r in full.runs}, run_dir=lambda n: os.path.join(folder, "mine", "runs", n))
        for run, mark in (("four-seed1", "20M"), ("four-seed1", "10M"), ("four-seed2", "10M"), ("four-seed2", "15M")):
            rd = os.path.join(of.run_dir(run), "snapshots")
            progress.write_json(os.path.join(rd, mark + ".json"), {"file": mark + ".pt", "snapshot_id": run + mark, "frames": int(mark[:-1]) * M + 4096})
            open(os.path.join(rd, mark + ".pt"), "w").close()
        ctx = types.SimpleNamespace(path=lambda *p: os.path.join(folder, "games", *p))
        due = lambda *a: [games.name_of(run, mark, kind) for kind, run, mark, _, _ in games.waiting(ctx, of, *a)]  # noqa: E731
        normal = ["four-seed1-10M", "four-seed2-10M", "four-seed1-20M"]
        assert due() == normal and due("20M") == normal + ["four-seed1-20M-shuffled", "four-seed1-20M-displaced"], due("20M")
        progress.write_json(ctx.path("measured", "four-seed1-10M.json"), {"snapshot_id": "four-seed110M"})
        progress.write_json(ctx.path("measured", "four-seed2-10M.json"), {"snapshot_id": "an older one"})
        assert due() == normal[1:], due()
    n = videos(games, progress, settings)
    assert games.number(None) == "none"
    return "the sums, 3 snapshots in order, and without looking only when asked for, %d videos" % n
