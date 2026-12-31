"""What the traces of 100 test games say of the shot (plan.md, "What is measured"): its level, the power-ups taken, how long ships live by level. Torch-free."""

from __future__ import annotations

import numpy as np

from powerups import analyze as A


def load(folder, about):
    return A.load(folder, about)


def first(g):
    """bool per row: a ship plays in the first stage."""
    return g.ship & (g.stage == 0)


def level(games, where):
    """The mean shot level over the time that ``where`` holds, all games together, or None."""
    time = sum(int(where(g).sum()) for g in games)
    return sum(int(g.power[where(g)].sum()) for g in games) / time if time else None


def ships(g):
    """[a ship]: when it began and ended (rows), the level it had over time, how many Ps it picked up, and whether it was lost before the boss, at it or after."""
    out, begin = [], 0
    for n, hit in enumerate([*g.hits, None]):
        play = [i for i in range(begin, g.n if hit is None else hit) if g.ship[i]]
        if play:
            since, last = play[0], play[-1]
            power = g.power[since : last + 1]
            turns = [0, *(np.flatnonzero(np.diff(power)) + 1).tolist()]
            part = "at" if g.at[last] else "before" if g.entrance is None or last < g.entrance else "after"
            out.append({
                "ship": n, "from": since, "to": last, "seconds": round(len(play) / g.second, 1), "lost": None if hit is None else part, "levels": [[t, int(power[t])] for t in turns],
                "picked": sum(i.kind in g.about.items.strong and i.how == "picked" and since <= i.end <= last for i in g.items), "since_boss_s": None if g.entrance is None or last < g.entrance else round((last - g.entrance) / g.second, 1),
            })
        begin = g.n if hit is None else hit
    return out


def way(g):
    """(per row, the furthest place so far; the frames of new ground up to then) of a game that sets a ship back: the last number is how far the game got, as `boss.games`' distance."""
    best = np.maximum.accumulate(np.where(g.playing > 0, g.place, 0))
    return best, 4 * np.cumsum((np.diff(best, prepend=best[:1]) > 0) & (g.boss == 0))


def lost_at(g):
    """[where each lost ship was, in the frames of new ground at which the game first came to that place]. A ship that is still there when the game is cut off isn't lost."""
    if not g.about.set_back:
        return []
    best, far = way(g)
    return [int(far[np.searchsorted(best, g.place[max(i for i in range(hit) if g.ship[i])])]) for hit in g.hits if g.ship[:hit].any()]


def median(waits):
    """The median of [(how long, whether it ended by itself)], in which the others lasted at least so long (Kaplan-Meier); None when over half of what can be known lasted longer than anything seen."""
    left = 1.0
    for t in sorted({t for t, ended in waits if ended}):
        left *= 1 - sum(ended for u, ended in waits if u == t) / sum(u >= t for u, _ in waits)
        if left <= 0.5 + 1e-12:
            return t
    return None


def bombs(games):
    """The bomb button and the first bomb of every ship. The share of the rows in play on which it is pressed: with a bomb that can go off (`usable`, the press that sets it off included), with one left while another still works, `scoring.game.Game.bomb_rest`,
    (`waiting`), and with `none` left. And how long a ship that begins with a bomb keeps its first one: a ship that is lost or plays on with it kept it at least so long; one gone on the ship's first row was
    kept for 0. A row has the last decision of its 4 frames."""
    pressed, rows, waits = dict.fromkeys(("usable", "waiting", "none"), 0), dict.fromkeys(("usable", "waiting", "none"), 0), []
    for g in games:
        play, had, free = g.ship, None, 0
        for i in range(g.n):
            if not play[i]:
                if had is not None:
                    waits.append((i - had, False))
                had = None
                continue
            gone = i > 0 and g.bombs[i] < g.bombs[i - 1]
            if i and play[i - 1]:
                k = "none" if g.bombs[i - 1] == 0 else "usable" if i >= free else "waiting"
                rows[k] += 1
                pressed[k] += int(g.action[i]) & g.about.bomb_bit > 0
                if gone and had is not None:
                    waits.append((i - had, True))
                    had = None
            else:
                free = 0
                if gone:
                    waits.append((0, True))
                else:
                    had = i if g.bombs[i] > 0 else None
            if gone:
                free = i + g.about.bomb_rest
        if had is not None:
            waits.append((g.n - had, False))
    kept = median(waits)
    share = {"pressed_" + k: pressed[k] / rows[k] if rows[k] else None for k in rows}
    return {**share, "rows": rows, "first_kept_s": None if kept is None else round(kept / games[0].second, 3), "first_bombs": len(waits), "first_used": sum(ended for _, ended in waits)}


def summary(games):
    """The shot and the bombs in the normal test games, in the first stage. ``ps``: the items that make the shot stronger, by where they appeared.
    ``lost_at``: the mean place of a game's lost ships, and of that the mean over the games that lost one."""
    games = list(games.values())
    ps = {}
    for key in ("before", "at"):
        found = [i.how for g in games for i in g.items if i.kind in g.about.items.strong and g.stage[i.start] == 0 and (g.at[i.start] if key == "at" else g.entrance is None or i.start < g.entrance)]
        ps[key] = {"appeared": len(found), "taken": found.count("picked"), "left": found.count("left")}
    entrance = [int(g.power[g.entrance]) for g in games if g.entrance is not None]
    lost = [float(np.mean(x)) for x in map(lost_at, games) if x]
    return {
        "lost_at": float(np.mean(lost)) if lost else None,
        "level_before": level(games, lambda g: first(g) & ((np.arange(g.n) < g.entrance) if g.entrance is not None else True)), "level_at": level(games, lambda g: first(g) & g.at), "level_stage1": level(games, first),
        "level_entrance": float(np.mean(entrance)) if entrance else None, "bombs": bombs(games), "entrances": len(entrance), "share_taken": ps["before"]["taken"] / ps["before"]["appeared"] if ps["before"]["appeared"] else None,
        "ps": ps,
    }


def lives(terms):
    """{part: {level: {"frames", "lost"}}} from `boss.shots.Ships`' counts summed over games."""
    out = {}
    for key, n in terms.items():
        if key.startswith(("ship_frames:", "ship_lost:")):
            what, _, lvl, part = key.split(":")
            out.setdefault(part, {}).setdefault(lvl, {"frames": 0, "lost": 0})["frames" if what == "ship_frames" else "lost"] += n
    return out


def weapons(terms):
    """{weapon: {level: the frames in which a ship plays with it}}, likewise."""
    out = {}
    for key, n in terms.items():
        if key.startswith("weapon_frames:"):
            _, weapon, lvl = key.split(":")
            out.setdefault(weapon, {})[lvl] = n
    return out
