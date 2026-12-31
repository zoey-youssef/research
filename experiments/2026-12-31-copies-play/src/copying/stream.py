"""The teachers' games played back from their buttons: the pictures before each decision, a random part of them mixed in shared memory. Torch-free: the playing processes import it, one emulator each."""

from __future__ import annotations

import hashlib
import multiprocessing
import os
from multiprocessing import shared_memory
from queue import Empty

import numpy as np

from boss import env, settings

from . import plan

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
    """Plays the games of ``seeds`` back again and again, in an order by chance, and puts the pictures of one in ``keep`` of the decisions into places from ``free``. Which ones, and their order, depend on ``seed``
    alone. It leaves when it is told to, and when the process that began it is gone, however that one ended."""
    parent = os.getppid()
    over = lambda: stop.is_set() or os.getppid() != parent  # noqa: E731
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
                    if slot is None:  # `Pool.close`
                        return
                    pictures[slot] = x
                    ready.put((slot, s, k))
    finally:
        e.close()
        del pictures
        memory.close()


class Pool:
    """One game's pictures: a playing process fills the ``scale.slots`` places, and `draw` hands out batches. A picture goes after ``uses`` batches, and its place is free again. A batch is drawn only when
    every place is full, so the batches depend on ``seed`` alone, never on how fast the pictures come."""

    def __init__(self, ctx, spec, folder, seeds, scale, seed):
        self.scale, self.have, self.uses, self.silent = scale, [], {}, 0
        self.rng = np.random.default_rng([*seed, 1])
        self.memory = shared_memory.SharedMemory(create=True, size=scale.slots * int(np.prod(shape(spec))))
        self.pictures = np.ndarray((scale.slots, *shape(spec)), np.uint8, self.memory.buf)
        self.free, self.ready, self.stop = ctx.Queue(), ctx.Queue(), ctx.Event()
        for k in range(scale.slots):
            self.free.put(k)
        self.process = ctx.Process(target=worker, args=(spec, folder, seeds, scale.slots, self.memory.name, self.free, self.ready, self.stop, [*seed, 2], scale.keep), daemon=True)
        self.process.start()

    def fill(self, asked=lambda: None):
        """Waits until every place is full. ``asked`` is called while it waits, and may raise."""
        while len(self.have) < self.scale.slots:
            try:
                slot, s, k = self.ready.get(timeout=1.0)
            except Empty:
                asked()
                if not self.process.is_alive():
                    raise Broken("the process that plays the games back has died (exit code %s)" % self.process.exitcode) from None
                self.silent += 1
                if self.silent > GONE_S:
                    raise Broken("no picture for %d s" % GONE_S) from None
                continue
            self.have.append((slot, s, k))
            self.uses[slot] = self.silent = 0

    def draw(self, asked=lambda: None):
        """([(seed, decision)] of a batch, their places). The pictures are `pictures` at those places until `give_back`."""
        self.fill(asked)
        rows = [self.have[i] for i in self.rng.choice(len(self.have), self.scale.batch, replace=False)]
        return [(s, k) for _, s, k in rows], [slot for slot, _, _ in rows]

    def give_back(self, slots):
        """Counts a batch's use, and frees the places that are used up."""
        gone = []
        for slot in slots:
            self.uses[slot] += 1
            if self.uses[slot] == self.scale.uses:
                gone.append(slot)
        left = set(gone)
        self.have = [h for h in self.have if h[0] not in left]
        for slot in gone:
            self.free.put(slot)

    def close(self):
        if self.process.is_alive():  # one that was killed may have held the event's lock, and `set` would wait for it for ever
            self.stop.set()
            self.free.put(None)  # it may be waiting for a place
            self.process.join(5)
        if self.process.is_alive():
            self.process.terminate()
            self.process.join(5)
        self.pictures = None
        self.memory.close()
        self.memory.unlink()


class Pictures:
    """The batches of one start, of every game of ``specs`` ({game: its `boss.env.Spec`}). All of it follows from the start's number, the game and the segment (`plan.Scale.segment` updates), so another network can be given the same batches
    at any time, and a stopped run goes on with the ones that it would have had."""

    def __init__(self, specs, folders, seeds, scale, start):
        self.specs, self.folders, self.seeds, self.scale, self.start = specs, folders, seeds, scale, start
        self.ctx, self.pools, self.at = multiprocessing.get_context("spawn"), {}, 0
        self.order = dict.fromkeys(specs, "")
        """{game: a fingerprint of the decisions handed out so far, in their order}."""

    def seek(self, done, order, asked=lambda: None):
        """Goes to where ``done`` updates have had their batches. ``order``: {game: the fingerprint}, at the beginning of that segment and there."""
        self.close()
        segment, more = divmod(done, self.scale.segment)
        self.order = dict(order["segment"])
        self.at = segment * self.scale.segment
        self.begun = dict(self.order)
        for _ in range(more):
            self.give_back(self.draw(asked))
        if self.order != order["now"]:
            raise Broken("after %d updates the pictures aren't those of before" % done)

    @property
    def where(self):
        """What `seek` needs to come back here."""
        fresh = self.at % self.scale.segment == 0
        return {"now": dict(self.order), "segment": dict(self.order if fresh else self.begun)}

    def draw(self, asked=lambda: None):
        """{game: ([(seed, decision)], places)} of the next update."""
        if self.at % self.scale.segment == 0:
            self.close()
            self.begun = dict(self.order)
            for g, spec in self.specs.items():
                self.pools[g] = Pool(self.ctx, spec, self.folders[g], self.seeds, self.scale, [self.start, plan.number(g), self.at // self.scale.segment])
        out = {g: pool.draw(asked) for g, pool in self.pools.items()}
        for g in out:  # only now: ``asked`` may have raised
            self.order[g] = hashlib.sha256(self.order[g].encode() + np.asarray(out[g][0], np.int64).tobytes()).hexdigest()
        self.at += 1
        return out

    def pictures(self, drawn, game):
        """A copy of the pictures of ``game``, [n, H, W, C]."""
        return self.pools[game].pictures[drawn[game][1]]

    def give_back(self, drawn):
        for g, (_, slots) in drawn.items():
            self.pools[g].give_back(slots)

    def close(self):
        for p in self.pools.values():
            p.close()
        self.pools = {}
