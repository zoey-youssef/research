"""The database, from made-up logs."""
import math
import pathlib
import re

import duckdb
import pytest
from made_up import Logs, one
from traindata import build

HEADER = {"kind": "header", "seed": 4, "code": {"commit": "c0de", "changed": False}, "harness": {"commit": "beef"}, "machine": "a-machine", "gpu": {"name": "A Card"}, "settings": {"num_envs": 16}}


@pytest.fixture
def logs(tmp_path):
    return Logs(tmp_path)


def test_what_a_run_was_made_with(logs):
    logs.run("e/run-0123abc__old", "e/run-0123abc/runs/old", curve__jsonl=[{"iteration": 1, "global_step": 8}])
    logs.run("e/new", "e/x/7-lstm-kick-seed9", times__jsonl=[HEADER, {"kind": "iteration", "iteration": 1, "cpu": {"act": 0.5}}])
    logs.write("e/_shared/invocations.jsonl", [{"prov": {"sha": "aaa"}}, {"prov": {"sha": "aaa"}}, {"prov": {"sha": "bbb"}}])
    logs.run("e/smoke__job", "e/smoke/state/runs/starts-pair2", ["e/_shared/invocations.jsonl"], curve__jsonl=[{"iteration": 1, "global_step": 8}],
             job__json={"ctx": {"spec": {"data_dir": "D:\\x\\data-9f89893"}}, "job": {"arm": "starts", "pair": 2}}, done__json={})
    con = logs.build()
    q = "SELECT arm, seed, pair, commit, commit_from, core, card, machine, kind, finished FROM runs WHERE run_id = '%s'"
    u = "unknown"
    assert one(con, q % "e/run-0123abc__old") == (u, u, u, "0123abc", "the clone's folder", u, u, u, "main", u)
    assert one(con, q % "e/new") == ("lstm-kick", "9", u, "c0de", "times.jsonl", u, "A Card", "a-machine", "main", u)
    assert one(con, q % "e/smoke__job") == ("starts", u, "2", "aaa, bbb", "invocations.jsonl", "9f89893", u, u, "smoke", "true")
    assert one(con, "SELECT settings->>'num_envs', changed, harness FROM runs WHERE run_id = 'e/new'") == ("16", "false", "beef")
    assert one(con, "SELECT settings->>'$' FROM runs WHERE run_id = 'e/run-0123abc__old'") == (u,)
    assert one(con, "SELECT (cpu->>'act')::DOUBLE FROM times WHERE kind = 'iteration'") == (0.5,)


def test_a_run_is_finished_only_where_a_file_says_so(logs):
    logs.write("e/_shared/status.json", {"runs": [{"run": "a", "state": "done"}, {"run": "b", "state": "training"}, {"run": "c", "done": False}, {"run": "d", "done": True}, {"run": "e", "done": False}]})
    for name in "abcdef":
        logs.run("e/" + name, "e/" + name, ["e/_shared/status.json"], curve__jsonl=[{"iteration": 1}], **({"done__json": {}} if name == "e" else {}))
    logs.run("e/g", "e/g", curve__jsonl=[{"iteration": 1}])
    s, u = "status.json", "unknown"
    assert logs.build().execute("SELECT finished, finished_from FROM runs ORDER BY run_id").fetchall() == [
        ("true", s), ("false", s), ("false", s), ("true", s), ("true", "done.json"), (u, u), (u, u)]


def test_a_damaged_settings_file_is_a_problem(logs):
    logs.write("e/_shared/status.json", '{"runs": [')
    logs.write("e/_shared/invocations.jsonl", ['{"prov": {"sha": "aaa"}}', '{"pro'])
    logs.run("e/a", "e/a", ["e/_shared/status.json", "e/_shared/invocations.jsonl"], curve__jsonl=[{"iteration": 1}], job__json="[1]")
    con = logs.build()
    assert con.execute("SELECT file, line_no FROM problems ORDER BY 1").fetchall() == [("../_shared/invocations.jsonl", 2), ("../_shared/status.json", None), ("job.json", None)]
    assert one(con, "SELECT commit, settings_from FROM runs") == ("aaa", "unknown")


def test_every_line_arrives_or_is_reported(logs):
    logs.run("e/a", "e/a", curve__jsonl=['{"iteration": 1, "loss": 1, "terms": {"x": NaN}}', '{"iteration": 2, "loss": NaN, "flag": true}', '{"iteration": 3, "lo'])
    logs.run("e/b", "e/b", curve__jsonl=[{"iteration": 1, "loss": 0.5, "flag": "yes", "return": None}], episodes__jsonl=[{"global_step": 1, "return": 2}])
    con = logs.build()
    rows = con.execute("SELECT run_id, line_no, iteration, loss FROM iterations ORDER BY 1, 2").fetchall()
    assert rows[0] == ("e/a", 1, 1, 1.0) and math.isnan(rows[1][3]) and rows[2] == ("e/b", 1, 1, 0.5) and len(rows) == 3
    assert one(con, "SELECT run_id, file, line_no FROM problems") == ("e/a", "curve.jsonl", 3)
    types = {r[0]: r[1] for r in con.execute("DESCRIBE iterations").fetchall()}
    assert (types["iteration"], types["loss"], types["terms"], types["flag"]) == ("BIGINT", "DOUBLE", "JSON", "JSON")
    assert one(con, 'SELECT "return" FROM episodes') == (2,)
    assert one(con, "SELECT count(*) FROM details") == (0,)


def test_evaluations_in_their_three_shapes(logs):
    logs.run("e/a", "e/a", curve__jsonl=[{"iteration": 1}])
    logs.write("e/a/evals/100-eval5.json", {"step": 101, "kind": "eval5", "summary": {"games": 2}, "games": [{"seed": 1, "score": 5}, {"seed": 2, "score": 7}]})
    logs.write("e/a/evals/200-final/1000.json", {"seed": 1000, "score": 9})
    logs.write("e/a/games/300-held/0-1-2000.json", {"seed": 2000, "score": 1.5, "how": "lost"})
    logs.write("e/a/games/strange.json", {})
    con = logs.build()
    assert con.execute("SELECT at_step, evaluation, game_no, game_seed, score FROM evaluations ORDER BY 1, 3").fetchall() == [
        (100, "eval", 0, 1, 5.0), (100, "eval", 1, 2, 7.0), (200, "final", 0, 1000, 9.0), (300, "held", 0, 2000, 1.5)]
    assert one(con, "SELECT file FROM problems") == ("games/strange.json",)
    doc = (pathlib.Path(__file__).parents[3] / "docs/training-data.md").read_text(encoding="utf-8")
    examples = re.findall(r"```sql\n(.+?)```", doc, re.S)
    assert examples and [con.execute(q).fetchall() for q in examples] == [[("e/a", "unknown", "unknown", 200, 9.0, 1)]]
    # The columns of `runs` can be used without naming the table.
    assert one(con, "SELECT kind, seed, max(at_step) FROM evaluations JOIN runs USING (run_id) GROUP BY ALL") == ("main", "unknown", 300)


def test_a_failed_build_leaves_the_last_one(logs):
    logs.run("e/a", "e/a", curve__jsonl=[{"iteration": 1}])
    logs.build().close()
    logs.write("e/a/curve.jsonl", [{"iteration": 1, "run_id": 3}])
    with pytest.raises(build.BuildError, match="run_id"):
        logs.build()
    with duckdb.connect(str(logs.folder / "out" / "t.duckdb"), read_only=True) as con:
        assert one(con, "SELECT count(*) FROM iterations") == (1,)
    assert [p.name for p in (logs.folder / "out").iterdir()] == ["t.duckdb"]
