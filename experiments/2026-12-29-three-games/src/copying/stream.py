"""The teachers' games played back from their buttons: the pictures before each decision, a random part of them mixed in shared memory. Torch-free: the playing processes import it, one emulator each."""

from __future__ import annotations

import multiprocessing
import os
from multiprocessing import shared_memory
from queue import Empty

import numpy as np

from boss import env, settings

GONE_S = 120.0
"""How long the training waits for a picture before it gives up."""


class Plain(env.Pieces):
    """The training's pictures, with nothing read or paid."""

    def look(self):
        return 0, 0

    def begin(self, row, word):
        pass

    def counted(self, row, word, frames):
        pass


def make(spec):
    return Plain(env.base(spec), spec.about, settings.ARMS["four"])


def shape(spec):
    """[H, W, C] of what the network sees: `settings.PICTURES` pictures, oldest first."""
    return (*spec.settings["obs_size"], settings.PICTURES * (1 if spec.settings["grayscale"] else 3))


class Broken(RuntimeError):
    """A played-back game isn't the stored one."""


def playback(e, path, seed):
    """Yields (the decision's number, what the network saw before it). The game must end exactly at the last stored decision."""
    with np.load(path) as z:
        decisions = z["decisions"].tolist()
    now, _ = e.reset(seed=int(seed))
    before = now  # `gthrl.evaluate.FrameStack` begins with the first pictures twice
    for k, action in enumerate(decisions):
        yield k, np.concatenate([before, now], axis=-1)
        before = now
        now, _, over, cut, _ = e.step(int(action))
        if (over or cut) != (k == len(decisions) - 1):
            raise Broken("%s ends at decision %d of %d" % (path, k + 1, len(decisions)))


def aside(spec, folder, picks, out):
    """The pictures of ``picks`` ({seed: its decisions, sorted}) in the file ``out``, a .npy that is mapped and not read whole. Returns [(seed, decision)], its rows."""
    rows = [(s, k) for s in sorted(picks) for k in picks[s]]
    kept = np.lib.format.open_memmap(out + ".part", mode="w+", dtype=np.uint8, shape=(len(rows), *shape(spec)))
    e, at = make(spec), 0
    try:
        for s in sorted(picks):
            want = set(picks[s])
            for k, x in playback(e, os.path.join(folder, "%d.npz" % s), s):
                if k in want:
                    kept[at] = x
                    at += 1
    finally:
        e.close()
    if at != len(rows):
        raise Broken("%d of %d pictures found" % (at, len(rows)))
    kept.flush()
    del kept
    os.replace(out + ".part", out)
    return rows


def worker(spec, folder, seeds, slots, name, free, ready, stop, seed, keep):
    """Plays the games of ``seeds`` back again and again, in random order, and puts the pictures of one in ``keep`` of the decisions into places from ``free``. It leaves when it is told to, and when the process that began it is gone, however that one ended."""
    parent = multiprocessing.parent_process()  # not os.getppid(): on Windows that stays the same after the parent's death
    over = lambda: stop.is_set() or not parent.is_alive()  # noqa: E731
    memory = shared_memory.SharedMemory(name=name)
    pictures = np.ndarray((slots, *shape(spec)), np.uint8, memory.buf)
    e, rng = make(spec), np.random.default_rng(seed)
    try:
        while True:
            for s in rng.permutation(seeds).tolist():
                for k, x in playback(e, os.path.join(folder, "%d.npz" % s), s):
                    if over():
                        return
                    if rng.integers(keep):
                        continue
                    while True:
                        if over():
                            return
                        try:
                            slot = free.get(timeout=1)
                            break
                        except Empty:
                            pass
                    pictures[slot] = x
                    ready.put((slot, s, k))
    finally:
        e.close()
        del pictures
        memory.close()


class Pool:
    """One game's pictures: a playing process fills ``slots`` places, and `draw` hands out batches. A picture goes after ``uses`` batches, and its place is free again."""

    def __init__(self, ctx, spec, folder, seeds, scale, seed):
        self.scale, self.played, self.have, self.uses, self.silent = scale, 0, [], {}, 0
        self.rng = np.random.default_rng([seed, 1])
        self.memory = shared_memory.SharedMemory(create=True, size=scale.slots * int(np.prod(shape(spec))))
        self.pictures = np.ndarray((scale.slots, *shape(spec)), np.uint8, self.memory.buf)
        self.free, self.ready, self.stop = ctx.Queue(), ctx.Queue(), ctx.Event()
        for k in range(scale.slots):
            self.free.put(k)
        self.process = ctx.Process(target=worker, args=(spec, folder, seeds, scale.slots, self.memory.name, self.free, self.ready, self.stop, [seed, 2], scale.keep), daemon=True)
        self.process.start()

    def fill(self, least):
        """Takes in what is ready, and waits until ``least`` pictures are there."""
        while True:
            try:
                slot, s, k = self.ready.get(timeout=1.0) if len(self.have) < least else self.ready.get_nowait()
                self.have.append((slot, s, k))
                self.uses[slot] = 0
                self.played += 1
                self.silent = 0
            except Empty:
                if len(self.have) >= least:
                    return
                if not self.process.is_alive():
                    raise Broken("the process that plays the games back has died (exit code %s)" % self.process.exitcode) from None
                self.silent += 1
                if self.silent > GONE_S:
                    raise Broken("no picture for %d s" % GONE_S) from None

    def draw(self):
        """(a copy of a batch's pictures, [(seed, decision)], their places for `give_back`)."""
        self.fill(self.scale.slots // 2)
        rows = [self.have[i] for i in self.rng.choice(len(self.have), self.scale.batch, replace=False)]
        slots = [slot for slot, _, _ in rows]
        return self.pictures[slots], [(s, k) for _, s, k in rows], slots

    def give_back(self, slots):
        """Counts a batch's use, and frees the places that are used up."""
        gone = set()
        for slot in slots:
            self.uses[slot] += 1
            if self.uses[slot] == self.scale.uses:
                gone.add(slot)
        self.have = [h for h in self.have if h[0] not in gone]
        for slot in gone:
            self.free.put(slot)

    def close(self):
        self.stop.set()
        self.process.join(5)
        if self.process.is_alive():
            self.process.terminate()
            self.process.join(5)
        self.pictures = None
        self.memory.close()
        self.memory.unlink()
