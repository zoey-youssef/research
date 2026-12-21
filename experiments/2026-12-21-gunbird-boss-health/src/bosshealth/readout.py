"""The readout: the health as one address or the sum of several (plan.md, "Success criteria"), and the guard that keeps
the held-out recordings shut until it is frozen."""

import hashlib
import json
import os

from .memory import View


class Readout:
    """``parts``: [{"width", "order", "offset", "down", "kill"}]. ``down``: the number falls as the boss is hurt; if not,
    it counts damage up to ``kill``, and is turned round."""

    def __init__(self, parts):
        self.parts = [dict(p) for p in parts]

    def _of(self, p, mem):
        v = View(p["width"], p["order"], 1).signed(mem, p["offset"])
        return max(v if p["down"] else p["kill"] - v, 0)

    def values(self, mem):
        return [self._of(p, mem) for p in self.parts]

    def value(self, mem):
        return sum(self.values(mem))

    def writes(self, mem, how):
        """What to write for ``how``: "one" (1 left in every part that has more), "less" (1 less in all, taken from the
        fullest part), "double". [] when nothing can change."""
        left = self.values(mem)
        new = list(left)
        if how == "one":
            new = [min(v, 1) for v in left]
        elif how == "less":
            i = max(range(len(left)), key=left.__getitem__)
            new[i] = max(left[i] - 1, 0)
        elif how == "double":
            new = [2 * v for v in left]
        else:
            raise ValueError(how)
        out = []
        for p, a, b in zip(self.parts, left, new):
            if a != b:
                most = (1 << 8 * p["width"] - (p["width"] > 1)) - 1
                raw = min(b, most) if p["down"] else max(p["kill"] - b, 0)
                out.append((p["offset"], View(p["width"], p["order"], 1).encode(raw)))
        return out


def freeze(path, what):
    """Writes ``what`` with its hash; a second call must bring the same."""
    text = json.dumps(what, sort_keys=True)
    data = {"what": what, "sha256": hashlib.sha256(text.encode()).hexdigest()}
    if os.path.exists(path):
        if thaw(path) != what:
            raise RuntimeError("%s is frozen with another content" % path)
        return data["sha256"]
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, sort_keys=True)
    os.replace(path + ".tmp", path)
    return data["sha256"]


def thaw(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if hashlib.sha256(json.dumps(data["what"], sort_keys=True).encode()).hexdigest() != data["sha256"]:
        raise RuntimeError("%s doesn't match its hash" % path)
    return data["what"]


class HeldOut(RuntimeError):
    pass


class Library:
    """The recordings by name. ``held``: those that need the frozen file at ``frozen`` first."""

    def __init__(self, load, held, frozen):
        self._load, self.held, self._frozen = load, frozenset(held), frozen
        self._more = []
        self._cache = {}

    def also_needs(self, frozen):
        """From now on the held-out recordings need this frozen file too."""
        self._more.append(frozen)

    def open(self, name):
        if name in self.held:
            for path in (self._frozen, *self._more):
                if not os.path.exists(path):
                    raise HeldOut("%s is held out until %s is written" % (name, os.path.basename(path)))
                thaw(path)
        if name not in self._cache:
            self._cache[name] = self._load(name)
        return self._cache[name]
