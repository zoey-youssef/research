"""What this plan adds to the training, without a game: the eight sources and their pairs; which run of a pair begins from which file, with what; and the pieces in which a run trains, so that new games begin
at every mark whether or not a pass ends there."""

import os
import tempfile
import types

KIND = "hand-worked, planted fault"
WHAT = "the eight sources are eight files of four kinds, two each, in the plan's order, and no file twice; of a pair, the first run alone gets a file, and every weight of it; a missing or other file, or no folder, begins nothing; what is carried has no default; a run trains in pieces that end at every mark of 5M frames and at its pass's end, the same pieces whether it trains straight through, in passes or from a checkpoint between two marks, and a later end only adds pieces"


def sources():
    from boss import settings, start

    nets = start.SOURCES
    assert list(sorted(nets)) == sorted(settings.SOURCES) == ["A1", "A2", "B1", "B2", "C1", "C2", "D1", "D2"] and sorted(start.KINDS) == ["A", "B", "C", "D"] and all(start.kind(k) in start.KINDS for k in nets)
    assert [start.kind(k) for k in settings.SOURCES[:4]] == ["A", "B", "C", "D"] == [start.kind(k) for k in settings.SOURCES[4:]], "each half of the order holds one source of every kind"
    for field in ("file", "snapshot_id", "sha256"):
        assert len({getattr(n, field) for n in nets.values()}) == 8, "two sources share a %s" % field
    assert len({(n.trained_by, n.run) for n in nets.values()}) == 8, "two sources are of one training run"
    assert all(len(n.sha256) == len(n.probe_sha256) == 64 and len(n.snapshot_id) == 32 and n.file == "20M-%s.pt" % n.snapshot_id[:8] and n.sort == start.GUNBIRD for n in nets.values()), "a source isn't a snapshot at 20M frames, named by its id"
    assert {k: n.run[-1] for k, n in nets.items()} == {k: k[1] for k in nets}, "a source's digit is its seed in Gunbird"
    assert start.CARRY == ("encoder", "all") and settings.ALL == start.ALL == "all" and start.DRIFT_ON in nets and start.OTHERS == {}
    try:
        start.load(None, None)
        raise AssertionError("what is carried has a default")
    except TypeError:
        pass
    return 8


def pairs():
    from boss import progress, settings, stage, start

    with tempfile.TemporaryDirectory() as tmp:
        made = {}
        for key, net in start.SOURCES.items():  # made-up files in the sources' places: `given` asks for the real ones' hashes
            os.makedirs(os.path.join(tmp, key))
            for name in (net.file, "probe.npy"):
                with open(os.path.join(tmp, key, name), "wb") as f:
                    f.write(("%s %s" % (key, name)).encode())
            made[key] = start.Net(net.trained_by, net.run, net.sort, net.file, net.snapshot_id, progress.sha256(os.path.join(tmp, key, net.file)), progress.sha256(os.path.join(tmp, key, "probe.npy")))
        real, start.SOURCES = start.SOURCES, made
        try:
            for name, pair in settings.PAIRS.items():
                one, other = pair.names
                begins, carry, on = stage.starts(name, tmp, list(pair.names))
                assert list(begins) == [one] and begins[one]["key"] == pair.source and begins[one]["snapshot_id"] == made[pair.source].snapshot_id and carry == {one: start.ALL}, "%s: its source run alone begins from its file, with every weight" % name
                assert on == {"path": os.path.join(tmp, start.DRIFT_ON, "probe.npy"), "sha256": made[start.DRIFT_ON].probe_sha256}
            for bad in (lambda: stage.starts("pair1", None, ["four-seed11", "four-seed21"]), lambda: stage.starts("pair1", os.path.join(tmp, "nowhere"), ["four-seed11", "four-seed21"])):
                try:
                    bad()
                    raise AssertionError("a pair began without its file")
                except SystemExit as e:
                    assert "may not begin" in str(e)
            start.SOURCES = real  # the real hashes against the made-up files: none is the one
            try:
                stage.starts("pair1", tmp, ["four-seed11", "four-seed21"])
                raise AssertionError("a file that isn't the plan's began a run")
            except SystemExit as e:
                assert "isn't the file that the plan names" in str(e), e
        finally:
            start.SOURCES = real
    return len(settings.PAIRS) + 3


def pieces():
    from boss import settings, trainer

    M, per = settings.M, settings.PER
    reach = lambda f: -(-f // per) * per  # noqa: E731

    def of(since, until, scale=settings.FULL, hooks=()):
        run = trainer.Run.__new__(trainer.Run)
        run.scale, run.per, run.ctx = scale, per, types.SimpleNamespace(hooks=dict.fromkeys(hooks, 1))
        return run.pieces(since, until)

    marks = [reach(k * 5 * M) for k in range(1, 5)]
    assert marks == [5_005_312, 10_002_432, 15_007_744, 20_004_864] and of(0, 20 * M) == marks, "straight through: a piece ends at every mark"
    # In passes: the same ends. A pass begins at the frame that the one before reached.
    assert of(0, 5 * M) + of(marks[0], 10 * M) + of(marks[1], 20 * M) == marks
    # From a checkpoint between two marks, after a kill or a pause: the next mark still ends a piece.
    assert of(7_782_400, 20 * M) == marks[1:] and of(marks[0] - per, 5 * M) == marks[:1] and of(marks[0], 5 * M) == []
    # A later end adds pieces and changes none; past the rate's line a mark comes every 80M.
    assert of(0, 40 * M)[:4] == marks and len(of(0, 40 * M)) == 8 and of(marks[3], 40 * M) == of(0, 40 * M)[4:] and of(reach(75 * M), 160 * M) == [reach(80 * M), reach(160 * M)]
    # An end that is no mark ends a piece of its own, as the speed test's does.
    assert of(0, 30 * per, settings.MEASURE) == [30 * per] and of(0, 7 * M) == [marks[0], reach(7 * M)]
    # Planted: one piece to the end, as the loop was entered before, isn't these.
    assert [reach(20 * M)] != of(0, 20 * M) and of(0, 20 * M, hooks=("one-piece",)) == [reach(20 * M)] and of(reach(20 * M), 20 * M, hooks=("one-piece",)) == []  # the smoke's control against the code before
    return 9


def run(smoke):
    return "%d sources, %d cases of the pairs' starts, %d of the pieces" % (sources(), pairs(), pieces())
