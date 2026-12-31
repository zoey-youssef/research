"""Step 2 (plan.md, "The pictures"): a game's stored games are played back from their buttons, one decision in some is kept, and every network's outputs on those pictures are stored: its last layer, its critic's
number, and the mean of each channel of its third stage. A process plays one game; each stored game is saved as it ends, so an interrupted run goes on from there."""

from __future__ import annotations

import os
import time

import numpy as np

from boss import progress
from powerups.layout import COLUMNS

from . import plan, readout

STORED, UNTRAINED = "stored", "untrained"


class Refused(RuntimeError):
    """Something that trying again won't mend."""


def premise(folder, seeds):
    """plan.md's P7 for the stored games of ``seeds`` in ``folder``: the ship count falls exactly as often as the game's total of ships lost, and there is a row for every decision. Returns (games, ships lost)."""
    total = 0
    for s in seeds:
        note = progress.read_json(os.path.join(folder, "%d.json" % s))
        with np.load(os.path.join(folder, "%d.npz" % s)) as z:
            lives, decisions = z["steps"][:, COLUMNS.index("lives")], len(z["decisions"])
        ships = sum(note["terms"]["ships_" + p] for p in ("before", "at", "after"))
        if len(lives) != decisions or readout.losses(lives) != ships:
            raise Refused("%s, start %d: the ship count falls %d times in %d rows, and the game's totals say %d ships in %d decisions" % (folder, s, readout.losses(lives), len(lives), ships, decisions))
        total += ships
    return len(seeds), total


def rows_of(folder, seeds, number, scale):
    """(rows [n, 2] of (start, decision), their labels [n], the rows whose pictures are kept [m]): one decision in ``scale.one_in`` of every game, and ``scale.kept`` of those of the odd starts, all drawn by
    `plan.SEED` and the game's ``number`` alone."""
    rng, rows, labels = np.random.default_rng([plan.SEED, number]), [], []
    for s in seeds:
        with np.load(os.path.join(folder, "%d.npz" % s)) as z:
            y = readout.labels(z["steps"][:, COLUMNS.index("lives")])
        for k in np.flatnonzero(rng.integers(scale.one_in, size=len(y)) == 0):
            rows.append((s, int(k)))
            labels.append(bool(y[k]))
    rows, labels = np.array(rows, np.int64).reshape(-1, 2), np.array(labels, bool)
    odd = np.flatnonzero(rows[:, 0] % 2 == 1)
    kept = np.sort(rng.choice(odd, min(scale.kept, len(odd)), replace=False))
    return rows, labels, kept


def load(net, hwc, mask):
    """A network of the job, on the CPU. A stored one must give its stored reference outputs again."""
    import torch
    from gthrun import resume

    from boss import model

    if net["kind"] == UNTRAINED:
        torch.manual_seed(net["seed"])
        return model.make_policy(hwc, mask, "untrained").eval()
    ck = resume.load_ckpt(net["path"])
    policy = model.make_policy(hwc, mask, "stored")
    policy.load_state_dict(ck["policy"])
    policy.eval()
    model.load_check(policy, model.probe_batch(np.load(net["probe"]), ck["ref_logits"].shape[0]), ck["ref_logits"])
    return policy


def outputs(policy, x):
    """(the last layer [n, U], the critic's number [n], the third stage's channels, each its mean over its places [n, C]) on pictures ``x`` (uint8 [n, C, H, W])."""
    import torch

    seen = {}
    hook = policy.encoder.trunk[2].register_forward_hook(lambda _m, _i, out: seen.update(stage=out))
    try:
        with torch.no_grad():
            last = policy.encoder(x)
            value = policy.critics[0](last).squeeze(-1)
    finally:
        hook.remove()
    return last.numpy(), value.numpy(), seen["stage"].mean((2, 3)).numpy()


def head(policy, mask):
    """(weights [A, U], shifts [A]) of the layer that reads the allowed actions' logits from the last layer."""
    can = np.flatnonzero(mask)
    return policy.actors[0].weight.detach().numpy()[can].astype(np.float64), policy.actors[0].bias.detach().numpy()[can].astype(np.float64)


