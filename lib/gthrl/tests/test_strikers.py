"""Strikers 1945's readings on made-up memory, its entry in an experiment's training code, and the judging of `strikers_look`'s parts. With GTHRL_DATA_DIR and GTH_ROM_DIR (holding s1945.zip and
gunbird.zip) set, also the quick parts of `strikers_look` on the real game; CI skips those."""

import importlib.util
import os
import shutil
import sys
import types
from pathlib import Path

import pytest

from gthrl import psikyo, strikers, strikers_look

SRC = Path(strikers_look.SRC)
WAY, BOSS_AT, LAST = strikers.SCRIPTS[0]


def memory(*scripts, mode=1, state=1, down=0, lives=3, bombs=2, stage=0, score=0, front=0, back=0, x=64, y=64):
    """Made-up work RAM, by the harness's games/s1945/README.md. ``scripts``: the address that the object in each slot from 5 on runs."""
    m = bytearray(0x20000)

    def put(at, value, size=2, signed=False):
        m[at : at + size] = value.to_bytes(size, "little", signed=signed)

    def long(at, value):  # a 68k long: the high word first
        put(at, value >> 16)
        put(at + 2, value & 0xFFFF)

    for at, value in ((strikers.MODE, mode), (strikers.STATE, state), (strikers.DOWN, down), (strikers.LIVES, lives), (strikers.BOMBS, bombs), (strikers.STAGE, stage), (strikers.FRONT, front), (strikers.BACK, back)):
        put(at, value)
    put(strikers.X, x, signed=True)
    put(strikers.Y, y, signed=True)
    long(strikers.SCORE, score)
    for k, address in enumerate(scripts):
        long(psikyo.OBJECTS + (5 + k) * psikyo.SIZE + strikers.SCRIPT, address)
    return bytes(m)


def test_a_boss_is_read_from_the_stages_script():
    assert not strikers.boss(memory(WAY)) and not strikers.boss(memory(BOSS_AT - 2))
    assert strikers.boss(memory(BOSS_AT)) and strikers.boss(memory(LAST))
    assert strikers.boss(memory()), "a fight that has outlived its script's object"
    assert not strikers.boss(memory(mode=8)), "the attract demo has no script either"
    assert not strikers.boss(memory(BOSS_AT, down=1)) and not strikers.boss(memory(BOSS_AT, state=0)) and not strikers.boss(memory(BOSS_AT, mode=2))
    # Every row by its own address: the stages' order changes from game to game.
    for first, comes, last in strikers.SCRIPTS:
        assert [strikers.boss(memory(a)) for a in (first, comes - 2, comes, last)] == [False, False, True, True]
    # The sixth row's boss may come before its step, with scripts that only it runs; other objects' scripts say nothing.
    early = strikers.SCRIPTS[5][1] - 0x1A
    assert not strikers.boss(memory(early, 0x20000)) and strikers.boss(memory(early, strikers.SIXTH_BOSS[0])) and strikers.boss(memory(early, 0x30000, strikers.SIXTH_BOSS[1]))
    assert not strikers.boss(memory(early, strikers.SIXTH_BOSS[1] + 2))


def test_the_scroll_is_0_where_the_stage_stands():
    moving = memory(WAY, front=0x0123, back=0x0456)
    assert strikers.scroll(moving) == 0x0123_0456 and not strikers.waits(moving)
    assert strikers.scroll(memory(WAY, front=0x0123, back=0x0457)) != strikers.scroll(moving), "the back layer alone moves it"
    assert strikers.scroll(memory(WAY, front=0xFFF0, back=1)) == 0xFFF0_0001, "a layer below 0 is no negative number"
    assert strikers.scroll(memory(BOSS_AT, front=5, back=6)) == 0
    assert strikers.scroll(memory(WAY, front=5, back=6, mode=2)) == 0 and strikers.scroll(memory(LAST, front=5, back=6, down=1)) == 0
    for at in strikers.WAITS:
        assert strikers.waits(memory(at)) and strikers.scroll(memory(at, front=5, back=6)) == 0
        assert not strikers.waits(memory(at + 2)) and not strikers.waits(memory(at, mode=8))
        assert any(first <= at < comes for first, comes, _ in strikers.SCRIPTS), "a wait lies before its stage's boss"
    assert strikers.ship(memory(x=213, y=-16)) == (213, -16)


@pytest.fixture(scope="module")
def code():
    """three-games' training code with the entry added to its games, in this process only: (scoring.game, boss.reward, boss.pay, boss.settings)."""
    before = set(sys.modules)
    sys.path.insert(0, str(SRC))
    try:
        from boss import pay, reward, settings

        from scoring import game as G

        strikers.add(G)
        yield G, reward, pay, settings
    finally:
        sys.path.remove(str(SRC))
        for name in set(sys.modules) - before:
            if name.split(".")[0] in ("boss", "scoring", "hold", "powerups"):
                del sys.modules[name]


