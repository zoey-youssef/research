"""The first ship at the first boss with the weakest shot against the strongest (plan.md, "Pairs, first ship"): the color agents' games, played once per level. A process of its own, since the
agents' code has packages with the same names as this experiment's:

    python -B -X utf8 first.py <where.json> <out folder> <agent> <level> <games>

The game is the same up to one step, `OPENING` steps after the boss's entrance, where the level is set in memory (ZOE-188's `trace.change`). Writes one .npz a game: a row a step."""

import importlib.util
import json
import os
import sys

os.environ["OPENBLAS_NUM_THREADS"] = "1"

OPENING = 280
FIRST_SEED = 1000
SCROLL = (0x218, 0x21C, 0x21E)
EXTRA = ("frames", "scroll0", "scroll1", "scroll2")


def main(where, out, agent, level, games):
    with open(where, encoding="utf-8") as f:
        w = json.load(f)
    color = w["color"]
    sys.path[:0] = [os.path.join(color["checkout"], "experiments", "2026-12-25-color-timing", "src"), os.path.join(color["checkout"], "lib"), w["powerups"]]
    import numpy as np
    import torch
    from boss import context, play, settings

    os.nice(10)
    torch.set_num_threads(1)
    spec = importlib.util.spec_from_file_location("powerup_trace", os.path.join(w["powerups"], "trace.py"))
    T = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(T)
    folder = os.path.join(out, agent, "first-%d" % level)
    os.makedirs(folder, exist_ok=True)
    ctx = context.Context({"scale": "full", "state": os.path.join(out, "none"), "spec": dict(game="gunbird", protocol=settings.PROTOCOL, data_dir=w["data"], rom_dir=w["roms"])})
    snapshots = os.path.join(color["trained"], "runs", agent, "snapshots")
    with open(os.path.join(snapshots, "80M.json"), encoding="utf-8") as f:
        side = json.load(f)
    now = {}

    class Traced(play.Watched):
        def step(self, action):
            o = super().step(action)
            core, i = self.unwrapped._core, len(now["rows"])
            ram, _ = T.read(T.words(core))
            if now["entered"] is None and ram["boss"] and ram["stage"] == 0:
                now["entered"] = i
            if i and ram["lives"] < now["rows"][-1]["lives"]:
                now["lost"] += 1
            hit = now["entered"] is not None and i - now["entered"] == OPENING and not now["lost"] and ram["stage"] == 0
            was = ram["power"]
            if hit:
                T.change(core, level)
            m = core.memory(2)
            now["rows"].append({**ram, "changed": int(hit), "was": was, "frames": 4, **{"scroll%d" % k: int.from_bytes(m[a : a + 2], "little") for k, a in enumerate(SCROLL)}})
            return o

    play.Watched = Traced
    for seed in range(FIRST_SEED, FIRST_SEED + games):
        path = os.path.join(folder, "%d.npz" % seed)
        if os.path.exists(path):
            continue
        now.update(rows=[], entered=None, lost=0)
        play.play({"spec": ctx.spec, "picture_hwc": ctx.picture_hwc, "mask": ctx.mask, "snapshot": os.path.join(snapshots, side["file"]), "snapshot_id": side["snapshot_id"], "probe": os.path.join(color["trained"], "probe.npy"), "seed": seed, "no_bomb": False, "die": None})
        names = list(now["rows"][0])
        with open(path + ".part", "wb") as f:
            np.savez_compressed(f, columns=np.array(names), rows=np.array([[r[c] for c in names] for r in now["rows"]], dtype=np.int64))
        os.replace(path + ".part", path)
        print(agent, level, seed, len(now["rows"]), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
