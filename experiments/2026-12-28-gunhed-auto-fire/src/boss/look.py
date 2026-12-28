"""What must hold on the real games before any training (plan.md, "Checks before any training"; `run.sh --stage look`, on the Mac): Gunbird plays and pays as in power-habit's code; in Gunhed nothing is paid
on covered ground or twice, the pay of training is the rule's over the whole game, both frame rates count alike, and our entry reads what the harness's own config reads. A process can load only one
emulator core, so every part with one runs in a process of its own."""

from __future__ import annotations

import dataclasses
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

from hold import reward as H
from scoring import game as G
from scoring import cores, steps

from . import env, ground, pay, progress, reward, same, scheduler, settings, stage, trace

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HABIT = os.path.normpath(os.path.join(SRC, "..", "..", "2026-12-26-power-habit", "src"))
COLOR = os.path.normpath(os.path.join(SRC, "..", "..", "2026-12-26-gunhed-color", "src"))
"""The code that trained the agents which learned one game alone: Gunbird's and Gunhed's."""
STILL, STEER = "still", "steered"


def beside(spec, *what, src=(SRC, HABIT)):
    """[what `beside.py` found with this code, with the other]."""
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        for k, s in enumerate(src):
            path = os.path.join(tmp, "%d.json" % k)
            subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", os.path.join(SRC, "beside.py"), s, json.dumps(spec), path, *what], check=True, timeout=1800)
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


class Kept(env.Training):
    """The training's environment, which keeps every row and what it counted."""

    def begin(self, row, word):
        super().begin(row, word)
        self.rows, self.took, self.counts = [row], [0], []

    def counted(self, row, word, frames):
        before = dict(self.terms)
        super().counted(row, word, frames)
        self.rows.append(row)
        self.took.append(frames)
        self.counts.append({k: v - before.get(k, 0) for k, v in self.terms.items()})


def kept(spec, arm):
    a = settings.ARMS[arm]
    return Kept(env.base(spec), spec.about, a, reward.weights(), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT), getattr(pay, settings.RULES))


