"""Plays one agent's branches (plan.md, "Method"), a process a share of the games. It runs in the color agents' environment, whose packages have the same names as this experiment's:

    python -B -X utf8 play.py <where.json> <out folder> <agent> <mark> <boss | start> <arms, or all> <games> <draws> <share> <shares>

Writes one .npz a game: per draw and arm a row a decision, and how the tested ship ended."""

import json
import os
import sys

os.environ["OPENBLAS_NUM_THREADS"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import rig as R  # noqa: E402

FIRST_SEED, SEEDS = 1000, 100
OPENING = 280
"""Decisions from the boss's entrance to the change, as in 2026-12-26-points-pay."""
LONGEST = {"boss": round(60 / R.STEP_S), "start": 700}
LEVEL = {"boss": (3, R.FULL_TIME), "start": (2, 0)}
WAIT = 25
"""Decisions after the ship stops answering in which its loss must show; otherwise the stage has ended."""
LOOK = 8
"""Decisions into which the two pictures of one moment are taken."""
PATH = 300

# arm: (strong?, the bullets' speed, whose damage, fires?)
ARMS = {
    "weak": (0, None, None, True), "strong": (1, None, None, True),
    "strong, slow bullets": (1, "slow", None, True), "weak, fast bullets": (0, "fast", None, True),
    "strong, weak's damage": (1, None, "weak", True), "weak, strong's damage": (0, None, "strong", True),
    "strong, slow bullets, weak's damage": (1, "slow", "weak", True),
    "weak, no fire": (0, None, None, False), "strong, no fire": (1, None, None, False),
    "strong early": (1, None, None, True),
}
TOUGH = "strong, tougher enemies"
AT_START = ["weak", "strong", TOUGH, "weak, no fire", "strong, no fire"]
TIMES = {"four-seed1": 1.5, "four-seed2": 3.0}
"""Of the enemies' health in `TOUGH`: the factor (of 1.3, 1.5, 2, 3 and 4) with which as many enemies are on screen before the boss as with the weak shot, on the weak game's own path. Set on 12 games that aren't scored."""
ARMS[TOUGH] = (1, None, None, True)
AT_BOSS = [a for a in ARMS if a != TOUGH]
NAMES = R.COLUMNS + ("balls", "enemies", "health")


def level(place, strong):
    a, t = LEVEL[place] if strong else (0, 0)
    return [(R.POWER, a), (R.POWER_TIME, t)]


def seen(r, m, action):
    t = R.enemies(m)
    alive = (t[:, 3] > 0) & (t[:, 3] <= t[:, 2]) & (t[:, 0] >= 0) & (t[:, 0] < R.WIDE) & (t[:, 1] >= 0) & (t[:, 1] < R.HIGH)
    return R.ram(m, action) + (len(R.balls(r.e)), int(alive.sum()), int(t[alive, 3].sum()))


def as_twin(m, twin):
    """Changes that give every living enemy the health of its record in the twin's ``twin`` [64, 4]: at least 1, and only where both started with the same."""
    now, out = R.enemies(m), []
    for s in range(R.SLOTS):
        most, left = now[s, 2], now[s, 3]
        if most > 0 and 0 < left <= most and twin[s, 2] == most and max(1, twin[s, 3]) != left and twin[s, 3] <= most:
            out.append((R.TABLE + s * R.SIZE + R.LEFT, max(1, int(twin[s, 3]))))
    return out


def branch(r, place, kept, seed, arm, twins, *, safe=False, actions=None, most=None, idle=False):
    """Plays on from ``kept``. Returns {"rows", "life" (decisions to the ship's loss, or to where it stopped), "lost", "health" [n, 64, 4], "changed"}. ``safe``: the ship can't be hit. ``idle``: writes back what is there."""
    strong, speed, damage, fires = ARMS[arm]
    if arm == "strong early":
        return early(r, kept, seed)
    r.back(kept if fires else dict(kept, action=r.no_shot[kept["action"]]), seed)
    r.write(level(place, strong))
    if speed:
        r.speed = R.Speed(speed, r.memory())
    if arm == TOUGH:
        r.tough = R.Tough(r.times)
    return on(r, place, r.memory()[R.LIVES], twins.get(damage), fires, safe, actions, most or LONGEST[place], idle)


def on(r, place, lives, twin, fires, safe, actions, most, idle=False):
    rows, health, life, lost, waited = [], [], None, False, 0
    while len(rows) < most + WAIT:
        i = len(rows)
        if life is None and i >= most:
            break
        a = r.choose() if actions is None else actions[i]
        a = a if fires else r.no_shot[a]
        if safe:
            r.write([(R.SAFE, R.SAFE_FRAMES)])
        if idle:
            m = r.memory()
            state = bytes(r.core.serialize())
            r.core.unserialize(state)
            if r.memory() != m:
                raise ValueError("a savestate changed the memory")
        over = r.act(a)
        m = r.memory()
        if twin is not None and i < len(twin):
            r.write(as_twin(m, twin[i]))
            m = r.memory()
        rows.append(seen(r, m, a))
        health.append(R.enemies(m))
        now = dict(zip(R.COLUMNS, rows[-1]))
        if now["lives"] < lives or over and not now["lives"]:
            lost = True
            life = i if life is None else life
            break
        if place == "start" and now["boss"] or now["stage"] > 0 or over:
            life = i if life is None else life
            break
        if now["state"] != R.PLAYS:
            life = i if life is None else life
            waited += 1
            if waited > WAIT:
                break
        elif life is not None:
            life, waited = None, 0
    return {"rows": np.array(rows, np.int32), "life": len(rows) if life is None else life, "lost": lost, "health": np.array(health), "changed": r.speed.changed if r.speed else 0}


def early(r, kept, seed):
    """The strong shot from the boss's entrance on, the enemies keeping the health of the game as it was, and from the change on like "strong". ``life`` is 0 if the ship is lost before."""
    e = kept["early"]
    r.back(e["at"], seed)
    r.write(level("boss", True))
    lives = r.memory()[R.LIVES]
    first = on(r, "boss", lives, e["health"], True, False, None, len(e["health"]))
    if first["lost"] or first["life"] < len(e["health"]):
        return {**first, "life": 0, "lost": True}
    r.write(level("boss", True))
    return on(r, "boss", lives, None, True, False, None, LONGEST["boss"])


def to_moment(r, seed, place, stored):
    """Plays a new game to the change. Returns what `Rig.keep` keeps, with the early arm's start, or None if the moment never comes. The game so far must be the stored one (its columns x, score, action)."""
    r.begin(seed)
    rows, health, entered, at = [], [], None, None
    while True:
        action = r.choose()
        over = r.act(action)
        m = r.memory()
        rows.append(R.ram(m, action))
        now = dict(zip(R.COLUMNS, rows[-1]))
        if entered is not None:
            health.append(R.enemies(m))
        if now["boss"] and now["stage"] == 0 and entered is None:
            entered, first = len(rows), now["lives"]
            at = r.keep(action)
        ready = now["state"] == R.PLAYS and now["lives"] > 0
        if place == "start" and ready:
            break
        if over or now["stage"] > 0 or entered is not None and now["lives"] < first or place == "boss" and entered is None and now["lives"] < rows[0][0]:
            return None
        if entered is not None and len(rows) - entered == OPENING:
            if not ready:
                return None
            break
    got = np.array(rows)
    if stored is not None:
        n = len(got)
        for ours, theirs in ((10, 8), (9, 3), (12, 13)):
            if not np.array_equal(got[:, ours], stored[:n, theirs]):
                raise ValueError("seed %d: the game isn't the stored one" % seed)
    kept = r.keep(action)
    if place == "boss":
        kept["early"] = {"at": at, "health": np.array(health)}
    return {**kept, "level": rows[-1][1], "steps": len(rows)}


def looks(r, place, kept, seed, actions):
    """[LOOK, 2]: how far the chances of the actions move (half the sum of the differences) between the weak and the strong shot's picture of one moment, both with the weak one's bullets and the same buttons before; and
    between two moments a decision apart with the weak shot."""
    p = []
    for arm in ("weak", "strong, slow bullets"):
        strong, speed, _, _ = ARMS[arm]
        r.back(kept, seed)
        r.write(level(place, strong))
        r.speed = R.Speed("slow", r.memory()) if place == "boss" else None
        p.append([])
        for a in actions[: 2 * LOOK]:
            r.act(a)
            p[-1].append(r.chances().numpy().ravel())
    w, s = (np.array(x) for x in p)
    half = slice(LOOK, 2 * LOOK)
    return np.stack([np.abs(w[half] - s[half]).sum(1) / 2, np.abs(w[half] - w[LOOK - 1 : 2 * LOOK - 1]).sum(1) / 2], 1)


def one_path(r, place, kept, seed, actions):
    """{name: rows and bullets} of the weak game's buttons played again with either level, with and without fire, the ship unhittable."""
    out = {}
    for name in ("weak, no fire", "strong, no fire", "weak", "strong"):
        strong, _, _, fires = ARMS[name]
        r.back(dict(kept, action=r.no_shot[kept["action"]]), seed)
        r.write(level(place, strong))
        made, size, old, rows = 0, [], {}, []
        for a in actions[:PATH]:
            r.write([(R.SAFE, R.SAFE_FRAMES)])
            r.act(a if fires else r.no_shot[a])
            m = r.memory()
            now = {k: v[2:] for k, v in R.bullets(m).items()}
            new = [v for k, v in now.items() if old.get(k) != v]
            made, old = made + len(new), now
            size += [float(np.hypot(*v)) for v in new]
            rows.append(seen(r, m, a))
        rows = np.array(rows)
        out[name] = [made, float(np.mean(size)) if size else np.nan, rows[:, len(R.COLUMNS)].mean(), rows[:, len(R.COLUMNS) + 1].mean(), len(rows)]
    return out


def games_of(where, run, mark, place, games):
    """The seeds to play. At 80M the stored games say which reach the moment: the first ``games`` of them. At the other marks all, until there are enough."""
    seeds = range(FIRST_SEED, FIRST_SEED + SEEDS)
    if mark != "80M":
        return list(seeds)
    if place == "start":
        return list(seeds)[:games]
    out = []
    for seed in seeds:
        s = np.load(os.path.join(where["color"]["traces"], run, "as-played", "%d.npz" % seed))["steps"]  # boss, lives, stage; 10: the ship's state
        up = np.flatnonzero((s[:, 0] > 0) & (s[:, 2] == 0))
        at = up[0] + OPENING if len(up) else len(s)
        if at < len(s) and s[at, 2] == 0 and s[at, 10] == R.PLAYS and s[at, 1] == s[up[0], 1] == s[0, 1]:
            out.append(seed)
    return out[:games]


def main(where, out, run, mark, place, arms, games, draws, share, shares):
    with open(where, encoding="utf-8") as f:
        where = json.load(f)
    os.nice(10)
    names = (AT_BOSS if place == "boss" else AT_START) if arms == "all" else arms.split(";")
    folder = os.path.join(out, "%s-%s-%s" % (run, mark, place))
    os.makedirs(folder, exist_ok=True)
    r = R.Rig(where, run, mark)
    r.times = TIMES[run]
    for seed in games_of(where, run, mark, place, games)[share::shares]:
        if mark != "80M" and sum(f.endswith(".npz") for f in os.listdir(folder)) >= games:
            break
        path = os.path.join(folder, "%d.npz" % seed)
        if os.path.exists(path) or os.path.exists(path + ".none"):
            continue
        stored = np.load(os.path.join(where["color"]["traces"], run, "as-played", "%d.npz" % seed))["steps"] if mark == "80M" else None
        kept = to_moment(r, seed, place, stored)
        if kept is None and mark == "80M":
            raise ValueError("seed %d never comes to the moment" % seed)
        if kept is None:
            open(path + ".none", "w").close()
            continue
        got = {}
        for d in range(draws):
            s = 100_000 + 100 * seed + d
            need = {ARMS[a][2] for a in names} - {None}
            twins = {t: branch(r, place, kept, s, t, {}, safe=True)["health"] for t in sorted(need)}
            for a in names:
                b = branch(r, place, kept, s, a, twins)
                got["%d|%s|rows" % (d, a)] = b["rows"]
                got["%d|%s|end" % (d, a)] = np.array([b["life"], b["lost"], b["changed"]])
            if d == 0 and arms == "all":
                acts = [int(x) for x in branch(r, place, kept, s, "weak", {}, safe=True, most=PATH)["rows"][:, R.COLUMNS.index("action")]]
                got["looks"] = looks(r, place, kept, s, acts)
                for k, v in one_path(r, place, kept, s, acts).items():
                    got["path|" + k] = np.array(v)
        with open(path + ".part", "wb") as f:
            np.savez_compressed(f, columns=np.array(NAMES), level=kept["level"], steps=kept["steps"], **got)
        os.replace(path + ".part", path)
        print(run, mark, place, seed, " ".join("%s %d" % (a, got["0|%s|end" % a][0]) for a in names), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:7], *(int(x) for x in sys.argv[7:11]))
