"""What check_spawn runs in the evaluator's real torch-free pool. Torch-free itself, so the
pool worker that unpickles it loads only what its initializer and __mp_main__ load."""

import os
import sys


def loaded(names):
    """(the given modules this process has loaded, OPENBLAS_NUM_THREADS, CUDA_VISIBLE_DEVICES)."""
    return sorted(n for n in names if n in sys.modules), os.environ.get("OPENBLAS_NUM_THREADS"), os.environ.get("CUDA_VISIBLE_DEVICES")


def priority():
    """This process's priority as psutil gives it (POSIX: the niceness; Windows: the class)."""
    import psutil

    return psutil.Process().nice()
