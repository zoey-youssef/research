"""The games that measure the agents, on the Mac (plan.md, "What is measured"): those of the starting agents before the training (`before`), and those of a stage's four snapshots
as soon as they are here (`stage`). Every finished game is on disk, so the same call goes on where it stopped.

Under ``state``: ``places.json`` ({kind: its places}), ``evaluator/``, ``start-<agent>.pt`` and ``runs/<run>-<mark>/`` with ``games/<kind>/`` and ``recordings/``."""

from __future__ import annotations

import dataclasses
import os

import numpy as np

from . import context, measures, progress, settings, starts, tasks

FULL, REACH, GREEDY, NO_BOMB, HELD, FIXED = "full", "reach", "greedy", "nobomb", "held", "fixed"
KINDS = {FULL: "sampled", REACH: "sampled", GREEDY: "greedy", NO_BOMB: "no bomb", HELD: "sampled", FIXED: "sampled"}
"""{kind: how its actions are chosen (`boss.jobs`)}. Full games start where the game does; `FIXED` are the late places, for kills; the others start at 70 to 100 s before the
clear: `REACH`, `GREEDY` and `NO_BOMB` at the same 300 places in wins that practice starts from, `HELD` in the three that none does."""
FORM = (REACH, GREEDY, NO_BOMB, HELD)
"""In these the last form is looked for."""
SEED = {FULL: 1000, FIXED: 2_000_000, REACH: 3_000_000, HELD: 4_000_000}
"""Of the places and the games. `REACH` and `FIXED` have boss-coupling's; `GREEDY` and `NO_BOMB` the ones of `REACH`."""
FILMED = SEED[FULL]
"""The full game that is recorded for the video: fixed beforehand, and the last snapshot's of its stage."""
POLL_S = 1.0


class Stop(Exception):
    def __init__(self, code, why):
        super().__init__(why)
        self.code = code


@dataclasses.dataclass(frozen=True)
class Player:
    """A snapshot. ``shares``: which of a stage's shares of the games it plays: one of `settings.SNAPSHOTS`, or, for a starting agent, all."""

    name: str
    snapshot: str
    snapshot_id: str
    probe: str
    """The frames that its snapshot's reference outputs are for: it must give them again here before it plays."""
    step: int
    shares: tuple


def in_the_fight(points, each, seed, letter, has_part=False):
    """``each`` places from each of `settings.REACH_PARTS`: "<letter><k>-<i>", from 10(k+1) up to 10(k+2) seconds before the clear and in the fight. Game i of a part starts in win i mod their number,
    of all the wins or, with ``has_part``, of those whose fight was so long."""
    out, inside = [], lambda win, far: [p for p in points.by[win] if far <= p["before_clear"] < far + 10 and p["before_boss"] < 0]
    for far in settings.REACH_PARTS:
        k = far // 10 - 1
        wins = [w for w in points.wins if inside(w, far)] if has_part else []
        wins = wins or points.wins
        for i in range(each):
            win = wins[i % len(wins)]
            own = inside(win, far)
            if not own:  # the made-up game's fights are short
                own = points.by[win]
            p = own[int(np.random.default_rng([seed, k, i]).integers(len(own)))]
            out.append({"place": "%s%d-%03d" % (letter, k, i), "seed": seed + 1000 * (k + 1) + i, "file": p["file"], "game": points.manifest["game"]})
    return out


