"""The copy, against a made-up training machine: a dict of files."""
import hashlib
import json
import os
from datetime import datetime, timedelta

import pytest
from traindata import fetch, layout

NOW = datetime(2026, 12, 22, 21, 0)
OLD = (NOW - timedelta(hours=2)).isoformat()
RUN = ("exp", "run-0123abc", "runs", "2026-12-01-exp", "state", "runs", "a-seed1")
SHELF = ("checkpoints", "exp", "kept", "state", "runs", "a-seed1")


class Machine:
    def __init__(self, files):
        self.files = {p: (t.encode(), OLD) for p, t in files.items()}
        self.jobs, self.hashed, self.got, self.garble = [], [], [], False

    def jobs_running(self):
        return self.jobs

    def listing(self):
        return NOW, {p: fetch.File(len(b), t) for p, (b, t) in self.files.items()}

    def hashes(self, files):
        self.hashed += files
        return {f: hashlib.sha256(self.files[f][0]).hexdigest() for f in files}

    def get(self, pairs):
        for f, to in pairs:
            self.got.append(f)
            with open(to, "wb") as out:
                out.write(self.files[f][0] + (b"x" if self.garble else b""))


@pytest.fixture
def pc():
    return Machine({RUN + ("curve.jsonl",): '{"iteration": 1}\n', RUN + ("evals", "5-final", "1.json"): "{}", RUN[:4] + ("invocations.jsonl",): "{}\n"})


def run(pc, out, free=100 * fetch.GB, **kw):
    pc.hashed, pc.got, pc.said = [], [], []
    return fetch.fetch(pc, str(out), idle_min=15, free_gb=6, log=pc.said.append, free=lambda p: free, **kw)


def test_copies_once_then_only_what_is_new(pc, tmp_path):
    assert run(pc, tmp_path) == 0
    copied = tmp_path / "exp" / "run-0123abc__a-seed1"
    assert (copied / "curve.jsonl").read_text() == '{"iteration": 1}\n' and (copied / "evals/5-final/1.json").exists()
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    assert manifest["runs"] == {"exp/run-0123abc__a-seed1": {"source": "/".join(RUN), "shared": ["exp/_shared/" + "/".join(RUN[:4]) + "/invocations.jsonl"]}}
    assert len((tmp_path / "SHA256SUMS").read_text().splitlines()) == 3
    assert run(pc, tmp_path) == 0 and pc.got == [] and pc.hashed == []
    pc.files[RUN + ("curve.jsonl",)] = (b'{"iteration": 1}\n{"iteration": 2}\n', OLD)
    assert run(pc, tmp_path) == 0 and pc.got == pc.hashed == [RUN + ("curve.jsonl",)]
    assert (copied / "curve.jsonl").read_text().count("\n") == 2
    assert fetch.verify(str(tmp_path), log=lambda *a: None) == 0


def test_a_deleted_copy_comes_back(pc, tmp_path):
    run(pc, tmp_path)
    (tmp_path / "exp/run-0123abc__a-seed1/curve.jsonl").unlink()
    assert fetch.verify(str(tmp_path), log=lambda *a: None) == 1
    assert run(pc, tmp_path) == 0 and pc.got == [RUN + ("curve.jsonl",)]


@pytest.mark.parametrize("rewritten", ["1\n2\n", "1\n2\n3 new\n4 new\n5 new\n", "1\n2\n3 new\n4 new\n"])
def test_a_rewritten_log_never_loses_the_old_rows(pc, tmp_path, rewritten):
    """A run that resumed from an older checkpoint: shorter, grown past the old length, or as long."""
    curve, first = RUN + ("curve.jsonl",), "1\n2\n3 old\n4 old\n"
    pc.files[curve] = (first.encode(), OLD)
    run(pc, tmp_path)
    pc.files[curve] = (rewritten.encode(), (NOW - timedelta(hours=1)).isoformat())
    assert run(pc, tmp_path) == 0
    folder = tmp_path / "exp/run-0123abc__a-seed1"
    old = list(folder.glob("curve.jsonl.old-20261222-*"))
    assert (folder / "curve.jsonl").read_text() == rewritten and [p.read_text() for p in old] == [first]
    assert any(old[0].name in line for line in pc.said)
    assert old[0].name in (tmp_path / "SHA256SUMS").read_text() and fetch.verify(str(tmp_path), log=lambda *a: None) == 0
    old[0].write_text("damaged")
    assert fetch.verify(str(tmp_path), log=lambda *a: None) == 1


def test_a_log_that_only_grew_keeps_no_old_copy(pc, tmp_path):
    run(pc, tmp_path)
    pc.files[RUN + ("curve.jsonl",)] = (b'{"iteration": 1}\n{"iteration": 2}\n', OLD)
    run(pc, tmp_path)
    assert not list(tmp_path.rglob("*.old-*"))


def test_a_file_above_a_left_out_run_is_copied_unless_it_is_elsewhere(pc, tmp_path):
    pc.files[SHELF + ("curve.jsonl",)] = pc.files[RUN + ("curve.jsonl",)]
    pc.files[SHELF[:3] + ("invocations.jsonl",)] = pc.files[RUN[:4] + ("invocations.jsonl",)]
    pc.files[SHELF[:3] + ("results.json",)] = (b'{"only": "here"}', OLD)
    run(pc, tmp_path)
    assert [p.name for p in (tmp_path / "exp/_shared/checkpoints").rglob("*.json*")] == ["results.json"]
    assert any("1 runs, 2 files" in line for line in pc.said)
    assert run(pc, tmp_path) == 0 and pc.got == [] and pc.hashed == []


