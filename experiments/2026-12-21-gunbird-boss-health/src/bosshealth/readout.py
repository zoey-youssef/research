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
    """Follows every part through one fight, a frame at a time (plan.md, "Success criteria"). ``parts``: {"width", "order",
    "offset", "down", "kill", "start", "hit", "marker", "pays", "core"}; ``marker`` is None or {"offset", "value"}, and ``pays``
    None or {"points", "within"}: what destroying the part adds to the score (the Var ``score``), and after how many frames at
    most."""

    def __init__(self, parts, score, at=None):
        self.parts, self.score = parts, score
        fresh = {"state": WAITING, "health": None, "damage": 0, "marked": False, "returns": 0, "score": None, "due": None, "low": 0, "large": 0}
        self.at = [dict(a) for a in at] if at else [{**fresh, "total": p["start"]} for p in parts]

    def snapshot(self):
        return [dict(a) for a in self.at]

    def update(self, mem):
        """Returns (the damage counted at this frame, the indexes of the parts that joined the fight)."""
        done, joined, score = 0, [], self.score.read(mem)
        for i, (p, a) in enumerate(zip(self.parts, self.at)):
            now, before, scored = health(p, mem), a["health"], a["score"]
            a["health"], a["score"] = now, score
            marked = p["marker"] is None or int(mem[p["marker"]["offset"]]) == p["marker"]["value"]
            if a["due"]:
                done += self._settle(p, a, score)
            elif a["state"] != FIGHTING:
                if now == p["start"] and before != now:
                    if a["state"] != WAITING:
                        if a["returns"] >= RETURNS:
                            continue
                        a["returns"] += 1
                        a["total"] += p["start"]
                    a["state"], a["marked"] = FIGHTING, marked
                    joined.append(i)
            else:
                a["marked"] = a["marked"] or marked
                fall = before - now
                if now == 0 and fall > 0 and not p["core"]:
                    a["due"] = {"fall": fall, "from": score if scored is None else scored, "frames": p["pays"]["within"] if p["pays"] else 0}
                    done += self._settle(p, a, score)
                elif now and a["marked"] and not marked and not p["core"]:
                    a["state"] = GONE
                    a["low"] += now <= p["hit"]
                elif fall > 0:
                    done += self._hurt(p, a, fall)
                    if now == 0:
                        a["state"] = DESTROYED
                elif fall < 0:
                    a["total"] -= fall
        return done, joined

    @staticmethod
    def _hurt(p, a, fall):
        a["damage"] += fall
        a["large"] += fall > p["hit"]
        return fall

    def _settle(self, p, a, score):
        """A turret's fall to 0 is a kill once its points come, and its leaving if they don't. Returns the damage."""
        due = a["due"]
        paid = score - due["from"] >= p["pays"]["points"] if p["pays"] else due["fall"] <= p["hit"]
        if not paid and due["frames"] > 0:
            due["frames"] -= 1
            return 0
        a["due"], a["state"] = None, DESTROYED if paid else GONE
        if paid:
            return self._hurt(p, a, due["fall"])
        a["low"] += due["fall"] <= p["hit"]
        return 0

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

    def which(self, state):
        return [p["offset"] for p, a in zip(self.parts, self.at) if a["state"] == state]

    def total(self, what):
        """Over the parts: "low", those that left with no more health than one usual hit, or "large", falls above one."""
        return sum(a[what] for a in self.at)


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
