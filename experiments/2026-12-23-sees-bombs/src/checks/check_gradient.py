"""The maps' gradients against finite differences, and the shares of a box against direct sums."""

import looks
import nets
import numpy as np
import pictures as P
import torch

KIND = "gradient"
WHAT = "the bomb action's and the value's gradients agree with central differences in float64; a box's share equals the direct sum"


def run(smoke):
    p = nets.untrained(5).double()
    rng = np.random.default_rng(0)
    x = torch.from_numpy(rng.uniform(0, 255, (1, P.STACK, P.H, P.W)))
    p.encoder.trunk.register_forward_pre_hook(lambda m, a: a[0].double())
    p.encoder.forward = lambda y: p.encoder.head(p.encoder.trunk(y / 255.0))
    x.requires_grad_(True)
    worst = 0.0
    for f in (lambda y: nets.odds(nets.run(p, y)[0]).sum(), lambda y: nets.run(p, y)[1].sum()):
        (g,) = torch.autograd.grad(f(x), x)
        way = g / g.norm()
        with torch.no_grad():
            got = (f(x + 1e-3 * way) - f(x - 1e-3 * way)) / 2e-3
        worst = max(worst, abs(float(got / g.norm()) - 1))
    assert worst < 1e-3, worst
    m = rng.uniform(size=(3, P.H, P.W))
    share, others = looks.box_shares(m, P.ICONS)
    assert np.allclose(share, m[(slice(None), *P.ICONS)].sum((1, 2)) / m.sum((1, 2)))
    assert np.allclose(others[:, 0], m[:, :8, :22].sum((1, 2)) / m.sum((1, 2)))
    return "largest relative gap %.1g" % worst