def test_a_run_cleaned_up_there_doesnt_come_back_as_its_kept_copy(pc, tmp_path):
    for name in (("curve.jsonl",), ("evals", "5-final", "1.json")):
        pc.files[SHELF + name] = pc.files[RUN + name]
    run(pc, tmp_path)
    for f in [f for f in pc.files if f[:len(RUN)] == RUN]:
        del pc.files[f]
    assert run(pc, tmp_path) == 0 and pc.got == []
    runs = json.loads((tmp_path / "manifest.json").read_text())["runs"]
    assert list(runs) == ["exp/run-0123abc__a-seed1"] and runs["exp/run-0123abc__a-seed1"]["also_at"] == ["/".join(SHELF)]
    # Without our copy of it, the kept one there is the last: it is fetched.
    (tmp_path / "exp/run-0123abc__a-seed1/curve.jsonl").unlink()
    run(pc, tmp_path)
    assert (tmp_path / "exp/checkpoints__kept__a-seed1/curve.jsonl").exists()


def test_a_run_being_written_stops_everything(pc, tmp_path):
    pc.files[RUN + ("curve.jsonl",)] = (b"{}\n", (NOW - timedelta(minutes=3)).isoformat())
    assert run(pc, tmp_path / "out") == 3 and pc.got == [] and not (tmp_path / "out").exists()


def test_a_running_job_stops_everything(pc, tmp_path):
    pc.jobs = ["job-1"]
    assert run(pc, tmp_path / "out") == 3 and not (tmp_path / "out").exists()


def test_a_file_that_arrives_different_is_refused(pc, tmp_path):
    pc.garble = True
    with pytest.raises(fetch.FetchError, match="another hash"):
        run(pc, tmp_path)
    assert not (tmp_path / "exp").exists()


def test_the_disk_limit(pc, tmp_path):
    with pytest.raises(fetch.FetchError, match="less than 6 GB"):
        run(pc, tmp_path, free=6 * fetch.GB)
    assert pc.got == []


def test_a_dry_run_writes_nothing(pc, tmp_path):
    assert run(pc, tmp_path / "out", dry_run=True) == 0 and pc.got == [] and not (tmp_path / "out").exists()


def test_a_kept_copy_is_left_out_only_when_all_of_it_is_elsewhere(pc, tmp_path):
    pc.files[SHELF + ("curve.jsonl",)] = pc.files[RUN + ("curve.jsonl",)]
    assert run(pc, tmp_path) == 0
    runs = json.loads((tmp_path / "manifest.json").read_text())["runs"]
    assert list(runs) == ["exp/run-0123abc__a-seed1"] and runs["exp/run-0123abc__a-seed1"]["also_at"] == ["/".join(SHELF)]
    assert run(pc, tmp_path) == 0 and pc.hashed == [] and pc.got == []
    pc.files[SHELF + ("episodes.jsonl",)] = (b"{}\n", OLD)
    run(pc, tmp_path)
    assert (tmp_path / "exp/checkpoints__kept__a-seed1/curve.jsonl").exists()


def test_what_belongs_to_a_run():
    found = layout.plan([
        RUN + ("curve.jsonl",), RUN + ("trace.json",), RUN + ("recordings", "x.json"), RUN + ("traces", "x.jsonl"),
        ("exp", "run-0123abc", "lib", "gthrl", "results", "curve.jsonl"), ("exp", "run-0123abc", "experiments", "e", "curve.jsonl"),
        ("exp", "run-0123abc", "notes.json"), RUN[:4] + ("progress", "status.json"), ("other", "requests.jsonl")])
    assert set(found["files"]) == {RUN + ("curve.jsonl",), RUN[:4] + ("progress", "status.json")}


def test_two_runs_never_share_a_folder():
    with pytest.raises(layout.LayoutError, match="both be copied"):
        layout.plan([("exp", "r", "runs", "a", "curve.jsonl"), ("exp", "r", "a", "curve.jsonl")])


LISTING = """NOW Tue 12/22/2026 21:03:12.41
 Volume in drive D has no label.

 Directory of D:\\research\\exp\\a [b]

12/21/2026  12:05 AM              6061 curve.jsonl
12/22/2026  01:06 PM                12 a name.json
               2 File(s)           6073 bytes
"""


def test_the_listing():
    now, files = fetch.parse_listing(LISTING, "D:\\research")
    assert now == datetime(2026, 12, 22, 21, 3)
    assert files == {("exp", "a [b]", "curve.jsonl"): fetch.File(6061, "2026-12-21T00:05:00"), ("exp", "a [b]", "a name.json"): fetch.File(12, "2026-12-22T13:06:00")}


@pytest.mark.parametrize("bad", [LISTING.replace("NOW", "THEN"), LISTING.replace("6061 curve", "6,061 curve")])
def test_a_listing_it_cant_read(bad):
    with pytest.raises(fetch.FetchError):
        fetch.parse_listing(bad, "D:\\research")


def test_sftp_paths_are_quoted(monkeypatch, tmp_path):
    sent = []

    class Done:
        returncode, stderr = 0, b""
    monkeypatch.setattr(fetch.subprocess, "run", lambda argv, **kw: sent.append((argv, kw["input"].decode())) or Done())
    fetch.Windows("pc", "D:\\research").get([(("exp", "a [b]", "x;1.jsonl"), "/tmp/out 1")])
    assert sent[0][1] == 'get "/D:/research/exp/a \\[b\\]/x;1.jsonl" "/tmp/out 1"\n'


def test_a_root_that_isnt_a_plain_path():
    with pytest.raises(fetch.FetchError):
        fetch.Windows("pc", "D:\\research & del x")


def test_nothing_but_the_needed_folder(tmp_path, pc):
    run(pc, tmp_path)
    assert sorted(os.listdir(tmp_path)) == ["SHA256SUMS", "exp", "manifest.json"]
