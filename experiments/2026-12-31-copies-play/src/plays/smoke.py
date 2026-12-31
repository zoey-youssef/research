"""The whole run on a made-up game (`boss.toy`) with made-up copies of both kinds, small and on the CPU, through the same code as the real one: a wrong file, a failed load check, a copy that parks, a game
whose process dies, a clock that ends the play, and going on after it."""

from __future__ import annotations

import os
import shutil
import types

import numpy as np
import torch
from gthrun import resume

from boss import env, model, progress, settings, teaching
from copying import nets, prepare, teachers
from copying import plan as recipe

from . import copies, page, plan, readings, sets, whole

TOY = "toy-back"
SHARP = 1500.0
"""What the made-up teacher's last layer is multiplied by, around its mean: an untrained network's choices are nearly even."""
SHAPE = recipe.SMOKE
SHORT_S = 4.0
"""The first play's clock: it ends before the sets do, or (on a fast machine) not; both are taken."""


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def make_teacher(spec, state, seed):
    """An untrained network with strong opinions, stored as the training stores its agents (2026-12-30-game-token's smoke)."""
    torch.manual_seed(seed)
    hwc, mask = (*spec.settings["obs_size"], 3), env.allowed(spec)
    os.makedirs(state)
    np.save(os.path.join(state, "probe.npy"), env.random_pictures(spec, mask, 8 + settings.PICTURES - 1, seed))
    ctx = types.SimpleNamespace(path=lambda *p: os.path.join(state, *p), scale=types.SimpleNamespace(probe_n=8), picture_hwc=hwc, mask=mask, names=[spec.game])
    policy = model.make_policy(hwc, mask, spec.game)
    batch = model.probe_batch(np.load(os.path.join(state, "probe.npy")), 8)
    with torch.no_grad():
        policy.actors[0].weight.mul_(SHARP)
        policy.actors[0].bias.sub_(model.logits(policy, batch, torch.device("cpu")).mean(0).float())
    folder = os.path.join(state, "runs", "four-seed2", "snapshots")
    model.save_snapshot(os.path.join(folder, "1.pt"), policy, ctx, snapshot_id=spec.game, arm="four", frames=1, nominal="80M", device="cpu")
    progress.write_json(os.path.join(folder, "80M.json"), {"file": "1.pt", "snapshot_id": spec.game, "nominal": "80M", "arm": "four", "seed": 2})
    return teaching.whole(state, "four-seed2", "80M")


def made(folder, name, kind, hwc, mask, seed, how=None):
    """A made-up copy's file, as the copy tests stored theirs. ``how(net)`` changes it first."""
    net = nets.make(recipe.T1 if kind == plan.TODAY else recipe.B1, hwc, mask, SHAPE, seed)
    if how:
        with torch.no_grad():
            how(net)
    path = os.path.join(folder, "full", "steps", name, "net.pt")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    resume.save_ckpt(path, {"net": net.state_dict(), "network": name})
    return path


def parked(net):
    """Only the shot, never a direction."""
    net.policy.actors[0].weight.zero_()
    net.policy.actors[0].bias.fill_(-30.0)
    net.policy.actors[0].bias[1] = 30.0


def the_copies(base, data, yard):
    """Five made-up copies in the plan's places, their stored numbers measured here, and a namespace with `plan`'s names for them."""
    hwc, mask, out = data.hwc, data.mask, []
    kinds = (("squares-a", plan.SQUARES, plan.TRIAL, None), ("today-a", plan.TODAY, plan.TRIAL, None), ("today-b", plan.TODAY, plan.TRIAL, None), ("today-c", plan.TODAY, plan.MARKS, None), ("today-d", plan.TODAY, plan.MARKS, None))
    for k, (name, kind, judged, how) in enumerate(kinds):
        made(base, name, kind, hwc, mask, 10 + k, how)
        c = plan.Copy(name, kind, 0.0, judged, plan.GAME_TOKEN, "full/steps/%s/net.pt" % name, "", name)
        path = os.path.join(base, *c.path.split("/"))
        stored = copies.closed(copies.load(c, path, hwc, mask, SHAPE), data, judged, plan.GAME, yard)
        out.append(plan.Copy(name, kind, stored, judged, plan.GAME_TOKEN, c.path, progress.sha256(path), name))
    return out


def namespace(cs):
    return types.SimpleNamespace(COPIES=tuple(cs), LANES=plan.LANES, EXTRAS=plan.EXTRAS, PAIR=plan.PAIR, GAP=plan.GAP, STOP=plan.STOP, SPREAD=plan.SPREAD)


