"""Do they still know Gunbird? (plan.md, "Before the training"): on the Mac's processor, without training. The eight networks that learnt Gunbird and then Strikers 1945 play Gunbird as they are; beside them
play the eight Gunbird networks they came from, and random play. All under training's rules, in training's own environment, one game a job, by `boss.zero.one`. Each finished game is a row of ``games.jsonl``,
so a test that was cut off goes on with the games that are left. It stops nothing and changes no mark of the training."""

from __future__ import annotations

import math
import os
import random
import time

from scoring import game as G

from . import marks, progress, start, zero

GAME = "gunbird"
GAMES, RANDOM_TIMES = 100, 4
"""Games a network, and how many times as many for random play."""
HALF = 0.5
"""With so much of the old skill left, or more, the page says `KNOWS`; under it, `PLAYS_ONE`."""
KNOWS, PLAYS_ONE, UNREAD = "knows two games", "has learnt two games and plays one", "can't be read: the networks they came from don't beat random play"
FOUND = "known.json"
RESAMPLES, RANGE = 2000, 0.95
LEARNT_BOTH = "gunbird, then s1945"
_PROBE = "5af6b4f3aa9096cafe93944aed0cd5e2fd8576340b8a4e6b23b0f9deec64d8ee"


def _net(seed, file, snapshot_id, sha256):
    return start.Net("2026-12-31-family-psikyo", "four-seed%d" % seed, LEARNT_BOTH, file, snapshot_id, sha256, _PROBE)


TWO = {
    "A1": _net(11, "20M-75070bf3.pt", "75070bf35bf94ab6b379e5a59c9c15c9", "16a08da39bcf019a5b76406a7700e3d2b22c00d053d07f2afdb3a121ec51664c"),
    "B2": _net(12, "20M-8eaee2ec.pt", "8eaee2ecce9d48409a01fd8f58b80a1a", "a08dcdf41834af9aff15876ee8fbef4f006617b36d697ad0255c3917fc0d09a1"),
    "C1": _net(13, "20M-531e587c.pt", "531e587c95ad40f5adb8f42c54150a93", "ca685cafad71cbe7f2eb38b3408bbff6d7b2e2af5facd7d4668f04887a96aa3a"),
    "D2": _net(14, "20M-c0d1d60a.pt", "c0d1d60abdc34a63a108ca899e050ffb", "3b7c307ad8cbc6239b3653bac6ea084c45a1db6cb84d44c5ac57cceb51708d36"),
    "A2": _net(15, "20M-f80463c0.pt", "f80463c0403e479e90d650fb8aef24d2", "a916ab6dd9b38d63ec2dd828805462ab6a42335a44193078a190208cbbbb5a4a"),
    "B1": _net(16, "20M-04a6ea36.pt", "04a6ea363e4642379c3ff83eee6b55fa", "65250bda341335a98cf604ccada912764b2fff83db5e2f46ab291130a6b5cfd7"),
    "C2": _net(17, "20M-0d2a9fb6.pt", "0d2a9fb6deb8463b8422b5ca1d81b02e", "1f15c570a7880a045983f08e4467a9372f52c0980cde526c4432ce60a0ee3d4c"),
    "D1": _net(18, "20M-1f16ea1d.pt", "1f16ea1d9f924efba6df23ab8eef3d26", "2154c1fa889d7358912adf0b4d37bf1fce8e513cfb572d00c5f792c8c954bb5b"),
}
"""{the network it came from (`boss.start.SOURCES`): the same network after 20M frames of Strikers 1945}, with the SHA-256 that plan.md's P8 is about."""


def two(key):
    """The player's name, and the folder's, of the network that ``key`` became."""
    return "two-" + key


def players():
    """[(name, kind, which stored network it needs)]"""
    return [(two(k), "source", two(k)) for k in TWO] + [(k, "source", k) for k in TWO] + [("random", "random", None)]


def games_of(kind, games=GAMES):
    return games * (RANDOM_TIMES if kind == "random" else 1)


def nets(folder):
    """{a player's network: `start.given`'s dict}: every file is there and the one that is named, or `start.Refused`."""
    named = {**start.SOURCES, **{two(k): n for k, n in TWO.items()}}
    return {need: start.given(folder, need, named) for _, _, need in players() if need}


