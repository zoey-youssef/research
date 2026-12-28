"""Everything on Gunbird's screen, every 2 frames, of stored test games played again (README.md). The memory is read for measuring; the policy sees pictures only.

    tracing.py agent RUN MARK FIRST LAST STEP     seeds FIRST, FIRST+STEP, ... < LAST; each must end as the stored game did
    tracing.py random - - FIRST LAST STEP         every allowed action alike, a decision every 4 frames, on the same seeds
    tracing.py human - - FIRST LAST STEP          the recordings, by number
    tracing.py kept RUN MARK FIRST LAST STEP      2026-12-26-power-habit's test games, from the actions they keep: every row of them must be met

OUT/traces/<set>/<seed or name>.npz: ram [n, COLUMNS], bullets [k, (row, slot, x, y, across, down)] with speeds in pixels a frame, enemies [k, (row, slot, x, y, health at the start, health now)].
A game that is there already is left alone."""

import json
import os
import sys
import time

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import gymnasium  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
import zstandard  # noqa: E402
from places import OUT, P, rig  # noqa: E402

from boss import context, env, play, settings  # noqa: E402
from gthrl.export_demos import read_masks  # noqa: E402
from gtharness import _native  # noqa: E402

R = rig()
COLUMNS = (*R.COLUMNS, "scroll0", "scroll1", "scroll2")


