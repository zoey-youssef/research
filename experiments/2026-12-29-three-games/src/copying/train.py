"""Trains the copies: one of each game's teacher alone, and one of all of them at once, side by side and on the very same batches. Everything of a run is under one folder, and a stopped run goes on
from its last measurement."""

from __future__ import annotations

import concurrent.futures
import dataclasses
import json
import multiprocessing
import os
import shutil
import time

import numpy as np
import torch

from boss import env, model, progress
from gthrun import resume

from . import plan, stream, teachers

ALIGNED = 1e-4
"""The mean distance between a teacher's stored odds and what it says on the played-back pictures: more means that pictures and odds don't belong together."""
LEAST_GB = 3.5
"""Disk that stays free."""
CLIP = 0.5


class Refused(RuntimeError):
    pass


def disk_ok(folder):
    free = shutil.disk_usage(folder).free / 1e9
    if free < LEAST_GB:
        raise Refused("only %.1f GB of disk are free, under %.1f" % (free, LEAST_GB))


def picks_of(odds, seeds, n):
    """{seed: sorted decisions}: ``n`` decisions of the games ``seeds``, drawn once."""
    every = [(s, k) for s in seeds for k in range(len(odds[s]))]
    if len(every) < n:
        raise ValueError("%d decisions in the games aside, under %d" % (len(every), n))
    out = {}
    for i in np.random.default_rng(1).choice(len(every), n, replace=False):
        out.setdefault(every[i][0], []).append(every[i][1])
    return {s: sorted(ks) for s, ks in out.items()}


class Net:
    """A policy that only its choices are asked of, and its optimizer."""

    def __init__(self, policy, columns, device):
        self.policy, self.device = policy.to(device), device
        self.columns = torch.from_numpy(columns.astype(np.int64)).to(device)
        self.opt = torch.optim.Adam(self.policy.parameters(), lr=plan.RATE, eps=1e-5)

    def logp(self, x):
        n = len(x)
        logits = self.policy(x, self.policy.initial_state(n, self.device), torch.zeros(n, device=self.device), torch.zeros(n, dtype=torch.long, device=self.device))[0]
        return torch.log_softmax(logits[:, self.columns], -1)

    def learn(self, batches, lr):
        """One step on ``batches``, [(pictures, the teacher's odds)], one of each game: the mean of their gradients. Returns each batch's error, on the device."""
        for group in self.opt.param_groups:
            group["lr"] = lr
        self.opt.zero_grad(set_to_none=True)
        losses = []
        for x, p in batches:
            loss = -(p * self.logp(x)).sum(1).mean()
            (loss / len(batches)).backward()
            losses.append(loss.detach())
        torch.nn.utils.clip_grad_norm_(self.policy.parameters(), CLIP)
        self.opt.step()
        return torch.stack(losses)

    @torch.no_grad()
    def distance(self, pictures, p, part=256):
        """The mean over ``pictures`` ([n, H, W, C], uint8, perhaps mapped from a file) of the Kullback-Leibler distance from the teacher's odds ``p`` to the policy's."""
        was, total = self.policy.training, 0.0
        self.policy.eval()
        for i in range(0, len(pictures), part):
            q, want = self.logp(chw(np.array(pictures[i : i + part]), self.device)), p[i : i + part]
            total += float(torch.where(want > 0, want * (want.clamp_min(1e-30).log() - q), 0.0).sum())
        self.policy.train(was)
        return total / len(pictures)


def chw(pictures, device):
    return torch.from_numpy(pictures).to(device).permute(0, 3, 1, 2).contiguous()


def aligned(net, pictures, p, late, game):
    """Refuses pictures on which the teacher ``net`` doesn't say what was stored, ``p``; also when the check couldn't tell: when the odds of the decisions before, ``late``, would pass too."""
    gap, other = net.distance(pictures, p), net.distance(pictures, late)
    if not abs(gap) < ALIGNED:
        raise Refused("%s: on the played-back pictures its teacher is %.3g away from its stored odds" % (game, gap))
    if not other > 10 * ALIGNED:
        raise Refused("%s: its stored odds of one decision before are only %.3g away: this says nothing" % (game, other))
    return gap, other