def one_game(e, choose, seed, most):
    """One game, ``choose()`` giving a button for every 4 frames; ``e`` keeps it."""
    e.reset(seed=seed)
    over = False
    while len(e.rows) <= most and not over:
        a = int(choose())
        for _ in range(settings.UNIT // (e.held * settings.PIECE)):
            if not over:
                _, _, terminated, truncated, _ = e.step(a)
                over = terminated or truncated


def tries(about, table, scored):
    """[(what a stop paid over all its tries, the scoring steps of its best try)] of a game, worked out from the rows alone: a stop is a place where the stage stands, a try ends when the ship is set back.
    ``scored``: the scoring steps paid. Only fights: elsewhere the rule about a stop's first and last frames would have to be written a second time."""
    rose, fight = np.concatenate([[False], np.diff(table["score"]) > 0]), (table["boss"] > 0) & (table["playing"] > 0)
    place, out, begun, was = table[G.PLACE], {}, 0, False
    for t in range(1, len(table)):
        if fight[t]:
            at = out.setdefault(int(place[t]), {"paid": 0, "tries": {}})
            begun += not was
            at["paid"] += int(scored[t - 1])
            at["tries"][begun] = at["tries"].get(begun, 0) + int(rose[t])
        was = bool(fight[t])
    return [(x["paid"], max(x["tries"].values())) for x in out.values()]


def nothing_twice(about, rows, took, counts):
    """{"steps", "covered": steps on covered ground, "paid_there": those of them that paid, "different": steps paid otherwise than `ground.paid` says of the whole game, "stops", "over": stops that paid
    more than their best try scored, or than a stop's limit, "most": the most one paid}."""
    table = steps.Table(about.columns, rows, took, [0] * len(rows), rows[0])
    new, scored, _ = ground.paid(table, about.fps)
    mine, again = (np.array([c[k] for c in counts]) for k in ("scroll", "scored-steps"))
    seen = np.where(table["playing"] > 0, table[G.PLACE], 0)
    covered = (table["playing"][1:] > 0) & (table[G.PLACE][1:] < np.maximum.accumulate(seen)[:-1])  # written out here, not taken from the rule's own code
    stops = tries(about, table, again)
    return {
        "steps": len(counts), "covered": int(covered.sum()), "paid_there": int((covered & ((mine > 0) | (again > 0))).sum()), "different": int(((mine != new) | (again != scored)).sum()), "stops": len(stops),
        "over": sum(p > min(best, H.SCORED_MOST) for p, best in stops), "most": max([p for p, _ in stops], default=0),
    }


def added(xs):
    return {k: (max if k == "most" else sum)(x[k] for x in xs) for k in xs[0]}


READS = {
    "stage": lambda r: r["stage"] - 1, "score": lambda r: r["score"], "bombs": lambda r: r["bombs"], "weapon": lambda r: r["weapon"], "power": lambda r: r["power"], "respawns": lambda r: r["respawns"], "state": lambda r: r["flying"],
    "lives": lambda r: 0 if r["game_over"] else r["lives"] + 1, "playing": lambda r: int(r["playing"] and r["mode"] == 0), G.PLACE: lambda r: r["position"],
}
"""What each field of Gunhed's entry is in the harness's own config of the game, by its [ram] names."""


def entry(e, info):
    """[(a field, ours, the harness's)] that differ now."""
    now = dict(zip(e.about.columns, e.look()[0]))
    out = [(k, now[k], int(f(info["ram"]))) for k, f in READS.items() if now[k] != int(f(info["ram"]))]
    fight = int(info["ram"]["fight"] >= 5)
    return out + ([("boss", now["boss"], fight)] if now["playing"] and now["boss"] != fight and not (fight and now[G.PLACE] % 100_000 < 200) else [])


SHIELD, IN_PLACE = 0x1310, 0x389
"""Gunhed's memory (the harness's games/gunhed/README.md): the ship can't be hit while the first is high, and the second is its stock of ships that come back in place."""
STEERED = dict(minis_reached=1, minis_passed=1, bosses_reached=1, stage=1, lost=3, in_place=1)
"""What a game of `steered` counts, by its script."""
STEER_SEED = 22
"""A game in which each of the three ships is hit before its moment is over."""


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


def steered(spec, arm, seed, most=16_000):
    """One game of Gunhed that goes where random play never does. The ship holds the shot, wanders and can't be hit, but for three times: in the first mini-boss, just behind it once that is beaten, and at
    the area's boss, there with a ship in stock that comes back in place. It ends a second after the area is cleared. Returns ({`nothing_twice`'s, `STEERED`'s
    counts and the reads that differ, as `played` has them}, the rows, how many frames each took)."""
    e, about, rng, wrong = kept(spec, arm), spec.about, np.random.default_rng(seed), []
    fire = env.shot_alone(spec)
    moves = [a for a in np.flatnonzero(env.allowed(spec)).tolist() if env.holds(spec, settings.SHOT_SLOT)[a] and not env.holds(spec, settings.BOMB_SLOT)[a]]
    try:
        e.reset(seed=seed)
        over, left, fought, after, action = False, ["mini", "behind", "boss"], 0, 0, fire
        while len(e.rows) <= most and not over and after < 15:
            now, memory = dict(zip(about.columns, e.rows[-1])), e.unwrapped.memory(G.SYSTEM_RAM)
            fight, mini = now["boss"] and now["playing"], about.mini(now[G.PLACE])
            fought = fought + 1 if fight else 0
            past = now["playing"] and not fight and any(m < now[G.PLACE] <= m + 2000 for m in about.minis)
            there = {"mini": fight and mini and fought > 60, "behind": past, "boss": fight and not mini and fought > 60}
            if left and there[left[0]]:
                if left[0] == "boss" and not now["respawns"]:
                    write(e, IN_PLACE, 1)
                if memory[SHIELD] > 1:
                    write(e, SHIELD, 0)
            elif memory[SHIELD] < 60:
                write(e, SHIELD, 0xFF)
            if len(e.rows) % 20 == 1:
                action = int(rng.choice(moves))
            for _ in range(settings.UNIT // (e.held * settings.PIECE)):
                if not over:
                    _, _, terminated, truncated, info = e.step(action)
                    over = terminated or truncated
            wrong.extend(entry(e, info))
            if left and e.rows[-1][about.columns.index("lives")] < now["lives"]:
                left.pop(0)
            after += e.rows[-1][about.columns.index("stage")] > 0
        return {"games": 1, **nothing_twice(about, e.rows, e.took, e.counts), **{k: sum(c[k] for c in e.counts) for k in STEERED}, "read_otherwise": len(wrong), "first": [str(w) for w in wrong[:3]]}, e.rows, e.took
    finally:
        e.close()


def forgetful(about, rows, took):
    """`nothing_twice`'s of the same rows, paid by a rule that forgets the furthest place as a ship is set back: the planted fault that the steered game must show."""
    c = reward.Counter(about, getattr(pay, settings.RULES))
    c.begin(rows[0], 0)
    counts, last, place, playing = [], 0, about.columns.index(G.PLACE), about.columns.index("playing")
    for now, frames in zip(rows[1:], took[1:]):
        if now[playing]:
            if now[place] < last:
                c.ground.best = now[place]
            last = now[place]
        counts.append(c.step(now, 0, frames))
    return nothing_twice(about, rows, took, counts)


def judged(player, x):
    """[what is wrong] with what `played` or `steered` found of Gunhed."""
    why = []
    if x["paid_there"] or x["different"] or x["over"]:
        why.append("Gunhed, %s: something pays twice, or not as the rule says: %s" % (player, x))
    if x["read_otherwise"]:
        why.append("Gunhed's entry reads otherwise than the harness: %s" % x["first"])
    if not (x["lost"] and x["covered"]) or player == STILL and not x["stops"]:
        why.append("Gunhed, %s: no ship was set back, or none came to a mini-boss, so nothing was tried" % player)
    if player == STILL and (not x["minis_reached"] or x["minis_passed"]):
        why.append("Gunhed, %s: it comes to the first mini-boss and never gets past it, and %d and %d were counted" % (player, x["minis_reached"], x["minis_passed"]))
    if player == STEER and {k: x[k] for k in STEERED} != STEERED:
        why.append("Gunhed, %s: it doesn't count %s, or didn't get there: %s" % (player, STEERED, {k: x[k] for k in STEERED}))
    return why


def played(spec, arm, player, seeds, most):
    """What whole games of Gunhed show, by random buttons or the still ship that shoots: `nothing_twice`'s, and how many steps our entry read otherwise than the harness's config."""
    e, can, out, wrong = kept(spec, arm), np.flatnonzero(env.allowed(spec)), [], []
    step = e.step

    def watched(action):
        got = step(action)
        wrong.extend(entry(e, got[4]))
        return got

    e.step = watched
    shot = env.shot_alone(spec)
    far, sums = [], dict.fromkeys(("lost", "minis_reached", "minis_passed"), 0)
    try:
        for seed in seeds:
            rng = np.random.default_rng(seed)
            one_game(e, (lambda: shot) if player == STILL else (lambda rng=rng: rng.choice(can)), seed, most)
            out.append(nothing_twice(spec.about, e.rows, e.took, e.counts))
            far.append(sum(c["scroll"] for c in e.counts))
            sums = {k: v + sum(c[k] for c in e.counts) for k, v in sums.items()}
    finally:
        e.close()
    return {"games": len(out), **added(out), **sums, "new_ground": round(float(np.mean(far)), 1), "read_otherwise": len(wrong), "first": [str(w) for w in wrong[:3]]}


def inputs(spec, choose, seeds, most):
    """What the emulator itself got in games of ``choose(rng)``'s actions, by the harness's own recording: ([each game's buttons, a bit mask a frame since the first decision], the games' mean score)."""
    from gtharness.record import Record

    out, score, arm = [], 0.0, settings.ARMS["four"]
    with tempfile.TemporaryDirectory() as tmp:
        record = Record(directory=tmp, recorder="scripted", player="look", license="CC-BY-NC-4.0", checks_every=600)
        e = env.Training(env.base(spec, record=record), spec.about, arm, reward.weights(), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT), getattr(pay, settings.RULES))
        try:
            for seed in seeds:
                rng = np.random.default_rng(seed)
                e.reset(seed=seed)
                for _ in range(most):
                    _, _, terminated, truncated, _ = e.step(int(choose(rng)))
                    if terminated or truncated:
                        break
                score += int(e.counter.row["score"]) / len(seeds)
        finally:
            e.close()
        for f in sorted(os.listdir(tmp)):
            if f.endswith(".gthrec"):
                got = cores.Recording(os.path.join(tmp, f), spec.settings["frameskip"])
                out.append(got.masks[got.ends[0] :])
    return out, score


def without(games, button):
    """(the decisions, those with a frame without ``button``) of `inputs`' games. After a reset nothing is held, and a sticky action can repeat that: the frames before the first press don't count."""
    n, bad, frames = 0, 0, settings.ARMS["four"].every
    for masks in games:
        down = (masks & button) > 0
        down = down[int(np.argmax(down)) if down.any() else 0 :]
        whole = down[: len(down) // frames * frames].reshape(-1, frames).all(1)
        n, bad = n + len(whole), bad + int((~whole).sum())
    return n, bad


def held(spec, games=4, most=2000):
    """The setting on the real game: {"why", "actions", ...}. ``spec``: Gunhed as the stored agents had it."""
    ours, bad = dataclasses.replace(spec, fire=settings.HELD), []
    can, before = np.flatnonzero(env.allowed(ours)), np.flatnonzero(env.allowed(spec))
    shot, bomb, way = env.holds(ours, settings.SHOT_SLOT), env.holds(ours, settings.BOMB_SLOT), env.directions(ours)
    if len(can) != 18 or not shot[can].all() or {(way[a], bool(bomb[a])) for a in can} != {(d, b) for d in range(9) for b in (False, True)} or not set(can) < set(before) or len(before) != 36:
        bad.append("the actions with the shot held aren't the 9 directions with and without a bomb: %s" % can.tolist())
    seeds = range(1000, 1000 + games)
    # It fires: a ship that stays where it is scores with the button down, and next to nothing without it. The same games show which bit of the emulator's input the button is.
    firing, fires = inputs(ours, lambda _: env.shot_alone(ours), seeds, most)
    still, quiet = inputs(spec, lambda _: next(a for a in before if way[a] == 0 and not shot[a] and not bomb[a]), seeds, most)
    button = int(np.bitwise_or.reduce(np.concatenate(firing)))
    if bin(button).count("1") != 1 or any((g & button).any() for g in still):
        bad.append("the shot isn't one button of its own: %s" % bin(button))
    if not fires > 10 * max(quiet, 100):
        bad.append("the ship doesn't seem to fire: it scores %.0f with the shot held and %.0f without" % (fires, quiet))
    n, missing = without(inputs(ours, lambda rng: rng.choice(can), seeds, most)[0], button)
    if missing or not n:
        bad.append("%d of %d decisions reached the emulator without the shot" % (missing, n))
    never = next(a for a in before if not shot[a] and way[a] == way[can[0]] and bomb[a] == bomb[can[0]])
    planted = without(inputs(ours, lambda rng: rng.choice([never, *can[1:]]), seeds[:1], most)[0], button)[1]
    if not planted:
        bad.append("an action without the shot among them isn't noticed")
    return {"why": bad, "actions": len(can), "decisions": n, "without": missing, "planted": planted, "score_firing": round(fires), "score_quiet": round(quiet)}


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
    d = {"scale": "look-games", "device": "cpu", "state": state, "games": [spec.game], "start": None, "spec": dict(game=spec.game, fire=spec.fire, protocol=settings.PROTOCOL, data_dir=spec.data_dir, rom_dir=spec.rom_dir), "ram_cap_gb": 8.0, "silence_s": 600.0, "deadline": None, "hooks": {}}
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
    if (began["from"], began["optimizer"]) != (None, 0) or abs(rows[0]["lr"] - settings.RATE) > 1e-12:
        bad.append("it began otherwise: %s, rate %s" % (began, rows[0]["lr"]))
    mean = lambda xs: round(sum(r["entropy"] for r in xs) / len(xs), 3)  # noqa: E731
    return {"why": bad, "weights": began["weights"], "iterations": len(rows), "counted": seen, "actions": sum(s.ctx.mask), "entropy": [mean(rows[:10]), mean(rows[-10:])]}


def run(gunhed, gunbird, *, stored=(), games=6, most=4000, log=print):
    """{"passed", "why", the numbers}. ``gunhed``, ``gunbird``: their `env.Spec`; ``stored``: files of stored Gunbird games (`scoring.steps.Table`)."""
    why, where = [], {"game": gunbird.game, "data_dir": gunbird.data_dir, "rom_dir": gunbird.rom_dir}
    ours, theirs = beside({**where, "seeds": list(range(games)), "most": 2 * most})
    control, every = differs(ours, theirs), [g for a in theirs.values() for g in a["games"]]
    log("Gunbird against power-habit's code: %d games, %d decisions, %d differences %s" % (len(every), sum(g["decisions"] for g in every), len(control), control[:3]))
    if control or not sum(g["over"] for g in every) or not any(g["paid"] > 0 for g in every):
        why.append("Gunbird doesn't play and pay as in power-habit: %s" % (control[:3] or "no game ended or paid"))
    hours, htheirs = beside({**where, "game": gunhed.game, "seeds": list(range(games)), "most": 2 * most}, src=(SRC, COLOR))
    other, more = differs(hours, htheirs), [g for a in htheirs.values() for g in a["games"]]
    log("Gunhed against gunhed-color's code: %d games, %d decisions, %d differences %s" % (len(more), sum(g["decisions"] for g in more), len(other), other[:3]))
    if other or not sum(g["over"] for g in more) or not any(g["paid"] > 0 for g in more):
        why.append("Gunhed doesn't play and pay as in gunhed-color: %s" % (other[:3] or "no game ended or paid"))
    control, every = control + other, every + more
    old, theirs = beside({"files": [os.path.abspath(f) for f in stored]}, "stored") if stored else ([], [])
    kept_games = {"credits": len(theirs), "steps": sum(x[0] for x in theirs), "different": sum(a != b for a, b in zip(old, theirs, strict=True)), "paid": round(sum(x[2] for x in theirs), 1)}
    log("stored Gunbird games against power-habit's code: %s" % kept_games)
    if kept_games["different"] or stored and not kept_games["paid"]:
        why.append("stored Gunbird games are paid otherwise: %s" % kept_games)
    found = {}
    for arm in settings.ARMS:
        found[arm] = {"random": played(gunhed, arm, "random", range(1000, 1000 + 2 * games), 10 * most), STILL: played(gunhed, arm, STILL, range(1000, 1000 + games), 10 * most)}
        found[arm][STEER], rows, took = steered(gunhed, arm, STEER_SEED)
        log("Gunhed, a decision every %d frames: %s" % (settings.ARMS[arm].every, found[arm]))
        for player, x in found[arm].items():
            why += judged(player, x)
        still, steer = found[arm][STILL], found[arm][STEER]
        planted = {"the furthest place forgotten": (STEER, {**steer, **forgetful(gunhed.about, rows, took)}), "every arrival a pass": (STILL, {**still, "minis_passed": still["minis_reached"]}), "no ship back in place": (STEER, {**steer, "in_place": 0})}
        missed = [name for name, x in planted.items() if not judged(*x)]
        if missed:
            why.append("planted faults that nothing noticed: %s" % ", ".join(missed))
    video = filmed(gunhed)
    log("Gunhed, the video of a game: %s" % video)
    if not video["noticed"] or not video["bytes"] or video["frames"] < video["of"] // 2 or video["left"] != ["game.mp4"]:
        why.append("the video of a test game: %s" % video)
    fire = held(gunhed)
    log("Gunhed with the shot held: %s" % fire)
    begun = {}
    for name in (settings.AGENT, settings.HELD):
        with tempfile.TemporaryDirectory() as tmp:
            begun[name] = begins(dataclasses.replace(gunhed, fire=name), os.path.join(tmp, "state"))
        log("fire: %s, a short training on Gunhed: %s" % (name, begun[name]))
        why += ["fire: %s: %s" % (name, w) for w in begun[name]["why"]]
    if begun[settings.AGENT].get("weights") != begun[settings.HELD].get("weights") or [begun[k].get("actions") for k in (settings.AGENT, settings.HELD)] != [36, 18]:
        why.append("the two settings don't begin with the same weights, and 36 and 18 actions: %s" % begun)
    why += fire["why"]
    alike = same.play(gunhed, range(2), most)
    log("Gunhed, the same buttons at both frame rates: %s" % alike)
    if alike["differences"] or not alike["ended"]:
        why.append("Gunhed counts differently at the two frame rates: %s" % alike["differences"][:3])
    return {"passed": not why, "why": why, "control": {"differences": len(control), "games": len(every), "decisions": sum(g["decisions"] for g in every)}, "stored": kept_games, "gunhed": found, "held": fire, "begins": begun, "video": video, "alike": {k: v if k != "differences" else len(v) for k, v in alike.items()}}