class Log:
    def __init__(self):
        self.ram, self.bullets, self.enemies = [], [], []

    def add(self, core, action, about):
        m, i = bytes(core.memory(2)), len(self.ram)
        self.ram.append((*R.ram(m, action), *(int.from_bytes(m[o : o + 2], "little") for o in about.scroll)))
        for a, (x, y, u, v) in R.bullets(m).items():
            self.bullets.append((i, (R.FLYING_END - a) // R.FLYING_SIZE, x, R.HIGH - y, u, -v))
        e = R.enemies(m)
        for s in np.flatnonzero((e[:, 3] > 0) & (e[:, 3] <= e[:, 2])):
            self.enemies.append((i, s, *e[s]))

    def save(self, path, **kw):
        f = lambda x, k: np.array(x, np.float32).reshape(-1, k)  # noqa: E731
        np.savez_compressed(path + ".tmp.npz", ram=np.array(self.ram, np.float64), bullets=f(self.bullets, 6), enemies=f(self.enemies, 6), **kw)
        os.replace(path + ".tmp.npz", path)


def read_json(path):
    with open(path) as f:
        return json.load(f)


def stored(run, mark, seed):
    for d in P["games"]:
        path = "%s/%d.json" % (d.format(run=run, mark=mark), seed)
        if os.path.exists(path):
            return read_json(path)
    raise SystemExit("no stored game %s-%s %d" % (run, mark, seed))


def make_context():
    return context.Context({"scale": "full", "state": OUT + "/none", "spec": dict(game="gunbird", protocol=settings.PROTOCOL, data_dir=P["data"], rom_dir=P["roms"])})


def load(core, folder):
    """Puts the game where a recording starts; [the buttons of a frame]."""
    with open(folder + "/start.state", "rb") as f:
        core.unserialize(zstandard.ZstdDecompressor().decompressobj().decompress(f.read()))
    return read_masks(folder).tolist()


def main():
    torch.set_num_threads(1)
    os.nice(10)
    kind, run, mark, first, last, step = sys.argv[1], sys.argv[2], sys.argv[3], *map(int, sys.argv[4:7])
    ctx = make_context()
    about = ctx.spec.about
    name = {"agent": "%s-%s" % (run, mark), "random": "random", "human": "human", "kept": "%s-%s" % (run, mark)}[kind]
    out = "%s/traces/%s" % (OUT, name)
    os.makedirs(out, exist_ok=True)
    if kind == "human":
        return human(ctx, about, out, first, last, step)
    if kind == "kept":
        return kept(ctx, about, out, run, mark, range(first, last, step))
    log, real = {}, env.base

    class Piece(gymnasium.Wrapper):
        def step(self, action):
            o = self.env.step(action)
            log["log"].add(self.unwrapped._core, int(action), about)
            return o

        def reset(self, **kw):
            o = self.env.reset(**kw)
            log["log"] = Log()
            log["log"].add(self.unwrapped._core, -1, about)
            return o

    env.base = lambda spec, record=None: Piece(real(spec, record))
    source, m = ("four-seed1", "80M") if kind == "random" else (run, mark)
    side = read_json("%s/runs/%s/snapshots/%s.json" % (P["trained"], source, m))
    for seed in range(first, last, step):
        path = "%s/%d.npz" % (out, seed)
        if os.path.exists(path):
            continue
        t0 = time.time()
        job = {"spec": ctx.spec, "picture_hwc": ctx.picture_hwc, "mask": ctx.mask, "snapshot": "%s/runs/%s/snapshots/%s" % (P["trained"], source, side["file"]), "snapshot_id": side["snapshot_id"], "probe": P["trained"] + "/probe.npy", "seed": seed, "no_bomb": False, "die": None}
        policy = play.policy_of(job)[0]
        if kind == "random":
            chances = torch.where(torch.tensor(ctx.mask), 0.0, -1e9)[None]
            policy.forward = lambda x, state, done, head: (chances, None, state)
        got = play.play(job)
        if kind == "agent":
            old = stored(run, mark, seed)
            diff = [k for k in old if k not in ("seconds", "load_gap", "kind") and k in got and json.loads(json.dumps(got[k])) != old[k]]
            if diff:
                raise SystemExit("%s %d differs in %s" % (name, seed, diff))
        log["log"].save(path, about=json.dumps({k: v for k, v in got.items()}), columns=COLUMNS)
        print(name, seed, len(log["log"].ram), "rows, %.1f s" % (time.time() - t0), flush=True)


def human(ctx, about, out, first, last, step):
    """The recordings, played by the harness's own replayer: it stops at the first of the recording's checksums (one per 60 frames, and at the end) that the replay doesn't meet."""
    them = read_json(P["recordings"])
    print(len(them), "recordings")
    for k in range(first, min(last, len(them)), step):
        x = them[k]
        name = x["id"]
        path = "%s/%s.npz" % (out, name)
        if os.path.exists(path):
            continue
        t0, log = time.time(), Log()
        replay = _native.Replayer(x["folder"], P["recorded_with"] + "/cores/fbneo_libretro.dylib", P["roms"] + "/gunbird.zip", P["recorded_with"] + "/system", 84, 84, None, 0, "area")
        try:
            frames = replay.frames
            for i in range(frames // 2):
                replay.run_to(2 * (i + 1))
                log.add(replay, -1, about)
            replay.run_to_end()
        finally:
            replay.close()
        r = np.array(log.ram)
        score, lost = int(r[-1, COLUMNS.index("score")]), int((np.diff(r[:, COLUMNS.index("lives")]) < 0).sum())
        if lost != x["lives_lost"]:
            raise SystemExit("%s loses %d ships, not %d" % (name, lost, x["lives_lost"]))
        log.save(path, about=json.dumps({"recording": name, "frames": frames, "score": score, "score_noted": x["score_last"]}), columns=COLUMNS)
        print("human", name, len(log.ram), "rows, every checksum met, score %d (noted %d), %.1f s" % (score, x["score_last"], time.time() - t0), flush=True)


KEPT = ("boss", "lives", "stage", "score", "reward", "power", "timer", "bombs", "x", "y", "state", "safe", "value", "action", "playing", "character", "changed")
"""The columns of `steps` in 2026-12-26-power-habit's traces (its `powerups.layout`): what is there after every 4 frames, and the action of these 4."""
SAME = {"boss": "boss", "lives": "lives", "stage": "stage", "score": "score", "power": "power", "timer": "power_time", "bombs": "bombs", "x": "x", "y": "y", "state": "state", "safe": "safe", "playing": "playing"}


def kept(ctx, about, out, run, mark, seeds):
    """Games of agents that decide every 4 frames, played again from the actions alone: the base environment takes 2 frames a step, and draws the sticky buttons from the same seed."""
    e = env.base(ctx.spec)
    for seed in seeds:
        path = "%s/%d.npz" % (out, seed)
        if os.path.exists(path):
            continue
        with np.load("%s/%d.npz" % (P["kept"].format(run=run, mark=mark), seed)) as z:
            rows = z["steps"]
        t0, log, core = time.time(), Log(), e.unwrapped._core
        e.reset(seed=seed)
        log.add(core, -1, about)
        for i, row in enumerate(rows):
            ended = False
            for _ in range(2):  # both, as in training, when the game ends on the first
                _, _, over, cut, _ = e.step(int(row[KEPT.index("action")]))
                ended |= over or cut
                log.add(core, int(row[KEPT.index("action")]), about)
            now, was = dict(zip(COLUMNS, log.ram[-1])), dict(zip(KEPT, row))
            was["y"] = R.HIGH - was["y"]
            differs = [k for k, mine in SAME.items() if now[mine] != was[k]]
            if differs or ended != (i == len(rows) - 1):
                raise SystemExit("%s-%s %d: row %d of %d differs in %s" % (run, mark, seed, i, len(rows), differs or "its end"))
        log.save(path, about=json.dumps({"kept": "%s-%s" % (run, mark), "seed": seed, "rows": len(rows)}), columns=COLUMNS)
        print("%s-%s" % (run, mark), seed, len(log.ram), "rows, all %d kept ones met, %.1f s" % (len(rows), time.time() - t0), flush=True)
    e.close()


if __name__ == "__main__":
    main()
