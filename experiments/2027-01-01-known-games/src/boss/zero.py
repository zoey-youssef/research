"""Stage 0 (plan.md, "Stage 0: the stored networks play Strikers 1945 untrained"): on the Mac's processor, before any training. Each of the eight stored Gunbird networks plays the game as it is, picking its
actions by its own odds and learning nothing; a blind twin of each picks every action as often as that network did in its own games here, without the screen; random play, eight times as many games as
another player, since eight sources and eight twins are all read against its one number (plan.md's dated note); and parked ships, which tap the shot and hold one place. All under training's rules, in training's own environment (`boss.play.watched`), so ships and frames of stage 1 are counted as the training counts them.

A game is a job in a process of its own pool; each finished game is a row of ``games.jsonl``, so a stage that was cut off goes on with the games that are left. The readings are fixed in plan.md and change
no mark of the training."""

from __future__ import annotations

import math
import os
import time

from . import marks, settings

GAMES = 100
"""Games a player."""
SEED = 7000
"""Game ``g`` of every player has the seed ``SEED + g % GAMES``: the same sticky buttons and waits at the start for all."""
RANDOM_TIMES = 8
"""Random play has so many times a player's games: each hundred on the same starts as the others', with draws of its own."""
RESAMPLES, RANGE = 2000, 0.95
"""How often the players and their games are drawn again for the range beside each of the readings' three numbers, and the range's level."""
HOLD = 12
"""Decisions, of 4 frames each, for which a parked ship steers before it stays."""
PLACES = {"parked": None, "parked-left": "left", "parked-right": "right"}
"""The fixed set of places: where the game puts the ship, and to its left and right by `HOLD` decisions."""
JOYPAD = {"up": 16, "down": 32, "left": 64, "right": 128}
"""The direction bits of the harness's joypad table (libretro's)."""
UNDER, OVER, OF = 0.05, 0.10, 6
"""The readings' marks: 5% under, 10% over, 6 of 8."""
LOG = "games.jsonl"
FOUND = "zero.json"
"""In src/stored/ once stage 0 is played: `found`'s, which the page reads."""


def games_of(kind, games=GAMES):
    return games * (RANDOM_TIMES if kind == "random" else 1)


def twin(key):
    return key + "-blind"


def players():
    """[(a player's name, its kind, what it needs)] in the order they are played: the twins after the sources, whose choices they copy."""
    return [(k, "source", k) for k in settings.SOURCES] + [("random", "random", None)] + [(p, "parked", how) for p, how in PLACES.items()] + [(twin(k), "blind", k) for k in settings.SOURCES]


def steer(spec, way):
    """The action that holds the direction ``way`` and no button."""
    from . import env

    ways = env.directions(spec)
    if spec.about.backend == "toy":
        number = 1  # the made-up game has one direction
    else:
        from gthrl import envs

        config = envs.game_config(spec.game)
        table = config.joypad_table()
        number = next(ways[a] for a in range(config.n_actions) if table[a] == JOYPAD[way])
    can, shot, bomb = env.allowed(spec), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT)
    return next(a for a in range(len(ways)) if can[a] and ways[a] == number and not shot[a] and not bomb[a])


def still(spec, with_shot):
    """The action without a direction and without the bomb, with or without the shot."""
    from . import env

    ways, can, shot, bomb = env.directions(spec), env.allowed(spec), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT)
    return next(a for a in range(len(ways)) if can[a] and ways[a] == 0 and bool(shot[a]) == with_shot and not bomb[a])


def parked(spec, way):
    """A parked ship's actions, without end: `HOLD` decisions towards ``way`` (None: none), then the shot pressed and let go in turn."""
    if way:
        yield from [steer(spec, way)] * HOLD
    tap = (still(spec, True), still(spec, False))
    k = 0
    while True:
        yield tap[k % 2]
        k += 1


def drawn(odds, seed, again=0):
    """A blind player's actions, without end: each drawn by the odds ``odds``, one per action, whatever came before. ``again``: which of the draws on the start ``seed``, for random play's eight hundreds."""
    import numpy as np

    rng, p = np.random.default_rng([seed, 1 + again]), np.asarray(odds, dtype=np.float64)
    while True:
        yield from rng.choice(len(p), size=256, p=p).tolist()


def odds_of(rows, n):
    """How often a player picked each of the ``n`` actions over the games ``rows``: the odds for its blind twin."""
    counts = [0] * n
    for r in rows:
        for a, c in r["actions"].items():
            counts[int(a)] += c
    total = sum(counts)
    return [c / total for c in counts]


_policies = {}


