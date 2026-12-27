"""The networks: sizes, what they are given, and c's positions."""

import inspect

import nets
import numpy as np
import torch
from settings import COLS, NETS, ROWS

KIND = "properties"
WHAT = "a+ and b are of one size; a network takes pictures only; b starts as a; c's attention sees only offsets from the ship it finds itself; every part of a network learns"


def run(smoke):
    size = {k: nets.size(nets.make(k, 0)) for k in NETS}
    assert abs(size["a+"] / size["b"] - 1) < 0.01 and abs(size["a+place"] / size["c"] - 1) < 0.01 and size["b"] / size["a"] < 1.05, size
    x = torch.from_numpy(np.random.default_rng(0).integers(0, 256, (2, 12, 160, 112), dtype=np.uint8))
    for k in NETS:
        n = nets.make(k, 0).eval()
        assert list(inspect.signature(n.forward).parameters) == ["pictures"]
        y, place = n(x)
        assert y.shape == (2, 2) and (place is None) == (k in ("a", "a+", "b"))
        if k in ("b", "b+place", "c"):
            with torch.no_grad():
                n.attention.back.weight.normal_(0, 0.1)  # zero at the start, which stops the gradient behind it for one update
        y, place = n(x)
        (y.square().sum() + (place.square().sum() if place is not None else 0)).backward()
        assert all(p.grad is not None and p.grad.abs().sum() > 0 for p in n.parameters()), k
    with torch.no_grad():
        a, b = nets.make("a", 3), nets.make("b", 3)
        b.head.load_state_dict(a.head.state_dict())
        b.labels.load_state_dict(a.labels.state_dict())
        assert torch.equal(a(x)[0], b(x)[0])
        # A patch and the ship moved together: the patch gets nearly the same from the attention (not exactly, since other empty cells come into the grid). Moved without the ship, it doesn't.
        t = nets.Attention(True).eval()
        t.back.weight.normal_()
        g = torch.zeros(1, 32, ROWS, COLS)
        g[:, :, 4:8, 3:7] = torch.randn(32, 4, 4)
        ship = torch.tensor([[6.0, 5.0]])
        moved, by = torch.roll(g, (3, 2), (2, 3)), torch.tensor([3.0, 2.0])
        was = t(g, ship)[:, :, 4:8, 3:7]
        along, alone = (float((t(moved, s)[:, :, 7:11, 5:9] - was).square().mean().sqrt()) for s in (ship + by, ship))
        assert along < alone / 3, (along, alone)
    return "parameters " + ", ".join("%s %d" % x for x in size.items()) + "; a patch moved with the ship changes by %.3f, without it by %.3f" % (along, alone)
