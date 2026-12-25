"""Looked at after the run, decides nothing: how close the kills were, and what the player had to shoot with. Plays seed 0 of some arms again (each fight must end as it did), every 4 frames:

    python analysis/margin.py <wins.pkl of the run>     with run.sh's Python and environment; writes margin.json here

- leaves_s: when the last form starts to leave (it sinks from its height of 256), in fights it survived.
- level: share of the time with a ship in play at each level of the shot. no_ship: share of the time without one that can shoot."""

import json
import os
import pickle
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src")]

import numpy as np  # noqa: E402

import firing  # noqa: E402
import player  # noqa: E402
import wins  # noqa: E402

ARMS = ("flip48", "flip37", "C-60M", "GLR-60M", "turns15", "places")
FPS, HEIGHT = player.GAME.fps, 256


def main():
    with open(sys.argv[1], "rb") as f:
        states = [w["state"] for w in pickle.load(f).values()]
    with open(os.path.join(HERE, "fights.jsonl"), encoding="utf-8") as f:
        ran = {(r["arm"], r["start"], r["win"], r["seed"]): r for r in map(json.loads, f)}
    played, core = firing.agents(), wins.harness().core()
    keys = player.learn_keys(core, states[0])
    read, seen = player.table, []

    def table(memory):
        t = read(memory)
        seen.append((t, dict(zip(player.GAME.columns, player.GAME.read(memory)))))
        return t

    player.table, out = table, {}
    for arm in ARMS:
        leaves, levels, none, kills = [], [], [], []
        for i, state in enumerate(states):
            for start in player.STARTS:
                f, wait = firing.make(arm, i, 0, played), firing.wait(i, 0)
                seen.clear()
                got = player.fight(core, state, f["shots"], keys=keys, path=f["path"], start=start, wait=wait)
                r = ran[arm, start, i, 0]
                if (got["how"], got["killed_at"], got["points"]) != (r["how"], r["killed_at"], r["points"]):
                    raise ValueError("%s %s %d isn't the run's fight" % (arm, start, i))
                rows = seen[::2]  # `fight` reads the table twice a step
                at = lambda k: (4 * k + wait) / FPS  # noqa: E731
                form = [(k, [q for q in t.tolist() if q[3] >= player.LAST_FORM and q[4] > 0]) for k, (t, _) in enumerate(rows)]
                first = next(k for k, q in form if q)
                if got["how"] == "killed":
                    kills.append(got["killed_at"] / FPS)
                else:
                    up = next(k for k, q in form if q and q[0][2] == HEIGHT)
                    leaves.append(at(next(k for k, q in form if k > up and q and q[0][2] < HEIGHT)))
                now = [row for _, row in rows if row["stage"] == 0]
                ship = [row["state"] == player.GAME.ready[1] for row in now[first:]] if got["how"] == "killed" else [row["state"] == player.GAME.ready[1] for row in now[first : up + 1 + int((leaves[-1] - at(up)) * FPS / 4)]]
                none.append(1 - float(np.mean(ship)))
                levels.append([float(np.mean([row["power"] == p for row in now if row["state"] == player.GAME.ready[1]])) for p in range(4)])
        out[arm] = {"fights": 2 * len(states), "kills_s": [round(f(kills), 1) for f in (min, np.median, max)] if kills else None, "leaves_s": [round(float(f(leaves)), 1) for f in (min, np.median, max)] if leaves else None,
                    "no_ship_in_last_form": round(float(np.mean(none)), 3), "level": [round(float(v), 3) for v in np.mean(levels, 0)]}
        print(arm, json.dumps(out[arm]), flush=True)
    with open(os.path.join(HERE, "margin.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
