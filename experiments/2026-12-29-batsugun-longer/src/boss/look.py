"""What must hold on the real games before any training (plan.md, "Checks before the training"; `run.sh --stage look`, on the Mac): Gunbird and Gunhed play and pay as with the code and the harness that
trained their agents; our entry of Batsugun reads what the harness's own config reads, in all 14 stages; its pay is the plan's rule, worked out here a second time from the rows; both frame rates count
alike. A process can load only one emulator core, so every part with one runs in a process of its own."""

from __future__ import annotations

import concurrent.futures
import dataclasses
import json
import multiprocessing
import os
import subprocess
import sys
import tempfile

import numpy as np

from hold import reward as H
from scoring import game as G

from . import env, pay, progress, reward, same, scheduler, settings, stage, trace

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_OTHER = lambda name: os.path.normpath(os.path.join(SRC, "..", "..", name, "src"))  # noqa: E731
TRAINED_BY = {"gunbird": _OTHER("2026-12-26-power-habit"), "gunhed": _OTHER("2026-12-26-gunhed-color")}
"""{game: the code that trained the agents which learned it alone}."""
RANDOM, FIRE, IDLE = "random", "fire", "idle"
"""Players of Batsugun: random buttons with ships that can be lost; a ship that can't be hit and always shoots, or never does."""


def beside(spec, *what, src, harness=None):
    """[what `beside.py` found with this code, with the other's]. ``harness``: a checkout of the harness that the other one plays on, None for this one's."""
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        for k, s in enumerate((SRC, src)):
            path = os.path.join(tmp, "%d.json" % k)
            more = ["harness=" + harness] if k and harness else []
            subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", os.path.join(SRC, "beside.py"), s, json.dumps(spec), path, *what, *more], check=True, timeout=1800)
            with open(path, encoding="utf-8") as f:
                out.append(json.load(f))
    return out


def differs(ours, theirs, at=""):
    """[where ``ours`` isn't what ``theirs`` says]: a count that only this code has is no difference."""
    if isinstance(theirs, dict) and isinstance(ours, dict):
        return [x for k in theirs for x in (differs(ours[k], theirs[k], "%s/%s" % (at, k)) if k in ours else ["%s/%s is missing" % (at, k)])]
    if isinstance(theirs, list) and isinstance(ours, list) and len(ours) == len(theirs):
        return [x for k, (a, b) in enumerate(zip(ours, theirs)) for x in differs(a, b, "%s/%d" % (at, k))]
    return [] if ours == theirs or ours != ours and theirs != theirs else ["%s: %s, not %s" % (at, str(ours)[:60], str(theirs)[:60])]


READS = ("lives", "stage", "playing", "boss", "score", "bombs", "scroll")
"""The fields of our entry that the harness's own config of the game has, under the same names in its [ram]."""


def entry(e, info):
    """[(a field, ours, the harness's)] that differ now."""
    now = dict(zip(e.about.columns, e.about.read(e.unwrapped.memory(G.SYSTEM_RAM))))
    return [(k, now[k], int(info["ram"][k])) for k in READS if now[k] != int(info["ram"][k])]


def by_the_rule(about, rows, took):
    """{"ground", "stage", "scored", "lost", "over": per step what the plan pays for}, from the rows alone and without the training's code: a stop begins with a step in play that finds no new ground, and ends
    with a stage passed, the last ship, or 120 frames of new ground that no such step interrupts. All steps of a stop, the one that ends it too, share the 100 paid hits."""
    at = {n: np.array([r[i] for r in rows]) for i, n in enumerate(about.columns)}
    n, out = len(rows) - 1, {}
    play, alive = at["playing"][1:] > 0, at["lives"][1:] > 0
    up = lambda k: np.diff(at[k]) > 0  # noqa: E731
    out["ground"] = np.where(play & (at["boss"][1:] == 0) & (np.diff(at["scroll"]) != 0), took[1:], 0)
    out["stage"], fell = np.maximum(0, np.diff(at["stage"])), -np.diff(at["lives"])
    out["over"] = ((at["lives"][1:] == 0) & (at["lives"][:-1] > 0)).astype(int)
    out["lost"] = (((fell == 1) | (out["over"] > 0)) & (at["playing"][:-1] == 1)).astype(int)
    out["scored"], hit = np.zeros(n, int), up("score") & play & alive
    stop, hits, way = False, 0, 0
    for t in range(n):
        ends = False
        if not alive[t] or out["stage"][t]:
            ends = stop
        elif play[t] and out["ground"][t]:
            way += took[t + 1]
            ends = stop and way >= 120
        elif play[t]:
            stop, way = True, 0
        out["scored"][t] = hit[t] and not (stop and hits >= 100)
        hits += int(out["scored"][t]) if stop else 0
        if ends:
            stop = False
        if not stop:
            hits, way = 0, 0
    return out


