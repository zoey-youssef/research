"""An encoder's pictures less a fixed mean picture, over one spread (README.md, "Centred pictures").

    encoder.centre = Centre(channels, (height, width))
    encoder.centre.measure(pictures)        # uint8 [N, C, H, W] of random play, before any training

An encoder without one (``centre`` is None, as it is made) divides by 255 and no more.
"""

from __future__ import annotations

import torch
from torch import nn


class Centre(nn.Module):
    """``(x / 255 - mean) / spread`` for uint8 frames [B, in_channels, H, W]. ``mean`` [C, H, W] has a number for each
    pixel of the stack and ``spread`` is one number for all. Both are buffers: no gradient reaches them, and they are in
    the policy's state, so checkpoints, snapshots and copies carry them. `measure` or a loaded state sets them; until
    then a pass raises."""

    def __init__(self, in_channels, obs_hw):
        super().__init__()
        self.register_buffer("mean", torch.zeros(in_channels, *obs_hw))
        self.register_buffer("spread", torch.zeros(()))
        self.ready = False  # on a GPU, looking at ``spread`` in every pass would wait for the device

    @torch.no_grad()
    def measure(self, pictures):
        """Sets ``mean`` and ``spread`` (the root of the mean squared distance from ``mean``, over all pixels) from uint8
        ``pictures`` [N, C, H, W], worked out on the CPU in fp64, so every device gets the same numbers."""
        if pictures.dtype != torch.uint8 or pictures.dim() != 4 or pictures.shape[1:] != self.mean.shape or len(pictures) < 2:
            raise ValueError("pictures must be uint8 [N, %d, %d, %d] with N at least 2, not %s %s" % (*self.mean.shape, pictures.dtype, list(pictures.shape)))
        if bool((pictures == pictures[0]).all()):  # by the spread it wouldn't show: rounding in the mean leaves about 1e-16
            raise ValueError("the %d pictures are all the same: they have no spread to divide by" % len(pictures))
        x = pictures.to("cpu").double() / 255.0
        mean = x.mean(0)
        self.mean.copy_(mean)
        self.spread.copy_((x - mean).square().mean().sqrt())
        self.ready = True

    def _load_from_state_dict(self, *args, **kw):
        super()._load_from_state_dict(*args, **kw)
        self.ready = bool(self.spread > 0)

    def forward(self, x):
        if not self.ready:
            raise RuntimeError("the pictures' mean isn't measured: call `measure`, or load a state that has it")
        return (x.float() / 255.0 - self.mean) / self.spread


def scaled(x, centre):
    """uint8 frames as an encoder's first layer takes them: over 255, or through ``centre``."""
    return x.float() / 255.0 if centre is None else centre(x)
