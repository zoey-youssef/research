"""Samurai Aces' readings on made-up memory, and its entry in an experiment's training code. `strikers_look`'s judging and its run on the real game are in test_strikers.py."""

import pytest

from gthrl import samurai
from psikyo_support import blank, code_with, counted, put, put_long, total

WAY, BOSS_AT, LAST = samurai.SCRIPTS[0]
BOSS = samurai.BOSSES[0][0]
MIDDLE, NINJAS, BEFORE_THE_FIFTH = samurai.WAITS


def memory(*scripts, area=1, mode=1, attract=0, down=0, lives=3, bombs=2, power=0, score=0, front=0, back=0, x=64, y=64):
    """Made-up work RAM, by the harness's games/samuraia/README.md. ``scripts``: the address that the object in each slot from 5 on runs."""
    m = blank(samurai.SCRIPT, scripts)
    for at, value in ((samurai.ATTRACT, attract), (samurai.AREA, area), (samurai.MODE, mode), (samurai.DOWN, down), (samurai.LIVES, lives), (samurai.BOMBS, bombs), (samurai.POWER, power)):
        put(m, at, value)
    for at, value in ((samurai.X, x), (samurai.Y, y), (samurai.FRONT, front), (samurai.BACK, back)):
        put(m, at, value, signed=True)
    put_long(m, samurai.SCORE, score)
    return bytes(m)


def test_a_boss_is_read_from_the_scripts_only_bosses_run():
    for first, last in samurai.BOSSES:
        assert [samurai.boss(memory(LAST, a)) for a in (first - 2, first, last, last + 2)] == [False, True, True, False]
    assert samurai.boss(memory(BOSS)), "a fight that has outlived its stage's script"
    assert not samurai.boss(memory(LAST)) and not samurai.boss(memory()), "the script's step alone isn't the boss"
    assert not samurai.boss(memory(LAST, BOSS, down=255)) and not samurai.boss(memory(LAST, BOSS, attract=0xFFFF, mode=2)), "a falling boss, and the demo's"
    assert samurai.boss(memory(LAST, BOSS, lives=0)), "GAME OVER in a fight"
    # The middle boss of the seventh row has scripts between the two ranges.
    assert not samurai.boss(memory(MIDDLE, 0x533EA)) and not samurai.boss(memory(MIDDLE, 0x544B2))


def test_the_stages_cleared_and_play():
    assert [samurai.stage(memory(area=a)) for a in (1, 2, 7, 9, 15, 16)] == [0, 1, 6, 7, 13, 14]
    assert samurai.playing(memory(mode=0)) and samurai.playing(memory(mode=3, area=16)), "the scenes between stages and the ending"
    for out in (dict(attract=0xFFFF, mode=2, area=3), dict(mode=4), dict(mode=5), dict(area=0)):
        assert not samurai.playing(memory(WAY, BOSS, **out)) and samurai.stage(memory(**out)) == 0
        assert not samurai.boss(memory(WAY, BOSS, **out)) and samurai.scroll(memory(WAY, front=5, back=6, **out)) == 0


def test_the_scroll_is_0_unless_the_stage_moves_on():
    moving = memory(WAY, front=0x0123, back=0x0456)
    assert samurai.scroll(moving) == 0x0123_0456
    assert samurai.scroll(memory(WAY, front=0x0123, back=0x0457)) != samurai.scroll(moving), "the back layer alone moves it"
    assert samurai.scroll(memory(WAY, front=-6, back=1)) == 0xFFFA_0001, "a layer below 0 is no negative number"
    for first, comes, last in samurai.SCRIPTS:
        here = [a for a in (first, comes - 2) if a not in samurai.WAITS]
        assert all(samurai.scroll(memory(a, front=5, back=6)) for a in here)
        # From the boss's step on, whether it is there, still to come or falling with no script of its own left.
        for at in (comes, last):
            assert samurai.scroll(memory(at, front=5, back=6)) == samurai.scroll(memory(at, BOSS, front=5, back=6)) == samurai.scroll(memory(at, front=5, back=6, down=255)) == 0
    assert samurai.scroll(memory(front=5, back=6)) == 0, "between two stages no script runs"
    assert samurai.scroll(memory(front=5355, back=5355, area=2)) == 0, "the next stage has begun, with the last one's layers"
    assert [samurai.scroll(memory(a, front=5, back=6)) for a in samurai.WAITS] == [0, 0, 0]
    assert samurai.scroll(memory(BEFORE_THE_FIFTH - 2, front=5, back=6)) and samurai.waits(memory(BEFORE_THE_FIFTH))
    assert samurai.waits(memory(MIDDLE)) and samurai.waits(memory(NINJAS)) and not samurai.waits(memory(NINJAS, BOSS)) and not samurai.waits(memory(MIDDLE + 2))
    assert not samurai.waits(memory(MIDDLE, attract=0xFFFF)) and not samurai.waits(memory(NINJAS, down=255)), "the demo's, and the sixth row's boss falling"
    assert samurai.ship(memory(x=213, y=-208)) == (213, -208)


