"""What must hold on the real games before any training (plan.md, "Checks before any training"; `run.sh --stage look`, on the Mac): Gunbird plays and pays as in power-habit's code; in Gunhed nothing is paid
on covered ground or twice, the pay of training is the rule's over the whole game, both frame rates count alike, and our entry reads what the harness's own config reads. A process can load only one
emulator core, so every part with one runs in a process of its own."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

from hold import reward as H
from scoring import game as G
from scoring import steps

from . import context, env, ground, pay, progress, reward, same, scheduler, settings, stage, trace

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HABIT = os.path.normpath(os.path.join(SRC, "..", "..", "2026-12-26-power-habit", "src"))
COLOR = os.path.normpath(os.path.join(SRC, "..", "..", "2026-12-26-gunhed-color", "src"))
BATSUGUN = os.path.normpath(os.path.join(SRC, "..", "..", "2026-12-28-batsugun-alone", "src"))
UNTAUGHT = os.path.normpath(os.path.join(SRC, "..", "..", "2026-12-27-two-games", "src"))
STAYS = os.path.normpath(os.path.join(SRC, "..", "..", "2026-12-28-two-games-pull-stays", "src"))
TAUGHT = os.path.normpath(os.path.join(SRC, "..", "..", "2026-12-27-two-games-taught", "src"))
"""The code that trained the agents which learned one game alone, Gunbird's, Gunhed's and Batsugun's; the untaught pair's; and that of the taught pair, whose pull ended. `STAYS`: that of the pair whose pull stayed,
which this run is measured against."""
STILL, STEER = "still", "steered"
OLDER = os.path.join(SRC, "boss", "older_games.json")
"""Random games as the harness and the code played them that trained the pair whose pull stayed (that experiment's analysis/older_games.py): the library has a newer harness since."""
OLDER_SPEC = {"seeds": 6, "most": 8000}


def short(found):
    """What `beside.py` found of a game, short enough for the repo: per arm and game, a hash of all pictures and pay, one of all that was counted from the memory, how many decisions, and whether it ended."""
    counted = lambda g: hashlib.sha256(json.dumps(g["counts"], sort_keys=True).encode()).hexdigest()  # noqa: E731
    return {arm: [{"pictures_and_pay": g["hash"], "counts": counted(g), "decisions": g["decisions"], "over": g["over"]} for g in x["games"]] for arm, x in found.items()}


def older(ours):
    """{"differences", "games", "ended", "harness"}: ``ours``, {game: what `beside.py` found with this code on today's harness}, against `OLDER`."""
    with open(OLDER, encoding="utf-8") as f:
        was = json.load(f)
    assert {k: was[k] for k in OLDER_SPEC} == OLDER_SPEC and set(was["games"]) < set(settings.GAMES), "not the games that were kept"
    every = [g for x in was["games"].values() for arm in x.values() for g in arm]
    return {"differences": differs({g: short(x) for g, x in ours.items()}, was["games"]), "games": len(every), "ended": sum(g["over"] for g in every), "harness": was["harness"]}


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


def together(specs, state):
    """A short training of one network on the real games, on the CPU, by the real scheduler and trainer: one environment a game, about 50 s of each game. {"why": [what is wrong], ...}"""
    d = {"scale": "look-games", "device": "cpu", "state": state, "games": [s.game for s in specs], "spec": dict(game=specs[0].game, protocol=settings.PROTOCOL, data_dir=specs[0].data_dir, rom_dir=specs[0].rom_dir), "ram_cap_gb": 8.0, "silence_s": 600.0, "deadline": None, "hooks": {}}
    s, outcome, _, why, _ = stage.schedule(d, lambda: None, free_fn=lambda _: 500.0)
    name = s.ctx.scale.names[0]
    read = lambda f: progress.read_jsonl(os.path.join(s.ctx.run_dir(name), f))  # noqa: E731
    rows, feed, bad = read("curve.jsonl"), read("feed.jsonl"), [] if outcome == scheduler.DONE else ["it ended %s: %s" % (outcome, why)]
    if not feed:
        return {"why": bad or ["it logged nothing"]}
    add = lambda x, k: sum(r["counted"].get(k, 0) for r in x)  # noqa: E731
    own = {g: progress.of_game(feed, g) for g in d["games"]}
    seen = {g: {k: add(x, k) for k in ("frames_before", "scroll", "scored-steps", "ships_before", "bosses_reached")} for g, x in own.items()}
    bad += ["%s: it never %s" % (g, w) for g, x in seen.items() for k, w in (("frames_before", "played"), ("scroll", "was paid for ground"), ("scored-steps", "was paid for a score")) if not x[k]]
    weapons = {g: any(k.startswith("weapon_frames:") for r in x for k in r["counted"]) for g, x in own.items()}
    if weapons != {g: "weapon" in G.GAMES[g].columns for g in own}:
        bad.append("the games' counts are exchanged: %s" % weapons)
    if any(not np.isfinite(x[k]) for r in rows for x in r["by_game"].values() for k in ("pg_loss", "v_loss", "entropy", "grad_norm")):
        bad.append("a loss isn't finite")
    pictures = np.load(s.ctx.path("probe.npy"))
    halves = [p.reshape(len(p), -1).mean() for p in np.array_split(pictures, len(specs))]
    if pictures.shape[1:] != context.Context(d).picture_hwc or min(halves) <= 0:
        bad.append("the pictures: %s, %s" % (pictures.shape, halves))
    return {"why": bad, "iterations": len(rows), "picture": list(pictures.shape[1:]), "counted": seen, "actions": sum(s.ctx.mask)}


def run(gunhed, gunbird, batsugun, *, stored=(), games=6, most=4000, log=print):
    """{"passed", "why", the numbers}. ``gunhed``, ``gunbird``, ``batsugun``: their `env.Spec`; ``stored``: files of stored Gunbird games (`scoring.steps.Table`)."""
    why, where = [], {"game": gunbird.game, "data_dir": gunbird.data_dir, "rom_dir": gunbird.rom_dir}
    ours, theirs = beside({**where, "seeds": list(range(OLDER_SPEC["seeds"])), "most": OLDER_SPEC["most"]})
    control, every = differs(ours, theirs), [g for a in theirs.values() for g in a["games"]]
    log("Gunbird against power-habit's code: %d games, %d decisions, %d differences %s" % (len(every), sum(g["decisions"] for g in every), len(control), control[:3]))
    if control or not sum(g["over"] for g in every) or not any(g["paid"] > 0 for g in every):
        why.append("Gunbird doesn't play and pay as in power-habit: %s" % (control[:3] or "no game ended or paid"))
    hours, htheirs = beside({**where, "game": gunhed.game, "seeds": list(range(OLDER_SPEC["seeds"])), "most": OLDER_SPEC["most"]}, src=(SRC, COLOR))
    other, more = differs(hours, htheirs), [g for a in htheirs.values() for g in a["games"]]
    log("Gunhed against gunhed-color's code: %d games, %d decisions, %d differences %s" % (len(more), sum(g["decisions"] for g in more), len(other), other[:3]))
    if other or not sum(g["over"] for g in more) or not any(g["paid"] > 0 for g in more):
        why.append("Gunhed doesn't play and pay as in gunhed-color: %s" % (other[:3] or "no game ended or paid"))
    bours, btheirs = beside({**where, "game": batsugun.game, "seeds": list(range(OLDER_SPEC["seeds"])), "most": OLDER_SPEC["most"]}, src=(SRC, BATSUGUN))
    third, most_of = differs(bours, btheirs), [g for a in btheirs.values() for g in a["games"]]
    log("Batsugun against batsugun-alone's code: %d games, %d decisions, %d differences %s" % (len(most_of), sum(g["decisions"] for g in most_of), len(third), third[:3]))
    if third or not sum(g["over"] for g in most_of) or not any(g["paid"] > 0 for g in most_of):
        why.append("Batsugun doesn't play and pay as in batsugun-alone: %s" % (third[:3] or "no game ended or paid"))
    btheirs["four"]["games"][0]["paid"] += 0.01
    if len(differs(bours, btheirs)) != len(third) + 1:
        why.append("another pay, planted, isn't noticed")
    control, every = control + other + third, every + more + most_of
    before = older({"gunbird": ours, "gunhed": hours})
    log("both games against the harness that trained the stored runs (%s): %d games, %d of them to their end, %d differences %s" % (before["harness"][:8], before["games"], before["ended"], len(before["differences"]), before["differences"][:3]))
    if before["differences"] or not before["ended"]:
        why.append("the games aren't those that the stored runs trained on: %s" % (before["differences"][:3] or "no game ended"))
    old, theirs = beside({"files": [os.path.abspath(f) for f in stored]}, "stored") if stored else ([], [])
    kept_games = {"credits": len(theirs), "steps": sum(x[0] for x in theirs), "different": sum(a != b for a, b in zip(old, theirs, strict=True)), "paid": round(sum(x[2] for x in theirs), 1)}
    log("stored Gunbird games against power-habit's code: %s" % kept_games)
    if kept_games["different"] or stored and not kept_games["paid"]:
        why.append("stored Gunbird games are paid otherwise: %s" % kept_games)
    names, n = ["toy", "toy-back"], 12  # the made-up games: the learner is what is compared
    zero, untaught = beside({"games": names, "iterations": n, "weights": {SRC: 0.0, UNTAUGHT: None}}, "together", src=(SRC, UNTAUGHT))
    apart = {"differences": len(differs(zero, untaught)), "iterations": sum(len(x["rows"]) for x in untaught.values())}
    log("teachers of weight 0 against the untaught build: %s" % apart)
    if apart["differences"] or apart["iterations"] != 2 * n:
        why.append("with teachers of weight 0 the training isn't the untaught build's: %s" % apart)
    # The pair that this run is measured against: teachers whose pull falls to a quarter and stays.
    pull = {"games": names, "iterations": n, "weights": {SRC: 1.0, STAYS: 1.0}, "fade": 8 * 64, "floor": 0.25}
    mine, pair = beside(pull, "together", src=(SRC, STAYS))
    two = {"differences": len(differs(mine, pair)), "iterations": sum(len(x["rows"]) for x in pair.values())}
    log("two games with teachers against the code of the pair whose pull stayed: %s" % two)
    if two["differences"] or two["iterations"] != 2 * n or {x["rows"][-1]["each"][0]["pull_weight"] for x in pair.values()} != {0.25}:
        why.append("with two games and teachers the training isn't the stored pair's: %s" % two)
    found = {}
    for arm in (a.name for a in settings.RATES):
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
    with tempfile.TemporaryDirectory() as tmp:
        joint = together([env.Spec.of(g, settings.PROTOCOL, gunhed.data_dir, gunhed.rom_dir) for g in settings.GAMES], os.path.join(tmp, "state"))
    log("one network on all three games: %s" % joint)
    why += ["one network on all three games: %s" % w for w in joint["why"]]
    alike = same.play(gunhed, range(2), most)
    log("Gunhed, the same buttons at both frame rates: %s" % alike)
    if alike["differences"] or not alike["ended"]:
        why.append("Gunhed counts differently at the two frame rates: %s" % alike["differences"][:3])
    return {"passed": not why, "why": why, "untaught": apart, "two_games": two, "control": {"differences": len(control), "games": len(every), "decisions": sum(g["decisions"] for g in every)}, "older_harness": {**before, "differences": len(before["differences"])}, "stored": kept_games, "gunhed": found, "together": joint, "video": video, "alike": {k: v if k != "differences" else len(v) for k, v in alike.items()}}