def places(points, scale, kind, held=None):
    """[{"place", "seed", "file" (None for a full game), "game"}], the same for every agent and stage. A level's place is "L<level>-<i>". ``held``: the held-out wins' `starts.Set`."""
    game, four = points.manifest["game"], settings.SNAPSHOTS
    if kind == FULL:
        return [{"place": "full-%03d" % i, "seed": SEED[FULL] + i, "file": None, "game": game} for i in range(four * scale.full_each)]
    if kind in (REACH, GREEDY, NO_BOMB):
        return in_the_fight(points, scale.reach_each, SEED[REACH], "P")
    if kind == HELD:
        n = four * scale.held_each
        some = in_the_fight(held, -(-n // len(settings.REACH_PARTS)), SEED[HELD], "H", has_part=True)
        return sorted(some, key=lambda g: (g["place"][3:], g["place"]))[:n]  # the parts in turn
    out = []
    for level in scale.fixed_levels:
        for i in range(scale.fixed_each):
            choices = points.choices(points.wins[i % len(points.wins)], level)
            p = choices[int(np.random.default_rng([SEED[kind], 0, level, i]).integers(len(choices)))]
            out.append({"place": "L%d-%03d" % (level, i), "seed": SEED[kind] + 1000 * level + i, "file": p["file"], "game": game})
    return out


def share(scale, kind, all_places, shares):
    """The places of a kind that a snapshot plays. ``shares``: numbers below `settings.SNAPSHOTS`; the last one has the filmed game."""
    four = settings.SNAPSHOTS
    if kind in (REACH, FIXED):
        return all_places
    if kind in (GREEDY, NO_BOMB):
        some = [g for i, g in enumerate(all_places) if (four - 1 - i % four) in shares]
        return some[: len(shares) * scale.part_each]
    return [g for i, g in enumerate(all_places) if (four - 1 - i % four) in shares]


def places_of(ctx, kind):
    return progress.read_json(ctx.path("places.json"))[kind]


def games_of(ctx, player, kind):
    return share(ctx.scale, kind, places_of(ctx, kind), player.shares)


def played(ctx, player, kind):
    """{(place, seed): the game} of the finished games of a kind that ``player`` played from its snapshot."""
    out = {}
    for g in games_of(ctx, player, kind):
        path = context.game_path(ctx.run_dir(player.name), kind, g["place"], g["seed"])
        if os.path.exists(path):
            got = progress.read_json(path)
            if got["snapshot_id"] == player.snapshot_id:
                out[g["place"], g["seed"]] = got
    return out


def make_pool(ctx, workers):
    from gthrl.evalpool import EvalPool

    return EvalPool(
        workers=workers, initializer=tasks.init_worker, initargs=(1,), tries=settings.GAME_TRIES, timeout_s=settings.GAME_TIMEOUT_S,
        log_dir=ctx.path("evaluator"), memory=lambda: {}, out_of_memory=tasks.out_of_memory,
    )


def drain(pool, watchdog, beat, put):
    """Waits for every task. ``put(key, value)`` takes each result; what failed is [(key, why)]."""
    failed = []
    while pool.pending():
        watchdog.look()
        beat()
        for key, how, value in pool.pump(wait_s=POLL_S):
            if how == "raised" and value.kind == "LoadCheckFailed":
                raise Stop(settings.LOAD_CHECK_EXIT, "a snapshot doesn't give its reference outputs on this machine: %s" % value)
            if how == "done":
                put(key, value)
            else:
                failed.append((key, value))
    return failed


def job_of(ctx, p, kind, g):
    hook = "worker-dies-%s-%s-%s" % (p.name, kind, g["place"])
    die = "always" if "always-" + hook in ctx.hooks else ctx.path("hooks", hook) if hook in ctx.hooks else None
    if die:
        os.makedirs(ctx.path("hooks"), exist_ok=True)
    filmed = kind == FULL and g["seed"] == FILMED
    return {
        "spec": ctx.spec, "obs_hwc": ctx.obs_hwc, "mask": ctx.mask, "shot": ctx.shot, "bomb": ctx.bomb, "snapshot": p.snapshot, "snapshot_id": p.snapshot_id, "probe": p.probe, "seed": g["seed"], "how": KINDS[kind], "start": g["file"],
        "starts": ctx.d["held"] if kind == HELD else ctx.d["starts"], "record_dir": os.path.join(ctx.run_dir(p.name), "recordings") if filmed else None, "player": "long-run %s" % p.name, "form": ctx.d["form"] if kind in FORM else False, "die": die,
    }


def play(ctx, players, kinds, *, watchdog, beat, log, workers=settings.GAME_WORKERS):
    """{kind: {name: `played`}} of ``players``, after every game that was missing. ``kinds``: of all of them, or a function of the player."""
    kinds_of = kinds if callable(kinds) else lambda p: kinds
    pool, count, todo, there, by = make_pool(ctx, workers), 0, 0, 0, {p.name: p for p in players}
    try:
        for kind in KINDS:
            for p in players:
                if kind not in kinds_of(p):
                    continue
                have = played(ctx, p, kind)
                there += len(have)
                for n, g in enumerate(games_of(ctx, p, kind)):
                    if (g["place"], g["seed"]) not in have:
                        pool.submit((p.name, kind, g["place"], g["seed"]), tasks.game, job_of(ctx, p, kind, g), priority=(kind == FIXED, n))
                        todo += 1
        log("games: %d to play, %d there" % (todo, there))

        def put(key, value):
            nonlocal count
            name, kind, place, seed = key
            if value["snapshot_id"] != by[name].snapshot_id:
                raise Stop(settings.LOAD_CHECK_EXIT, "%s was played by another snapshot" % name)
            progress.write_json(context.game_path(ctx.run_dir(name), kind, place, seed), value)
            count += 1
            if count % 250 == 0:
                log("games: %d of %d played" % (count, todo))

        failed = drain(pool, watchdog, beat, put)
    finally:
        pool.close()
    if failed:
        raise Stop(settings.EVAL_EXIT, "%d games failed (%s); the next start tries them again" % (len(failed), failed[0]))
    return {kind: {p.name: played(ctx, p, kind) for p in players if kind in kinds_of(p)} for kind in KINDS}


def complete(ctx, player, kinds):
    return all(len(played(ctx, player, k)) == len(games_of(ctx, player, k)) for k in kinds)


def reached(games):
    """(games that reached the last form, games)."""
    return sum(bool(g["last_form"]) for g in games.values()), len(games)


def killed(games):
    return sum(g["how"] == measures.KILLED for g in games.values()), len(games)


# Before the training.


def same(path, want, what):
    got = progress.sha256(path) if os.path.exists(path) else "no file"
    if got != want:
        raise Stop(settings.STARTS_EXIT, "%s, %s: SHA-256 %s, not the recorded %s" % (what, path, got, want))


def prepare(ctx):
    """The starting agents, the start points and the picture are the recorded ones; the places are drawn; the agents are wrapped as snapshots."""
    same(os.path.join(ctx.d["starts"], starts.MANIFEST), ctx.d["starts_sha256"], "the start points' manifest")
    same(os.path.join(ctx.d["held"], starts.MANIFEST), ctx.d["held_sha256"], "the held-out wins' manifest")
    if ctx.d["form"] is not None:
        same(ctx.d["form"], settings.FORM_SHA256, "the last form's picture")
    points, held = starts.Set(ctx.d["starts"]), starts.Set(ctx.d["held"])
    if set(points.wins) & set(held.wins):
        raise Stop(settings.STARTS_EXIT, "a held-out win is among the practice's")
    progress.write_json(ctx.path("places.json"), {k: places(points, ctx.scale, k, held) for k in KINDS})
    ctx.make_probe()
    return [starting(ctx, a) for a in settings.AGENTS]


def starting(ctx, agent):
    """The starting agent as a player of every share."""
    path, sha = os.path.join(ctx.d["agents"], agent, "checkpoint.pt"), ctx.d["agent_sha256"][agent]
    same(path, sha, "the starting agent " + agent)
    snapshot = ctx.path("start-%s.pt" % agent)
    if not os.path.exists(snapshot):
        import torch
        from gthrun import resume

        from . import jobs, model

        policy = model.make_policy(ctx.obs_hwc, ctx.mask, ctx.spec.game)
        policy.load_state_dict(resume.load_ckpt(path)["policy"])
        jobs.save_snapshot(snapshot, policy, ctx, snapshot_id=sha, step=0, nominal="start", device=torch.device("cpu"))
    return Player("start-" + agent, snapshot, sha, ctx.path("probe.npy"), 0, tuple(range(settings.SNAPSHOTS)))


def before(ctx, kinds, *, watchdog, beat, log, **how):
    """{kind: {name: its games}} of the starting agents. Raises `Stop` if the 300 places didn't come out as they did before (`settings.KNOWN_REACH`)."""
    got = play(ctx, prepare(ctx), kinds, watchdog=watchdog, beat=beat, log=log, **how)
    if REACH in kinds:
        for agent, want in (ctx.d["known_reach"] or {}).items():
            have = reached(got[REACH]["start-" + agent])
            if have[0] != want:
                raise Stop(settings.BLIND_EXIT, "%s reached the last form in %d of %d games, not in the recorded %d" % (agent, *have, want))
    return got


# While it trains.


def stage_players(of, run, stage):
    """The players of a stage's snapshots in the order of their steps, or None while one isn't here whole. ``of``: the context over the copied state folder."""
    out = []
    for k, mark in enumerate(of.scale.snapshots(stage)):
        side = context.sidecar(of.run_dir(run), mark)
        path = side and os.path.join(of.run_dir(run), "snapshots", side["file"])
        if side is None or not os.path.exists(path):
            return None
        out.append(Player("%s-%s" % (run, mark), path, side["snapshot_id"], of.path("probe.npy"), side["step"], (k,)))
    return out


def kinds_at(scale, stage):
    """A function: a stage's player -> the kinds it plays."""
    last = settings.SNAPSHOTS - 1
    return lambda p: tuple(k for k in KINDS if k != FIXED or stage in scale.fixed_at and last in p.shares)


def stage(ctx, of, run, name, *, watchdog, beat, log, **how):
    """{kind: {player: its games}} of one run's stage ``name``; None while its snapshots aren't all here."""
    players = stage_players(of, run, name)
    if players is None:
        return None
    return play(ctx, players, kinds_at(of.scale, name), watchdog=watchdog, beat=beat, log=log, **how)


def finished(ctx, of, run, name):
    """Whether every game of a run's stage is there."""
    players, kinds = stage_players(of, run, name), kinds_at(of.scale, name)
    return players is not None and all(complete(ctx, p, kinds(p)) for p in players)