def policy_of(job):
    """A stored network as its file has it, every weight, on the processor: loaded once in a process."""
    from . import context, env, model, start

    key = job["needs"]
    if key not in _policies:
        import torch

        torch.set_num_threads(1)
        spec = job["spec"]
        hwc = (*spec.settings["obs_size"], 1 if spec.settings["grayscale"] else 3)
        policy = model.make_policy(hwc, tuple(env.allowed(spec)), spec.game)
        net = job["net"] or start.given(job["sources"], key)
        got = start.load(policy, net, start.ALL)
        if start.differences(policy, net, start.ALL):
            raise start.Refused("%s isn't its file's network after the load" % key)
        policy.eval()
        _policies[key] = (policy, got["tensors"])
        del context
    return _policies[key][0]


def one(job):
    """Plays one game: ``job`` is {"player", "kind", "needs", "game", "spec", "sources": the stored networks' folder, "net": a made-up one's for the smoke or None, "odds": a twin's}. Returns its row."""
    from . import env, play

    per = job.get("games", GAMES)
    seed, again, spec, t0 = SEED + job["game"] % per, job["game"] // per, job["spec"], time.time()
    chosen = []

    class Counting(play.Watched):
        def step(self, action):
            chosen.append(int(action))
            return super().step(action)

    e = Counting(env.base(spec), spec.about, settings.ARMS[settings.ARM], play.reward.weights(), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT), getattr(play.pay, settings.RULES))
    try:
        if job["kind"] == "source":
            from gthrl.evaluate import play_game

            out = play_game(policy_of(job), e, game=0, frame_stack=settings.ARMS[settings.ARM].stack, life_loss_ends_episode=False, greedy=False, seed=seed)
            truncated = bool(out["truncated"])
        else:
            import numpy as np

            if job["kind"] == "random":
                can = np.flatnonzero(env.allowed(spec))
                uniform = [1.0 / len(can) if a in set(can.tolist()) else 0.0 for a in range(len(env.allowed(spec)))]
                buttons = drawn(uniform, seed, again)
            else:
                buttons = drawn(job["odds"], seed) if job["kind"] == "blind" else parked(spec, job["needs"])
            e.reset(seed=seed)
            for action in buttons:
                _, _, over, truncated, _ = e.step(action)
                if over or truncated:
                    break
        ways, shot = env.directions(spec), env.holds(spec, settings.SHOT_SLOT)
        actions = {}
        for a in chosen:
            actions[a] = actions.get(a, 0) + 1
        stage = "_stage%d" % marks.STAGE
        return {
            "player": job["player"], "kind": job["kind"], "game": job["game"], "seed": seed, "ships": int(e.total.get("ships" + stage, 0)), "frames": int(e.total.get("frames" + stage, 0)), "all_frames": int(e.frame - e.began),
            "decisions": len(chosen), "undirected": sum(1 for a in chosen if ways[a] == 0), "shot_anew": sum(1 for was, a in zip([None] + chosen, chosen) if shot[a] and (was is None or not shot[was])),
            "score": int(e.counter.row["score"]), "reached": int(e.counter.row["stage"]), "truncated": bool(truncated), "actions": {str(a): c for a, c in sorted(actions.items())}, "seconds": round(time.time() - t0, 2),
        }
    finally:
        e.close()


def number(rows, fps=marks.FPS):
    """Ships lost a minute in stage 1 over a player's games, as the training's number: the ships over the minutes, summed. None when no ship was lost there."""
    ships, frames = sum(r["ships"] for r in rows), sum(r["frames"] for r in rows)
    return ships / (frames / fps / 60) if ships > 0 and frames > 0 else None


def summary(rows, fps=marks.FPS):
    """A player's numbers over its games."""
    decisions, frames = sum(r["decisions"] for r in rows), sum(r["all_frames"] for r in rows)
    return {"games": len(rows), "number": number(rows, fps), "no_direction_share": sum(r["undirected"] for r in rows) / decisions, "shot_anew_per_s": sum(r["shot_anew"] for r in rows) / (frames / fps),
            "score_per_min": sum(r["score"] for r in rows) / (frames / fps / 60), "minutes": frames / fps / 60, "past_stage_1": sum(1 for r in rows if r["reached"] > 0), "truncated": sum(1 for r in rows if r["truncated"])}


