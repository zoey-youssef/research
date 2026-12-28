"""What the traces of 100 test games say of the shot (plan.md, "What is measured"): its level, the power-ups taken, how long ships live by level, and the paired tests. Torch-free."""

from __future__ import annotations

import numpy as np

from powerups import analyze as A

from . import settings

GAMMA = settings.FOUR.gamma
"""Per row of 4 frames; the same per second at 2 frames."""


def load(folder):
    games = A.load(folder)
    A.power_table(list(games.values()))  # sets .nth and .at
    return games


def plays(g):
    """bool per row: a ship plays in stage 1."""
    return (g.state == A.PLAYS) & (g.playing == 1) & (g.stage == 0)


def level(games, where):
    """The mean shot level over the time that ``where`` holds, all games together, or None."""
    time = sum(int(where(g).sum()) for g in games)
    return sum(int(g.power[where(g)].sum()) for g in games) / time if time else None


def ships(g):
    """[a ship]: when it began and ended (rows), the level it had over time, how many Ps it picked up, and whether it was lost before the boss, at it or after."""
    out, begin = [], 0
    for n, hit in enumerate([*g.hits, None]):
        play = [i for i in range(begin, g.n if hit is None else hit) if g.state[i] == A.PLAYS and g.playing[i]]
        if play:
            first, last = play[0], play[-1]
            power = g.power[first : last + 1]
            turns = [0, *(np.flatnonzero(np.diff(power)) + 1).tolist()]
            part = "after" if g.stage[last] > 0 else "at" if g.boss[last] or g.entrance is not None and last >= g.entrance else "before"
            out.append({
                "ship": n, "from": first, "to": last, "seconds": round(len(play) / A.SECOND, 1), "lost": None if hit is None else part, "levels": [[t, int(power[t])] for t in turns],
                "picked": sum(i.kind == A.P and i.how == "picked" and first <= i.end <= last for i in g.items), "since_boss_s": None if g.entrance is None or last < g.entrance else round((last - g.entrance) / A.SECOND, 1),
            })
        begin = g.n if hit is None else hit
    return out


BOMB = 2
"""The bit of the bomb button in an action's number, in Gunbird and in the made-up game (`boss.look` and check_reading compare it with the games' own tables)."""


def median(waits):
    """The median of [(how long, whether it ended by itself)], in which the others lasted at least so long (Kaplan-Meier); None when over half of what can be known lasted longer than anything seen."""
    left = 1.0
    for t in sorted({t for t, ended in waits if ended}):
        left *= 1 - sum(ended for u, ended in waits if u == t) / sum(u >= t for u, _ in waits)
        if left <= 0.5 + 1e-12:
            return t
    return None


REST = 32
"""Rows after a bomb went off in which the button does nothing (2026-12-23-boss-coupling); two bombs of one ship are at least 28 rows apart in the controls' games."""


def bombs(games):
    """The bomb button and the first bomb of every ship. The share of the rows in play on which it is pressed: with a bomb that can go off (`usable`, the press that sets it off included), with one left in the `REST` rows after another
    (`waiting`), and with `none` left. And how long a ship that begins with a bomb keeps its first one: a ship that is lost or plays on with it kept it at least so long; one gone on the ship's first row was
    kept for 0. A row has the last decision of its 4 frames."""
    pressed, rows, waits = dict.fromkeys(("usable", "waiting", "none"), 0), dict.fromkeys(("usable", "waiting", "none"), 0), []
    for g in games:
        play = (g.state == A.PLAYS) & (g.playing == 1)
        first, free = None, 0
        for i in range(g.n):
            if not play[i]:
                if first is not None:
                    waits.append((i - first, False))
                first = None
                continue
            gone = i > 0 and g.bombs[i] < g.bombs[i - 1]
            if i and play[i - 1]:
                k = "none" if g.bombs[i - 1] == 0 else "usable" if i >= free else "waiting"
                rows[k] += 1
                pressed[k] += int(g.action[i]) & BOMB > 0
                if gone and first is not None:
                    waits.append((i - first, True))
                    first = None
            else:
                free = 0
                if gone:
                    waits.append((0, True))
                else:
                    first = i if g.bombs[i] > 0 else None
            if gone:
                free = i + REST
        if first is not None:
            waits.append((g.n - first, False))
    kept = median(waits)
    share = {"pressed_" + k: pressed[k] / rows[k] if rows[k] else None for k in rows}
    return {**share, "rows": rows, "first_kept_s": None if kept is None else round(kept / A.SECOND, 3), "first_bombs": len(waits), "first_used": sum(ended for _, ended in waits)}


def summary(games):
    """The shot and the bombs in the normal test games."""
    games = list(games.values())
    table = A.item_table(games)
    ps = {}
    for key, place in (("before", "P, before the boss"), ("lost_before", "P, from a ship lost before the boss"), ("lost_at", "P, from a ship lost at the boss"), ("at", "P, at the boss")):
        row = table.get(place)
        ps[key] = {"appeared": row["appeared"], "taken": row["picked up"], "left": row["left the screen"]} if row else {"appeared": 0, "taken": 0, "left": 0}
    entrance = [int(g.power[g.entrance]) for g in games if g.entrance is not None]
    return {
        "level_before": level(games, lambda g: plays(g) & ~g.at), "level_at": level(games, lambda g: plays(g) & g.at), "level_stage1": level(games, plays), "level_entrance": float(np.mean(entrance)) if entrance else None,
        "bombs": bombs(games), "entrances": len(entrance), "share_taken": ps["before"]["taken"] / ps["before"]["appeared"] if ps["before"]["appeared"] else None, "ps": ps,
    }


def lives(terms):
    """{part: {level: {"seconds", "lost", "seconds_a_loss"}}} from `boss.shots.Ships`' counts summed over games, given levels apart under "given"."""
    out = {}
    for key, n in terms.items():
        if key.startswith(("ship_frames:", "ship_lost:")):
            what, whose, lvl, part = key.split(":")
            row = out.setdefault(part if whose == "own" else "given, " + part, {}).setdefault(lvl, {"frames": 0, "lost": 0})
            row["frames" if what == "ship_frames" else "lost"] += n
    return out


PAIRED = {
    "reward": "reward, to the end at 0.999", "critic_1s": "critic's value, steps 1 to 15 after", "critic_5s": "critic's value, steps 46 to 75 after", "first_ship_rows": "steps the ship lasts",
}
assert GAMMA == 0.999  # `powerups.analyze`'s


def paired(same, strong):
    """Level 2 less level 0 from a game's first moment, on the same seeds: {name: {"control", "changed", "difference", "se", "n"}}."""
    got = A.paired(same, strong)
    out = {k: got.get(v) for k, v in PAIRED.items()}
    if out["first_ship_rows"]:
        out["first_ship_s"] = {k: v if k == "n" or v is None else round(v / A.SECOND, 2) for k, v in out.pop("first_ship_rows").items()}
    return out
