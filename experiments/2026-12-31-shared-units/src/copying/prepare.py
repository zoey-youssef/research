"""The data of every step: the stored games, held to their hash, the pictures kept aside, and the two checks that they are what plan.md says. Done once; `Data` then reads it."""

from __future__ import annotations

import concurrent.futures
import hashlib
import multiprocessing
import os
import shutil

import numpy as np
import torch
from gthrun import resume

from boss import env, progress

from . import nets, plan, stream, teachers

ALIGNED = 1e-4
"""The mean distance between a teacher's stored odds and what it says on the played-back pictures: more means that pictures and odds don't belong together."""
LEAST_GB = 3.5
"""Disk that stays free."""
MARKS, TRIAL = "marks", "trial"
"""The games kept aside for the marks, and those for the trial."""


class Refused(RuntimeError):
    """Something that trying again won't mend."""


def disk_ok(folder):
    free = shutil.disk_usage(folder).free / 1e9
    if free < LEAST_GB:
        raise Refused("only %.1f GB of disk are free, under %.1f" % (free, LEAST_GB))


def seeds_of(scale):
    return range(teachers.SEED, teachers.SEED + scale.games)


def fingerprint(folder, seeds):
    """SHA-256 over the hashes of the stored games in ``folder``."""
    h = hashlib.sha256()
    for s in seeds:
        path = os.path.join(folder, "%d.npz" % s)
        if not os.path.exists(path):
            raise Refused("the stored game %s isn't there" % path)
        h.update(bytes.fromhex(progress.sha256(path)))
    return h.hexdigest()


def picks_of(odds, seeds, n):
    """{seed: sorted decisions}: ``n`` decisions of the games ``seeds``, drawn once."""
    every = [(s, k) for s in seeds for k in range(len(odds[s]))]
    if len(every) < n:
        raise ValueError("%d decisions in the games aside, under %d" % (len(every), n))
    out = {}
    for i in np.random.default_rng(1).choice(len(every), n, replace=False):
        out.setdefault(every[i][0], []).append(every[i][1])
    return {s: sorted(ks) for s, ks in out.items()}


def chw(pictures, device):
    return torch.from_numpy(pictures).to(device).permute(0, 3, 1, 2).contiguous()


@torch.no_grad()
def distance(net, columns, pictures, p, device, number, part, wrong=None, scale_wrong=None):
    """The mean over ``pictures`` ([n, H, W, C], uint8, perhaps mapped from a file) of the Kullback-Leibler distance from the teacher's odds ``p`` to the network's. ``number``: the game's; ``wrong``: what its
    token is told instead, and ``scale_wrong`` what its scales and shifts are."""
    was, total = net.training, 0.0
    net.eval()
    for i in range(0, len(pictures), part):
        x, want = chw(np.array(pictures[i : i + part]), device), p[i : i + part]
        told = lambda k: torch.full((len(x),), number if k is None else k, dtype=torch.long, device=device)  # noqa: E731, B023
        q = torch.log_softmax(net(x, told(wrong), told(scale_wrong))[:, columns], -1)
        total += float(torch.where(want > 0, want * (want.clamp_min(1e-30).log() - q), 0.0).sum())
    net.train(was)
    return total / len(pictures)


