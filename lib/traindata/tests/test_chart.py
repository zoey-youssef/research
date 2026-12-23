"""The curves and pictures, from made-up logs."""
import pytest
from made_up import Logs
from traindata import chart


@pytest.fixture
def logs(tmp_path):
    return Logs(tmp_path)


def game(step, kill, wait, late=1):
    return {"global_step": step, "terms": {"late": late, "first_kill": kill, "first_wait": wait}}


@pytest.fixture
def boss(logs):
    def add(arm, seed, games, prefix=""):
        logs.run("boss/%s%s-seed%d" % (prefix.replace("/", "__"), arm, seed), "boss/%s%s-seed%d" % (prefix, arm, seed), curve__jsonl=[{"iteration": i, "global_step": 10 * i, "loss": i} for i in range(1, 7)], episodes__jsonl=games)
    add("a", 1, [game(10, 1, 0), game(20, 0, 1), game(20, 1, 1, late=0), game(21, 0, 1), game(60, 0, 1)])
    add("a", 2, [game(5, 0, 0), game(40, 1, 0)])
    add("b", 1, [game(1, 1, 0)])
    add("b", 1, [game(1, 0, 0)], prefix="smoke/")
    return logs, add


def test_the_curves_by_hand(boss, tmp_path):
    con = boss[0].build()
    out = tmp_path / "x.png"
    data = chart.draw(con, "boss", ["kills", "loss"], 20, str(out))
    # Seed 1: 1 kill in the 2 practice games of steps 1-20 (a step on the edge counts below it).
    assert data["kills", "a"]["runs"] == {"seed 1": [(10.0, 50.0, 2), (30.0, 0.0, 1), (50.0, 0.0, 1)], "seed 2": [(10.0, 0.0, 1), (30.0, 100.0, 1)]}
    assert data["kills", "a"]["mean"] == [(10.0, 25.0), (30.0, 50.0)]  # not at 50: seed 2 has no game there
    assert data["loss", "b"] == {"runs": {"seed 1": [(10.0, 1.5, 2), (30.0, 3.5, 2), (50.0, 5.5, 2)]}, "mean": []}
    assert out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_a_stretch_barely_begun_is_left_out(logs):
    logs.run("e/a-seed1", "e/a-seed1", curve__jsonl=[{"iteration": i, "global_step": s, "loss": 1} for i, s in enumerate((9, 20, 40, 41))])
    con = logs.build()
    assert [p[0] for p in chart.curve(con, chart.measure(con, "loss"), "e/a-seed1", 20)] == [10.0, 30.0]
    assert [p[0] for p in chart.curve(con, chart.measure(con, "loss"), "e/a-seed1", 40)] == [20.0]


def test_what_a_chart_refuses(boss, tmp_path):
    logs, add = boss
    add("a", 2, [game(5, 0, 0)], prefix="again/")
    con = logs.build()
    out = str(tmp_path / "x.png")
    with pytest.raises(chart.ChartError, match="choose with --runs"):
        chart.draw(con, "boss", ["kills"], 20, out)
    assert set(chart.draw(con, "boss", ["kills"], 20, out, only="boss/a-%")) == {("kills", "a")}
    for names, arms, match in ((["nope"], None, "no measure"), (["kills"], ["z"], "its arms: a, b")):
        with pytest.raises(chart.ChartError, match=match):
            chart.draw(con, "boss", names, 20, out, arms=arms, only="boss/a-%" if arms is None else "%")


def test_an_arm_keeps_its_colour(boss):
    con = boss[0].build()
    assert chart.colours(con, "boss", "main", ["b"]) == {"b": chart.colours(con, "boss", "main", ["a", "b"])["b"]} == {"b": chart.COLOURS[1]}


def test_the_first_stretch_is_kept_when_iterations_are_long(logs):
    logs.run("e/a-seed1", "e/a-seed1", curve__jsonl=[{"iteration": i, "global_step": 32768 * i, "loss": 1} for i in range(1, 5)])
    con = logs.build()
    assert [p[0] for p in chart.curve(con, chart.measure(con, "loss"), "e/a-seed1", 50000)] == [25000.0, 75000.0, 125000.0]


def test_values_that_arent_numbers_are_named_and_not_bridged(logs, tmp_path, monkeypatch):
    values = [1, 2, float("nan"), float("inf"), 5, 6]
    logs.run("e/a-seed1", "e/a-seed1", curve__jsonl=[{"iteration": i, "global_step": 10 * i, "loss": v} for i, v in enumerate(values, 1)])
    con = logs.build()
    notes, text = [], chart.plt.Figure.text
    monkeypatch.setattr(chart.plt.Figure, "text", lambda self, x, y, s, **kw: notes.append(s) or text(self, x, y, s, **kw))
    data = chart.draw(con, "e", ["loss"], 20, str(tmp_path / "x.png"))
    curve = data["loss", "a"]["runs"]["seed 1"]
    assert curve == [(10.0, 1.5, 2), (50.0, 5.5, 2)] and len(chart.pieces(curve, 20)) == 2
    assert any("Left out as NaN or infinite: 2 of a, seed 1 (loss)." in n for n in notes)


def test_a_run_without_a_curve_is_named(boss):
    boss[0].run("boss/c-seed1", "boss/c-seed1", imitation__jsonl=[{"update": 1}])
    said = []
    assert list(chart.runs_of(boss[0].build(), "boss", "main", None, "%", said.append)) == ["a", "b"]
    assert said == ["not drawn, it has no training iterations: boss/c-seed1"]
