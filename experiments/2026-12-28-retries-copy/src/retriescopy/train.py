"""One round of one game: the retry side and the plain side side by side, both from the agent's own weights, with the same recipe (plan.md, "The training")."""

from __future__ import annotations

import copy
import dataclasses
import json
import math
import multiprocessing as mp
import os
import time
from multiprocessing import shared_memory
from queue import Empty

import numpy as np

from . import data, jobs, setup, stored, stream
from .deal import MOST_OVERLAP, SIDES, histories, overlap


@dataclasses.dataclass(frozen=True)
class Recipe:
    updates: int = 4200
    batch: int = 256
    slots: int = 6144
    """A side's pictures in memory."""
    uses: int = 3
    """How often a picture is learned from before another takes its place."""
    keep: float = 1 / 3
    rate: float = 3e-4
    shift: int = 4
    average: float = 0.998
    clip: float = 0.5
    look: int = 250
    aside: int = 3072
    """Decisions of a side's games kept aside that every look reads."""


FULL = Recipe()
SMALL = Recipe(updates=6, batch=8, slots=96, look=3, aside=24)
WAIT_S = 300
FIRST_WAIT_S = 1200
"""Longest wait for the next picture, and for the first one: before it, 16 games are played to a random place."""
SAME = 1e-3
"""Largest difference of a log probability between the card and the processor, for the saved network."""


class WorkerDied(RuntimeError):
    pass


class NotFinite(RuntimeError):
    pass


def shifted(x, d):
    """[n, C, H, W] of the [n, C, H, W] pictures ``x``, each moved by its own ``d`` [n, 2] rows and columns, the edge repeated."""
    import torch

    n, _, h, w = x.shape
    rows = torch.from_numpy(np.clip(np.arange(h)[None] + d[:, :1], 0, h - 1)).to(x.device)
    cols = torch.from_numpy(np.clip(np.arange(w)[None] + d[:, 1:], 0, w - 1)).to(x.device)
    at = torch.arange(n, device=x.device)[:, None, None]
    return x[at, :, rows[:, :, None], cols[:, None, :]].permute(0, 3, 1, 2).contiguous()


def rate(recipe, u):
    return recipe.rate * 0.5 * (1 + math.cos(math.pi * u / recipe.updates))


class Pool:
    """A side's pictures in shared memory, and the process that fills it."""

    def __init__(self, places, work, game, side, round_, seeds, recipe, seed):
        self.recipe, self.side = recipe, side
        self.mem = shared_memory.SharedMemory(create=True, size=recipe.slots * int(np.prod(stream.SHAPE)))
        self.buf = np.ndarray((recipe.slots, *stream.SHAPE), np.uint8, self.mem.buf)
        ctx = mp.get_context("spawn")
        self.free, self.ready, self.stop = ctx.Queue(), ctx.Queue(), ctx.Event()
        for i in range(recipe.slots):
            self.free.put(i)
        self.process = jobs.process(ctx, stream.worker, name="playback " + side, daemon=True, args=(places, work, game, side, round_, seeds, recipe.slots, self.mem.name, self.free, self.ready, self.stop, seed, recipe.keep))
        self.process.start()
        self.have, self.uses, self.rng, self.played, self.waited = [], {}, np.random.default_rng([seed, 2]), 0, 0.0

    def fill(self):
        """Tops the stock up to three quarters of the slots, never more: what a batch is drawn from must not depend on how fast the playback was."""
        t, need = time.time(), self.recipe.slots * 3 // 4
        last = t
        while len(self.have) < need:
            if not self.process.is_alive():
                raise WorkerDied("the %s side's playback ended with exit code %s" % (self.side, self.process.exitcode))
            limit = WAIT_S if self.played else FIRST_WAIT_S
            if time.time() - last > limit:
                raise WorkerDied("the %s side's playback gave nothing for %d s" % (self.side, limit))
            try:
                slot, j, k = self.ready.get(timeout=1)
            except Empty:
                continue
            self.have.append((slot, j, k))
            self.uses[slot] = self.recipe.uses
            self.played += 1
            last = time.time()
        self.waited += time.time() - t

    def batch(self):
        """(pictures [n, H, W, C], [(game, decision)])."""
        self.fill()
        rows = [self.have[i] for i in self.rng.choice(len(self.have), self.recipe.batch, replace=False)]
        x = self.buf[[r[0] for r in rows]]
        gone = set()
        for slot, _, _ in rows:
            self.uses[slot] -= 1
            if not self.uses[slot]:
                gone.add(slot)
                self.free.put(slot)
        if gone:
            self.have = [h for h in self.have if h[0] not in gone]
        return x, [r[1:] for r in rows]

    def close(self):
        self.stop.set()
        self.process.join(5)
        if self.process.is_alive():
            self.process.terminate()
            self.process.join()
        for q in (self.free, self.ready):
            q.cancel_join_thread()
            q.close()
        self.buf = None
        self.mem.close()
        self.mem.unlink()


