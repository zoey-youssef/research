"""The bomb left alone: the split of the policy into "bomb or not" and the rest, and what the learner's loss does with it (plan.md, "Method")."""

import json
import os

import numpy as np

KIND = "reference, gradient, identity"
WHAT = "the entropies of \"bomb or not\" and of the rest add up to the whole entropy, and so do the two parts of the pull, against sums over the actions one by one; moving all bomb scores together changes neither the bonus nor the pull in the learner's own loss, and changes both without the bomb's change; every other score still feels them as it should; the constant keeps the choice beside the bomb and gives 5% of presses on the steps it was measured on"


def by_hand(p, q, mask, bomb):
    """(entropy of the sides, of the rest, KL of the sides, of the rest) of the student ``p`` and the teacher ``q``, action by action."""
    out = np.zeros(4)
    for side in (False, True):
        at = [a for a in range(len(p)) if mask[a] and bomb[a] == side]
        ps, qs = sum(p[a] for a in at), sum(q[a] for a in at)
        out[0] -= ps * np.log(ps)
        out[2] += qs * np.log(qs / ps)
        for a in at:
            out[1] -= p[a] * np.log(p[a] / ps)
            out[3] += q[a] * np.log(q[a] / qs / (p[a] / ps))
    return out


def parts():
    import torch
    from boss import learner
    from gthrl.ppo import distill_kl

    rng, n = np.random.default_rng(0), 24
    bomb, mask = np.arange(n) % 4 >= 2, np.arange(n) % 3 != 0
    worst = 0.0
    for scale in (0.5, 3.0):
        x, y = (torch.tensor(np.where(mask, rng.normal(0, scale, (50, n)), -1e9), dtype=torch.float64) for _ in range(2))
        got = learner.bomb_parts(x, y, torch.as_tensor(bomb))
        whole, kl = torch.distributions.Categorical(logits=x).entropy(), distill_kl(y, x, 1.0)
        for i in range(50):
            p, q = (torch.softmax(z[i], -1).numpy() for z in (x, y))
            want = by_hand(p, q, mask, bomb)
            have = np.array([float(got[0][i]), float(got[1][i]), float(got[2][i]), float(kl[i] - got[2][i])])
            worst = max(worst, np.abs(have - want).max(), abs(want[0] + want[1] - float(whole[i])), abs(want[2] + want[3] - float(kl[i])))
    assert worst < 1e-9, worst
    return worst


def gradients():
    """The learner's own loss without the game's part of it (no advantage): its slope along the actor's bias, bomb by bomb and all together."""
    import torch
    from boss import device, learner

    n, slopes = device.ENVS * device.STEPS, {}
    for name, bomb in (("whole", None), ("alone", device.BOMB)):
        tr = device.make(torch.device("cpu"), 3, lambda row: None, bomb=bomb)
        tr.train(until_step=2 * n)  # the critic's steps
        adv, ret, _ = tr._rollout()
        with torch.no_grad():
            tr.policy.actors[0].bias += torch.linspace(-1.0, 1.0, 8)
        b = tr._batch(torch.zeros_like(adv), ret)
        b["tlogits"][0].copy_(torch.randn(b["tlogits"][0].shape, generator=torch.Generator().manual_seed(1)))
        for what, coef, pull in (("bonus", 1.0, 0.0), ("pull", 0.0, 0.5)):
            tr.cfg = __import__("dataclasses").replace(tr.cfg, ent_coef=coef)
            tr.teacher_weight = [pull]
            tr.optimizer.zero_grad()
            tr._loss({**b, "tvalid": [torch.ones(n, dtype=torch.bool)]}, torch.arange(n), None)[0].backward()
            slopes[name, what] = tr.policy.actors[0].bias.grad.clone()
        assert "act" not in vars(tr.policy)
        # The rest's part: the slope of the bonus and the pull computed from the split alone.
        if bomb is not None:
            logits = tr.policy(b["obs"], None, b["dones"], b["game"])[0].detach().requires_grad_()
            side, given = learner.sides(logits, tr.bomb)
            want_side, want_given = learner.sides(b["tlogits"][0], tr.bomb)
            share, want_share = side.exp().detach()[:, tr.bomb.long()], want_side.exp()[:, tr.bomb.long()]
            for what, loss in (("bonus", (share * given.exp() * given).sum(-1).mean()), ("pull", 0.5 * (want_share * want_given.exp() * (want_given - given)).sum(-1).mean())):
                slope = torch.autograd.grad(loss, logits, retain_graph=True)[0].sum(0)
                assert torch.allclose(slope, slopes["alone", what], atol=1e-6) and slope.abs().max() > 1e-3, (what, slope, slopes["alone", what])
    along = {k: float(g[torch.as_tensor(device.BOMB)].sum()) for k, g in slopes.items()}
    assert all(abs(along["alone", w]) < 1e-6 < 1e-3 < abs(along["whole", w]) for w in ("bonus", "pull")), along
    return along


def shift():
    import torch
    from boss import learner, model, settings, trainer

    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bomb_odds.json"), encoding="utf-8") as f:
        steps = json.load(f)
    shares = {}
    for agent, by in settings.BOMB_SHIFT.items():
        odds, n = np.array([int(k) / 10 for k in steps[agent]]), np.array(list(steps[agent].values()))
        press = lambda by: float((n / (1 + np.exp(-(odds + by)))).sum() / n.sum())  # noqa: B023, E731
        shares[agent] = press(0.0), press(by)
        assert 0.4 < shares[agent][0] < 0.6 and abs(shares[agent][1] - 0.05) < 0.001, shares
    torch.manual_seed(0)
    mask, bomb = tuple(a != 5 for a in range(8)), torch.arange(8) & 2 > 0
    policy = model.make_policy((48, 36, 1), mask, "toy")
    x = torch.randint(0, 255, (6, 4, 48, 36), dtype=torch.uint8)
    out = lambda: policy(x, None, torch.zeros(6), torch.zeros(6, dtype=torch.long))[0].detach().double()  # noqa: E731
    before = learner.sides(out(), bomb)
    trainer.press_less(policy, bomb, -3.0)
    after = learner.sides(out(), bomb)
    odds = lambda s: s[:, 1] - s[:, 0]  # noqa: E731
    use = [a for a in range(8) if mask[a]]
    assert torch.allclose(odds(after[0]) - odds(before[0]), torch.full((6,), -3.0, dtype=torch.float64), atol=1e-5) and torch.allclose(after[1][:, use], before[1][:, use], atol=1e-5)
    return shares


def run(smoke):
    worst, along, shares = parts(), gradients(), shift()
    return "100 policies within %.1g; along all bomb scores the bonus slopes by %.1g and the pull by %.1g, before the change by %.2g and %.2g; presses %s" % (
        worst, along["alone", "bonus"], along["alone", "pull"], along["whole", "bonus"], along["whole", "pull"], ", ".join("%.1f%% to %.2f%%" % (100 * a, 100 * b) for a, b in shares.values()))
