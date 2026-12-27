"""The moments' pictures on disk: one file of zstd blocks, memory-mapped, 4 pictures a moment, and their table (npz)."""

import os
import shutil

import numpy as np
import zstandard
from settings import DISK_CAP_GB, DISK_FREE_GB, H, HIDDEN, KB_A_MOMENT, PICTURES, W

GB = 1e9
SHAPE = (3 * PICTURES, H, W)


class DiskStop(RuntimeError):
    pass


def disk_check(folder, written, cap_gb=DISK_CAP_GB, free_gb=DISK_FREE_GB, free=lambda d: shutil.disk_usage(d).free):
    if written > cap_gb * GB:
        raise DiskStop("the pictures take %.2f GB, over the plan's %.1f: draw fewer moments (settings.FULL.draws)" % (written / GB, cap_gb))
    if free(folder) < free_gb * GB:
        raise DiskStop("%.2f GB free on the disk, under %.1f: free some, then --resume" % (free(folder) / GB, free_gb))


def room(folder, moments, check=disk_check, free=lambda d: shutil.disk_usage(d).free):
    """Stops before any work if the pictures to come wouldn't fit. Returns the GB expected."""
    need = moments * KB_A_MOMENT * 1e3
    check(folder, need, free=lambda d: free(d) - need)
    return need / GB


def hide(pictures):
    out = pictures.copy()
    for top, bottom, left, right in HIDDEN:
        out[:, top:bottom, left:right] = 0
    return out


class Writer:
    def __init__(self, path, check=disk_check):
        self.path, self.f, self.ends, self.z, self.check = path, open(path + ".tmp", "wb"), [0], zstandard.ZstdCompressor(level=9), check

    def add(self, pictures):
        """pictures: [4, H, W, 3] uint8, oldest first; kept as the agents get them, [12, H, W], but for `settings.HIDDEN`."""
        x = hide(pictures).transpose(0, 3, 1, 2).reshape(SHAPE)
        self.f.write(self.z.compress(np.ascontiguousarray(x).tobytes()))
        self.ends.append(self.f.tell())
        if len(self.ends) % 200 == 2:
            self.check(os.path.dirname(self.path) or ".", self.ends[-1])
        return len(self.ends) - 2

    def close(self):
        self.check(os.path.dirname(self.path) or ".", self.f.tell())
        self.f.close()
        os.replace(self.path + ".tmp", self.path)
        return np.array(self.ends, np.int64)


class Reader:
    def __init__(self, path, ends):
        self.data, self.ends, self.z = np.memmap(path, np.uint8, "r"), ends, zstandard.ZstdDecompressor()

    def batch(self, which):
        out = np.empty((len(which), *SHAPE), np.uint8)
        for k, i in enumerate(which):
            out[k] = np.frombuffer(self.z.decompress(self.data[self.ends[i] : self.ends[i + 1]].tobytes()), np.uint8).reshape(SHAPE)
        return out