def test_the_entry_reads_the_memory(code):
    G = code[0]
    g = G.GAMES[strikers.GAME]
    row = lambda *a, **k: dict(zip(g.columns, g.read(memory(*a, **k))))  # noqa: E731
    assert row(WAY, lives=2, bombs=5, stage=9, score=0x0003_E7FC, front=2, back=3) == {"lives": 2, "stage": 9, "playing": 1, "boss": 0, "score": 255_996, "bombs": 5, "scroll": 0x2_0003, "power": 0}
    fight = row(BOSS_AT, front=2, back=3)
    assert (fight["boss"], fight["scroll"], fight["playing"]) == (1, 0, 1)
    demo = row(WAY, mode=8, front=2, back=3)
    assert (demo["playing"], demo["boss"], demo["scroll"]) == (0, 0, 0)
    assert not g.set_back and g.plays(fight) and not g.plays(demo) and g.items.ship(memory(x=10, y=272)) == (10, 272)
    assert set(strikers.MAPPED) < set(g.columns) and g.fires == "shot"


def test_the_training_pays_a_made_up_game_as_the_rules_say(code):
    """The way, a wait and a fight with the background running on in both, a ship lost in the fight, the boss's fall and the next stage; then the last ships."""
    G, reward, pay, settings = code
    g = G.GAMES[strikers.GAME]
    wait = strikers.WAITS[0]
    first, comes = next((first, comes) for first, comes, _ in strikers.SCRIPTS if first <= wait < comes)
    plan = (
        [dict(scripts=(first,), score=100 * k) for k in range(1, 11)]  # 10 units of the way, each scoring
        + [dict(scripts=(wait,), score=1000) for _ in range(10)]  # a wait
        + [dict(scripts=(wait + 2,), score=1000) for _ in range(5)]  # the way again
        + [dict(scripts=(comes,), score=1000, lives=3 - (k >= 4)) for k in range(10)]  # the fight, a ship lost in it
        + [dict(scripts=(comes,), score=51_000, lives=2, down=1) for _ in range(3)]  # the boss falls
        + [dict(scripts=(strikers.SCRIPTS[0][0],), score=51_000, lives=2, stage=1) for _ in range(5)]  # the next stage
        + [dict(scripts=(strikers.SCRIPTS[0][0],), score=51_000, lives=1, stage=1), dict(scripts=(strikers.SCRIPTS[0][0],), score=51_000, lives=0, stage=1)]
    )
    c = reward.Counter(g, getattr(pay, settings.RULES))
    c.begin(g.read(memory(first)), 0)
    counts = [c.step(g.read(memory(*p.pop("scripts"), front=7 * k, back=3 * k, **p)), 0, 4) for k, p in enumerate(plan, 1)]
    total = lambda name, a=0, b=None: sum(x[name] for x in counts[a:b])  # noqa: E731
    assert total("scroll", 0, 10) == 40 and total("scored-steps", 0, 10) == 10, "the way pays its frames, and each step that scores"
    assert total("scroll", 10, 20) == 4, "a wait pays the unit that came to it and nothing after"
    assert total("scroll", 20, 25) == 20
    assert total("scroll", 25, 38) == 0, "no ground in a fight or while the boss falls"
    assert total("scroll", 38, 43) == 20 and total("stage") == total("clears") == 1
    assert total("lost") == 3 and total("lost_at_boss") == 1 and total("over") == 1 and total("kills") == 0
    weights = reward.weights()
    assert sum(reward.pay(weights, x) for x in counts) == pytest.approx(sum(weights[k] * total(k) for k in weights))


def test_a_copy_of_the_code_gets_the_entry():
    with pytest.raises(ValueError, match="three folders"):
        strikers_look.with_entry(str(SRC), os.path.join(strikers_look.REPO, "runs", "a", "b", "src"))
    to = os.path.join(strikers_look.REPO, "runs", "strikers-look-test-%d" % os.getpid(), "src")
    try:
        strikers_look.with_entry(str(SRC), to)
        spec = importlib.util.spec_from_file_location("copied_game_%d" % os.getpid(), os.path.join(to, "scoring", "game.py"))
        copied = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = copied  # dataclasses look the module up
        try:
            spec.loader.exec_module(copied)
        finally:
            del sys.modules[spec.name]
        assert copied.GAMES[strikers.GAME] is copied.STRIKERS and copied.STRIKERS.rom == "s1945.zip" and set(copied.GAMES) > {"gunbird", "gunhed", "batsugunsp"}
        with open(SRC / "scoring" / "game.py", encoding="utf-8") as f:
            assert strikers.GAME not in f.read(), "the experiment's own file isn't changed"
    finally:
        shutil.rmtree(os.path.dirname(to), ignore_errors=True)


def kept(counts, heard, rows):
    return types.SimpleNamespace(about=types.SimpleNamespace(columns=["lives", "playing"]), counts=counts, heard=heard, rows=rows, pays=[0.0] * len(counts))


