"""The sets of games on the play's clock (plan.md, "Time"): two processes, one game each at a time; the first three copies in their lanes, copies 4 and 5 only if their set would end in time; every game kept as
it ends, so a run that is interrupted goes on with the games that are missing. Torch-free but for the processes it begins."""

from __future__ import annotations

import multiprocessing
import os
import time

from boss import progress

from . import plan

BEGUN = "begun"


class Died(RuntimeError):
    """A game's process ended ``tries`` times without the game."""


def serve(conn):
    """A process: plays the games it is sent until it is sent None."""
    from . import game

    game.init()
    while True:
        job = conn.recv()
        if job is None:
            return
        try:
            conn.send(("done", game.play(job)))
        except Exception as e:  # noqa: BLE001: the other side raises it
            conn.send(("raised", "%s: %s" % (type(e).__name__, e)))


class Process:
    """One playing process. `ask` hands it a game, `poll` gives (how, what) once it has ended: "done" with its totals, "raised" with the error's words, or "died"."""

    def __init__(self):
        self.ctx, self.process = multiprocessing.get_context("spawn"), None

    def ask(self, job):
        if self.process is None or not self.process.is_alive():
            self.conn, there = self.ctx.Pipe()
            self.process = self.ctx.Process(target=serve, args=(there,), daemon=True)
            self.process.start()
            there.close()
        self.conn.send(job)

    def poll(self):
        try:
            if self.conn.poll():
                return self.conn.recv()
        except (EOFError, OSError):
            pass
        if not self.process.is_alive():
            self.process = None
            return "died", None
        return None

    def close(self):
        if self.process is not None and self.process.is_alive():
            self.process.terminate()
            self.process.join(10)
        self.process = None


class Clock:
    """The time in which games are played, over all restarts, kept in a file after every look."""

    def __init__(self, path, now=time.monotonic):
        self.path, self.now, self.last = path, now, None
        self.spent = progress.read_json(path)["spent_s"] if os.path.exists(path) else 0.0

    def tick(self, playing):
        """Counts the time since the last look if games were being played over it."""
        now = self.now()
        if self.last is not None and playing:
            self.spent += now - self.last
            progress.write_json(self.path, {"spent_s": self.spent})
        self.last = now


def at(folder, copy, seed=None, end="json"):
    return os.path.join(folder, copy.name, *(["%d.%s" % (seed, end)] if seed is not None else []))


def have(folder, copy, seeds):
    """{seed: totals} of the copy's games that are kept whole, and are this copy's."""
    out = {}
    for s in seeds:
        if os.path.exists(at(folder, copy, s)) and os.path.exists(at(folder, copy, s, "npz")):
            got = progress.read_json(at(folder, copy, s))
            if got["snapshot_id"] == copy.sha256:
                out[s] = got
    return out


def seconds_a_game(folder, copies, seeds, kind):
    """The mean time of the finished games of the copies of ``kind``, or None before the first."""
    took = [g["seconds"] for c in copies if c.kind == kind for g in have(folder, c, seeds).values()]
    return sum(took) / len(took) if took else None


def fits(spent, left, each, limit):
    """Whether a set with ``left`` games to play, at ``each`` seconds a game, would end before the limit. Unknown speed: not yet."""
    return each is not None and spent + left * each <= limit


def run(copies, playable, folder, job_of, scale, log, *, seeds, lanes=plan.LANES, extras=plan.EXTRAS, clock=None, make=Process, wait=time.sleep, beat=lambda: None):
    """Plays what the clock allows. ``copies``: `plan.Copy`s; ``playable``: the names of those that passed their load check; ``job_of(copy, seed)``: `game.play`'s job. Returns
    {name: {"games": finished, "whole": all of them, "begun"}} and the clock's seconds."""
    clock = clock or Clock(os.path.join(folder, "clock.json"))
    mine = [[copies[i] for i in lane if copies[i].name in playable] for lane in lanes]
    later = [copies[i] for i in extras if copies[i].name in playable]
    done = {c.name: have(folder, c, seeds) for c in copies}
    whole = lambda c: len(done[c.name]) == len(seeds)  # noqa: E731
    begun = lambda c: os.path.exists(os.path.join(folder, c.name, BEGUN))  # noqa: E731
    taken, tries = {}, {}
    workers, busy = [make() for _ in lanes], [None] * len(lanes)

    def next_of(k):
        """The copy lane ``k`` plays next: its own first, then an extra that nobody plays, has been begun or fits."""
        for c in mine[k]:
            if not whole(c):
                return c
        for c in later:
            if whole(c) or taken.get(c.name, k) != k:
                continue
            each = seconds_a_game(folder, copies, seeds, c.kind)
            if begun(c) or fits(clock.spent, len(seeds) - len(done[c.name]), each, scale.limit_s):
                return c
            return None  # copy 5 never before copy 4
        return None

    try:
        while True:
            clock.tick(any(b is not None for b in busy))
            if clock.spent >= scale.limit_s:
                log("the clock is at %d minutes: the play ends" % (scale.limit_s // 60))
                break
            for k, w in enumerate(workers):
                if busy[k] is not None:
                    got = w.poll()
                    if got is None:
                        continue
                    c, s = busy[k]
                    busy[k] = None
                    if got[0] == "done":
                        progress.write_json(at(folder, c, s), got[1])
                        done[c.name][s] = got[1]
                        if whole(c):
                            log("%s: all %d games played, at %.1f minutes of play" % (c.name, len(seeds), clock.spent / 60))
                    elif got[0] == "raised":
                        raise RuntimeError("%s, start %d: %s" % (c.name, s, got[1]))
                    else:
                        tries[c.name, s] = tries.get((c.name, s), 0) + 1
                        log("%s, start %d: its process died (%d of %d)" % (c.name, s, tries[c.name, s], scale.tries))
                        if tries[c.name, s] >= scale.tries:
                            raise Died("%s, start %d: its process died %d times" % (c.name, s, scale.tries))
                if busy[k] is None:
                    c = next_of(k)
                    if c is not None:
                        if not begun(c):
                            os.makedirs(os.path.join(folder, c.name), exist_ok=True)
                            progress.write_text(os.path.join(folder, c.name, BEGUN), "")
                            log("%s: its set begins, at %.1f minutes of play" % (c.name, clock.spent / 60))
                        taken[c.name] = k
                        s = next(s for s in seeds if s not in done[c.name])
                        w.ask(job_of(c, s))
                        busy[k] = (c, s)
            if all(b is None for b in busy):
                break  # nothing is played and nothing more fits
            wait(scale.tick_s)
            beat()
    finally:
        for w in workers:
            w.close()
    return {c.name: {"games": len(done[c.name]), "whole": whole(c), "begun": begun(c)} for c in copies}, clock.spent
