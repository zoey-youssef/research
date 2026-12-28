"""What each layer of an agent knows: linear read-outs of the ship, the boss and the bullets near the ship from the input picture, the three convolution stages and the
256 units (plan.md, "Probes"). The truth comes from the game's memory and its sprite list, which no agent sees. All agents are read on the same stored frames.

A read-out is a ridge regression, solved over the frames instead of the numbers (there are up to 71,680 of those in a layer). Its strictness is chosen inside the fitting games; the
score is from games that no fit has seen. It shows that something can be read there, not that the agent uses it."""

from __future__ import annotations

import os

import numpy as np

from . import env, progress, settings

LAYERS = ("picture", "stage 1", "stage 2", "stage 3", "256 units")
PLACES, YES_NO = ("ship across", "ship down", "boss across", "boss down"), ("boss is there", "bullet is near")
TARGETS = (*PLACES, *YES_NO)
NEAR = 48
"""Pixels of the game's 224 x 320 between the middles of the ship and of a bullet: about 1.5 ships' widths."""
STRICT = (1e-4, 1e-3, 1e-2, 1e-1, 1.0, 10.0)
"""Ridge penalties, in units of the mean squared length of a frame's numbers."""

# Gunbird's sprites. Checked by eye on 65 pictures of the first boss's fight, 2026-12-24: an older table (2026-11-27-sprite-grouping) also calls 3468 to 3479 bullets, which here are sparks on the boss.
BULLETS, BULLET_PALETTE = range(3597, 3618), 32
"""The orange balls. What else the boss sends (missiles, its body) isn't counted."""
BOSS_PALETTES = (384, 400, 416)
SHIP_X, SHIP_Y = 0x2D8, 0x2DC
SPRITE = np.dtype([("flip", "i1"), ("prio", "i1"), ("palette", "<i2"), ("x", "<i4"), ("y", "<i4"), ("cols", "<i4"), ("rows", "<i4"), ("xzoom", "<i4"), ("yzoom", "<i4"), ("code", "<i4")])
WIDE, HIGH = 224, 320


def sprites(e):
    """The list the next picture is drawn from (game-transformer-harness, docs/sprite-boards/psikyo.md), read between two frames."""
    lists = np.frombuffer(e.area("Psikyo sprite lists"), dtype=SPRITE).reshape(2, -1)
    index, ends = (np.frombuffer(e.area("Psikyo sprite list " + n), dtype="<i4") for n in ("index", "ends"))
    k = (int(index[0]) & 1) ^ 1
    return lists[k][: int(ends.reshape(2, -1)[k].max()) + 1]


def middles(s):
    """(across, down) [n, 2] of the sprites' middles on the upright picture, and the part of each that is on it, in pixels [n]. The board's picture lies on its side."""
    left, top, wide, high = s["y"], HIGH - s["x"] - 16 * s["cols"], 16 * s["rows"], 16 * s["cols"]
    a, b, c, d = np.clip(left, 0, WIDE), np.clip(left + wide, 0, WIDE), np.clip(top, 0, HIGH), np.clip(top + high, 0, HIGH)
    return np.stack([(a + b) / 2, (c + d) / 2], 1), (b - a) * (d - c)


def truth_of(row, ship, s):
    """{target: a number, or nan where there is nothing to find}. ``row``: {RAM field: value}; ``ship``: (across, down); ``s``: the sprites."""
    out = dict.fromkeys(TARGETS, np.nan)
    if not row["playing"] or not row["lives"] or not 0 <= ship[1] <= HIGH:
        return out
    out["ship across"], out["ship down"], out["boss is there"] = *ship, float(row["boss"] > 0)
    at, seen = middles(s)
    ball = np.isin(s["code"], BULLETS) & (s["palette"] == BULLET_PALETTE) & (seen > 0)
    out["bullet is near"] = float((np.hypot(*(at[ball] - ship).T) < NEAR).any())
    boss = np.isin(s["palette"], BOSS_PALETTES) & (seen > 0)
    if row["boss"] and boss.any():
        out["boss across"], out["boss down"] = np.average(at[boss], axis=0, weights=seen[boss])
    return out


def toy_truth(e, row):
    """The made-up game's: its ship only moves across, and its numbers stand in for the rest."""
    at = e.unwrapped._core["at"]
    return {"ship across": at, "ship down": row["scroll0"], "boss across": row["boss_health"] if row["boss"] else np.nan, "boss down": row["lives"], "boss is there": float(row["boss"] > 0), "bullet is near": float(at % 2)}