def make_asides(specs, folders, picks, at):
    """Each game's pictures from the games kept aside, in files; one process a game. Returns {game: (the mapped file, its rows)}."""
    jobs = {}
    pools = [concurrent.futures.ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn")) for _ in specs]
    try:
        for pool, spec in zip(pools, specs):
            jobs[spec.game] = pool.submit(stream.aside, spec, folders[spec.game], picks[spec.game], at("aside-%s.npy" % spec.game))
        return {g: (np.load(at("aside-%s.npy" % g), mmap_mode="r"), job.result()) for g, job in ((g, j) for g, j in jobs.items() if j.result() is not None)}
    finally:
        for pool in pools:
            pool.shutdown(cancel_futures=True)


def memory(device, guard):
    """{"card": the graphics memory that the process holds, "private": the most private memory of all processes so far}, in GB."""
    card = torch.mps.driver_allocated_memory() if device.type == "mps" else 0
    return {"card": round(card / 1e9, 2), "private": round(guard.overall_peak / 1e9, 2)}


def state_of(nets, done, best, untrained, of):
    return {"of": of, "nets": {k: {"policy": n.policy.state_dict(), "opt": n.opt.state_dict()} for k, n in nets.items()}, "done": done, "best": best, "untrained": untrained}


def run(specs, found, folders, at, scale, device, *, log, guard, code, rounds=2, die_at=None):
    """Trains for ``rounds`` rounds, the second only after another word than "room enough", and returns {"reading", "rounds", ...}. ``specs``: the games' `boss.env.Spec`; ``found``: {game: its teacher's file, as
    `teachers.find` gives}; ``folders``: {game: its played games}; ``at``: a path in the run's own folder. ``code``: the fingerprint of the code; a stored state of other code, teachers or scale is refused."""
    specs = [teachers.spec_of(s) for s in specs]
    env.alike(specs)
    games, mask, name = [s.game for s in specs], env.allowed(specs[0]), "+".join(s.game for s in specs)
    hwc = (*specs[0].settings["obs_size"], stream.shape(specs[0])[2] // 4)
    os.makedirs(at(), exist_ok=True)
    disk_ok(at())
    guard.check()
    seeds = range(teachers.SEED, teachers.SEED + scale.games)
    apart, rest = plan.split(seeds, scale.aside)
    odds, columns = {}, None
    for g in games:
        odds[g], of = teachers.odds(folders[g], seeds)
        if columns is not None and not np.array_equal(columns, of):
            raise Refused("%s has other choices than %s" % (g, games[0]))
        columns = of
    batch_odds = lambda g, rows: torch.from_numpy(np.stack([odds[g][s][k] for s, k in rows])).to(device)  # noqa: E731

    t = time.time()
    asides = make_asides(specs, folders, {g: picks_of(odds[g], apart, scale.looked) for g in games}, at)
    looked = {g: (x, batch_odds(g, rows)) for g, (x, rows) in asides.items()}
    for g in games:
        teacher = model.make_policy(hwc, mask, name)
        teacher.load_state_dict(resume.load_ckpt(found[g]["path"])["policy"])
        before = batch_odds(g, [(s, max(0, k - 1)) for s, k in asides[g][1]])
        log("%s: the teacher on the played-back pictures is %.2g from its stored odds, and %.2g from those of one decision before" % (g, *aligned(Net(teacher, columns, device), *looked[g], before, g)))
        del teacher
    log("pictures aside: %.0f s" % (time.time() - t))

    torch.manual_seed(0)
    first = model.make_policy(hwc, mask, name).state_dict()
    nets = {}
    for k in (*games, plan.JOINT):
        policy = model.make_policy(hwc, mask, name)
        policy.load_state_dict(first)
        nets[k] = Net(policy, columns, device)
    has = {k: games if k == plan.JOINT else [k] for k in nets}
    done, best, untrained, state = 0, {}, None, at("state.pt")
    of = {"code": code, "teachers": {g: found[g]["sha256"] for g in games}, "scale": dataclasses.asdict(scale)}
    if os.path.exists(state):
        was = resume.load_ckpt(state)
        if was.get("of") != of:
            raise Refused("the stored state is of something else: %s" % sorted(k for k in of if (was.get("of") or {}).get(k) != of[k]))
        for k, n in nets.items():
            n.policy.load_state_dict(was["nets"][k]["policy"])
            n.opt.load_state_dict(was["nets"][k]["opt"])
        done, best, untrained = was["done"], was["best"], was["untrained"]
        rows = [x for x in progress.read_jsonl(at("curve.jsonl")) if x["update"] <= done]
        os.remove(at("curve.jsonl"))
        progress.append(at("curve.jsonl"), *rows)
        log("goes on after %d updates" % done)

    def look(u, trained):
        nonlocal untrained
        disk_ok(at())
        kl = {k: {g: n.distance(*looked[g]) for g in has[k]} for k, n in nets.items()}
        if untrained is None:
            untrained = {g: kl[plan.JOINT][g] for g in games}
            if any(kl[g][g] != untrained[g] for g in games):
                raise Refused("the copies don't begin alike: %s" % kl)
        for k, n in nets.items():
            error = sum(kl[k].values())  # the teacher's own randomness is the same for every version
            if not np.isfinite(error):
                raise Refused("%s: a distance that isn't finite after %d updates" % (k, u))
            if k not in best or error < best[k]["error"]:
                best[k] = {"error": error, "update": u, "distance": kl[k], "closed": {g: plan.closed(x, untrained[g]) for g, x in kl[k].items()}}
                resume.save_ckpt(at("copy-%s.pt" % k), {"policy": model.cpu_state(n.policy), **best[k]})
        closed = {k: {g: plan.closed(x, untrained[g]) for g, x in v.items()} for k, v in kl.items()}
        progress.append(at("curve.jsonl"), {"update": u, "t": time.time(), "distance": kl, "closed": closed, "memory_gb": memory(device, guard), **trained})
        resume.save_ckpt(state, state_of(nets, u, best, untrained, of))
        log("%5d updates: joint %s; alone %s; %s; %s" % (u, " ".join("%s %.3f" % x for x in closed[plan.JOINT].items()), " ".join("%s %.3f" % (g, closed[g][g]) for g in games), json.dumps(trained.get("seconds", {})), json.dumps(memory(device, guard))))

    def word():
        joint, single = best[plan.JOINT]["closed"], {g: best[g]["closed"][g] for g in games}
        return {"reading": plan.reading(joint, single), "joint": joint, "single": single, "tight": plan.tight(joint, single), "kept_at": {k: b["update"] for k, b in best.items()}}

    out = progress.read_json(at("read.json")) if os.path.exists(at("read.json")) else {"rounds": []}
    out["rounds"] = [r for r in out["rounds"] if r["updates"] <= done]
    ctx, pools = multiprocessing.get_context("spawn"), {}
    try:
        for turn in range(rounds):
            end = (turn + 1) * scale.updates
            if done < end:
                if not pools:
                    # after a stop the draws go on with other numbers, so that nothing is learned twice in the same order
                    pools = {s.game: stream.Pool(ctx, s, folders[s.game], rest, scale, 100 * (i + 1) + done // scale.look) for i, s in enumerate(specs)}
                if done == 0:
                    look(0, {})
                seconds, losses, since = dict.fromkeys(("wait", "copy", "learn"), 0.0), [], time.time()
                while done < end:
                    guard.check()
                    if die_at == done:
                        os._exit(9)
                    a = time.time()
                    drawn = {g: pools[g].draw() for g in games}
                    b = time.time()
                    batch = {g: (chw(x, device), batch_odds(g, rows)) for g, (x, rows, _) in drawn.items()}
                    for g in games:
                        pools[g].give_back(drawn[g][2])
                    c = time.time()
                    lr = plan.rate(done, scale.updates)
                    losses.append(torch.cat([n.learn([batch[g] for g in has[k]], lr) for k, n in nets.items()]).cpu())  # waits for the device once an update, for all four
                    done += 1
                    d = time.time()
                    for what, s in (("wait", b - a), ("copy", c - b), ("learn", d - c)):
                        seconds[what] += s
                    if done % scale.look == 0 or done == end:
                        order = [(k, g) for k in nets for g in has[k]]
                        look(done, {"lr": lr, "train": {"%s:%s" % (k, g): float(x) for (k, g), x in zip(order, torch.stack(losses).mean(0))}, "played": {g: pools[g].played for g in games}, "seconds": {**{k: round(v, 2) for k, v in seconds.items()}, "all": round(time.time() - since, 2)}, "updates": len(losses), "memory_gb": round(guard.overall_peak / 1e9, 2)})
                        seconds, losses, since = dict.fromkeys(seconds, 0.0), [], time.time()
            if len(out["rounds"]) <= turn:
                out["rounds"].append({"updates": end, **word()})
            out.update(out["rounds"][turn], untrained=untrained)
            progress.write_json(at("read.json"), out)
            log("after %d updates: %s" % (end, out["reading"]))
            if out["reading"] == plan.ENOUGH:
                break
    finally:
        for p in pools.values():
            p.close()
    return out
