"""The games of plan.md, one file each under the run's folder, so a second call goes on where the first stopped; and the checks on them."""

from __future__ import annotations

import concurrent.futures
import glob
import hashlib
import json
import multiprocessing
import os
import time

import numpy as np

from . import count
from . import game as G

AGENTS = ("C-seed1", "GLR-seed3")
MARKS = {"start": None, "40M": (37, 38, 39, 40), "60M": (57, 58, 59, 60)}
LATE = {"80M": (77, 78, 79, 80)}
"""Played last, if its snapshots are there and the time is."""
FULL, NO_BOMB, TWO, TWO_NO_BOMB = "full", "full-nobomb", "two", "two-nobomb"
SETS = (FULL, NO_BOMB, TWO, TWO_NO_BOMB)
GAMES, SHARES, WORKERS = 100, 4, 4
SEED = {FULL: 1000, NO_BOMB: 1000, TWO: 7_000_000, TWO_NO_BOMB: 7_000_000}
"""Of game i: this and i. The full games' are the long run's."""
GAMES_MIN = 180
"""plan.md, "Budget": of games, over all calls."""
_loaded = {}


class OutOfTime(Exception):
    pass


def name(agent, mark):
    return "%s %s" % (agent, mark)


def snapshot(args, agent, mark, i):
    """(the file, the long run's name of the player) of game i's snapshot; None while it isn't there. The long run's shares: game 0 is the last snapshot's."""
    if mark == "start":
        return os.path.join(args.start_agents, "start-%s.pt" % agent), "start-" + agent
    m = {**MARKS, **LATE}[mark][SHARES - 1 - i % SHARES]
    got = glob.glob(os.path.join(args.snapshots, "%s-long" % agent, "snapshots", "%dM-*.pt" % m))
    if len(got) > 1:
        raise ValueError("two snapshots at %dM of %s" % (m, agent))
    return (got[0], "%s-long-%dM" % (agent, m)) if got else None


def there(args, agent, mark):
    return all(snapshot(args, agent, mark, i) and os.path.exists(snapshot(args, agent, mark, i)[0]) for i in range(SHARES))


def path_of(work, kind, agent, mark, i):
    return os.path.join(work, "games", kind, "%s-%s" % (agent, mark), "%03d.npz" % i)


def jobs(args, work, marks, starts):
    """In the order they are played: a whole set of every agent before the next."""
    out = []
    for kind in SETS:
        for agent in AGENTS:
            for mark in marks:
                for i in range(GAMES):
                    start = starts[i % len(starts)] if kind in (TWO, TWO_NO_BOMB) else None
                    file, _ = snapshot(args, agent, mark, i)
                    out.append({"out": path_of(work, kind, agent, mark, i), "snapshot": file, "seed": SEED[kind] + i, "bombs": kind in (FULL, TWO), "start": start and os.path.join(work, "starts", start["file"]), "sha256": start and start["sha256"], "data": args.data_dir, "roms": args.rom_dir})
    return out


def work_on(job):
    """In a worker process: plays a game and writes it."""
    t0 = time.time()
    if _loaded.get("path") != job["snapshot"]:
        os.nice(max(0, 10 - os.nice(0)))
        _loaded.update(path=job["snapshot"], policy=G.policy_of(job["snapshot"], G.buttons()[0]))
    policy, sid = _loaded["policy"]
    state = None
    if job["start"]:
        with open(job["start"], "rb") as f:
            state = f.read()
        if hashlib.sha256(state).hexdigest() != job["sha256"]:
            raise ValueError("%s isn't the start that was cut" % job["start"])
    env = G.make_env(job["data"], job["roms"])
    try:
        got = G.play(policy, env, job["seed"], bombs=job["bombs"], state=state)
    finally:
        env.close()
    os.makedirs(os.path.dirname(job["out"]), exist_ok=True)
    np.savez_compressed(job["out"] + ".tmp.npz", **got, snapshot=sid, seconds=time.time() - t0)
    os.replace(job["out"] + ".tmp.npz", job["out"])
    return time.time() - t0


