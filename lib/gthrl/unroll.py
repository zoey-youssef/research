"""The recurrent core's pass over a minibatch, launched once instead of step by step.

In the update the LSTM is stepped over the rollout's 128 steps (`gthrl.policy.unroll`), forward and then
backward, a few small kernels a step: the GPU waits while the threads launch them. On CUDA `Recorded`
records both passes as CUDA graphs and replays them: the same kernels, so the same bits (README.md,
"The core's update").

A recording writes its gradients to the same memory each time, and autograd would make that memory the
parameters' ``.grad``: a second backward without setting them to None would then add to what it had just
overwritten. So the parameters get copies.
"""

from __future__ import annotations

import contextlib

import torch
from torch import nn

from .acting import nothing_freed
from .policy import unroll


class _Unroll(nn.Module):
    def __init__(self, lstm):
        super().__init__()
        self.lstm = lstm

    def forward(self, hidden, h, c, done):
        # Without the last state: the update has no use for it, and it would take a gradient of zeros.
        return unroll(self.lstm, hidden, (h, c), done)[0]


class Recorded:
    """``policy``'s core for the update. ``with recorded.used(): policy.act(...)`` replays the recording
    for a pass with gradients, made when a shape is first seen."""

    def __init__(self, policy, device, *, record=True):
        self.policy = policy
        self.record = record and getattr(policy, "lstm", None) is not None and torch.device(device).type == "cuda"
        self.recordings, self.where, self.copying = {}, None, False

    @contextlib.contextmanager
    def used(self):
        if self.record:
            where = [p.data_ptr() for p in self.policy.lstm.parameters()]
            if where != self.where:  # a recording reads the weights where they were
                self.recordings, self.where = {}, where
            self.policy.core_in_update = self._run
        try:
            yield
        finally:
            if self.record:
                self.policy.core_in_update = None

    def _run(self, hidden, state, done):
        inputs = (hidden, state[0], state[1], done)
        key = tuple((x.shape, x.dtype, x.requires_grad) for x in inputs)
        if key not in self.recordings:
            if not self.copying:
                for p in self.policy.lstm.parameters():
                    p.register_hook(torch.clone)
                self.copying = True
            samples = tuple(x.detach().clone().requires_grad_(x.requires_grad) for x in inputs)
            with nothing_freed():
                self.recordings[key] = torch.cuda.make_graphed_callables(_Unroll(self.policy.lstm), samples)
        return self.recordings[key](*inputs), None