def look(e, about):
    row = dict(zip(about.columns, about.read(e.unwrapped.memory(2))))
    if about.name == "toy":
        return toy_truth(e, row)
    memory = e.unwrapped.memory(2)
    x, y = (int.from_bytes(memory[a : a + 2], "little", signed=True) for a in (SHIP_X, SHIP_Y))
    return truth_of(row, np.array([x, HIGH - y]), sprites(e.unwrapped))


# The stored frames.


def record(job):
    """One game of a starting agent, a frame stack kept every ``every`` steps with the truth: (stacks [n, 4, H, W] uint8, truths [n, targets])."""
    import torch

    from . import jobs, model, starts
    from gthrl.ppo import FrameStack

    policy, _ = jobs.policy_of(job)
    spec, gen, (h, w, _) = job["spec"], torch.Generator().manual_seed(job["seed"]), job["obs_hwc"]
    options = None
    if job["start"] is not None:
        points = starts.Set(job["starts"])
        options = {"state": points.state(next(p for p in points.points if p["file"] == job["start"])), "credit": 1}
    e, stack, first, stacks, truths = env.base(spec), FrameStack(1, model.FRAME_STACK, (h, w, 1), torch.device("cpu")), True, [], []
    try:
        obs, _ = e.reset(seed=job["seed"], options=options)
        with torch.inference_mode():
            for t in range(job["steps"]):
                x = stack.push(torch.from_numpy(np.ascontiguousarray(obs)).reshape(1, h, w, 1).permute(0, 3, 1, 2), torch.tensor([first]))
                first = False
                if t % job["every"] == job["every"] - 1:
                    stacks.append(x[0].numpy().astype(np.uint8).copy())
                    got = look(e, spec.about)
                    truths.append([got[k] for k in TARGETS])
                logits, _, _ = policy(x, policy.initial_state(1, torch.device("cpu")), torch.zeros(1), torch.zeros(1, dtype=torch.long))
                obs, _, over, cut, _ = e.step(int(torch.multinomial(torch.softmax(logits, -1), 1, generator=gen)))
                if over or cut:
                    break
    finally:
        e.close()
    return np.array(stacks, dtype=np.uint8).reshape(-1, model.FRAME_STACK, h, w), np.array(truths, dtype=np.float64).reshape(-1, len(TARGETS))


def fitting(games):
    """bool per frame: whether its game is one to fit on, by the game's number: two in three, among full and late games alike."""
    return np.asarray(games) % 3 != 0


# The read-outs.


def outputs(policy, stacks, batch=64):
    """{layer: [frames, numbers] float32}, each frame's numbers after the layer's last step."""
    import torch

    out = {k: [] for k in LAYERS}
    parts = [m for m in policy.encoder.trunk.children()]
    with torch.inference_mode():
        for i in range(0, len(stacks), batch):
            x = torch.from_numpy(stacks[i : i + batch]).float() / 255.0
            out[LAYERS[0]].append(x.flatten(1).numpy().copy())
            for k, stage in zip(LAYERS[1:4], parts[:3]):
                x = stage(x)
                out[k].append(torch.relu(x).flatten(1).numpy().copy())
            out[LAYERS[4]].append(policy.encoder.head(torch.relu(x).flatten(1)).numpy().copy())
    return out


def gram(blocks):
    """The products of all pairs of frames [n, n], from a list of [some, numbers]: never more than two blocks at once in 64-bit."""
    sizes = np.cumsum([0, *map(len, blocks)])
    out = np.empty((sizes[-1], sizes[-1]))
    for i, a in enumerate(blocks):
        for j, b in enumerate(blocks[: i + 1]):
            p = a @ b.T
            out[sizes[i] : sizes[i + 1], sizes[j] : sizes[j + 1]], out[sizes[j] : sizes[j + 1], sizes[i] : sizes[i + 1]] = p, p.T
    return out


def predicted(K, y, fit, ask, strict):
    """What a ridge read-out with an intercept, fitted on the frames ``fit``, says of ``ask``."""
    A, B = K[np.ix_(fit, fit)], K[np.ix_(ask, fit)]
    mean, whole, my = A.mean(0), A.mean(), y[fit].mean()
    A, B = A - mean - mean[:, None] + whole, B - mean - B.mean(1, keepdims=True) + whole
    scale = max(np.trace(A) / len(A), 1e-12)
    return my + B @ np.linalg.solve(A + strict * scale * np.eye(len(A)), y[fit] - my)


def score(target, y, said):
    """For a place: the share of its variance that is explained. For yes or no: how often a frame with a yes gets the higher number of a pair (0.5 is a guess)."""
    if target in PLACES:
        return float(1 - np.mean((y - said) ** 2) / np.var(y))
    order = np.empty(len(y))
    _, inverse, count = np.unique(said, return_inverse=True, return_counts=True)
    order = (np.cumsum(count) - (count - 1) / 2)[inverse]
    yes = y > 0
    return float((order[yes].mean() - (yes.sum() + 1) / 2) / (~yes).sum())


