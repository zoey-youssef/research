"""One job of each kind, run in a worker process (`scoring.worker`). A job is a dict with an
``id``; what it returns is saved as its done file, so a stopped stage goes on after it."""

from __future__ import annotations

import os

import numpy as np

from . import bonus, candidates, cores, players, steps
from . import game as G

_cache = {}


def _once(key, make):
    if key not in _cache:
        _cache[key] = make()
    return _cache[key]


def _harness(ctx):
    return _once("harness", lambda: cores.Harness(G.GAMES[ctx["game"]], ctx["where"]))


def _player(ctx):
    game = G.GAMES[ctx["game"]]
    return _once("player", lambda: players.PLAYERS[game.backend](game, ctx["where"]))


def exact(job, ctx):
    return _player(ctx).exact(job)


def record(job, ctx):
    return _player(ctx).record(job)


def change(job, ctx):
    return _player(ctx).change(job)


def read_back(job, ctx):
    return _player(ctx).read_back(job)


def paths(folder, name):
    return {k: os.path.join(folder, name + ext) for k, ext in (("table", ".npz"), ("frames", ".frames.zst"), ("spectra", ".spectra.npy"), ("state", ".state"))}


def write(path, data):
    with open(path + ".part", "wb") as f:
        f.write(data)
    os.replace(path + ".part", path)


def save_frames(path, frames):
    import zstandard

    write(path, zstandard.ZstdCompressor(level=3).compress(frames.tobytes()))


def load_frames(path):
    return np.frombuffer(cores.unzstd(path), dtype=np.uint8).reshape(-1, cores.SIDE, cores.SIDE)


def replay(job, ctx):
    """``job``: {"path", "keep_frames", "state_at_stage" (None: no savestate), "played" (what the
    player said of the game, or None)}. Writes the table, the spectra and, if asked, the frames."""
    harness = _harness(ctx)
    game = harness.game
    ready, value = game.ready
    stage = job["state_at_stage"]
    when = None if stage is None else lambda row: row["stage"] == stage and row[ready] == value and row["playing"] and row["lives"] > 0
    got = cores.replay(harness, job["path"], frames=job["keep_frames"], audio=True, state_when=when)
    out = paths(ctx["data"], job["id"])
    table = got["table"]
    if job["played"] is not None:
        same_as_played(table, game, job["played"])
    if game.backend == "harness":
        same_as_training_reward(table, game, harness.config)
    if job["keep_frames"]:
        save_frames(out["frames"], got["frames"])
    if got["spectra"] is not None:
        np.save(out["spectra"], got["spectra"])
    if got["state"] is not None:
        write(out["state"], got["state"])
    table.save(out["table"])
    return {"rows": len(table), "sound": got["spectra"] is not None, "state": got["state"] is not None}


def same_as_played(table, game, played):
    """The replay's table must give the totals the player reported."""
    credit = steps.credits(table, game.ships)[0]
    c = candidates.counts(table, credit, steps.clock(table))
    ours = {"score": int(table["score"][credit.last]), "stage": int(table["stage"][credit.last]), "length": credit.last - credit.first}
    if "return" in played:
        ours["return"] = float(sum(v.sum() for v in candidates.terms(candidates.weights()["current"], c).values()))
        ours["ships"] = steps.ship_clocks(table, credit, steps.clock(table, scroll=False))
    different = {k: (v, played[k]) for k, v in ours.items() if v != played[k]}
    if different:
        raise ValueError("the replay's totals differ from the game's (replayed, played): %s" % different)


def same_as_training_reward(table, game, config):
    """``current`` is `gthrl.rewards.ScoreRiseReward`, step by step, on this game."""
    from gthrl.rewards import ScoreRiseReward

    reward = ScoreRiseReward(config, score_rise=1.0, life_loss=-1.0, stage_bonus=1.0)
    names = ("lives", "stage", "score", "playing")
    rows = [dict(zip(names, r), game_over=int(r[0] == 0), cleared=0) for r in zip(*(table[n].tolist() for n in names))]
    theirs = np.array([reward(a, b) for a, b in zip(rows, rows[1:])])
    whole = steps.Credit(0, len(table) - 1, False, False)
    ours = sum(candidates.terms(candidates.weights()["current"], candidates.counts(table, whole, steps.clock(table))).values())
    if not np.array_equal(ours, theirs):
        raise ValueError("`current` differs from the training reward at step %d" % (np.flatnonzero(ours != theirs)[0] + 1))


# --- The bonuses -----------------------------------------------------------------------------


def _events(ctx):
    def load():
        with np.load(ctx["events"], allow_pickle=False) as z:
            return bonus.Events(z["centres"], z["scale"])

    return _once("events", load)


def _game(ctx, name, path=None):
    """A stored game as `bonus.play_through` takes it. Without stored frames, ``path``'s recording
    is played once more for them."""
    p = paths(ctx["data"], name)
    table = steps.Table.load(p["table"])
    if os.path.exists(p["frames"]):
        frames = load_frames(p["frames"])
    else:
        frames = cores.replay(_harness(ctx), path, frames=True)["frames"]
    if len(frames) != len(table):
        raise ValueError("%s: %d frames for %d rows" % (name, len(frames), len(table)))
    out = {"frames": frames, "buttons": table.buttons}
    if ctx["events"]:
        out["events"] = _events(ctx).of(np.load(p["spectra"]))
    return out


def fit(job, ctx):
    """``job``: {"kind", "seed", "names", "scale" (a file), "out"}."""
    with np.load(job["scale"], allow_pickle=False) as z:
        scale = (z["mean"], z["std"])
    got, _ = bonus.fit(job["kind"], job["seed"], scale, job["names"], lambda n: _game(ctx, n), job["out"])
    with open(job["out"] + ".npz.part", "wb") as f:
        np.savez(f, **got)
    os.replace(job["out"] + ".npz.part", job["out"] + ".npz")
    return {"games": len(got)}


def _frozen(kind, seed, path):
    from gthrun import resume

    saved = resume.load_ckpt(path)["model"]
    model = bonus.MODELS[kind](seed, saved["mean"], saved["std"])
    model.load(saved)
    return model


def score(job, ctx):
    """Every fitted network's bonus on one game, frozen. ``job``: {"path", "fits": [[kind, seed,
    file]]}."""
    game = _game(ctx, job["id"], job["path"])
    out = {}
    for kind, seed, path in job["fits"]:
        model = _once(("model", kind, seed), lambda: _frozen(kind, seed, path))
        out["%s-%d" % (kind, seed)] = bonus.play_through(model, game, learn=False)
    target = os.path.join(ctx["data"], job["id"] + ".bonus.npz")
    with open(target + ".part", "wb") as f:
        np.savez(f, **out)
    os.replace(target + ".part", target)
    return {"rows": len(game["frames"])}


FUNCTIONS = {f.__name__: f for f in (exact, record, change, read_back, replay, fit, score)}
