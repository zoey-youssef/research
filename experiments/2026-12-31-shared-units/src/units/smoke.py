"""The whole run, small, on two made-up games (`boss.toy`) with small made-up networks, through the same code as the real one: stored games that are others, a stored game whose ship count disagrees, a
network's file that is another, a process that dies, an instrument test that can end the run, a restart, and the readings (forced when the instrument fails on these networks, which know nothing)."""

from __future__ import annotations

import dataclasses
import os
import shutil
import types

import numpy as np
import torch

from boss import env, model, progress, settings, teaching
from copying import prepare, teachers
from powerups.layout import COLUMNS

from . import page, passes, plan, whole

TOYS = {"gunbird": "toy", "gunhed": "toy-back"}
SHARP = 1500.0
SCALE = plan.SMOKE


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def make_network(spec, state, seed):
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
    model.save_snapshot(os.path.join(folder, "1.pt"), policy, ctx, snapshot_id="made-up-%d" % seed, arm="four", frames=1, nominal="80M", device="cpu")
    progress.write_json(os.path.join(folder, "80M.json"), {"file": "1.pt", "snapshot_id": "made-up-%d" % seed, "nominal": "80M", "arm": "four", "seed": 2})
    return teaching.whole(state, "four-seed2", "80M")


def spoiled(folder, out, seeds):
    """A copy of the stored games in which one game's ship count falls once more than its totals say."""
    shutil.copytree(folder, out)
    path = os.path.join(out, "%d.npz" % seeds[1])
    with np.load(path) as z:
        was = dict(z)
    steps = was["steps"].copy()
    steps[len(steps) // 2 :, COLUMNS.index("lives")] -= 1
    np.savez_compressed(path, **{**was, "steps": steps})
    return out


def run(base, log=print):
    """Returns the last run's `whole.run`, for the results' writer."""
    at = lambda *p: os.path.join(base, *p)  # noqa: E731
    shutil.rmtree(base, ignore_errors=True)  # the smoke before this one
    games, seeds = tuple(TOYS), list(range(plan.START, plan.START + SCALE.stored))
    specs = {g: env.Spec.of(toy, settings.TOY_PROTOCOL) for g, toy in TOYS.items()}
    found, folders = {}, {}
    was, teachers.WORKERS = teachers.WORKERS, 2
    try:
        for k, g in enumerate(games):
            found[g], folders[g] = make_network(specs[g], at("state", g), k), at("games", g)
            teachers.play_all(specs[g], found[g], folders[g], SCALE.stored, lambda _: None)
    finally:
        teachers.WORKERS = was
    networks = []
    for k, (name, kind) in enumerate((("three-games-1", plan.THREE), ("three-games-2", plan.THREE), ("pull-kept-1", plan.KEPT), ("pull-kept-2", plan.KEPT))):
        f = make_network(specs[games[k % 2]], at("state", name), 10 + k)
        networks.append((plan.Network(name, kind, "four-seed2", "80M", f["sha256"], games), f))
    stored = {g: prepare.fingerprint(folders[g], seeds) for g in games}
    setup = whole.Setup(games, specs, folders, stored, found, networks, plan.UNTRAINED, SCALE)
    quiet = lambda _: None  # noqa: E731

    # 1. What must end the run before a picture is played back.
    bad = spoiled(folders[games[0]], at("spoiled"), seeds)
    other = [(dataclasses.replace(networks[0][0], sha256="0" * 64), networks[0][1]), *networks[1:]]
    for name, changed in (
        ("other games", {"stored": {**stored, games[0]: "0" * 64}}),
        ("a ship count that disagrees", {"folders": {**folders, games[0]: bad}, "stored": {**stored, games[0]: prepare.fingerprint(bad, seeds)}}),
        ("another file", {"networks": other}),
    ):
        work = at("refused-" + name.replace(" ", "-"))
        try:
            whole.run(whole.Setup(**{**vars(setup), **changed}), work, quiet)
        except passes.Refused as e:
            log("smoke, %s: refused (%s)" % (name, e))
        else:
            raise AssertionError("%s went unnoticed" % name)
        need(not os.path.exists(os.path.join(work, "passes")), "%s: pictures were played back" % name)

    # 2. The run as it is, with a process that dies half-way through a game's stored games. These networks know nothing, so the instrument may fail: then there is no reading.
    first = whole.run(setup, at("run"), log, die={games[1]: at("died")})
    need(os.path.exists(at("died")), "the planted death didn't happen")
    need(first["stopped"] == (first["ranking"] is None) and first["stopped"] == ("networks" not in first), "a stopped run with readings, or the other way round")
    need(all(len(t["rows"]) == 3 and t["passed"] == (not t["why"]) for t in first["instrument"].values()), "an instrument test without its three rows, or failed without a word")
    need("passed" not in progress.read_json(at("run", "instrument-own-damage.json")), "the instrument test's verdict is kept in a file")
    for g in games:
        need(not os.listdir(at("run", "passes", g, "parts")), "%s: parts were left" % g)
        rows, kept = np.load(at("run", "passes", g, "rows.npy")), np.load(at("run", "passes", g, "kept.npy"))
        need(len(np.load(at("run", "passes", g, "pictures.npy"), mmap_mode="r")) == len(kept) and (rows[kept, 0] % 2 == 1).all() and len(np.unique(rows[:, 0])) == SCALE.games, "%s: its rows aren't the plan's" % g)
        for n in [n.name for n, _ in networks] + ["untrained-1", "teacher-" + g]:
            with np.load(at("run", "passes", g, n + ".npz")) as z:
                need(len(z["last"]) == len(z["value"]) == len(z["channels"]) == len(rows) and np.isfinite(z["last"]).all(), "%s, %s: its outputs aren't whole" % (g, n))
    page.top(first), page.instrument_rows(first)
    log("smoke: the instrument %s" % ("failed on these networks, and the run stopped" if first["stopped"] else "passed with the ranking by %s" % first["ranking"]))

    # 3. The same again: nothing is played back or tested again, and it says the same.
    stamps = {g: os.stat(at("run", "passes", g, "done.json")).st_mtime_ns for g in games}
    again = whole.run(setup, at("run"), quiet)
    need(again == first, "the same run twice says something else")
    need(all(os.stat(at("run", "passes", g, "done.json")).st_mtime_ns == t for g, t in stamps.items()), "a finished game was played back again")

    # 4. The readings, forced if the instrument failed, and once more from what was kept.
    read = whole.run(setup, at("run"), log, force=plan.READ_WITH)
    need(set(read["networks"]) == {n.name for n, _ in networks} and set(read["kinds"]) == {plan.THREE, plan.KEPT}, "a network or a kind without a reading")
    for n in read["networks"].values():
        need(set(n["off"]) == {plan.ACTIVITY, plan.OWN} and len(n["across"]["pairs"]) == 2 and len(n["channels"]) == 2 and len(n["like_share"]) == 2, "a network's numbers aren't whole: %s" % sorted(n))
    need(whole.run(setup, at("run"), quiet, force=plan.READ_WITH) == read, "the readings from what was kept are others")
    text = "\n".join([page.top(read), *page.instrument_rows(read), *page.curve_rows(read), *page.switching_rows(read), *page.across_rows(read), *page.beside_rows(read)])
    need("nan" not in text.lower(), "the page has a number that isn't one")
    return read