def net_path(work, game, side, round_):
    return os.path.join(work, "nets", "%s-%s-%d" % (game, side, round_))


def trained(work, game, round_):
    return all(os.path.exists(net_path(work, game, s, round_) + ".json") for s in SIDES)


def aside_path(work, game, round_):
    return os.path.join(work, "aside", "%s-%d.npz" % (game, round_))


def aside_pictures(places, work, game, round_, seeds, recipe):
    """{side: (pictures, [(game, decision)])}: ``recipe.aside`` decisions of each side's games kept aside, drawn once. Checks that hardly any of them is also learned from. Runs in a process of its own (one emulator core a process)."""
    path = aside_path(work, game, round_)
    if os.path.exists(path):
        return
    from .emulator import Emulator

    games = stream.load_games(places, work, game, seeds)
    sides, out, said = stream.dealt(games, round_), {}, {}
    for side in SIDES:
        names = histories(games[side])
        said[side] = {"decisions": sum(map(len, names)), "different_decisions": len({n for v in names for n in v}), "learned_from": sides[side].decisions, "overlap": overlap(names, sides[side])}
        if said[side]["overlap"] > MOST_OVERLAP and recipe != SMALL:
            raise ValueError("%s, %s side: %.1f%% of the decisions kept aside are also learned from" % (game, side, 100 * said[side]["overlap"]))
    data.save(path[:-4] + ".json", said)
    e = Emulator(game, places)
    for i, side in enumerate(SIDES):
        all_ = [(j, k) for j in sides[side].aside for k in range(len(games[side][j]))]
        pick = np.random.default_rng([1, i, round_]).choice(len(all_), min(recipe.aside, len(all_)), replace=False)
        want = {all_[i] for i in pick}
        xs, who = [], []
        for j in sides[side].aside:
            p = stored.Playback(e, games[side][j])
            while not p.done:
                if (j, p.k) in want:
                    xs.append(e.x)
                    who.append((j, p.k))
                p.step()
        out[side + "_x"], out[side + "_who"] = np.stack(xs), np.array(who)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "wb") as f:
        np.savez_compressed(f, **out)
    os.replace(path + ".tmp", path)
    print("%s round %d: %s" % (game, round_, said), flush=True)
    e.close()


