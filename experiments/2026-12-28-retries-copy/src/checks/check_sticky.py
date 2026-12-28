"""The copied random numbers and the sticky rule."""

from retriescopy.emulator import Split, Sticky

KIND = "known values"
WHAT = "the copied SplitMix64 gives its published first numbers for seed 1234567, and a quarter of the frames keep the buttons of the frame before"
KNOWN = (6457827717110365317, 3203168211198807973, 9817491932198370423, 4593380528125082431, 16408922859458223821)


def run(smoke):
    s = Split(1234567)
    got = tuple(s.u64() for _ in KNOWN)
    if got != KNOWN:
        raise AssertionError("SplitMix64 gives %s" % (got,))
    n, kept, sticky, last = 200_000, 0, Sticky(Split(5)), 0
    for want in range(1, n + 1):  # another button every frame
        (b,) = sticky.frames(want, 1)
        if b not in (want, last):
            raise AssertionError("neither the old buttons nor the new ones")
        kept += b == last
        last = b
    if abs(kept / n - 0.25) > 0.005:
        raise AssertionError("%.4f of the frames kept the buttons" % (kept / n))
    return "%d numbers equal, share kept %.4f of %d frames" % (len(KNOWN), kept / n, n)
