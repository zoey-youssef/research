"""How the boss's kill is told from everything else (plan.md, "The reward"): every recording played again frame by frame, and the rule tried on it at each of the four ways a 4-frame step can fall.

    python kill_sign.py <list of recordings> <core> <rom> <system folder> <the harness's games folder> <out.json>

The list has a path a line; those before a line "|" were used to find the sign, the rest weren't. Run it with the experiment's own Python (runs/<id>/.venv). The recordings, the core and the ROM stay outside the repo."""

import collections
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src"), os.path.join(HERE, "..", "..", "..", "lib")]
SIGN, BOSS_UP, STEP = 0x7908, 0x27D, 4


def frames(recording, where):
    from scoring import cores, game

    r = cores.Recording(recording, STEP)
    core = cores.Harness(game.GUNBIRD, where).core()
    core.unserialize(r.start)
    try:
        for m in r.masks.tolist():
            core.run_inputs([(m, 1)])
            ram = bytes(core.memory(2))
            row = dict(zip(game.GUNBIRD.columns, game.GUNBIRD.read(ram)))
            yield row["score"], int.from_bytes(ram[SIGN : SIGN + 2], "little"), ram[BOSS_UP], row["stage"], row["lives"]
    finally:
        core.close()


def fights(job):
    """A row per boss of the recording: what happened, by single frames, and how many kills the rule sees at each of the four offsets."""
    recording, where, used = job
    score, sign, up, stage, lives = map(np.array, zip(*frames(recording, where)))
    out = []
    for st in sorted(set(stage[up > 0].tolist())):
        if st > 5:
            continue
        at = np.flatnonzero((stage == st) & (up > 0))
        a, b, gain = at[0], at[-1], np.diff(score)
        kills = [t + 1 for t in range(a, b) if 10000 <= gain[t] < 20000]
        seen = []
        for off in range(STEP):
            ix = np.arange(a + off, b + 1, STEP)
            moved = np.diff(sign[ix]) != 0
            seen.append(int(((np.diff(score[ix]) >= 10000) & (moved | np.append(moved[1:], False))).sum()))
        cleared = bool((stage[b:] > st).any())
        out.append({"used_to_find_it": used, "stage": int(st) + 1, "what": "kill" if kills else "outlasted" if cleared else "lost" if lives[-1] == 0 else "cut off", "cleared": cleared, "kill_at_frame": int(kills[0]) if kills else None,
                    "sign_moved_at": [t + 1 for t in range(a, b) if sign[t + 1] != sign[t]], "kills_seen": seen, "fight_ends_at": int(b)})
    return out


def table(rows):
    count = collections.Counter((r["stage"], r["what"], set(r["kills_seen"]) == {int(r["what"] == "kill")}) for r in rows)
    return ["stage %d, %s: right at all four offsets in %d, not in %d" % (s, w, count[s, w, True], count[s, w, False]) for s, w in sorted({k[:2] for k in count})]


if __name__ == "__main__":
    lines, core, rom, system, games, out = sys.argv[1:]
    names, where = open(lines, encoding="utf-8").read().split("\n"), {"core": core, "rom": rom, "system": system, "games": games}
    cut = names.index("|")
    jobs = [(n, where, i < cut) for i, n in enumerate(names) if n.strip() and n != "|"]
    with ProcessPoolExecutor(4) as ex:
        rows = [r for found in ex.map(fights, jobs, chunksize=4) for r in found]
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"recordings": len(jobs), "table": table(rows), "fights": rows}, f, separators=(",", ":"))
    print("\n".join(table(rows)))