class Data:
    """``specs``: {game: `boss.env.Spec`}; ``folders``: {game: its stored games}; ``at``: a path in the run's folder."""

    def __init__(self, specs, folders, at, scale, device):
        self.specs = {g: teachers.spec_of(s) for g, s in specs.items()}
        env.alike(list(self.specs.values()))
        one = next(iter(self.specs.values()))
        self.folders, self.at, self.scale, self.device = folders, at, scale, device
        self.mask, self.hwc = env.allowed(one), (*one.settings["obs_size"], stream.shape(one)[2] // 4)
        self.odds, of = {}, None
        for g in self.specs:
            self.odds[g], now = teachers.odds(folders[g], seeds_of(scale))
            if of is not None and not np.array_equal(of, now):
                raise Refused("%s has other choices than the games before it" % g)
            of = now
        self.columns = torch.from_numpy(of.astype(np.int64)).to(device)

    def batch_odds(self, game, rows):
        return torch.from_numpy(np.stack([self.odds[game][s][k] for s, k in rows])).to(self.device)

    def file(self, which, game):
        return self.at("aside", "%s-%s.npy" % (which, game))

    def picks(self, which, game):
        """[(seed, decision)]: the rows of `file`."""
        marks, own, _ = plan.split(seeds_of(self.scale), self.scale.aside)
        picks = picks_of(self.odds[game], marks if which == MARKS else own, self.scale.looked)
        return picks, [(s, k) for s in sorted(picks) for k in picks[s]]

    def aside(self, which, games):
        """{game: (the pictures, mapped, their odds)}."""
        return {g: (np.load(self.file(which, g), mmap_mode="r"), self.batch_odds(g, self.picks(which, g)[1])) for g in games}


def play(data, beat):
    """Makes the files of the pictures aside, one process for each: it holds one emulator."""
    jobs = [(MARKS, g) for g in data.specs] + [(TRIAL, plan.JUDGE)]
    pools = [concurrent.futures.ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn")) for _ in jobs]
    try:
        waiting = {pool.submit(stream.aside, data.specs[g], data.folders[g], data.picks(which, g)[0], data.file(which, g)): (which, g) for pool, (which, g) in zip(pools, jobs)}
        while waiting:
            done, _ = concurrent.futures.wait(waiting, timeout=1, return_when=concurrent.futures.FIRST_COMPLETED)
            for f in done:
                which, g = waiting.pop(f)
                if f.result() != data.picks(which, g)[1]:
                    raise Refused("%s's pictures aside have other rows" % g)
            beat()
    finally:
        for pool in pools:
            pool.shutdown(cancel_futures=True)


def aligned(net, data, which, game):
    """Refuses pictures on which the teacher ``net`` doesn't say what was stored; also when the check couldn't tell: when the odds of the decisions before would pass too."""
    (x, p), rows = data.aside(which, [game])[game], data.picks(which, game)[1]
    late = data.batch_odds(game, [(s, max(0, k - 1)) for s, k in rows])
    gap, other = (distance(net, data.columns, x, q, data.device, plan.number(game), 256) for q in (p, late))
    if not abs(gap) < ALIGNED:
        raise Refused("%s: on the played-back pictures its teacher is %.3g away from its stored odds" % (game, gap))
    if not other > 10 * ALIGNED:
        raise Refused("%s: its stored odds of one decision before are only %.3g away: this says nothing" % (game, other))
    return gap, other


def run(data, found, stored, yardstick, *, log, beat=lambda: None):
    """``found``: {game: its teacher's file, as `teachers.find` gives}; ``stored``: {game: `fingerprint`}; ``yardstick``: {game: the untrained distance}, or None to take what is measured (the smoke). Returns
    what `prepared.json` keeps."""
    os.makedirs(data.at("aside"), exist_ok=True)
    disk_ok(data.at())
    for g, want in stored.items():
        if fingerprint(data.folders[g], seeds_of(data.scale)) != want:
            raise Refused("%s: the stored games aren't those of the plan" % g)
    play(data, beat)
    for which, g in [(MARKS, g) for g in data.specs] + [(TRIAL, plan.JUDGE)]:
        teacher = nets.Today(data.hwc, data.mask)
        teacher.policy.load_state_dict(resume.load_ckpt(found[g]["path"])["policy"])
        log("%s, %s: the teacher on the played-back pictures is %.2g from its stored odds, and %.2g from those of one decision before" % (g, which, *aligned(teacher.to(data.device), data, which, g)))
        beat()
    first = nets.make(plan.T, data.hwc, data.mask, data.scale, 0).to(data.device)  # as the stored copies began
    now = {g: distance(first, data.columns, x, p, data.device, plan.number(g), 256) for g, (x, p) in data.aside(MARKS, data.specs).items()}
    if yardstick is None:
        yardstick = now
    far = {g: abs(now[g] - yardstick[g]) for g in now}
    if not max(far.values()) <= plan.NEAR_YARDSTICK:
        raise Refused("an untrained network is at %s, not at the yardstick %s" % (now, yardstick))
    log("an untrained network is at %s, the yardstick at %s" % (now, yardstick))
    return {"yardstick": yardstick, "untrained": now, "teachers": {g: x["sha256"] for g, x in found.items()}, "stored": stored}
