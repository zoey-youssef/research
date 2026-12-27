"""After the results, read by no mark: 100 normal test games of `levels`' networks at 25M, 30M and 35M frames and of its checkpoints from just before the resume at 27.8M, with the experiment's own code, seeds and workers.

    python analysis/between.py <out folder> <the arms' trained folder> <folder with seed1/ and seed2/ checkpoint.pt and .json> <the harness's data folder> <the ROMs' folder>

A checkpoint has no reference outputs, so they are worked out here on the processor. The same call goes on where it stopped."""

import argparse
import hashlib
import json
import os
import sys

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.normpath(os.path.join(HERE, "..", "..", "lib"))]


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def snapshot(ctx, of, folder, like, out):
    """The checkpoint in ``folder`` as a snapshot file; ``like``: one of the same run, whose other entries it takes."""
    import numpy as np
    import torch
    from boss import model
    from gthrun import resume

    policy, like = model.make_policy(ctx.picture_hwc, ctx.mask, ctx.spec.game), resume.load_ckpt(like)
    policy.load_state_dict(resume.load_ckpt(os.path.join(folder, "checkpoint.pt"))["policy"])
    policy.eval()
    with open(os.path.join(folder, "checkpoint.pt"), "rb") as f:
        sid = hashlib.sha256(f.read()).hexdigest()[:32]
    ref = model.logits(policy, model.probe_batch(np.load(of.path("probe.npy")), like["ref_logits"].shape[0]), torch.device("cpu"))
    torch.save({**like, "policy": model.cpu_state(policy), "ref_logits": ref, "snapshot_id": sid}, out)


def main(out, trained, before, data, roms):
    from boss import context, games, progress, stage, strength
    from gthrun import resume

    args = argparse.Namespace(every=4, data_dir=data, rom_dir=roms, device=None, ram_cap_gb=None)
    ctx, of = (context.Context(stage.context_dict(args, os.path.abspath(p), "full-4")) for p in (os.path.join(out, "state"), trained))
    log, todo = context.logger(os.path.join(out, "log.txt")), []
    for seed in (1, 2):
        run, folder = "levels4-seed%d" % seed, os.path.join(before, "seed%d" % seed)
        snaps, made = os.path.join(of.run_dir(run), "snapshots"), os.path.join(out, "%s-27.8M.pt" % run)
        sides = {m: load(os.path.join(snaps, m + ".json")) for m in ("25M", "30M", "35M")}
        if not os.path.exists(made):
            snapshot(ctx, of, folder, os.path.join(snaps, sides["25M"]["file"]), made)
        todo.append((run, "27.8M", {"snapshot_id": resume.load_ckpt(made)["snapshot_id"], "arm": "levels4", "seed": seed, "frames": load(os.path.join(folder, "checkpoint.json"))["frames"]}, made))
        todo += [(run, m, side, os.path.join(snaps, side["file"])) for m, side in sides.items()]
    for run, mark, side, path in sorted(todo, key=lambda x: (("27.8M", "30M", "25M", "35M").index(x[1]), x[0])):
        done = os.path.join(out, "%s-%s.json" % (run, mark))
        if os.path.exists(done):
            continue
        found = games.play(ctx, [of], games.MEASURED, of, run, mark, side, path, each=games.EACH, guard=games.look, log=log)
        progress.write_json(done, {**games.summary(found, ctx.spec.about.fps), "frames": side["frames"], "strength": strength.summary(strength.load(ctx.path("games", run + "-" + mark)))})


if __name__ == "__main__":
    main(*sys.argv[1:])