def left(theirs, parents, rand):
    """How much of the old skill is left: random play's ships lost a minute minus theirs, over random play's minus their parents'. None when the parents don't beat random play."""
    return (rand - theirs) / (rand - parents) if rand - parents > 1e-9 * rand else None


def mean(numbers):
    """Of several networks' ships lost a minute: by logarithms, as every mean of this experiment is."""
    return math.exp(marks.mean([math.log(x) for x in numbers]))


def reading(theirs, parents, rand):
    """{"left", "said", "two", "parents", "random", "each": {key: what is left of that one}} of {key: number} of the eight networks, {key: number} of those they came from, and random play's number."""
    keys = sorted(TWO)
    if sorted(theirs) != keys or sorted(parents) != keys or not rand or any(not x for x in (*theirs.values(), *parents.values())):
        raise ValueError("it is read off the eight networks', their eight parents' and random play's numbers, each above 0")
    a, b = mean(theirs.values()), mean(parents.values())
    share = left(a, b, rand)
    said = UNREAD if share is None else KNOWS if share >= HALF else PLAYS_ONE
    return {"left": share, "said": said, "two": a, "parents": b, "random": rand, "each": {k: left(theirs[k], parents[k], rand) for k in keys}}


def ranges(by, fps, resamples=RESAMPLES, seed=0):
    """{"left": [low, high] at `RANGE`, "half": in how many of the resamples it is `HALF` or more, "resamples"}, by drawing again with replacement: the eight pairs of a network and its parent, each one's
    games, and random play's games."""
    rng, keys = random.Random(seed), list(TWO)

    def again(name):
        return zero.number(rng.choices(by[name], k=len(by[name])), fps)

    got = []
    for _ in range(resamples):
        drawn = rng.choices(keys, k=len(keys))
        theirs, parents, rand = [again(two(k)) for k in drawn], [again(k) for k in drawn], again("random")
        if None in theirs or None in parents or rand is None:
            continue
        share = left(mean(theirs), mean(parents), rand)
        if share is not None:
            got.append(share)
    got.sort()
    n = len(got)
    return {"resamples": n, "left": [got[int((1 - RANGE) / 2 * (n - 1))], got[int((1 + RANGE) / 2 * (n - 1))]] if n else None, "half": sum(1 for x in got if x >= HALF) / n if n else None}


def found(rows, games=GAMES, fps=None, resamples=RESAMPLES):
    """What the test found, of all its games' rows. Raises unless every player has all its games, once."""
    fps, by = fps or G.GAMES[GAME].fps, {}
    for r in rows:
        by.setdefault(r["player"], []).append(r)
    for name, kind, _ in players():
        if sorted(r["game"] for r in by.get(name, [])) != list(range(games_of(kind, games))):
            raise ValueError("%s has %d of its %d games" % (name, len(by.get(name, [])), games_of(kind, games)))
    table = {name: zero.summary(by[name], fps) for name, _, _ in players()}
    number = lambda name: table[name]["number"]  # noqa: E731
    return {"games": games, "random_games": games_of("random", games), "players": table, "reading": reading({k: number(two(k)) for k in TWO}, {k: number(k) for k in TWO}, number("random")),
            "ranges": ranges(by, fps, resamples), "play_s": sum(r["seconds"] for r in rows)}


def run(folder, spec, stored, *, games=GAMES, processes=2, resamples=RESAMPLES, log=print):
    """Plays what is left of the test into ``folder`` and returns `found`'s. ``stored``: `nets`'s, or made-up ones."""
    import multiprocessing

    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, zero.LOG)
    rows = progress.read_jsonl(path) if os.path.exists(path) else []
    done, t0 = {(r["player"], r["game"]) for r in rows}, time.time()
    # Game by game over all players, so that a test that is cut off has about as many games of each.
    jobs = [{"player": name, "kind": kind, "needs": need, "game": g, "games": games, "spec": spec, "sources": None, "net": stored.get(need), "odds": None}
            for g in range(games_of("random", games)) for name, kind, need in players() if g < games_of(kind, games) and (name, g) not in done]
    with multiprocessing.get_context("spawn").Pool(processes) as pool:
        for k, row in enumerate(pool.imap_unordered(zero.one, jobs), 1):
            progress.append(path, row)
            rows.append(row)
            if k % 50 == 0 or k == len(jobs):
                log("the Gunbird test: %d of %d games, %.0f s so far" % (k, len(jobs), time.time() - t0))
    return found(rows, games, spec.about.fps, resamples)