def spent(work):
    """The minutes of games so far, over all calls."""
    path = os.path.join(work, "minutes.json")
    if not os.path.exists(path):
        return 0.0
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def play_all(todo, work, log, workers=WORKERS, do=work_on, most=GAMES_MIN):
    """Plays what is missing with ``do``; raises `OutOfTime` once ``most`` minutes of games are spent, and keeps what was played."""
    todo, t0, before, done = [j for j in todo if not os.path.exists(j["out"])], time.time(), spent(work), 0
    if not todo:
        return
    log("games: %d to play, %.0f minutes spent" % (len(todo), before))
    os.makedirs(work, exist_ok=True)

    def note():
        now = before + (time.time() - t0) / 60
        with open(os.path.join(work, "minutes.json"), "w", encoding="utf-8") as f:
            json.dump(now, f)
        return now

    pool = concurrent.futures.ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("spawn"))
    try:
        waiting, rest = set(), iter(todo)
        while True:
            while len(waiting) < 2 * workers and (j := next(rest, None)) is not None:
                waiting.add(pool.submit(do, j))
            if not waiting:
                break
            over, waiting = concurrent.futures.wait(waiting, return_when=concurrent.futures.FIRST_COMPLETED)
            for f in over:
                f.result()
                done += 1
                if done % 50 == 0 or done == len(todo):
                    log("games: %d of %d, %.0f minutes in all" % (done, len(todo), note()))
            if note() >= most and (waiting or done < len(todo)):
                for f in waiting:
                    f.cancel()
                raise OutOfTime("%d of %d games played in %.0f minutes" % (done, len(todo), spent(work)))
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
        note()


def load(work, kind, agent, mark):
    """The games of a set, in order."""
    out = []
    for i in range(GAMES):
        with np.load(path_of(work, kind, agent, mark, i)) as z:
            out.append({k: z[k] for k in z.files})
    return out


# The checks on the games.


def as_stored(args, agent, mark, games):
    """Raises unless every full game with bombs is the long run's stored one."""
    for i, g in enumerate(games):
        _, player = snapshot(args, agent, mark, i)
        with open(os.path.join(args.stored, player, "games", "full", "full-%03d-%d.json" % (i, SEED[FULL] + i)), encoding="utf-8") as f:
            want = json.load(f)
        have = count.full_game(g["rows"])
        ours = {"snapshot_id": str(g["snapshot"]), "length": have["length"], "frames": int(g["end"]), "score": have["score"], "stage": have["stage"], "cleared": have["past"], "lost_at_boss": have["boss"]["lost"], "bombs_dropped": have["dropped_at_boss"], "boss_seconds": round(have["boss"]["minutes"] * 60, 6)}
        theirs = {k: round(want[k], 6) if k == "boss_seconds" else want[k] for k in ours}
        if ours != theirs:
            raise AssertionError("%s %s, game %d isn't the stored one: %s, not %s" % (agent, mark, i, ours, theirs))
    return len(games)


def no_bomb_dropped(games):
    """Raises if a game without bombs pressed or dropped one. Returns (bombs that touching an enemy took, those of them that went while the ship had power)."""
    facts = [count.full_game(g["rows"]) if not g["rows"][0, count.C["stage"]] else count.stage_two(g["rows"]) for g in games]
    if any(f["dropped"] or f["bomb_steps"] for f in facts):
        raise AssertionError("a game without bombs has pressed or dropped one")
    return sum(f["touched"] for f in facts), sum(f["touched_with_power"] for f in facts)


def equal_starts(sets):
    """Raises unless game i begins with the same memory in all ``sets`` ({who: games}), with a new game's ships, bombs and power."""
    for i, same in enumerate(zip(*sets.values())):
        if len({str(g["begin"]) for g in same}) != 1:
            raise AssertionError("game %d doesn't begin alike: %s" % (i, {who: str(g[i]["begin"])[:8] for who, g in sets.items()}))
        for g in same:
            begin = {k: int(g["rows"][0, count.C[k]]) for k in ("lives", "bombs", "power")}
            if any(G.NEW_GAME[k] != v for k, v in begin.items()):
                raise AssertionError("game %d begins with %s" % (i, begin))
    return len(sets)
