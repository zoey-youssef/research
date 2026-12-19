"""What the evaluator's workers run (`gthrl.evalpool`), named without importing torch, so that
the scheduler, which hands the tasks out, never loads it."""

from __future__ import annotations

import os

BELOW_NORMAL_NICE = 10


def init_random_worker():
    """For random play: no GPU and no torch, which commits about 1.4 GB a process on Windows."""
    os.environ["CUDA_VISIBLE_DEVICES"] = ""


def init_policy_worker(threads):
    """No GPU (CUDA reads this when it initialises), ``threads`` torch threads, and a priority
    below training's, so games take the CPU time the trainers leave."""
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    import psutil
    import torch

    torch.set_num_threads(int(threads))
    p = psutil.Process()
    if os.name == "nt":
        p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    elif p.nice() < BELOW_NORMAL_NICE:
        p.nice(BELOW_NORMAL_NICE)


def out_of_memory(e):
    """Whether a game's exception means that memory ran out (then a new worker tries it again)."""
    from gthrl.evalpool import torch_out_of_memory

    return torch_out_of_memory(e)


def policy_game(job):
    import jobs

    return jobs.play(job)


def random_game(job):
    import games

    return games.random_game(job["spec"], job["mask"], job["seed"])