def game(job):
    """A process's work: {"spec", "game", "number", "folder", "seeds", "scale", "networks": [{"name", "kind", "path", "probe", "seed"}], "hwc", "mask", "out", "die": the smoke's hook}. Leaves in ``out``:
    rows.npy, labels.npy, kept.npy, pictures.npy (of the kept rows, [m, H, W, C]), and <network>.npz with "last", "value" and "channels". Returns the seconds of playing back and of the networks, a picture."""
    import torch

    from copying import stream

    torch.set_num_threads(1)
    out, scale, seeds = job["out"], job["scale"], job["seeds"]
    done = os.path.join(out, "done.json")
    if os.path.exists(done):
        return progress.read_json(done)
    os.makedirs(os.path.join(out, "parts"), exist_ok=True)
    rows, labels, kept = rows_of(job["folder"], seeds, job["number"], scale)
    is_kept = np.zeros(len(rows), bool)
    is_kept[kept] = True
    nets = {n["name"]: load(n, tuple(job["hwc"]), tuple(job["mask"])) for n in job["networks"]}
    part = lambda s: os.path.join(out, "parts", "%d.npz" % s)  # noqa: E731
    e, played, passed, pictures = stream.make(job["spec"]), 0.0, 0.0, 0
    try:
        for s in seeds:
            if os.path.exists(part(s)):
                continue
            if job.get("die") and not os.path.exists(job["die"]) and s == seeds[len(seeds) // 2]:
                open(job["die"], "w").close()
                os._exit(9)
            mine = np.flatnonzero(rows[:, 0] == s)
            want, t0, seen = set(rows[mine, 1].tolist()), time.time(), []
            for k, x in stream.playback(e, os.path.join(job["folder"], "%d.npz" % s), s):
                if k in want:
                    seen.append(x)
            played += time.time() - t0
            if len(seen) != len(mine):
                raise Refused("%s, start %d: %d of %d pictures found" % (job["game"], s, len(seen), len(mine)))
            seen = np.stack(seen) if seen else np.zeros((0, *stream.shape(job["spec"])), np.uint8)
            t0, got = time.time(), {}
            for name, policy in nets.items():
                parts = [outputs(policy, torch.from_numpy(np.ascontiguousarray(seen[i : i + scale.batch].transpose(0, 3, 1, 2)))) for i in range(0, len(seen), scale.batch)]
                for key, each, width in (("last", 0, policy.encoder.out_dim), ("value", 1, None), ("channels", 2, None)):
                    got["%s/%s" % (name, key)] = np.concatenate([p[each] for p in parts]) if parts else np.zeros((0, width) if width else (0,), np.float32)
            passed += time.time() - t0
            pictures += len(seen)
            np.savez(part(s) + ".tmp.npz", pictures=seen[is_kept[mine]], **got)
            os.replace(part(s) + ".tmp.npz", part(s))
            if s == seeds[0]:
                per = passed / max(1, len(seen)) / len(nets)
                print("%s: its first stored game took %.1f s to play back, and a network %.4f s a picture: about %.0f minutes for its %d games and %d pictures" % (job["game"], played, per, (played * len(seeds) + per * len(nets) * len(rows)) / 60, len(seeds), len(rows)), flush=True)
    finally:
        e.close()
    with np.load(part(seeds[0])) as z:
        names = [k for k in z.files if k != "pictures"]
    whole = {k: [] for k in ["pictures", *names]}
    for s in seeds:
        with np.load(part(s)) as z:
            for k in whole:
                whole[k].append(z[k])
    np.save(os.path.join(out, "pictures.npy"), np.concatenate(whole["pictures"]))
    for name in nets:
        np.savez(os.path.join(out, name + ".tmp.npz"), **{k.split("/")[1]: np.concatenate(v) for k, v in whole.items() if k.startswith(name + "/")})
        os.replace(os.path.join(out, name + ".tmp.npz"), os.path.join(out, name + ".npz"))
    np.save(os.path.join(out, "rows.npy"), rows)
    np.save(os.path.join(out, "labels.npy"), labels)
    np.save(os.path.join(out, "kept.npy"), kept)
    for s in seeds:
        os.remove(part(s))
    took = {"played_s": played, "networks_s": passed, "pictures": pictures, "rows": int(len(rows)), "kept": int(len(kept)), "with_label": int(labels.sum())}
    progress.write_json(done, took)
    return took


def all_games(jobs, log, tries=3, processes=2):
    """Every game's `game`, ``processes`` at a time, each in a process of its own (it holds one emulator). A process that dies is begun again, ``tries`` times at most. Returns {game: what it took}."""
    import concurrent.futures
    import multiprocessing
    from concurrent.futures.process import BrokenProcessPool

    out, left = {}, {j["game"]: tries for j in jobs}
    todo = list(jobs)
    while todo:
        again = []
        with concurrent.futures.ProcessPoolExecutor(processes, mp_context=multiprocessing.get_context("spawn"), max_tasks_per_child=1) as pool:
            waiting = {pool.submit(game, j): j for j in todo}
            for f in concurrent.futures.as_completed(waiting):
                j = waiting[f]
                try:
                    out[j["game"]] = f.result()
                    log("%s: %d pictures through %d networks; %.0f s of playing back, %.0f s of networks" % (j["game"], out[j["game"]]["rows"], len(j["networks"]), out[j["game"]]["played_s"], out[j["game"]]["networks_s"]))
                except BrokenProcessPool:
                    left[j["game"]] -= 1
                    log("%s: its process died (%d tries left)" % (j["game"], left[j["game"]]))
                    if left[j["game"]] <= 0:
                        raise Refused("%s: its process died %d times" % (j["game"], tries)) from None
                    again.append(j)
        todo = again
    return out