@pytest.fixture(scope="module")
def code():
    with code_with(samurai) as found:
        yield found


def test_the_entry_reads_the_memory(code):
    g = code[0].GAMES[samurai.GAME]
    row = lambda *a, **k: dict(zip(g.columns, g.read(memory(*a, **k))))  # noqa: E731
    assert row(WAY, lives=2, bombs=5, power=3, area=9, score=0x0003_E7FC, front=2, back=3) == {"lives": 2, "stage": 7, "playing": 1, "boss": 0, "score": 255_996, "bombs": 5, "scroll": 0x2_0003, "power": 3}
    fight = row(LAST, BOSS, front=2, back=3)
    assert (fight["boss"], fight["scroll"], fight["playing"]) == (1, 0, 1)
    demo = row(WAY, BOSS, attract=0xFFFF, mode=2, area=3, score=5000, front=2, back=3)
    assert [demo[k] for k in ("playing", "boss", "scroll", "score", "stage")] == [0] * 5
    assert not g.set_back and g.plays(fight) and not g.plays(demo) and g.items.ship(memory(x=10, y=272)) == (10, 272)
    assert g.levels == 4 and g.rom == "samuraia.zip" and g.fires == "shot"


def test_the_training_pays_a_made_up_game_as_the_rules_say(code):
    """The way, the middle boss, the way again and a fight, with the background running on in all of them, a ship lost in the fight, the boss's wreck and its fall, and the next stage; then the last ships."""
    first, comes, last = samurai.SCRIPTS[6]
    plan = (
        [dict(scripts=(first,), score=100 * k) for k in range(1, 11)]  # 10 units of the way, each scoring
        + [dict(scripts=(MIDDLE, 0x533EA), score=1000) for _ in range(10)]  # the middle boss
        + [dict(scripts=(MIDDLE + 2,), score=1000) for _ in range(5)]  # the way again
        + [dict(scripts=(comes, BOSS), score=1000, lives=3 - (k >= 4)) for k in range(10)]  # the fight, a ship lost in it
        + [dict(scripts=(last,), score=51_000, lives=2) for _ in range(5)]  # its wreck, with no boss's script left
        + [dict(scripts=(), score=51_000, lives=2, down=255) for _ in range(3)]  # the boss is down
        + [dict(scripts=(WAY,), score=51_000, lives=2, area=2) for _ in range(5)]  # the next stage
        + [dict(scripts=(WAY,), score=51_000, lives=lives, area=2) for lives in (1, 0)]
    )
    counts = counted(code, samurai, memory(first), [memory(*p.pop("scripts"), front=7 * k, back=3 * k, **p) for k, p in enumerate(plan, 1)])
    assert total(counts, "scroll", 0, 10) == 40 and total(counts, "scored-steps", 0, 10) == 10, "the way pays its frames, and each step that scores"
    assert total(counts, "scroll", 10, 20) == 4, "the middle boss's wait pays the unit that came to it and nothing after"
    assert total(counts, "scroll", 20, 25) == 20
    assert total(counts, "scroll", 25, 43) == 0, "no ground in a fight or while the boss falls"
    assert total(counts, "scroll", 43, 48) == 20 and total(counts, "stage") == total(counts, "clears") == 1
    assert total(counts, "lost") == 3 and total(counts, "lost_at_boss") == 1 and total(counts, "over") == 1 and total(counts, "kills") == 0
