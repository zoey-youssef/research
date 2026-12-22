"""Numbers in a game's work RAM: every byte, 16-bit word and 32-bit long, in a machine's byte orders."""

from dataclasses import dataclass

import numpy as np

ORDERS = {
    # The offsets of a number's bytes, the highest byte first. "-swap16" is a 68000's RAM kept as the host's 16-bit words.
    (1, ""): (0,),
    (2, "le"): (1, 0),
    (2, "be"): (0, 1),
    (4, "le"): (3, 2, 1, 0),
    (4, "be"): (0, 1, 2, 3),
    (4, "be-swap16"): (1, 0, 3, 2),
    (4, "le-swap16"): (2, 3, 0, 1),
}


@dataclass(frozen=True)
class View:
    """One way to read all of RAM: numbers of ``width`` bytes in ``order`` at every ``step`` bytes."""

    width: int
    order: str
    step: int

    @property
    def bytes_(self):
        return ORDERS[self.width, self.order]

    def count(self, size):
        return (size - self.width) // self.step + 1

    def all(self, mem):
        """Every number of this view in ``mem`` (uint8), signed when wider than a byte, so that 1 -> -1 is a fall."""
        n = self.count(len(mem))
        if self.width == 1:
            return mem[:: self.step][:n]
        out = np.zeros(n, np.uint16 if self.width == 2 else np.uint32)
        for i, o in enumerate(self.bytes_):
            out |= mem[o :: self.step][:n].astype(out.dtype) << (8 * (self.width - 1 - i))
        return out.view(np.int16 if self.width == 2 else np.int32)

    def read(self, mem, offset):
        v = 0
        for o in self.bytes_:
            v = v << 8 | int(mem[offset + o])
        return v

    def signed(self, mem, offset):
        """The number, read as signed when it is wider than a byte: a health that runs past 0 is negative, not huge."""
        v = self.read(mem, offset)
        return v - (1 << 8 * self.width) if self.width > 1 and v >> (8 * self.width - 1) else v

    def encode(self, value):
        """The bytes to write at the number's offset."""
        out = bytearray(self.width)
        for i, o in enumerate(self.bytes_):
            out[o] = value >> (8 * (self.width - 1 - i)) & 255
        return bytes(out)


@dataclass(frozen=True)
class Var:
    """A known variable of a game."""

    offset: int
    width: int = 1
    order: str = ""

    def read(self, mem):
        return View(self.width, self.order, 1).read(mem, self.offset)
