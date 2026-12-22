"""Finished work on disk, an item a file, so that a stopped run resumes; and the limits checked after each item."""

import io
import json
import os
import shutil
import time

import numpy as np
import zstandard


class LimitReached(RuntimeError):
    pass


class Limits:
    """Stops the run, with the finished items kept, when memory, disk or time runs past what plan.md allows.
    ``peak_bytes()`` is the process's peak memory (`gthrun.memguard.peak_private_bytes`)."""

    def __init__(self, folder, *, ram_gb, min_free_gb, start_free_gb, minutes, peak_bytes, spent_s=0.0):
        self.folder, self.ram_gb, self.min_free_gb, self.minutes = folder, ram_gb, min_free_gb, minutes
        self._peak = peak_bytes
        self._t0 = time.monotonic() - spent_s
        if self.free_gb() < start_free_gb:
            raise LimitReached("only %.1f GB free, and the run starts with %.1f or more" % (self.free_gb(), start_free_gb))

    def free_gb(self):
        return shutil.disk_usage(self.folder).free / 1e9

    def peak_gb(self):
        return self._peak() / 1e9

    def check(self):
        if self.peak_gb() > self.ram_gb:
            raise LimitReached("peak memory %.2f GB is over the cap of %.2f" % (self.peak_gb(), self.ram_gb))
        if self.free_gb() < self.min_free_gb:
            raise LimitReached("only %.1f GB of disk is left" % self.free_gb())
        if time.monotonic() - self._t0 > 60 * self.minutes:
            raise LimitReached("the run took %d minutes, twice its budget: stop and report" % self.minutes)


class Store:
    def __init__(self, folder, limits=None, beat=None, stop_after=None):
        self.folder, self.limits, self.beat, self.stop_after = folder, limits, beat, stop_after
        self.made = 0
        os.makedirs(folder, exist_ok=True)

    def _item(self, key, ext, make, dump, load):
        path = os.path.join(self.folder, key + ext)
        if not os.path.exists(path):
            if self.stop_after is not None and self.made >= self.stop_after:
                raise InterruptedError("stopped on purpose after %d items" % self.made)
            data = dump(make())
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path + ".tmp", "wb") as f:
                f.write(data)
            os.replace(path + ".tmp", path)
            self.made += 1
            if self.beat:
                self.beat()
            if self.limits:
                self.limits.check()
        with open(path, "rb") as f:  # what a resume would read, also on the first pass
            return load(f.read())

    def json(self, key, make):
        return self._item(key, ".json", make, lambda v: json.dumps(v, sort_keys=True).encode(), json.loads)

    def arrays(self, key, make):
        def dump(v):
            b = io.BytesIO()
            np.savez_compressed(b, **v)
            return b.getvalue()

        def load(b):
            with np.load(io.BytesIO(b)) as z:
                return {k: z[k] for k in z.files}

        return self._item(key, ".npz", make, dump, load)

    def has_state(self, key):
        return os.path.exists(os.path.join(self.folder, "states", key + ".state.zst"))

    def state(self, key, make=None):
        """A savestate. Without ``make`` it must be there."""
        if make is None:

            def make():
                raise KeyError(key)

        return self._item("states/" + key, ".state.zst", make, zstandard.ZstdCompressor(level=3).compress, zstandard.ZstdDecompressor().decompress)
