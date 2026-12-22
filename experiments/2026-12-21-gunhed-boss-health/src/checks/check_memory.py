import struct

import numpy as np

from bosshealth.memory import ORDERS, View

KIND = "table"
WHAT = "every number format reads and writes what Python's struct does, including a 68000's RAM kept as the host's words"
FORMATS = {(1, ""): "B", (2, "le"): "<h", (2, "be"): ">h", (4, "le"): "<i", (4, "be"): ">i", (4, "be-swap16"): ">i", (4, "le-swap16"): "<i"}


def swapped(b):
    return bytes(b[i ^ 1] for i in range(len(b)))


def run(smoke):
    if set(FORMATS) != set(ORDERS):
        raise AssertionError("a format without a test")
    mem = bytes((i * 73 + 41) % 256 for i in range(64))
    n = 0
    for (width, order), fmt in FORMATS.items():
        source = swapped(mem) if order.endswith("swap16") else mem
        v = View(width, order, width)
        a = np.frombuffer(mem, np.uint8)
        want = [struct.unpack_from(fmt, source, o)[0] for o in range(0, 64, width)]
        if v.all(a).tolist() != want or [v.signed(a, o) for o in range(0, 64, width)] != want:
            raise AssertionError("%d bytes, %s: reads %s, not %s" % (width, order, v.all(a).tolist()[:4], want[:4]))
        for o, x in zip(range(0, 64, width), want):
            if v.encode(x & (1 << 8 * width) - 1) != mem[o : o + width]:
                raise AssertionError("%d bytes, %s: writes other bytes than it reads" % (width, order))
            n += 1
    return "%d numbers in %d formats" % (n, len(FORMATS))