def readings(sources, twins, random):
    """The four readings (plan.md's table) of {a source: its number}, {a source: its twin's number} and random play's number. Means are of logarithms, as in the marks.
    {"sees", "habit", "neither", "starts_worse": bools, "source_under_twin": 1 minus the sources' mean over the twins', "sources_under_own_twin": of 8, "twin_under_random", "twins_under_random",
    "source_over_random", "sources_over_random"}."""
    keys = list(settings.SOURCES)
    if sorted(sources) != sorted(keys) or sorted(twins) != sorted(keys) or not random or random <= 0 or any(not x or x <= 0 for x in (*sources.values(), *twins.values())):
        raise ValueError("stage 0 is read off the eight sources', their eight twins' and random play's numbers, each above 0")
    mean = lambda xs: marks.mean([math.log(x) for x in xs])  # noqa: E731
    s, t, r = mean(sources.values()), mean(twins.values()), math.log(random)
    out = {
        "source_under_twin": 1 - math.exp(s - t), "sources_under_own_twin": sum(1 for k in keys if sources[k] < twins[k]),
        "twin_under_random": 1 - math.exp(t - r), "twins_under_random": sum(1 for k in keys if twins[k] < random),
        "source_over_random": math.exp(s - r) - 1, "sources_over_random": sum(1 for k in keys if sources[k] > random),
    }
    out["sees"] = out["source_under_twin"] >= UNDER and out["sources_under_own_twin"] >= OF
    out["habit"] = out["twin_under_random"] >= UNDER and out["twins_under_random"] >= OF
    out["starts_worse"] = out["source_over_random"] >= OVER and out["sources_over_random"] >= OF
    out["neither"] = not out["sees"] and not out["habit"]
    return out


def words(read):
    """The readings' names, as the plan's table has them."""
    said = [name for key, name in (("sees", "sees at once"), ("habit", "habit helps"), ("neither", "neither"), ("starts_worse", "starts worse")) if read[key]]
    return " and ".join(said)


def found(rows, games=GAMES, fps=marks.FPS):
    """What stage 0 found, of all its games' rows: {"players": {name: `summary`}, "parked": the best place and its number, "readings", "said"}. Raises unless every player has all its games, once."""
    by = {}
    for r in rows:
        by.setdefault(r["player"], []).append(r)
    for name, kind, _ in players():
        if sorted(r["game"] for r in by.get(name, [])) != list(range(games_of(kind, games))):
            raise ValueError("%s has %d of its %d games" % (name, len(by.get(name, [])), games_of(kind, games)))
    table = {name: summary(by[name], fps) for name, _, _ in players()}
    places = {p: table[p]["number"] for p in PLACES if table[p]["number"]}
    best = min(places, key=places.get) if places else None
    read = readings({k: table[k]["number"] for k in settings.SOURCES}, {k: table[twin(k)]["number"] for k in settings.SOURCES}, table["random"]["number"])
    return {"games": games, "random_games": games_of("random", games), "players": table, "parked": {"place": best, "number": places.get(best)}, "readings": read, "said": words(read), "ranges": ranges(by, fps), "play_s": sum(r.get("seconds", 0.0) for r in rows)}


RANGED = ("source_under_twin", "twin_under_random", "source_over_random")


def ranges(by, fps=marks.FPS, resamples=RESAMPLES, seed=0):
    """{one of the readings' three numbers: [low, high] at `RANGE`, "luck": {a reading: in how many of the resamples it holds}} by drawing again, with replacement: the eight sources (each with its
    twin), each drawn one's games, each twin's games, and random play's games. So the luck of which networks were stored and of every player's games is in it, random play's too."""
    import random

    rng, keys = random.Random(seed), list(settings.SOURCES)
    pairs = lambda rows: [(r["ships"], r["frames"]) for r in rows]  # noqa: E731
    games = {name: pairs(rows) for name, rows in by.items()}

    def again(name):
        picked = rng.choices(games[name], k=len(games[name]))
        ships, frames = sum(s for s, _ in picked), sum(f for _, f in picked)
        return ships / (frames / fps / 60) if ships > 0 and frames > 0 else None

    got, held = {k: [] for k in RANGED}, dict.fromkeys(("sees", "habit", "starts_worse"), 0)
    for _ in range(resamples):
        drawn_keys = rng.choices(keys, k=len(keys))
        src, twins, rand = [again(k) for k in drawn_keys], [again(twin(k)) for k in drawn_keys], again("random")
        if rand is None or None in src or None in twins:
            continue
        mean = lambda xs: marks.mean([math.log(x) for x in xs])  # noqa: E731
        s, t, r = mean(src), mean(twins), math.log(rand)
        one = {"source_under_twin": 1 - math.exp(s - t), "twin_under_random": 1 - math.exp(t - r), "source_over_random": math.exp(s - r) - 1}
        for k in RANGED:
            got[k].append(one[k])
        held["sees"] += one["source_under_twin"] >= UNDER and sum(1 for a, b in zip(src, twins) if a < b) >= OF
        held["habit"] += one["twin_under_random"] >= UNDER and sum(1 for b in twins if b < rand) >= OF
        held["starts_worse"] += one["source_over_random"] >= OVER and sum(1 for a in src if a > rand) >= OF
    out, n = {}, len(got[RANGED[0]])
    for k in RANGED:
        xs = sorted(got[k])
        out[k] = [xs[int((1 - RANGE) / 2 * (n - 1))], xs[int((1 + RANGE) / 2 * (n - 1))]] if n else None
    return {**out, "resamples": n, "luck": {k: v / n for k, v in held.items()} if n else None}