def read(K, truths, games, rng=None):
    """{target: {"score", "strict", "frames", "yes"}} of one layer, or None where there is too little to find. ``rng``: shuffles the truths first, among the frames that have one."""
    out, fit_games = {}, fitting(games)
    for t, target in enumerate(TARGETS):
        y, there = truths[:, t].copy(), np.isfinite(truths[:, t])
        if rng is not None:
            y[there] = rng.permutation(y[there])
        fit, ask = np.flatnonzero(there & fit_games), np.flatnonzero(there & ~fit_games)
        inner = games[fit] % 9 != 1  # inside the fitting games: which strictness to take
        enough = all(len(i) >= 8 and y[i].std() > 0 for i in (fit[inner], fit[~inner], ask)) if len(fit) and len(ask) else False
        if not enough:
            out[target] = None
            continue
        tried = [score(target, y[fit[~inner]], predicted(K, y, fit[inner], fit[~inner], s)) for s in STRICT]
        strict = STRICT[int(np.argmax(tried))]
        out[target] = {"score": score(target, y[ask], predicted(K, y, fit, ask, strict)), "strict": strict, "frames": [len(fit), len(ask)], **({} if target in PLACES else {"yes": float(y[ask].mean())})}
    return out


def probe(policy, stacks, truths, games, *, shuffled=False):
    """{layer: {target: ...}} of an agent. ``shuffled``: the same with the truths in another order, which must find nothing."""
    out = {}
    for layer, blocks in outputs(policy, stacks).items():
        out[layer] = read(gram(blocks), truths, games, np.random.default_rng(0) if shuffled else None)
        blocks.clear()
    return out


# On the Mac.


FRAMES = "probe-frames.npz"


def frames_jobs(ctx, players):
    """The games whose frames are stored: full ones and ones from the 300 places, half by each starting agent."""
    from . import games as G

    sc, out = ctx.scale, []
    full, late = G.places_of(ctx, G.FULL), G.places_of(ctx, G.REACH)
    for i in range(sc.probe_games):
        p, g = players[i // 2 % len(players)], (full if i % 2 else late)[(7 * i) % len(full if i % 2 else late)]
        out.append({**G.job_of(ctx, p, G.FULL, dict(g, seed=5_000_000 + i)), "start": g["file"], "steps": sc.probe_steps, "every": sc.probe_every})
    return out


def keep_frames(ctx, players, *, watchdog, beat, log, workers=settings.GAME_WORKERS):
    """Plays and stores the frames, once: (stacks, truths, the game of each)."""
    from . import games as G
    from . import tasks

    path = ctx.path(FRAMES)
    if not os.path.exists(path):
        got, pool = {}, G.make_pool(ctx, workers)
        try:
            for i, job in enumerate(frames_jobs(ctx, players)):
                pool.submit(i, tasks.frames, job, priority=i)
            failed = G.drain(pool, watchdog, beat, got.__setitem__)
        finally:
            pool.close()
        if failed:
            raise G.Stop(settings.EVAL_EXIT, "%d of the probes' games failed (%s)" % (len(failed), failed[0]))
        stacks, truths = (np.concatenate([got[i][k] for i in sorted(got)]) for k in (0, 1))
        tmp = ctx.path("probe-frames.tmp.npz")
        np.savez_compressed(tmp, stacks=stacks, truths=truths, games=np.repeat(sorted(got), [len(got[i][0]) for i in sorted(got)]))
        os.replace(tmp, path)
        log("probes: %d frames of %d games" % (len(stacks), len(got)))
    with np.load(path) as z:
        return z["stacks"], z["truths"], z["games"]


def of_player(ctx, player, frames, *, shuffled=False):
    """`probe` of a snapshot, kept in ``probes/<name>.json``. ``player``: a `boss.games.Player`, or None: an untrained network."""
    import torch
    from gthrun import resume

    from . import model

    name = ("untrained" if player is None else player.name) + ("-shuffled" if shuffled else "")
    path, sid = ctx.path("probes", name + ".json"), None if player is None else player.snapshot_id
    if os.path.exists(path):
        got = progress.read_json(path)
        if got["snapshot_id"] == sid:
            return got
    torch.manual_seed(0)
    policy = model.make_policy(ctx.obs_hwc, ctx.mask, ctx.spec.game)
    if player is not None:
        policy.load_state_dict(resume.load_ckpt(player.snapshot)["policy"])
    policy.eval()
    got = {"snapshot_id": sid, "step": None if player is None else player.step, "layers": probe(policy, *frames, shuffled=shuffled)}
    progress.write_json(path, got)
    return got
