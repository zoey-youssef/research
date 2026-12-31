"""Measure 1 on small made-up networks whose answer is known, and the split of a real network at its third stage."""

import numpy as np

KIND = "hand-worked"
WHAT = "the damage against the formula written out; the index, the random floor and both rankings on made-up layers: two blocks that share nothing, one block for both, a mix by a known share, busy units that nothing reads, a large unit that tells nothing, units that never fire; that switching off a channel changes nothing before its layer"

U, A, N = 20, 6, 400


def layers(rng):
    """Two games on 20 units: units 0 to 9 are game a's, 10 to 19 game b's. Each game's block is busy on its own pictures, more so its first units; the other block is silent."""
    def last(block):
        x = np.zeros((N, U))
        x[:, block] = np.maximum(rng.normal(size=(N, 10)) + np.linspace(2.0, 0.5, 10), 0)
        return x

    def head(block):
        w = np.zeros((A, U))
        w[:, block] = rng.normal(size=(A, 10)) * np.linspace(2.0, 0.5, 10)
        return w, rng.normal(size=A)

    a, b = slice(0, 10), slice(10, 20)
    return last(a), last(b), head(a), head(b)


def run(smoke):
    import torch

    from boss import model
    from units import channels, measure, plan

    rng = np.random.default_rng(0)
    side = lambda x, h: measure.Side(x[: N // 2], x[N // 2 :], h[0], h[1])  # noqa: E731
    xa, xb, ha, hb = layers(rng)

    # The damage, against the formula written out for a few rows.
    units, x, (w, c) = [10, 13], xb[:5], hb
    y = x.copy()
    y[:, units] = x[:, units].mean(0)
    kl = 0.0
    for before, after in zip(x @ w.T + c, y @ w.T + c):
        p, q = np.exp(before) / np.exp(before).sum(), np.exp(after) / np.exp(after).sum()
        kl += float((p * np.log(p / q)).sum()) / len(x)
    assert abs(measure.damage(x, w, c, units) - kl) < 1e-12 and measure.damage(x, w, c, []) == 0 and measure.damage(x, w, c, units, measure.ZERO) > 0

    # Two blocks that share nothing: 0 by either ranking. One block for both: 1.
    for ranking in (plan.ACTIVITY, plan.OWN):
        assert measure.index(side(xa, ha), side(xb, hb), ranking) == 0, ranking
        assert abs(measure.index(side(xb, hb), side(xb[::-1].copy(), hb), ranking) - 1) < 0.05, ranking
    assert set(measure.by_activity(side(xa, ha))[:4]) == {0, 1, 2, 3} and set(measure.by_own_damage(side(xb, hb))[:10]) == set(range(10, 20))

    # A mix by a known share: both blocks see game b's pictures, and b's odds are read from both. The ranking by own damage follows the share up to where the index levels off near 1.
    both = xb.copy()
    both[:, :10] = np.maximum(rng.normal(size=(N, 10)) + np.linspace(1.0, 1.6, 10), 0)  # game a's block, busy in another order than on a's own pictures
    got = [measure.index(side(xa, ha), side(both, (s * ha[0] + (1 - s) * hb[0], hb[1])), plan.OWN) for s in plan.SHARES]
    assert got[0] == 0 and got[0] < got[1] < got[2] and min(got[2:]) >= 0.5 and abs(got[-1] - 1) < 0.1, got  # near 1 it levels off: a's units and b's own are then nearly the same ones

    # Busy units that nothing reads: game a's block is busier on b's pictures than b's own, and b reads only its own. Activity takes them for b's: no damage at all, so no index. Own damage finds b's.
    busy = xb.copy()
    busy[:, :10] = 10 + rng.random((N, 10))
    assert measure.index(side(xa, ha), side(busy, hb), plan.ACTIVITY) is None and measure.index(side(xa, ha), side(busy, hb), plan.OWN) == 0
    assert set(measure.by_activity(side(busy, hb))[:10]) == set(range(10)) and set(measure.by_own_damage(side(busy, hb))[:10]) == set(range(10, 20))

    # A game with fewer used units than a set holds takes no others: units that are silent on its pictures don't stand in by their number. (Game b's block comes first here, and a has only 3 busy units.)
    few_x, few_h = np.zeros((N, U)), (np.zeros((A, U)), ha[1])
    few_x[:, 10:13], few_h[0][:, 10:13] = np.maximum(rng.normal(size=(N, 3)) + 1, 0), rng.normal(size=(A, 3))
    first_x, first_h = np.zeros((N, U)), (np.zeros((A, U)), hb[1])
    first_x[:, :10], first_h[0][:, :10] = xa[:, :10], ha[0][:, :10]
    for ranking in (plan.ACTIVITY, plan.OWN):
        assert len(measure.RANKINGS[ranking](side(few_x, few_h))) == 3 and measure.index(side(few_x, few_h), side(first_x, first_h), ranking) == 0, ranking

    # A large unit that tells nothing: always 100, and read. Its mean changes nothing; 0 would.
    big, wide = xb.copy(), (hb[0].copy(), hb[1])
    big[:, 0], wide[0][:, 0] = 100.0, rng.normal(size=A)
    assert measure.damage(big, *wide, [0]) < 1e-12 and measure.damage(big, *wide, [0], measure.ZERO) > 1

    # Units that never fire aren't drawn for the random floor; the floor is the same when asked again, and lies around its mean.
    more = lambda x: np.concatenate([x, np.zeros((N, 30))], 1)  # noqa: E731
    wide = lambda h: (np.concatenate([h[0], np.zeros((A, 30))], 1), h[1])  # noqa: E731
    a, b = side(more(xa), wide(ha)), side(more(xb), wide(hb))
    floor = measure.random_floor(a, b, plan.OWN, draws=100)
    assert floor["firing"] == 20 and floor["units"] == 50 and floor == measure.random_floor(a, b, plan.OWN, draws=100) and 0 < floor["low"] <= floor["mean"] <= floor["high"]
    thin = measure.random_floor(a, b, plan.OWN, draws=100, share=0.5)  # 25 units from 20 that fire: then from all
    assert thin["low"] >= 0 and measure.index(a, b, plan.OWN) == 0 and measure.mark(0.0, floor, 0.0) == "side by side"

    # A real network, small: the layers after the third stage give the network's own odds, an empty set does no damage, and a channel does.
    torch.manual_seed(0)
    mask = (True,) * 8
    policy = model.make_policy((36, 48, 3), mask, "check").eval()
    with torch.no_grad():
        policy.actors[0].weight.mul_(100.0)
    pictures = np.random.default_rng(1).integers(0, 255, (12, 36, 48, 12), dtype=np.uint8)
    x = channels.stage(policy, pictures, 5)
    with torch.no_grad():
        whole = policy(torch.from_numpy(pictures.transpose(0, 3, 1, 2).copy()), None, torch.zeros(12), torch.zeros(12, dtype=torch.long))[0].double().numpy()
    can = np.flatnonzero(mask)
    assert x.shape[:2] == (12, 32) and np.abs(channels.after(policy, x, can) - whole).max() < 1e-5
    assert channels.damage(policy, x, can, []) == 0 and channels.damage(policy, x, can, [0, 1, 2]) > 0 and torch.equal(x, channels.stage(policy, pictures, 12))
    return "the index is 0 for two blocks, 1 for one, and follows a known share until it levels off (%s); busy units fool activity alone" % " ".join("%.2f" % v for v in got)
