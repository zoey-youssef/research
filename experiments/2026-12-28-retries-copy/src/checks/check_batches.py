"""What a training learns from must not depend on how fast the playback was."""

import time
from multiprocessing import shared_memory
from queue import Empty

import numpy as np
from retriescopy import stream, train

KIND = "second way"
WHAT = "the same batches in the same order from a fast playback with a slow training and from a slow playback with a fast one, each picture with its own decision; the playback is made up, the stock is the training's"
BATCHES = 60


def numbered(pause, slots, memory, free, ready, stop):
    """Stands in for `stream.worker`: picture ``k`` holds the number ``k``."""
    m = shared_memory.SharedMemory(name=memory)
    buf = np.ndarray((slots, *stream.SHAPE), np.uint8, m.buf)
    k = 0
    while not stop.is_set():
        try:
            slot = free.get(timeout=0.1)
        except Empty:
            continue
        time.sleep(pause)
        buf[slot] = 0
        buf[slot].reshape(-1)[:4] = np.frombuffer(np.uint32(k).tobytes(), np.uint8)
        ready.put((slot, k % 7, k))
        k += 1
    del buf
    m.close()


def slow_playback(places, work, game, side, round_, seeds, slots, memory, free, ready, stop, seed, keep):
    numbered(0.004, slots, memory, free, ready, stop)


def fast_playback(places, work, game, side, round_, seeds, slots, memory, free, ready, stop, seed, keep):
    numbered(0.0, slots, memory, free, ready, stop)


def drawn(playback, pause):
    """The decisions of `BATCHES` batches, with ``pause`` seconds of training after each."""
    before, stream.worker = stream.worker, playback
    try:
        pool = train.Pool(None, None, None, "retry", 1, None, train.SMALL, 5)
    finally:
        stream.worker = before
    out = []
    try:
        for _ in range(BATCHES):
            x, who = pool.batch()
            seen = [int(np.frombuffer(p.reshape(-1)[:4].tobytes(), np.uint32)[0]) for p in x]
            if seen != [k for _, k in who]:
                raise AssertionError("pictures %s stand beside the decisions %s" % (seen, who))
            out.append(who)
            time.sleep(pause)
    finally:
        pool.close()
    return out


def run(smoke):
    a, b = drawn(fast_playback, 0.02), drawn(slow_playback, 0.0)
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            raise AssertionError("batch %d depends on the playback's speed: %s, %s" % (i, x, y))
    return "%d batches of %d equal" % (len(a), len(a[0]))