PAYS = {"ground": 0.01, "stage": 10.0, "scored": 0.1, "lost": -1.0, "over": -5.0}
"""The plan's table."""


def paid_right(about, rows, took, counts, paid):
    """{"steps", "different": steps paid otherwise than `by_the_rule`, "in_fights": the steps of the boss fights, "for_nothing": those of them that paid for ground, or for a hit without points, "most": the hits
    that one fight paid, at most}. ``paid``: the reward of every step."""
    rule = by_the_rule(about, rows, took)
    at = {n: np.array([r[i] for r in rows]) for i, n in enumerate(about.columns)}
    want = sum(w * rule[k] for k, w in PAYS.items())
    fight, ground, hits = (at["boss"][1:] > 0) & (at["playing"][1:] > 0), np.array([c["scroll"] for c in counts]), np.array([c["scored-steps"] for c in counts])
    begins = np.cumsum(fight & ~np.concatenate([[False], fight[:-1]]))
    return {
        "steps": len(counts), "different": int((np.abs(want - np.array(paid)) > 1e-9).sum()), "in_fights": int(fight.sum()), "for_nothing": int((fight & ((ground > 0) | (hits > 0) & (np.diff(at["score"]) <= 0))).sum()),
        "most": max((int(hits[fight & (begins == k)].sum()) for k in range(1, int(begins.max()) + 1)), default=0),
    }


class Kept(env.Training):
    """The training's environment, which keeps every row, what it counted and what it paid, and where our entry reads otherwise than the harness."""

    def begin(self, row, word):
        super().begin(row, word)
        self.rows, self.took, self.counts, self.pays = [row], [0], [], []

    def counted(self, row, word, frames):
        before, had = dict(self.terms), self.paid
        super().counted(row, word, frames)
        self.rows.append(row)
        self.took.append(frames)
        self.counts.append({k: v - before.get(k, 0) for k, v in self.terms.items()})
        self.pays.append(self.paid - had)


def kept(spec, arm):
    a = settings.ARMS[arm]
    return Kept(env.base(spec), spec.about, a, reward.weights(), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT), getattr(pay, settings.RULES))


SHIELD = 0x141F
"""Batsugun's memory (the harness's games/batsugunsp/README.md): the ship can't be hit while this isn't 0."""


def write(e, at, value):
    """Sets one byte of the work RAM through a savestate, as `scoring.cores.poke` does."""
    core = e.unwrapped._core
    ram, state = bytes(core.memory(G.SYSTEM_RAM)), bytes(core.serialize())
    if state.count(ram) != 1:
        raise ValueError("the RAM isn't once in the savestate")
    want = ram[:at] + bytes([value]) + ram[at + 1 :]
    core.unserialize(state.replace(ram, want))
    if bytes(core.memory(G.SYSTEM_RAM)) != want:
        raise ValueError("a change didn't take, or changed something else")


