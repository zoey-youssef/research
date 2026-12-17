"""`analyze.py` on games made up here. Needs the experiment's venv (torch), for the repo's own GAE:

    python -B -m pytest experiments/2026-12-12-gunbird-2x2/powerups/test_analyze.py"""

import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, *[os.pardir] * 3, "lib")]
import analyze  # noqa: E402
from layout import COLUMNS  # noqa: E402

CHANGED, HIT, ENTRANCE = 60, 200, 20


def game(gain=0, hit=HIT, n=400, seed=0, items=(), **columns):
    """A game of ``n`` steps at the boss with one ship lost at step ``hit``: one point every third step, and ``gain`` more
    every second step after `CHANGED`. ``items``: (step, slot, kind, x, y) rows; ``columns``: values for those columns."""
    s = {c: np.zeros(n) for c in COLUMNS}
    t = np.arange(n)
    up = (t % 3 == 0) * 1 + (t > CHANGED) * (t % 2 == 0) * gain
    loss = hit + analyze.HIT
    s.update(playing=np.ones(n), boss=(t >= ENTRANCE) * 1, score=np.cumsum(up), lives=np.where(t < loss, 3, 2), state=np.where((t < hit) | (t > loss + 20), 17, 1))
    s["reward"] = np.where(t == loss, -1.0, (up > 0) * 1.0)
    s["value"] = np.random.default_rng(seed).normal(5, 1, n)
    s["changed"] = (t == CHANGED) * 1
    s.update({c: np.broadcast_to(v, n) for c, v in columns.items()})
    return analyze.Game("made up", np.stack([s[c] for c in COLUMNS], 1).astype(float), np.array(items, int).reshape(-1, 5), 0, n)


@pytest.mark.parametrize("gamma, lam", [(0.995, 0.95), (0.999, 0.99)])
@pytest.mark.parametrize("n", [400, 100])  # 100: the game ends inside the rollout
def test_targets_are_the_trainer_s_returns(gamma, lam, n):
    torch = pytest.importorskip("torch")
    from gthrl.ppo import gae

    g, rollout = game(gain=2, hit=80, n=n), 128
    got = analyze.targets(g, CHANGED, gamma, lam, rollout)
    for left in (1, 2, 17, 38, 39, 40, 127, 128):
        t = slice(CHANGED + 1, CHANGED + 1 + left)
        r, v = g.reward[t], g.value[t]
        pad = left - len(r)  # steps of the next game
        dones = np.concatenate([np.zeros(len(r)), np.ones(min(1, pad)), np.zeros(max(0, pad - 1))])
        r, v = np.concatenate([r, np.full(pad, 9.0)]), np.concatenate([v, np.full(pad, 7.0)])
        end = CHANGED + 1 + left
        over = end >= g.n
        column = lambda x: torch.tensor(np.asarray(x, float))[:, None]  # noqa: E731
        _, returns = gae(column(r), column(v), column(dones), torch.tensor([7.0 if over else g.value[end]], dtype=torch.float64), torch.tensor([float(end == g.n)], dtype=torch.float64), gamma, lam)
        assert got[left - 1] == pytest.approx(float(returns[0, 0])), left
    assert analyze.target(g, CHANGED, gamma, lam, rollout) == pytest.approx(got.mean())


def test_passed_on_stops_at_the_rollout_s_end():
    assert analyze.passed_on(0.999, 0.99, 128, 148) == 0
    places = [(0.995 * 0.95) ** 74 if place + 74 < 128 else 0 for place in range(128)]
    assert analyze.passed_on(0.995, 0.95, 128, 74) == pytest.approx(np.mean(places))


def test_paired_compares_the_same_ship_from_the_change_on():
    a, b = game(), game(gain=2, hit=HIT + 30, seed=1)
    got = analyze.paired({"1": a}, {"1": b})
    assert a.hits == [HIT] and b.hits == [HIT + 30]
    assert got["steps the ship lasts"]["difference"] == 30
    assert got["points the ship makes"]["control"] == a.score[HIT] - a.score[CHANGED]
    assert got["points the ship makes"]["changed"] == b.score[HIT + 30] - b.score[CHANGED]
    assert got["steps on which the ship scores"]["control"] == a.reward[CHANGED + 1 : HIT + 1].sum()
    assert got["reward, 5 s"]["changed"] == b.reward[CHANGED + 1 : CHANGED + 75].sum()
    assert got["critic's value, steps 76 to 105 after"]["n"] == 1
    critic = got["critic's value, steps 16 to 45 after"]
    for arm, g in (("control", a), ("changed", b)):
        assert critic[arm] == pytest.approx(g.value[CHANGED + 17 : CHANGED + 47].mean(), abs=5e-4)
    # The control's ship is lost 140 steps after the change and the other's 170: either side of 10 s (148 steps).
    hit = got["ship hit within 10 s"]
    assert (hit["control"], hit["changed"]) == (1, 0)
    assert "critic's value, steps 106 to 150 after" not in got  # the control's ship is lost 140 steps after the change
    later = CHANGED + 2
    assert analyze.to_come(a)[later] == pytest.approx((a.reward[later:] * 0.995 ** np.arange(a.n - later)).sum())


def test_paired_refuses_games_that_differ_before_the_change():
    a, b = game(), game()
    b.score = b.score + 1
    with pytest.raises(ValueError, match="differ before"):
        analyze.paired({"1": a}, {"1": b})


def test_an_item_is_picked_up_or_leaves():
    steps, gone = range(100, 103), 103
    rows = [(s, 0, analyze.P, 100 + analyze.JUMP * k, 200) for k, s in enumerate(steps)]  # vanishes mid-screen
    rows += [(s, 1, analyze.P, 190 + 16 * k, 250) for k, s in enumerate(steps)]  # off the edge, the ship far
    rows += [(s, 2, analyze.B, 2, 100) for s in steps]  # at the edge, 30 pixels from the ship, which gains a bomb
    g = game(items=rows, x=32, y=100, bombs=(np.arange(400) >= gone) * 1)
    assert sorted((i.kind, i.path[0][1], i.start, i.end, i.how) for i in g.items) == sorted(
        [(analyze.P, 100, 100, 102, "picked"), (analyze.P, 190, 100, 102, "left"), (analyze.B, 2, 100, 102, "picked")]
    )