def test_a_game_is_held_against_the_harness_unit_by_unit():
    count = lambda **k: {"lost": 0, "stage": 0, "points": 0, "scored-steps": 0, "unpaid": 0, **k}  # noqa: E731
    counts = [count(points=100, **{"scored-steps": 1}), count(lost=1), count(stage=1, points=5000, unpaid=1)]
    heard = [{"score": 100}, {"life_loss": 1, "score": 0, "stage_clear": 0}, {"stage_clear": 1, "score": 5000}]
    rows = [[3, 1], [3, 1], [2, 1], [2, 1]]
    weights = {"lost": -1.0, "stage": 10.0, "scored-steps": 0.1}
    found = strikers_look.beside(kept(counts, heard, rows), weights, 9.1)
    assert found["different"] == 0 and found["ours"] == {"lost": 1, "stage": 1, "points": 5100} and found["harness"] == {"life_loss": 1, "stage_clear": 1, "score": 5100}
    assert found["scoring"] == found["scored"] == 2 and found["by_harness"] == pytest.approx(9.1)
    # A ship counted a unit late is two differences, though the sums agree; left out, they aren't looked at.
    late = [counts[0], count(), count(lost=1, stage=1, points=5000, unpaid=1)]
    found = strikers_look.beside(kept(late, heard, rows), weights, 9.1)
    assert found["different"] == 2 and found["ours"]["lost"] == found["harness"]["life_loss"]
    assert strikers_look.beside(kept(late, heard, rows), weights, 9.1, skip={1, 2})["different"] == 0


def test_the_parts_judgements_notice_planted_faults():
    sharp = {"upright": 1.4, "mirrored": 0.4, "upside down": 0.4, "turned half": 0.4}
    picture = lambda game, **k: {"game": game, "shape": [160, 112, 3], "wanted": [160, 112, 3], "pictures": 1500, "sharp": sharp, "ship_x": [47, 177], "ship_y": [47, 272], **k}  # noqa: E731
    ours, gunbird = picture("s1945"), picture("gunbird")
    assert not strikers_look.picture_judged(ours, gunbird)
    for fault in (dict(sharp={**sharp, "upright": 0.4, "turned half": 1.4}), dict(sharp={**sharp, "upright": 0.7}), dict(shape=[112, 160, 3]), dict(ship_x=[60, 70]), dict(pictures=100)):
        assert strikers_look.picture_judged(picture("s1945", **fault), gunbird), fault
    assert strikers_look.picture_judged(picture("s1945", wanted=[84, 84, 1]), gunbird) and strikers_look.picture_judged(ours, picture("gunbird", shape=[84, 84, 3]))
    events = [[2, 1, 0, False, False], [1, 1, 0, False, False], [0, 1, 1, True, False]]
    ends = lambda game, **k: {"game": game, "events": events, "last_unit_whole": True, "next": [3, 1, 0], **k}  # noqa: E731
    assert not strikers_look.ends_judged(ends("s1945"), ends("gunbird"))
    for fault in (dict(events=[[2, 1, 0, True, False]]), dict(events=events[:2] + [[0, 1, 0, True, False]]), dict(events=events[:2] + [[0, 2, 1, True, False]]), dict(last_unit_whole=False), dict(next=[2, 1, 0])):
        assert strikers_look.ends_judged(ends("s1945", **fault), ends("gunbird")), fault


def test_a_part_that_breaks_has_failed_and_the_others_findings_stay(monkeypatch):
    def call(part, src, where, **how):
        if part == "buttons":
            raise ImportError("No module named 'resource'")
        return {"why": [], "part": part}

    monkeypatch.setattr(strikers_look, "call", call)
    found = strikers_look.look("src", {}, ("pay", "buttons", "replay"), log=lambda _: None)
    assert not found["passed"] and found["pay"]["part"] == "pay" and found["replay"]["part"] == "replay"
    assert found["why"] == ["buttons: it broke: ImportError: No module named 'resource'"]
    assert strikers_look.look("src", {}, ("pay", "replay"), log=lambda _: None)["passed"]
    assert strikers_look.peak_mb() > 1


REAL = ("GTHRL_DATA_DIR", "GTH_ROM_DIR")


@pytest.mark.skipif(not all(os.environ.get(k) for k in REAL) or not all(os.path.exists(os.path.join(os.environ["GTH_ROM_DIR"], f)) for f in ("s1945.zip", "gunbird.zip")), reason="needs %s with s1945.zip and gunbird.zip" % ", ".join(REAL))
def test_on_the_real_game():
    """The parts that take seconds; the others (alive, replay, speed, train) are run by hand: README.md, "Strikers 1945"."""
    assert strikers_look.main(["--data-dir", os.environ["GTHRL_DATA_DIR"], "--rom-dir", os.environ["GTH_ROM_DIR"], "--parts", "pay", "picture", "buttons", "ends"]) == 0
