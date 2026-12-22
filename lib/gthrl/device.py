"""The training device: named by the caller, checked against what this machine has.

``"auto"`` is an explicit choice too: it queries the machine (CUDA, then MPS, then CPU) and
the resolved name is what a run records. A named device that isn't there is an error, never a
silent fall back to the CPU.
"""

from __future__ import annotations

import contextlib

import numpy as np
import torch

DEVICES = ("auto", "cuda", "mps", "cpu")


def available():
    """The devices this process can use, fastest first."""
    out = []
    if torch.cuda.is_available():
        out.append("cuda")
    if torch.backends.mps.is_available():
        out.append("mps")
    out.append("cpu")
    return out


def resolve(name):
    """The torch.device for ``name`` (one of DEVICES). Raises ValueError for an unknown name or
    a device this machine lacks."""
    if name not in DEVICES:
        raise ValueError("device must be one of %s, not %r" % (DEVICES, name))
    have = available()
    if name == "auto":
        name = have[0]
    if name not in have:
        raise ValueError("device %r isn't available here (available: %s)" % (name, have))
    return torch.device(name)


class Upload:
    """Copies numpy arrays to ``device``. On CUDA they go together, in one copy from pinned memory that the
    caller doesn't wait for: an ordinary copy waits until the GPU has done all that was started before it, and
    with another process's work on the GPU each wait can cost a time slice (README.md, "Acting"). There they
    land in the same GPU memory every time, so a recording can read them: what a call returns is overwritten by
    the next call's copy, in the GPU's order of work.

    `fill` is the CPU's part and `send` launches the copy; a call does both."""

    def __init__(self, device):
        self.device = torch.device(device)
        self.host, self.there, self.copied, self.layout = None, None, None, None

    def __call__(self, *arrays):
        out = self.fill(*arrays)
        self.send()
        return out

    def fill(self, *arrays):
        """Where ``arrays`` will be on the device once `send` is called."""
        if self.device.type != "cuda":
            return [torch.from_numpy(a.copy()).to(self.device) for a in arrays]
        if self.copied is not None:
            self.copied.synchronize()  # the last copy may still read what is written next
        key = tuple((a.shape, a.dtype) for a in arrays)
        if self.layout is None or self.layout[0] != key:
            self._lay_out(key)
        for a, mine in zip(arrays, self.layout[1]):
            mine[...] = a
        return self.layout[4]

    def send(self):
        if self.device.type != "cuda":
            return  # `fill` has copied them
        _, _, here, there, _ = self.layout
        there.copy_(here, non_blocking=True)
        self.copied.record()

    def _lay_out(self, key):
        """Where arrays of these shapes and types go, in memory that grows when they need more. Kept from call to
        call, with the views on both sides, rather than worked out again each step."""
        starts, size = [], 0
        for shape, dtype in key:
            starts.append(size)
            size += -(-int(np.prod(shape, dtype=np.int64)) * dtype.itemsize // 16) * 16  # any type can start there
        if self.host is None or len(self.host) < size:
            self.host = torch.empty(size, dtype=torch.uint8, pin_memory=True)
            self.there = torch.empty(size, dtype=torch.uint8, device=self.device)
            self.copied = torch.cuda.Event()
        bytes_ = self.host.numpy()
        into = [np.frombuffer(bytes_, dtype, int(np.prod(shape, dtype=np.int64)), at).reshape(shape) for (shape, dtype), at in zip(key, starts)]
        out = [self.there[at : at + x.nbytes].view(torch.from_numpy(x[:0].copy()).dtype).reshape(x.shape) for x, at in zip(into, starts)]
        self.layout = (key, into, self.host[:size], self.there[:size], out)


@contextlib.contextmanager
def conv_tf32(on):
    """For the block, whether convolutions may use TF32 on CUDA (README.md, "TF32"). torch's switch is the
    whole process's, so it is put back afterwards."""
    was = torch.backends.cudnn.allow_tf32
    torch.backends.cudnn.allow_tf32 = bool(on)
    try:
        yield
    finally:
        torch.backends.cudnn.allow_tf32 = was


def describe(device):
    """A dict for logs and results: the device and, on a GPU, its name."""
    device = torch.device(device)
    out = {"device": device.type, "torch": torch.__version__}
    if device.type == "cuda":
        out["gpu"] = torch.cuda.get_device_name(device)
    elif device.type == "mps":
        import platform

        out["gpu"] = "Apple %s (MPS)" % platform.machine()
    return out


def rng_state(device):
    """The device's own generator state, which gthrun.resume.rng_state leaves out on MPS (it
    saves the CPU's, numpy's, Python's and CUDA's). None on the CPU and CUDA, which gthrun
    covers."""
    if torch.device(device).type == "mps":
        return torch.mps.get_rng_state()
    return None


def set_rng_state(device, state):
    if state is not None and torch.device(device).type == "mps":
        torch.mps.set_rng_state(state.cpu())