def played(spec, arm, player, seeds, stages=None):
    """What whole games of Batsugun show: `paid_right`'s, how often our entry read otherwise than the harness, and what happened. ``stages``: a game also ends once so many are passed."""
    e, can, shot, bomb = kept(spec, arm), np.flatnonzero(env.allowed(spec)), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT)
    buttons = {RANDOM: can, FIRE: [a for a in can if shot[a] and not bomb[a]], IDLE: [a for a in can if not shot[a] and not bomb[a]]}[player]
    out, wrong, reads, last = [], [], 0, None
    try:
        for seed in seeds:
            rng, over, k = np.random.default_rng([seed, 7]), False, 0
            e.reset(seed=seed)
            while not over and (stages is None or e.counter.row["stage"] < stages):
                if player != RANDOM and e.unwrapped.memory(G.SYSTEM_RAM)[SHIELD] < 60:
                    write(e, SHIELD, 0xAA)
                if k % (1 if player == RANDOM else 5) == 0:
                    action = int(rng.choice(buttons))
                for _ in range(settings.UNIT // settings.ARMS[arm].every):
                    if not over:
                        _, _, terminated, truncated, info = e.step(action)
                        over, reads = terminated or truncated, reads + 1
                        wrong.extend(entry(e, info))
                k += 1
            last = e.rows, e.took, e.counts, e.pays
            count = lambda k: sum(c[k] for c in e.counts)  # noqa: E731
            out.append({**paid_right(spec.about, *last), "lost": count("lost"), "bosses": count("clears"), "beaten": count("kills"), "stages": count("stage"), "passed": e.rows[-1][spec.about.columns.index("stage")], "bombs_got": count("got_b")})
        found = {k: (max if k in ("most", "passed") else sum)(x[k] for x in out) for k in out[0]}
        return {"games": len(out), "reads": reads, **found, "read_otherwise": len(wrong), "first": [str(w) for w in wrong[:3]], "unnoticed": planted(spec.about, e, last, info)}
    finally:
        e.close()


def planted(about, e, last, info):
    """[the faults, each put on purpose into the last game's pay or into our entry, that nothing noticed]."""
    rows, took, counts, pays = last
    boss, scroll, score = (about.columns.index(k) for k in ("boss", "scroll", "score"))
    seen = [list(r) for r in rows]
    for t, r in enumerate(seen):  # a fight that passes for the way
        if r[boss]:
            r[boss], r[scroll] = 0, t + 1
    small = [list(r) for r in rows]
    for t, r in enumerate(small):  # points in every step
        r[score] = t
    missed = []
    fights = any(r[boss] for r in rows)
    for name, use in ((("ground paid in a fight", seen),) if fights else ()) + (("a hit paid without points", small),):
        c, had, got = reward.Counter(about, getattr(pay, settings.RULES)), [], []
        c.begin(use[0], 0)
        for now, frames in zip(use[1:], took[1:]):
            had.append(c.step(now, 0, frames))
            got.append(reward.pay(reward.weights(), had[-1]))
        found = paid_right(about, rows, took, had, got)
        if not found["different"] or fights and not found["for_nothing"]:
            missed.append(name)
    if not paid_right(about, rows, took, counts, [p + (k == len(pays) // 2) for k, p in enumerate(pays)])["different"]:
        missed.append("one step paid otherwise")
    was, e.about = e.about, dataclasses.replace(about, fields=tuple((k, G.Field(0x139A) if k == "bombs" else f) for k, f in about.fields))  # the bombs read where the ships are
    try:
        if e.unwrapped.memory(G.SYSTEM_RAM)[0x139A] == e.unwrapped.memory(G.SYSTEM_RAM)[0x1414]:
            write(e, 0x1414, 9)
            info = {"ram": {**info["ram"], "bombs": 9}}
        if not entry(e, info):
            missed.append("a field read at another's place")
    finally:
        e.about = was
    return missed


def judged(player, x, whole=False):
    """[what is wrong] with what `played` found."""
    why = []
    if x["different"] or x["for_nothing"] or x["most"] > H.SCORED_MOST:
        why.append("Batsugun, %s: something is paid otherwise than the rule says: %s" % (player, x))
    if x["read_otherwise"] or not x["reads"]:
        why.append("Batsugun's entry reads otherwise than the harness: %s" % x["first"])
    if x["unnoticed"]:
        why.append("Batsugun, %s: planted faults that nothing noticed: %s" % (player, ", ".join(x["unnoticed"])))
    if player == RANDOM and (x["lost"] != 3 * x["games"] or x["bombs_got"] > x["lost"]):
        why.append("Batsugun, random: %d ships lost in %d games of three, and %d bombs counted as found" % (x["lost"], x["games"], x["bombs_got"]))
    if player != RANDOM and (not x["stages"] or x["bosses"] < x["stages"] - 1 or x["lost"]):
        why.append("Batsugun, %s: the ship that can't be hit got nowhere, or was lost: %s" % (player, x))
    if player == FIRE and x["beaten"] < x["bosses"] - 1 or player == IDLE and x["beaten"]:
        why.append("Batsugun, %s: %d of %d bosses count as beaten" % (player, x["beaten"], x["bosses"]))
    if whole and x["stages"] < 14:
        why.append("Batsugun: the whole game passed %d of 14 stages" % x["stages"])
    return why


def filmed(spec, seed=1000):
    """{"frames": of the video of a whole random game, "noticed": whether the same game with another button in its middle is refused}: `boss.film`, as the test games use it."""
    from . import film, play

    with tempfile.TemporaryDirectory() as tmp:
        kept, rng, can = trace.Trace(spec.about), np.random.default_rng(seed), np.flatnonzero(env.allowed(spec))
        e = play.watched(spec, "four", trace=kept, values=[0.0])
        try:
            e.reset(seed=seed)
            over = False
            while not over:
                _, _, terminated, truncated, _ = e.step(int(rng.choice(can)))
                over = terminated or truncated
            ended = {"score": int(e.counter.row["score"]), "frames": e.frame - e.began, "distance": e.total["scroll"]}
        finally:
            e.close()
        job = {"spec": spec, "arm": "four", "seed": seed, "trace": os.path.join(tmp, "game.npz"), "ended": ended, "out": os.path.join(tmp, "videos", "game.mp4")}
        kept.save(job["trace"])
        made = film.make(job)
        size = os.path.getsize(job["out"])
        half = len(kept.decisions) // 2
        kept.decisions[half : half + 60] = [int(can[0])] * 60
        kept.save(job["trace"])
        try:
            film.make(job)
        except film.Differs:
            return {"frames": made["frames"], "of": ended["frames"], "bytes": size, "noticed": True, "left": sorted(os.listdir(os.path.dirname(job["out"])))}
        return {"frames": made["frames"], "of": ended["frames"], "bytes": size, "noticed": False, "left": []}


def begins(spec, state):
    """A short training on a real game on the CPU, by the real scheduler and trainer, about 50 s of play, from new weights.
    {"why": [what is wrong], "entropy": of the first and the last ten iterations, ...}"""
    d = {"scale": "look-games", "device": "cpu", "state": state, "games": [spec.game], "spec": dict(game=spec.game, protocol=settings.PROTOCOL, data_dir=spec.data_dir, rom_dir=spec.rom_dir), "ram_cap_gb": 8.0, "silence_s": 600.0, "deadline": None, "hooks": {}}
    s, outcome, _, why, _ = stage.schedule(d, lambda: None, free_fn=lambda _: 500.0)
    name = s.ctx.scale.names[0]
    read = lambda f: progress.read_jsonl(os.path.join(s.ctx.run_dir(name), f))  # noqa: E731
    rows, feed, bad = read("curve.jsonl"), read("feed.jsonl"), [] if outcome == scheduler.DONE else ["it ended %s: %s" % (outcome, why)]
    if not feed:
        return {"why": bad or ["it logged nothing"]}
    seen = {k: sum(r["counted"].get(k, 0) for r in feed) for k in ("frames_before", "scroll", "scored-steps", "ships_before")}
    bad += ["it never %s" % w for k, w in (("frames_before", "played"), ("scroll", "was paid for ground"), ("scored-steps", "was paid for a score")) if not seen[k]]
    if any(k.startswith("weapon_frames:") for r in feed for k in r["counted"]) != ("weapon" in spec.about.columns):
        bad.append("the counts are of another game")
    if any(not np.isfinite(r[k]) for r in rows for k in ("pg_loss", "v_loss", "entropy", "grad_norm")):
        bad.append("a loss isn't finite")
    began = progress.read_json(os.path.join(s.ctx.run_dir(name), "started.json"))
    if began["optimizer"] != 0 or abs(rows[0]["lr"] - settings.RATE) > 1e-12:
        bad.append("it began otherwise: %s, rate %s" % (began, rows[0]["lr"]))
    mean = lambda xs: round(sum(r["entropy"] for r in xs) / len(xs), 3)  # noqa: E731
    return {"why": bad, "iterations": len(rows), "counted": seen, "actions": sum(s.ctx.mask), "entropy": [mean(rows[:10]), mean(rows[-10:])]}


def apart(what, *args):
    """``what(*args)`` in a process of its own: each loads one emulator core."""
    with concurrent.futures.ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn")) as pool:
        return pool.submit(what, *args).result()


def run(batsugun, others, harness, *, games=6, most=8000, stages=14, log=print):
    """{"passed", "why", the numbers}. ``batsugun``: its `env.Spec`, ``others``: Gunbird's and Gunhed's; ``harness``: a built checkout of the harness that trained those two."""
    why, control = [], {"differences": 0, "games": 0, "decisions": 0}
    for spec in others:
        ours, theirs = beside({"game": spec.game, "data_dir": spec.data_dir, "rom_dir": spec.rom_dir, "seeds": list(range(games)), "most": most}, src=TRAINED_BY[spec.game], harness=harness)
        wrong, every = differs(ours, theirs), [g for a in theirs.values() for g in a["games"]]
        found = {"differences": len(wrong), "games": len(every), "decisions": sum(g["decisions"] for g in every)}
        log("%s against the code and the harness that trained its agents: %s %s" % (spec.game, found, wrong[:3]))
        control = {k: v + found[k] for k, v in control.items()}
        if wrong or not sum(g["over"] for g in every) or not any(g["paid"] > 0 for g in every):
            why.append("%s doesn't play and pay as before: %s" % (spec.game, wrong[:3] or "no game ended or paid"))
        one = next(iter(theirs.values()))["games"][0]
        one["paid"] += 0.01
        if len(differs(ours, theirs)) != len(wrong) + 1:
            why.append("%s: another pay, planted, isn't noticed" % spec.game)
    found = {}
    for name, arm, player, seeds, until in (
        ("random", "four", RANDOM, range(1000, 1000 + 2 * games), None), ("random, 2 frames a decision", "two", RANDOM, range(1000, 1000 + games), None), ("a whole game", "four", FIRE, [1], stages),
        ("never shooting", "four", IDLE, [1], min(3, stages)), ("shooting, 2 frames a decision", "two", FIRE, [2], min(2, stages)),
    ):
        found[name] = apart(played, batsugun, arm, player, seeds, until)
        log("Batsugun, %s: %s" % (name, found[name]))
        why += judged(player, found[name], whole=until == stages)
    video = apart(filmed, batsugun)
    log("Batsugun, the video of a game: %s" % video)
    if not video["noticed"] or not video["bytes"] or video["frames"] < video["of"] // 2 or video["left"] != ["game.mp4"]:
        why.append("the video of a test game: %s" % video)
    with tempfile.TemporaryDirectory() as tmp:
        begun = begins(batsugun, os.path.join(tmp, "state"))
    log("a short training on Batsugun: %s" % begun)
    why += ["the short training: %s" % w for w in begun["why"]]
    alike = apart(same.play, batsugun, range(2), most // 2)
    log("Batsugun, the same buttons at both frame rates: %s" % alike)
    if alike["differences"] or not alike["ended"]:
        why.append("Batsugun counts differently at the two frame rates: %s" % alike["differences"][:3])
    return {"passed": not why, "why": why, "control": control, "batsugun": found, "begins": begun, "video": video, "alike": {k: v if k != "differences" else len(v) for k, v in alike.items()}}
