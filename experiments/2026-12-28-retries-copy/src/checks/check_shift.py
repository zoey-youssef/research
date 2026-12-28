"""The shifted pictures."""

import numpy as np
import torch
from retriescopy.train import shifted

KIND = "second way"
WHAT = "each picture stack is moved by its own rows and columns with the edge repeated, as padding and cutting does"


def run(smoke):
    rng = np.random.default_rng(0)
    x = rng.integers(0, 256, (40, 12, 20, 14), dtype=np.uint8)
    d = rng.integers(-4, 5, (40, 2))
    d[:4] = [(-4, -4), (4, 4), (0, 0), (-4, 4)]
    got = shifted(torch.from_numpy(x), d).numpy()
    padded = np.pad(x, ((0, 0), (0, 0), (4, 4), (4, 4)), mode="edge")
    want = np.stack([p[:, 4 + a : 24 + a, 4 + b : 18 + b] for p, (a, b) in zip(padded, d.tolist())])
    if not np.array_equal(got, want):
        raise AssertionError("the shift differs from padding and cutting")
    return "%d stacks equal" % len(x)
