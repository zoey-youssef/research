"""The readout: the boss's health as counters, one per part (plan.md, "Success criteria"), and the guard that keeps the
held-out recordings shut until it is frozen."""

import hashlib
import json
import os

from .memory import View

WAITING, FIGHTING, DESTROYED, GONE = "waiting", "fighting", "destroyed", "gone"
RETURNS = 3
"""How often a part may come back, or be filled up, in a fight (plan.md, step 2)."""


def turned(part, raw):
    """A counter's health left: itself, or for one that counts damage, what is missing to its value at the kill."""
    return max(raw if part["down"] else part["kill"] - raw, 0)


def health(part, mem):
    return turned(part, View(part["width"], part["order"], 1).signed(mem, part["offset"]))


def write(part, new):
    """(offset, bytes) that leave the part ``new`` health."""
    raw = new if part["down"] else part["kill"] - new
    return part["offset"], View(part["width"], part["order"], 1).encode(raw)


def changed(part, left, how):
    """The health for ``how``: "one", "less" (by 1) or "double" (as far as the counter goes)."""
    most = (1 << 8 * part["width"] - (part["width"] > 1)) - 1 if part["down"] else part["kill"]
    return {"one": min(left, 1), "less": max(left - 1, 0), "double": min(2 * left, most)}[how]


class Tracker:
    """Follows every part through one fight, a frame at a time. ``parts``: {"width", "order", "offset", "down", "kill", "start",
    "hit", "marker", "core"}; ``marker`` is None or {"offset", "value"}."""

    def __init__(self, parts, at=None):
        self.parts = parts
        self.at = [dict(a) for a in at] if at else [{"state": WAITING, "health": None, "damage": 0, "total": p["start"], "marked": False, "returns": 0} for p in parts]

    def snapshot(self):
        return [dict(a) for a in self.at]

    def update(self, mem):
        """Returns (the damage this frame's hits did, the indexes of the parts that joined the fight)."""
        done, joined = 0, []
        for i, (p, a) in enumerate(zip(self.parts, self.at)):
            now, before = health(p, mem), a["health"]
            marked = p["marker"] is None or int(mem[p["marker"]["offset"]]) == p["marker"]["value"]
            a["health"] = now
            if a["state"] != FIGHTING:
                if now == p["start"] and before != now:
                    if a["state"] != WAITING:
                        if a["returns"] >= RETURNS:
                            continue
                        a["returns"] += 1
                        a["total"] += p["start"]
                    a["state"], a["marked"] = FIGHTING, marked
                    joined.append(i)
                continue
            fall = before - now
            if fall > p["hit"]:
                a["state"] = GONE
                continue
            if fall > 0:
                done += fall
                a["damage"] += fall
            elif fall < 0:
                a["total"] -= fall
            a["marked"] = a["marked"] or marked
            if now == 0:
                a["state"] = DESTROYED
            elif a["marked"] and not marked:
                a["state"] = GONE
        return done, joined

    def writes(self, how, which=None):
        """What to write for ``how`` into the parts in the fight (of the indexes ``which``), which this tracker then expects."""
        out = []
        for i, (p, a) in enumerate(zip(self.parts, self.at)):
            if a["state"] == FIGHTING and (which is None or i in which):
                new = changed(p, a["health"], how)
                if new != a["health"]:
                    a["health"] = new
                    out.append(write(p, new))
        return out

    def _core(self):
        core = [i for i, p in enumerate(self.parts) if p["core"]]
        return core or range(len(self.parts))

    def damage(self):
        """Damage done, as a share of all parts' health."""
        return sum(a["damage"] for a in self.at) / max(sum(a["total"] for a in self.at), 1)

    def core_damage(self):
        return sum(self.at[i]["damage"] for i in self._core())

    def left(self):
        """The core's share left; of all parts if none is core."""
        left = sum(self.parts[i]["start"] if self.at[i]["state"] == WAITING else self.at[i]["health"] if self.at[i]["state"] == FIGHTING else 0 for i in self._core())
        return left / (left + self.core_damage()) if left else 0.0 if self.core_damage() else 1.0

    def count(self, state):
        return sum(a["state"] == state for a in self.at)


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
