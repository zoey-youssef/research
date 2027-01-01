"""What the test games' workers run (`gthrl.evalpool`), named without importing torch. From 2026-12-24-long-run."""

from __future__ import annotations

import os

BELOW_NORMAL_NICE = 10


def init_worker(threads):
    """No GPU, ``threads`` torch threads, and a low priority: people use this machine."""
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    import psutil
    import torch

    torch.set_num_threads(int(threads))
    p = psutil.Process()
    if os.name != "nt" and p.nice() < BELOW_NORMAL_NICE:
        p.nice(BELOW_NORMAL_NICE)


def out_of_memory(e):
    from gthrl.evalpool import torch_out_of_memory

    return torch_out_of_memory(e)


def film(job):
    from . import film as F

    return F.make(job)


def game(job):
    from . import play

    return play.play(job)