def run(folder, spec, sources, *, games=GAMES, processes=2, nets=None, log=print):
    """Plays what is left of stage 0 into ``folder`` and returns `found`'s. ``nets``: made-up networks in the sources' places, for the smoke. The twins are played once their sources' games are all there."""
    import multiprocessing

    from . import env, progress

    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, LOG)
    rows = progress.read_jsonl(path) if os.path.exists(path) else []
    done = {(r["player"], r["game"]) for r in rows}
    n = len(env.allowed(spec))
    job = lambda name, kind, needs, g, **more: {"player": name, "kind": kind, "needs": needs, "game": g, "spec": spec, "sources": sources, "net": (nets or {}).get(needs), "odds": None, **more}  # noqa: E731
    t0 = time.time()
    with multiprocessing.get_context("spawn").Pool(processes) as pool:
        for first in (True, False):
            jobs = []
            for name, kind, needs in players():
                if (kind != "blind") != first:
                    continue
                more = {"odds": odds_of([r for r in rows if r["player"] == needs], n)} if kind == "blind" else {}
                jobs += [job(name, kind, needs, g, games=games, **more) for g in range(games_of(kind, games)) if (name, g) not in done]
            for k, row in enumerate(pool.imap_unordered(one, jobs), 1):
                progress.append(path, row)
                rows.append(row)
                if k % 50 == 0 or k == len(jobs):
                    log("stage 0: %d of %d games of the %s, %.0f s so far" % (k, len(jobs), "sources, random play and the parked ships" if first else "blind twins", time.time() - t0))
    return found(rows, games)


def page(got):
    """[(heading, lines)] for the results' page."""
    line = lambda *c: "| " + " | ".join(str(x) for x in c) + " |"  # noqa: E731
    num = lambda x: "none lost" if x is None else "%.2f" % x  # noqa: E731
    pct = lambda x: "%.0f%%" % (100 * x)  # noqa: E731
    side = lambda under: "%.0f%% %s" % (100 * abs(under), "under" if under >= 0 else "over")  # noqa: E731
    r, t = got["readings"], got["players"]
    rows = [
        "**%s.** Against their blind twins the sources' mean is %s (%d of 8 under their own twin); against random play the twins' mean is %s (%d of 8 under it) and the sources' mean is %s (%d of 8 over it)."
        % (got["said"].capitalize(), side(r["source_under_twin"]), r["sources_under_own_twin"], side(r["twin_under_random"]), r["twins_under_random"], "%.0f%% %s" % (100 * abs(r["source_over_random"]), "over" if r["source_over_random"] >= 0 else "under"), r["sources_over_random"]),
        "",
        "- **The marks:** sees at once at 5% under the twins and 6 of 8; habit helps at 5% under random play and 6 of 8; starts worse at 10% over random play and 6 of 8.",
        *([] if not got.get("ranges") or not got["ranges"]["resamples"] else [
            "- **How much is luck,** from %d resamples of the eight sources and of every player's games (%.0f%% ranges): sources under twins %s to %s; twins under random play %s to %s; sources over random play %s to %s. The readings hold in %s (sees at once), %s (habit helps) and %s (starts worse) of the resamples."
            % (got["ranges"]["resamples"], 100 * RANGE, *(pct(x) for k in RANGED for x in got["ranges"][k]), *(pct(got["ranges"]["luck"][k]) for k in ("sees", "habit", "starts_worse")))]),
        "", line("Player", "Ships lost a minute in stage 1", "No direction", "Shot pressed anew a second", "Score a minute", "Games past stage 1"), line(*["---"] * 6),
    ]
    rows += [line(name, num(t[name]["number"]), "%.2f" % t[name]["no_direction_share"], "%.1f" % t[name]["shot_anew_per_s"], "%.0f" % t[name]["score_per_min"], t[name]["past_stage_1"]) for name, _, _ in players()]
    rows += ["", "- %d games a player and %d of random play, under training's rules; nothing was trained. These readings change no mark of the training." % (got["games"], got["random_games"]),
             "- **The best parked ship** is \"%s\" at %s ships a minute." % (got["parked"]["place"], num(got["parked"]["number"])),
             "- How much luck is in each number is what the ranges above say. A blind twin copies how often each action comes, not when."]
    if got.get("play_s"):
        rows.append("- The games took %.0f minutes of play in all, each game's own time added up; on two processes that is about half as long by the clock." % (got["play_s"] / 60))
    return [("Stage 0: the stored networks play Strikers 1945 untrained", rows)]
