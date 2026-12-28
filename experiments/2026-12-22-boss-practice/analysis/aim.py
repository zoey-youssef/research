"""The aim at the boss's last form (plan.md, "What is measured beside the verdict"): the share of the ship's shots that are fired from
under it, per agent, from the recorded games, on the steps where the form is recognised. As measured on the stopped run by hand.

    runs/<id>/.venv/bin/python -I -B -X utf8 analysis/aim.py <the run's state folder> <template.npy> <core> <rom zip> <system folder>

The template is a piece of a game picture (the last form's trunk, 80 x 120 pixels, grey), so it stays outside the repo. Prints one
line of JSON per agent: games, steps looked at (every 5th in the fight, if the form is recognised), and the shares."""

import glob
import json
import os
import sys

EXP = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [os.path.join(EXP, "src"), os.path.join(EXP, "..", "..", "lib")]

import main as M  # noqa: E402
import numpy as np  # noqa: E402
from scoring import cores  # noqa: E402
from scoring import game as G  # noqa: E402

FIGHT, EVERY, AFTER_STEPS, ALIKE = 17, 5, 110, 0.55
"""The state byte from a few seconds into the fight to its end, so not the last form alone: only the picture finds that, and it misses many steps
(in one recorded win it finds 26 of about 59); one step in so many is looked at; the explosion and the scene after a won fight, which aren't the
fight; how alike the picture and the template must be."""
SHIP_X, SHOT = 0x2D8, 1


def signed(memory, at):
    return (int.from_bytes(memory[at : at + 2], "little") ^ 0x8000) - 0x8000


def trunk(frame, template):
    """(left, right) edge of the form's trunk in upright pixels, or None when it isn't in view."""
    f, best = np.rot90(frame, 1).astype(float).mean(2), (-1.0, 0)
    for down in range(-30, 41, 2):
        for right in range(-58, 86, 2):
            q = f[30 + down : 150 + down : 4, 58 + right : 138 + right : 4]
            if q.shape == template.shape and q.std() > 1:
                best = max(best, (float((q * template).mean() / q.std()), right))
    return (58 + best[1], 138 + best[1]) if best[0] > ALIKE else None


def of_game(harness, game, template):
    """[(under the form, shooting)] of the steps looked at."""
    rec, core, out, begin = cores.Recording(game["recording"], G.GUNBIRD.frameskip), harness.core(), [], 0
    core.unserialize(rec.start)
    last = len(rec.ends) - (game["how"] != "lost") * AFTER_STEPS
    for i, end in enumerate(rec.ends.tolist()[: max(0, last)]):
        masks, begin = rec.masks[begin:end], end
        if len(masks):
            core.run_inputs([(int(m), 1) for m in masks])
        now = dict(zip(G.GUNBIRD.columns, G.GUNBIRD.read(core.memory(G.SYSTEM_RAM))))
        if i % EVERY or not now["playing"] or not now["boss"] or now["state"] != FIGHT:
            continue
        edges = trunk(core.native_frame(), template)
        if edges:
            out.append((edges[0] <= signed(core.memory(G.SYSTEM_RAM), SHIP_X) <= edges[1], bool(len(masks) and np.bitwise_or.reduce(masks) & SHOT)))
    core.close()
    return out


def main(state, template, core, rom, system):
    t = np.load(template)[::4, ::4].astype(float)
    t = (t - t.mean()) / t.std()
    harness = cores.Harness(G.GUNBIRD, {"core": core, "rom": rom, "system": system, "games": os.path.join(M.harness_dir(), "games")})
    for rd in sorted(glob.glob(os.path.join(state, "runs", "*"))):
        steps, games = [], 0
        for path in sorted(glob.glob(os.path.join(rd, "games", "*", "*.json"))):
            with open(path, encoding="utf-8") as f:
                g = json.load(f)
            if g.get("recording"):
                steps, games = steps + of_game(harness, g, t), games + 1
        shots = [under for under, shoots in steps if shoots]
        print(json.dumps({"agent": os.path.basename(rd), "games": games, "steps": len(steps), "under": float(np.mean([u for u, _ in steps])) if steps else None, "shooting": len(shots) / len(steps) if steps else None, "shots_from_under": float(np.mean(shots)) if shots else None}), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:6])