def run(base, log=print):
    """Returns the last play's `whole.run`, for the results' writer."""
    at = lambda *p: os.path.join(base, *p)  # noqa: E731
    shutil.rmtree(base, ignore_errors=True)  # the smoke before this one
    spec = env.Spec.of(TOY, settings.TOY_PROTOCOL)
    found, games = make_teacher(spec, at("state"), 0), at("games")
    was, teachers.WORKERS = teachers.WORKERS, 2
    try:
        teachers.play_all(spec, found, games, SHAPE.games, lambda _: None)
    finally:
        teachers.WORKERS = was
    stored = prepare.fingerprint(games, prepare.seeds_of(SHAPE))
    scale = plan.Scale(games=SHAPE.games, limit_s=600.0, draws=200, tries=3, tick_s=0.02)
    kw = dict(spec=spec, stored_games=games, found=found, stored=stored, yardstick=None, runs={plan.GAME_TOKEN: at("copies"), plan.COPY_RATE: at("copies")}, shape=SHAPE, log=log)

    # The data once, for the made-up copies' own numbers.
    data = prepare.Data({plan.GAME: spec}, {plan.GAME: games}, lambda *p: at("first", "data", *p), SHAPE, torch.device("cpu"))
    yard = whole.prepared(data, found, stored, None, lambda *p: at("first", "data", *p), log)
    cs = the_copies(at("copies"), data, yard)

    # 1. Stored games that aren't the plan's, a teacher's count that is another, and a copy's file that is another: each refuses before a game is played.
    for name, change in (("other games", dict(stored="0" * 64)), ("another count", dict(must=(1, 1))), ("another file", dict(the=namespace([cs[0], plan.Copy(**{**vars(cs[1]), "sha256": "0" * 64}), *cs[2:]])))):
        try:
            whole.run(**{**kw, "the": namespace(cs), "scale": scale, "work": at("refused-" + name.replace(" ", "-")), **change})
        except (prepare.Refused, copies.Refused) as e:
            log("smoke, %s: refused (%s)" % (name, e))
        else:
            raise AssertionError("%s went unnoticed" % name)
        need(not os.path.exists(at("refused-" + name.replace(" ", "-"), "sets")), "%s: games were played" % name)

    # 2. The clock ends the play before the sets do; a game's process dies once on the way.
    seeds = list(prepare.seeds_of(SHAPE))
    die = {(cs[1].name, seeds[0]): at("died")}
    short = whole.run(**kw, the=namespace(cs), scale=plan.Scale(**{**vars(scale), "limit_s": SHORT_S}), work=at("first"), die=die)
    need(os.path.exists(at("died")), "the planted death didn't happen")
    need(short["spent_s"] >= SHORT_S or all(s["whole"] for s in list(short["sets"].values())[:3]), "the play ended early without its sets")
    cut = [n for n, s in short["sets"].items() if s["begun"] and not s["whole"]]
    for key, idx in (("pair", plan.PAIR), ("gap", plan.GAP)):
        names = [cs[i].name for i in idx]
        d = short["read"][key]
        need(d is None or short["read"]["hint"][key] == any(n in cut for n in names), "a cut set's reading isn't called a hint")
    page.top(short, namespace(cs)), page.table(short, namespace(cs))
    log("smoke, short clock: %.1f s of play, sets %s" % (short["spent_s"], {n: s["games"] for n, s in short["sets"].items()}))

    # 3. The same command again, with time: it goes on with the games that are missing, and the clock goes on from where it was.
    played = {c.name: set(sets.have(at("first", "sets"), c, seeds)) for c in cs}
    stamps = {(n, s): os.stat(at("first", "sets", n, "%d.npz" % s)).st_mtime_ns for n, ss in played.items() for s in ss}
    full = whole.run(**kw, the=namespace(cs), scale=scale, work=at("first"))
    need(all(s["whole"] for s in full["sets"].values()), "with time, a set stayed unfinished: %s" % full["sets"])
    need(full["spent_s"] >= short["spent_s"], "the clock began again")
    need(all(os.stat(at("first", "sets", n, "%d.npz" % s)).st_mtime_ns == t for (n, s), t in stamps.items()), "a finished game was played again")
    need(not any(full["read"]["hint"].values()) and full["read"]["alike"] is not None, "whole sets, and still a hint or no spread")
    for c in cs:
        r = full["rows"][c.name]
        need(r["games"] == SHAPE.games and r["frames"] > 0 and 0 <= r["still"] <= 1, "%s: its row is %s" % (c.name, r))
        for s in seeds:  # a game is its start's: the same start gives every copy the same first picture, and the trace is whole
            with np.load(at("first", "sets", c.name, "%d.npz" % s)) as z:
                need(len(z["decisions"]) == len(z["odds"]) == full_games(at("first", "sets", c.name), s)["decisions"], "%s, start %d: its trace isn't whole" % (c.name, s))
    need(full["teacher"]["games"] == SHAPE.games, "the teacher's row")
    again = whole.run(**kw, the=namespace(cs), scale=scale, work=at("first"))
    need(again["read"] == full["read"] and again["rows"] == full["rows"], "the same games read twice gave other numbers")

    # 4. A copy whose stored number isn't what it gives doesn't play, and its reading is "no reading"; one that only shoots is seen to park.
    made(at("copies"), "parks", plan.TODAY, data.hwc, data.mask, 30, parked)
    path = at("copies", "full", "steps", "parks", "net.pt")
    c = plan.Copy("parks", plan.TODAY, 0.0, plan.TRIAL, plan.GAME_TOKEN, "full/steps/parks/net.pt", progress.sha256(path), "parks")
    stays = plan.Copy(**{**vars(c), "stored": copies.closed(copies.load(c, path, data.hwc, data.mask, SHAPE), data, plan.TRIAL, plan.GAME, yard)})
    off = plan.Copy(**{**vars(cs[2]), "stored": cs[2].stored + 10 * plan.LOAD_TOL})
    the = namespace([cs[0], stays, off, cs[3], cs[4]])
    the.EXTRAS = ()
    odd = whole.run(**kw, the=the, scale=scale, work=at("second"))
    need(odd["read"]["reading1"] == readings.PARKS and odd["read"]["parked"]["parks"] and odd["rows"]["parks"]["still"] == 1.0, "a ship that only shoots wasn't seen to park: %s" % odd["rows"]["parks"])
    need(odd["read"]["reading2"] == readings.NO_READING and odd["rows"][off.name] is None and not odd["sets"][off.name]["begun"], "a copy that failed its load check played")
    need(odd["read"]["outcome"] == readings.NO_CHANGE and odd["read"]["alike"] is None, "the outcome of a parked pair")
    need("Parks" in page.top(odd, the) and "Load check failed" in page.top(odd, the) and "not played" in "\n".join(page.table(odd, the)), "the page hides it")
    return full, namespace(cs)


def full_games(folder, seed):
    return progress.read_json(os.path.join(folder, "%d.json" % seed))
