"""How the agents' ships end at the first mini-boss. Plays every stored test game that got there again from its decisions, checks that it ends as stored, and notes each fight. Added after the results were known; no mark reads it.

    <the experiment's venv python> -B analysis/fights.py <test games folder> <data folder> <ROM folder> <out.json> [<folder for pictures>]

The pictures (the ship's last 80 frames, every 8th, and one 8 frames after) show the game: they stay out of git."""

import glob
import json
import os
import sys
import tempfile
import tomllib

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [os.path.join(HERE, "src"), os.path.join(HERE, "..", "..", "lib")]
import numpy as np  # noqa: E402
from boss import env, pay, reward, settings  # noqa: E402
from gtharness import _native  # noqa: E402
from gtharness.env import core_library, find_content  # noqa: E402
from gtharness.record import Record, Replayer  # noqa: E402
from scoring import game as G  # noqa: E402

MARK, WRAP = "40M", 32
"""``WRAP``: the ship's place is stored in one byte a side; a number under this lies past 255, at the right or the lower edge (seen in the pictures)."""


def again(spec, path, folder):
    """The recording of the stored game ``path`` (without its ending), played anew."""
    with open(path + ".json", encoding="utf-8") as f:
        g = json.load(f)
    with np.load(path + ".npz") as z:
        decisions = z["decisions"].tolist()
    inner = env.base(spec, record=Record(directory=folder, recorder="policy", player="gunhed-color", license="CC-BY-NC-4.0", checks_every=600))
    e = env.Training(inner, spec.about, settings.ARMS[g["arm"]], reward.weights(), env.holds(spec, settings.SHOT_SLOT), env.holds(spec, settings.BOMB_SLOT), getattr(pay, settings.RULES))
    try:
        e.reset(seed=g["seed"])
        far = sum(e.step(a)[4]["reward_terms"].get("scroll", 0) for a in decisions)
        ended = {"score": int(e.counter.row["score"]), "frames": e.frame - e.began, "distance": far}
    finally:
        e.close()
    if ended != {k: g[k] for k in ended}:
        raise SystemExit("%s ends at %s" % (path, ended))
    return glob.glob(os.path.join(folder, "*.gthrec"))[0]


def fights(spec, recording):
    """[a fight]: {its first frame's bombs, weapon and shot level, the frames the ship lived, its places, pictures}."""
    config = _native.GameConfig.load(os.path.join(recording, "game.toml"))
    with open(os.path.join(recording, "meta.toml"), encoding="utf-8") as f:
        meta = tomllib.loads(f.read())
    r = Replayer(recording, core_library(spec.data_dir, config.core), find_content(config, meta["game_id"], spec.rom_dir), os.path.join(spec.data_dir, "system"), 2, 2, None, 0, "area")
    out, now = [], None
    for f in range(1, r.frames + 1):
        r.run_to(f)
        m = r.memory(G.SYSTEM_RAM)
        row = dict(zip(spec.about.columns, spec.about.read(m)))
        if not row["boss"]:
            now = None
            continue
        if now is None:
            now = {"bombs": row["bombs"], "weapon": row["weapon"] + 1, "level": row["power"], "score": row["score"], "alive": True, "frames": 0, "at": [], "pictures": []}
            out.append(now)
        now["pictures"].append(r.native_frame().copy() if now["alive"] or len(now["pictures"]) < now["frames"] + 9 else None)
        now["alive"] = now["alive"] and spec.about.plays(row)
        if now["alive"]:
            now["frames"] += 1
            now["at"].append([v + 256 if v < WRAP else v for v in spec.about.items.ship(m)])
            now["earned"] = row["score"] - now["score"]
    r.close()
    return out, float(meta["fps"])


def main(games, data, roms, out, pictures=None):
    spec, found = env.Spec.of(settings.GAME, settings.PROTOCOL, os.path.abspath(data), os.path.abspath(roms)), {}
    for path in sorted(glob.glob(os.path.join(games, "games", "*-" + MARK, "*.json"))):
        with open(path, encoding="utf-8") as f:
            if not json.load(f)["terms"]["minis_reached"]:
                continue
        run, seed = os.path.basename(os.path.dirname(path))[: -len(MARK) - 1], int(os.path.basename(path)[:-5])
        with tempfile.TemporaryDirectory() as tmp:
            of, fps = fights(spec, again(spec, path[:-5], tmp))
        for n, x in enumerate(of):
            at = np.array(x["at"])
            found.setdefault(run, []).append({"seed": seed, "fight": n, "seconds": round(x["frames"] / fps, 2), "bombs": x["bombs"], "weapon": x["weapon"], "level": x["level"], "earned": x["earned"], "last": at[-1].tolist(), "right": round(float((at[:, 0] >= 224).mean()), 3), "passed": bool(x["alive"])})
            if pictures:
                os.makedirs(pictures, exist_ok=True)
                last = len(x["pictures"]) - 1
                np.savez_compressed(os.path.join(pictures, "%s-%d-%d.npz" % (run, seed, n)), pics=np.stack([x["pictures"][min(last, max(0, x["frames"] - k))] for k in range(80, -9, -8)]))
        print(run, seed, [round(x["frames"] / fps, 1) for x in of], flush=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n%s\n}\n" % ",\n".join("%s: [\n%s\n]" % (json.dumps(k), ",\n".join(" " + json.dumps(x) for x in v)) for k, v in found.items()))


if __name__ == "__main__":
    main(*sys.argv[1:6])
