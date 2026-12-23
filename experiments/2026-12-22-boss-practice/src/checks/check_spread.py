"""The intervals, the bars and the tables on the practice games (`boss.spread`)."""

import json
import os
import tempfile
import types

import numpy as np

KIND = "hand-worked, exhaustive"
WHAT = "the bar is the fewest kills that the rule grades \"kept\"; the intervals on games with a known answer, with games and wins drawn as said; the chance of a pass; the kills after the pull and what each ending paid; the sentences beside the verdict"


def bars(M, R):
    n = 0
    for games, pool in ((12, 24), (20, 40), (7, 9)):
        for start in range(1, games + 1):
            for none in range(pool + 1):
                if start * pool <= none * games:
                    continue
                kept = [k for k in range(games + 1) if R.grade((k, games), (start, games), (none, pool)) != "lost"]
                assert M.bar((start, games), (none, pool)) == min(kept, default=games + 1), (start, none, games)
                n += 1
    return n


def intervals(M):
    rng = np.random.default_rng(1)
    win_of = np.arange(200) % 10
    draw = lambda p: (rng.random((2, 200)) < p).astype(float)  # noqa: E731
    start, none = draw(0.6), [draw(0.2), draw(0.2)]
    same = M.of_run(start, start, none, win_of)
    assert np.allclose(same["by_game"], 1) and np.allclose(same["by_win"], 1) and same["to_start"] == [0, 0] and same["at_the_bar"] == 1 and same["no_lead"] == 0
    gone = M.of_run(none[0], start, none, win_of)
    assert gone["by_game"][0] < 0.05 < gone["by_game"][1] < 2 / 3 and gone["at_the_bar"] == 0 and gone["to_start"][1] < 0
    # The width of a difference in rates over independent games, against the formula.
    apart = M.of_run(draw(0.5), start, none, win_of)["to_start"]
    assert abs((apart[1] - apart[0]) - 2 * 1.96 * np.sqrt((0.25 + 0.24) / 400)) < 0.015, apart
    # Kills that hang on the win alone are sure by game's level and unsure by win.
    by_win = np.tile((win_of < 5).astype(float), (2, 1))
    game, win = (np.std(M.rates(by_win[None], win_of, np.random.default_rng(0), how)) for how in (False, True))
    assert abs(game - 0.5 / np.sqrt(400)) < 0.002 and abs(win - 0.5 / np.sqrt(10)) < 0.01, (game, win)
    flat = np.zeros((2, 200))
    none_leads = M.of_run(flat, flat, [flat, flat], win_of)
    assert none_leads["by_game"] is None and none_leads["at_the_bar"] is None and none_leads["no_lead"] == 1
    games = {("L%d-%03d" % (level, i), i): {"how": "killed" if (level, i) in ((3, 1), (5, 12)) else "lost"} for level in (5, 3) for i in range(13)}
    got, of = M.kills(games, 10)
    assert got.shape == (2, 13) and got.sum() == 2 and got[0, 1] == got[1, 12] == 1 and list(of[[0, 9, 10, 12]]) == [0, 9, 0, 2]


def after(M):
    game = lambda step, ret, late=1, killed=0, clears=0: {"global_step": step, "return": ret, "terms": {"late": late, "first_kill": killed, "clears": clears}}  # noqa: E731
    rows = [game(100, 9, killed=1), game(101, 10, killed=1, clears=1), game(120, 20, killed=1, clears=1), game(121, 4, clears=1), game(200, -6), game(200, 99, late=0)]
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "episodes.jsonl"), "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))
        got = M.practice(types.SimpleNamespace(scale=types.SimpleNamespace(late_from=100, stop_steps=200), run_dir=lambda _: d), "x")
    assert [(p["games"], p["killed"]) for p in got["parts"]] == [(2, 2), (1, 0), (0, 0), (0, 0), (1, 0)], got
    assert got["pay"] == {"killed": {"games": 2, "mean": 15}, "outlasted": {"games": 1, "mean": 4}, "lost": {"games": 1, "mean": -6}}, got
    text = "\n".join(M.after_the_pull({"runs": {"x": got}}))
    assert "| `x` | 2 of 2 | 0 of 1 | 0 of 0 | 0 of 0 | 0 of 1 |" in text and "| `x` | 15.0 (2) | 4.0 (1) | -6.0 (1) | 10.0 |" in text, text


def words(M):
    r = {"bar": 9, "by_game": [0.5, 1.25], "by_win": None, "at_the_bar": 0.86, "at_the_bar_by_win": None}
    runs = {"a": {"passes": True, "fixed": {"killed": 11}}, "b": {"passes": False, "fixed": {"killed": 1}}}
    said = "\n".join(M.beside({"runs": {"a": r, "b": r}, "chance": {"1": {"both": 0.806}}}, runs))
    assert "**`a` passes by 2 kills** (11, bar 9)" in said and "in 86% of draws" in said and "only 81% of tries" in said and "`b` 0.50 to 1.25" in said and "`b` passes" not in said, said


def run(smoke):
    from boss import rules as R
    from boss import spread as M

    n = bars(M, R)
    intervals(M)
    after(M)
    words(M)
    all_, none = M.chance((60, 200), (40, 400), 1), M.chance((60, 200), (40, 400), 0)
    assert all_ > 0.9 and none < 0.01
    return "%d bars against the rule" % n
