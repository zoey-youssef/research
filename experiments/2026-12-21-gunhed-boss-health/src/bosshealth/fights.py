"""Replaying recordings: where the boss fights are, savestates inside them, and windows played from a savestate."""

import numpy as np

from .recordings import ram_hash

FLAGS = ("boss", "stage", "lives", "ship", "score")


class Desync(RuntimeError):
    pass


def replay(machine, rec, upto=None):
    """Plays ``rec`` from its start, yielding (frames run, RAM) after each frame, and compares RAM with its checks."""
    machine.load(rec.start)
    for f, mask in enumerate(rec.masks[:upto], 1):
        machine.run(mask)
        mem = machine.ram()
        if f in rec.checks and ram_hash(mem) != rec.checks[f]:
            raise Desync("%s: RAM differs from the recording's at frame %d" % (rec.id, f))
        yield f, mem


def scan(machine, game, rec):
    """The flags after every frame (row 0 is frame 1)."""
    flags = np.zeros((len(rec.masks), len(FLAGS)), np.int64)
    for f, mem in replay(machine, rec):
        flags[f - 1] = [getattr(game, k).read(mem) for k in FLAGS]
    return flags


def find_fights(game, flags):
    """The boss fights: [{"stage", "entrance", "end", "last", "won", "points"}], in frames run. ``entrance``: the boss's flag
    is up. ``end``: the stage is cleared, or the game over, or the recording's end. ``last``: the last frame up to ``end``
    with the ship in play, so before the clear's scenes."""
    boss, stage, lives, ship, score = (flags[:, FLAGS.index(k)] for k in FLAGS)
    n, out, i = len(flags), [], 0
    while i < n:
        if not boss[i] or lives[i] == 0:
            i += 1
            continue
        won, j = False, i + 1
        while j < n:
            if stage[j] == stage[i] + 1:
                won = True
                break
            if not boss[j] or stage[j] != stage[i]:
                break
            j += 1
        end = min(j, n - 1)
        if not won:
            # A game over ends the fight, unless the credit was continued and play went on.
            dead = np.flatnonzero(lives[i:end + 1] == 0)
            alive = np.flatnonzero(lives[i:end + 1] > 0)
            if len(dead) and dead[-1] > alive[-1]:
                end = i + int(alive[-1]) + 1
        plays = np.flatnonzero(ship[i:end + 1] == game.ship_plays)
        if len(plays):  # without any, it was a scene and no fight
            out.append({"stage": int(stage[i]), "entrance": i + 1, "end": end + 1, "last": i + int(plays[-1]) + 1, "won": won, "points": int(score[end] - score[i])})
        # The flag can stay up into the next stage: that is still this boss.
        while j < n and boss[j]:
            j += 1
        i = j
    return out


def spaced(fight, step):
    """The frames at which savestates are cut in a fight: every ``step`` frames from its entrance."""
    return list(range(fight["entrance"], fight["last"], step))


def tally_fight(machine, game, rec, fight, cuts, save):
    """One pass over a fight for the search: saves a state at each frame of ``cuts`` with ``save(frame, state)`` and
    returns, for every number of every view, how often it moved back after it had first moved (up after a fall, down after a
    rise), and its highest value."""
    back = {}
    prev, last_mem = None, None
    cuts = set(cuts)
    for f, mem in replay(machine, rec, max([fight["last"], *cuts])):
        if f in cuts:
            save(f, machine.save())
        if not fight["entrance"] <= f <= fight["last"]:
            continue
        if last_mem is not None and np.array_equal(mem, last_mem):
            continue
        last_mem = mem.copy()
        cur = [v.all(mem) for v in game.views]
        if prev is None:
            for i, c in enumerate(cur):
                back[i] = {"fell": np.zeros(len(c), bool), "rose": np.zeros(len(c), bool), "up": np.zeros(len(c), np.uint16), "down": np.zeros(len(c), np.uint16), "max": c.copy()}
        else:
            for i, (p, c) in enumerate(zip(prev, cur)):
                b, down, up = back[i], c < p, c > p
                b["up"] += (up & b["fell"] & (b["up"] < 60000)).astype(np.uint16)
                b["down"] += (down & b["rose"] & (b["down"] < 60000)).astype(np.uint16)
                b["fell"] |= down
                b["rose"] |= up
                np.maximum(b["max"], c, out=b["max"])
        prev = [c.copy() for c in cur]
    return {"%s_%d" % (k, i): b[k] for i, b in back.items() for k in ("up", "down", "max")}


def play(machine, game, state, masks):
    """Plays ``masks`` from ``state``, yielding RAM after each frame. Ends early, at a hit, with None."""
    machine.load(state)
    if game.ship.read(machine.ram()) != game.ship_plays:
        yield None
        return
    for m in masks:
        machine.run(m)
        mem = machine.ram()
        if game.ship.read(mem) != game.ship_plays:
            yield None
            return
        yield mem


def quiet(game, masks):
    """The inputs without shot and bomb."""
    return masks & np.uint16(0xFFFF & ~game.fires())


def window_all(machine, game, state, masks, skip):
    """For every number of every view, after the first ``skip`` frames: whether it fell, whether it rose, and whether its only
    fall emptied it, as when the game clears it. None if the ship was hit."""
    fell = [None] * len(game.views)
    rose = [None] * len(game.views)
    cleared = [None] * len(game.views)
    prev, last_mem = None, None
    for i, mem in enumerate(play(machine, game, state, masks), 1):
        if mem is None:
            return None
        if i < skip or (last_mem is not None and np.array_equal(mem, last_mem)):
            continue
        last_mem = mem.copy()
        cur = [v.all(mem) for v in game.views]
        for k, c in enumerate(cur):
            if prev is None:
                fell[k], rose[k], cleared[k] = (np.zeros(len(c), bool) for _ in range(3))
            else:
                down = c < prev[k]
                cleared[k] = np.where(down, ~fell[k] & (c <= 0), cleared[k])
                fell[k] |= down
                rose[k] |= c > prev[k]
        prev = [c.copy() for c in cur]
    return fell, rose, cleared


def window_damage(machine, game, state, masks, skip, tracker):
    """(whether ``tracker``, as it stood at ``state``, counts damage after the first ``skip`` frames, how many parts left), or
    None if the ship was hit."""
    hurt, gone = False, tracker.count("gone")
    for i, mem in enumerate(play(machine, game, state, masks), 1):
        if mem is None:
            return None
        done, _ = tracker.update(mem)
        hurt = hurt or (i > skip and done > 0)
    return hurt, tracker.count("gone") - gone
