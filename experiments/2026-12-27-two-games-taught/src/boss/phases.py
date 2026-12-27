"""The time of each game's gradient on the card, apart, inside the update's own phase (plan.md, "What is measured"). `gthrl.timing`'s phases don't nest and their sum is the time that the card was busy, so
these go beside them: a line of times.jsonl has "update_parts", {"game 0", "game 1", "step": seconds of the whole iteration}, whose sum is about "gpu"'s "update"."""

from __future__ import annotations

from gthrl.timing import Times

TIMED = 4
"""About so many minibatches of an iteration are timed, others each time; the time is their mean times the number of minibatches. An event costs a launch, which is dear on Windows."""


class Parted(Times):
    open = None
    """The events of the minibatch that is being timed, or None."""

    def minibatch(self, index, calls):
        """Begins a minibatch, the ``index``-th of ``calls``: `split` then ends a part of it. Waits for nothing."""
        self.open = None
        every = max(1, calls // TIMED) | 1  # odd, so that it doesn't keep to the same places of an epoch
        if self.now is not None and self.events and index % every == self.begun % every:
            self.open = [self._event()]
            if not hasattr(self.now, "parts"):
                self.now.parts, self.now.of = [], calls
            self.now.parts.append((self.open, []))

    def split(self, name):
        """The kernels launched since the last call are the part ``name``."""
        if self.open is not None:
            self.open.append(self._event())
            self.now.parts[-1][1].append(name)

    def _done(self, it, read=True):
        parts = getattr(it, "parts", [])
        if parts and read:
            sums = {}
            for events, names in parts:
                for name, a, b in zip(names, events, events[1:]):
                    sums[name] = sums.get(name, 0.0) + a.elapsed_time(b) / 1e3
            it.about["update_parts"] = {k: v * it.of / len(parts) for k, v in sums.items()}
        super()._done(it, read)
        if read:
            self.free += [e for events, _ in parts for e in events]
