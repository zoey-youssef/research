"""The entropy's two parts (`boss.learner.entropy_parts`)."""

import numpy as np

KIND = "reference"
WHAT = "the entropy of \"bomb or not\" and that of move and shot given it, against sums over the actions one by one, add up to the whole entropy, with some actions masked; pure chance over 18 moves and shots is 2.89 whatever the bomb does"


def by_hand(p, mask, bomb):
    out = np.zeros(2)
    for side in (False, True):
        at = [a for a in range(len(p)) if mask[a] and bomb[a] == side]
        whole = sum(p[a] for a in at)
        out[0] -= whole * np.log(whole)
        out[1] -= sum(p[a] * np.log(p[a] / whole) for a in at)
    return out


def run(smoke):
    import torch
    from boss import learner

    rng, n, worst = np.random.default_rng(0), 24, 0.0
    bomb, mask = np.arange(n) % 4 >= 2, np.arange(n) % 3 != 0
    for scale in (0.5, 3.0):
        x = torch.tensor(np.where(mask, rng.normal(0, scale, (50, n)), -1e9), dtype=torch.float64)
        got, whole = torch.stack(learner.entropy_parts(x, torch.as_tensor(bomb)), -1).numpy(), torch.distributions.Categorical(logits=x).entropy().numpy()
        want = np.stack([by_hand(torch.softmax(z, -1).numpy(), mask, bomb) for z in x])
        worst = max(worst, np.abs(got - want).max(), np.abs(want.sum(-1) - whole).max())
    assert worst < 1e-9, worst
    for shift in (-6.0, 0.0, 2.0):
        both = learner.entropy_parts(torch.tensor([[0.0] * 18 + [shift] * 18], dtype=torch.float64), torch.arange(36) >= 18)
        assert np.isclose(float(both[1][0]), np.log(18)), both
    return "100 policies, largest difference %.2g" % worst
