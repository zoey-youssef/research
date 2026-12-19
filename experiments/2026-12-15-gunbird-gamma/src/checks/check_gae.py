"""Advantages and returns at every arm's gamma, lambda and rollout."""

KIND = "reference"
WHAT = "gthrl.ppo.gae against a sum worked out term by term (every later step's discounted error, cut at the end of an episode and of the rollout), for each arm's gamma and lambda at 128 and 512 steps; a sum with the lambdas swapped fails"


def by_hand(r, v, d, last_v, last_d, gamma, lam):
    """Advantage of each step of one environment, straight from the definition."""
    n, vs, ds = len(r), [*v, last_v], [*d, last_d]
    delta = [r[t] + gamma * vs[t + 1] * (1 - ds[t + 1]) - vs[t] for t in range(n)]
    out = []
    for t in range(n):
        total, k = 0.0, t
        while True:
            total += (gamma * lam) ** (k - t) * delta[k]
            k += 1
            if k == n or ds[k]:
                break
        out.append(total)
    return out


def run(smoke):
    import torch
    from gthrl.ppo import gae

    import settings

    g, worst = torch.Generator().manual_seed(0), 0.0
    cases = sorted({(a["gamma"], a["gae_lambda"]) for a in settings.ARMS.values()})
    for steps in (128, 512):
        r, v = torch.randint(-1, 3, (steps, 3), generator=g).double(), torch.randn(steps, 3, generator=g, dtype=torch.float64) * 5
        d = (torch.rand(steps, 3, generator=g) < 0.01).double()
        last_v, last_d = torch.randn(3, generator=g, dtype=torch.float64), torch.tensor([0.0, 1.0, 0.0], dtype=torch.float64)
        for gamma, lam in cases:
            adv, ret = gae(r, v, d, last_v, last_d, gamma, lam)
            hand = lambda lam: torch.tensor([by_hand(r[:, e].tolist(), v[:, e].tolist(), d[:, e].tolist(), float(last_v[e]), float(last_d[e]), gamma, lam) for e in range(3)], dtype=torch.float64).T  # noqa: E731, B023
            want = hand(lam)
            worst = max(worst, float((adv - want).abs().max()), float((ret - want - v).abs().max()))
            assert worst < 1e-9, (steps, gamma, lam, worst)
            assert float((adv - hand(0.95 if lam == 0.99 else 0.99)).abs().max()) > 0.1, "another lambda wasn't found"
    return "%d settings at 2 lengths, largest difference %.1e" % (len(cases), worst)
