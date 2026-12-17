"""The training device: named by the caller, checked against what this machine has.

``"auto"`` is an explicit choice too: it queries the machine (CUDA, then MPS, then CPU) and
the resolved name is what a run records. A named device that isn't there is an error, never a
silent fall back to the CPU.
"""

from __future__ import annotations

import contextlib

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