def train(places, work, game, round_, seeds, recipe, device):
    """Writes nets/<game>-<side>-<round>.pt and .json for both sides, and one line a look to <game>-<round>.jsonl. A round that was stopped starts again from the agent."""
    if trained(work, game, round_):
        return
    import torch
    import torch.nn.functional as F

    from . import player
    from .emulator import spec_of

    torch.set_num_threads(2)
    torch.manual_seed(round_)
    spec = spec_of(game, places)
    can = player.allowed(spec)
    index = {int(a): i for i, a in enumerate(can)}
    games = stream.load_games(places, work, game, seeds)
    sides = stream.dealt(games, round_)
    label = lambda side, who: torch.tensor([index[int(games[side][j].acts[k])] for j, k in who], device=device)
    can_t = torch.from_numpy(can).to(device)
    state, gap = player.agent_state(game, places)

    def net():
        n = player.network(spec)
        n.load_state_dict(state)
        return n.to(device)

    def out(n, x):
        m = len(x)
        return F.log_softmax(n(x, None, torch.zeros(m, device=device), torch.zeros(m, dtype=torch.long, device=device))[0][:, can_t], -1)

    chw = lambda a: torch.from_numpy(np.ascontiguousarray(a.transpose(0, 3, 1, 2))).to(device)
    with np.load(aside_path(work, game, round_)) as z:
        aside = {s: (z[s + "_x"], [tuple(w) for w in z[s + "_who"].tolist()]) for s in SIDES}
    agent = net().eval()
    start = [p.detach().clone() for p in agent.parameters()]
    size = math.sqrt(sum(float((p**2).sum()) for p in start))

    @torch.no_grad()
    def on(n, side):
        return torch.cat([out(n, chw(aside[side][0][i : i + 256])) for i in range(0, len(aside[side][0]), 256)])

    labels, truth = {s: label(s, aside[s][1]) for s in SIDES}, {s: on(agent, s) for s in SIDES}

    @torch.no_grad()
    def look(n, side):
        """The button error on the side's own games kept aside, and how far the network is from the agent on both sides'."""
        n.eval()
        q = {s: on(n, s) for s in SIDES}
        n.train()
        r = {"error": float(-q[side].gather(1, labels[side][:, None]).mean())}
        for s in SIDES:
            r["from_agent_on_" + s] = float((truth[s].exp() * (truth[s] - q[s])).sum(1).mean())
        r["entropy"] = float(-(q[side].exp() * q[side]).sum(1).mean())
        r["weights_moved"] = math.sqrt(sum(float(((p - a) ** 2).sum()) for p, a in zip(n.parameters(), start))) / size
        if not all(math.isfinite(v) for v in r.values()):
            raise NotFinite("%s, %s side: %s" % (game, side, r))
        return r

    os.makedirs(os.path.join(work, "nets"), exist_ok=True)
    nets = {s: net().train() for s in SIDES}
    mean = {s: copy.deepcopy(n) for s, n in nets.items()}
    opts = {s: torch.optim.Adam(n.parameters(), lr=recipe.rate, eps=1e-5) for s, n in nets.items()}
    shifts = {s: np.random.default_rng([round_, 3]) for s in SIDES}
    best, last, sums, spent = {}, {}, {s: 0.0 for s in SIDES}, {"copy_s": 0.0, "learn_s": 0.0}
    t0 = time.time()
    pools = {}
    with open(os.path.join(work, "nets", "%s-%d.jsonl" % (game, round_)), "w", encoding="utf-8", newline="\n") as log:
        try:
            for i, s in enumerate(SIDES):
                pools[s] = Pool(places, work, game, s, round_, seeds, recipe, 10 * round_ + i)
            for u in range(recipe.updates + 1):
                if u % recipe.look == 0 or u == recipe.updates:
                    for s in SIDES:
                        for version, n in (("trained", nets[s]), ("averaged", mean[s])):
                            r = look(n, s)
                            if not u and max(r["from_agent_on_retry"], r["from_agent_on_plain"], r["weights_moved"]) > 1e-6:
                                raise ValueError("%s, %s side doesn't start as the agent: %s" % (game, s, r))
                            row = {"update": u, "side": s, "version": version, **r, "learning_error": sums[s] / max(1, (u - 1) % recipe.look + 1) if u else None, "seconds": round(time.time() - t0, 1), "waited_s": round(pools[s].waited, 1), **{k: round(v, 1) for k, v in spent.items()}, "played": pools[s].played, "card_gb": round(torch.mps.driver_allocated_memory() / 1e9, 2) if str(device) == "mps" else None}
                            log.write(json.dumps(row) + "\n")
                            if u and (s not in best or r["error"] < best[s]["error"]):
                                best[s] = row
                            last[s] = row  # the averaged weights come second: these play
                        sums[s] = 0.0
                        print("%s round %d: %s" % (game, round_, json.dumps(row)), flush=True)
                    log.flush()
                if u == recipe.updates:
                    break
                for s in SIDES:
                    x, who = pools[s].batch()
                    t = time.time()
                    x, b = chw(x), label(s, who)
                    x = shifted(x, shifts[s].integers(-recipe.shift, recipe.shift + 1, (len(x), 2)))
                    spent["copy_s"] += time.time() - t
                    t = time.time()
                    opts[s].param_groups[0]["lr"] = rate(recipe, u)
                    loss = -out(nets[s], x).gather(1, b[:, None]).mean()
                    opts[s].zero_grad(set_to_none=True)
                    loss.backward()
                    torch.nn.utils.clip_grad_norm_(nets[s].parameters(), recipe.clip)
                    opts[s].step()
                    with torch.no_grad():
                        k = min(recipe.average, (u + 1) / (u + 10))
                        for a, v in zip(mean[s].parameters(), nets[s].parameters()):
                            a.lerp_(v, 1 - k)
                    sums[s] += float(loss.detach())
                    spent["learn_s"] += time.time() - t
        finally:
            for p in pools.values():
                p.close()
    for s in SIDES:
        path, weights = net_path(work, game, s, round_), {k: v.detach().to("cpu", copy=True) for k, v in mean[s].state_dict().items()}
        torch.save(weights, path + ".pt.tmp")
        again = player.network(spec)
        again.load_state_dict(torch.load(path + ".pt.tmp", map_location="cpu", weights_only=True))
        x = aside[s][0][:256]
        with torch.no_grad():
            there = out(mean[s].eval(), chw(x)).cpu()
            here = F.log_softmax(again.eval()(torch.from_numpy(np.ascontiguousarray(x.transpose(0, 3, 1, 2))), None, torch.zeros(len(x)), torch.zeros(len(x), dtype=torch.long))[0][:, torch.from_numpy(can)], -1)
        off = float((there - here).abs().max())
        print("%s round %d, %s side: saved, largest difference of a log probability on the processor %.1e" % (game, round_, s, off), flush=True)
        if not off <= SAME:
            raise NotFinite("%s, %s side: the saved network differs by %s on the processor" % (game, s, off))
        os.replace(path + ".pt.tmp", path + ".pt")
        data.save(path + ".json", {"game": game, "side": s, "round": round_, "played": last[s], "lowest_error": best[s], "decisions": sides[s].decisions, "learning_games": len(sides[s].learn), "aside_games": [games[s][j].name for j in sides[s].aside], "agent_load_gap": gap, "off_on_processor": off, "device": str(device), "recipe": dataclasses.asdict(recipe)})
    os.remove(aside_path(work, game, round_))  # up to 0.4 GB, and quick to make again


def blown_up(places, work, game, round_, seeds, recipe, device):
    """Raises unless a training with an endless learning rate is noticed, before it leaves a network."""
    try:
        train(places, work, game, round_, seeds, dataclasses.replace(recipe, rate=float("inf")), device)
    except NotFinite as x:
        print("as it must: %s" % x, flush=True)
    else:
        raise RuntimeError("a training that isn't finite went through")
    if any(os.path.exists(net_path(work, game, s, round_) + ".pt") for s in SIDES):
        raise RuntimeError("a training that isn't finite left a network")


def dead_worker(places, work, game, seeds, recipe):
    """Raises unless a pool notices that its playback process has died."""
    pool = Pool(places, work, game, "retry", 1, seeds, recipe, 0)
    try:
        pool.batch()
        pool.process.kill()
        pool.process.join()
        while True:
            pool.batch()
    except WorkerDied as x:
        print("as it must: %s" % x, flush=True)
    finally:
        pool.close()
