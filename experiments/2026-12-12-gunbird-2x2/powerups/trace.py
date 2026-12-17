"""What a step of Gunbird holds that the evaluations don't store: the shot's power, the bombs, the items on screen and
what the critic expects (README.md). Plays a run's 100-game sets again on the CPU, as extend/bossfight.py does, and
stops at a game that doesn't end as the stored one. RAM is read for measuring only; the policy sees frames.

    python -I -B -u -X utf8 trace.py agent <clone> <state folder> <run> <snapshot> <arm> <out folder> <harness data> <ROMs> <workers> [<games>]
    python -I -B -u -X utf8 trace.py human <clone> <recordings' parent> <out folder> <harness data> <ROMs>

``arm``: "as-played", or a paired test, in which one game a seed is the same up to a moment and is then changed once
through a savestate, and the agent plays on (`ARMS`). Writes one .npz a game: ``steps`` (a row an agent step, `COLUMNS`)
and ``items`` (a row an item on screen a step: step, slot, kind, x, y)."""

import multiprocessing
import os
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I leaves it out
from layout import COLUMNS, P

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
EXPERIMENT = "experiments/2026-12-12-gunbird-2x2"

ITEMS, WORDS, SLOTS = 0x37EC // 2, 0x2C // 2, 32
OPENING = 280
"""Agent steps from the boss's entrance to "first-*"'s change. No ship is lost before step 304 in any of the 400 games."""

FULL = 900
"""The frames of firing level 3 lasts, as a P gives it."""

BOMB = 1 << 8
"""The bomb's button in the joypad table (RetroPad A)."""
LATE = 74
"""Steps, 5 s."""
STEER = 148
"""Steps, 10 s."""

ARMS = {
    "as-played": None,
    # The second ship to play at the boss, on the first step it answers the stick: it starts at level 0.
    "second-same": ("second", None), "second-1": ("second", 1), "second-2": ("second", 2), "second-3": ("second", 3), "second-no-P": ("second", "no-P"),
    # The same ship steered to the nearest P, the agent keeping the buttons: until it has one (at most `STEER` steps).
    # It flies straight, without dodging.
    "second-fetch": ("second", "fetch"),
    # A new ship can't be hit for 2 s, but its first bomb ends that, and the agent bombs within a few steps. The bomb button is
    # held back while the ship can't be hit: alone, and with the steering.
    "second-hold": ("second", "hold"), "second-fetch-safe": ("second", "fetch-safe"),
    # Added after the review of the first report: the bomb held back for `LATE` steps, so that it isn't dropped as the 2 s end.
    "second-hold-5s": ("second", "hold-5s"), "second-fetch-5s": ("second", "fetch-5s"),
    # The first ship there, `OPENING` steps after the boss's entrance.
    "first-same": ("first", None), "first-0": ("first", 0), "first-1": ("first", 1), "first-2": ("first", 2), "first-3": ("first", 3),
}


def words(core):
    import numpy as np

    return np.frombuffer(core.memory(2), dtype="<i2")


def read(a):
    """(the RAM columns, the items) of one dump of the work RAM."""
    low = lambda o: int(a[o // 2]) & 255  # noqa: E731
    high = lambda o: int(a[o // 2]) >> 8 & 255  # noqa: E731
    ram = {
        "boss": int(high(0x27C) != 0), "lives": low(0x328), "stage": low(0x26C), "score": (int(a[0x2F4 // 2]) & 0xFFFF) << 16 | int(a[0x2F6 // 2]) & 0xFFFF,
        "power": low(0x32E), "timer": int(a[0x31C // 2]), "bombs": low(0x32C), "x": int(a[0x2D8 // 2]), "y": int(a[0x2DC // 2]), "state": low(0x326),
        "safe": int(a[0x346 // 2]), "playing": int(low(0x274) == 1), "character": low(0x3E50),
    }
    table = a[ITEMS : ITEMS + WORDS * SLOTS].reshape(SLOTS, WORDS) if ram["playing"] else a[:0].reshape(0, WORDS)
    return ram, [(slot, int(w[16]) << 16 | int(w[17]) & 0xFFFF, int(w[0]), int(w[2])) for slot, w in enumerate(table) if w[18] != -1]


def change(core, what):
    """Sets the power level (None: to what it is), or takes every P off the screen ("no-P")."""
    ram = core.memory(2)
    a = words(core)
    poke = {}
    if what == "no-P":
        for slot, kind, _, _ in read(a)[1]:
            if kind == P:
                poke[2 * (ITEMS + WORDS * slot) + 0x24] = -1
    elif what in (None, "fetch", "hold", "fetch-safe", "hold-5s", "fetch-5s"):
        poke[0x32E] = int(a[0x32E // 2])
    else:
        poke.update({0x32E: what, 0x31C: FULL if what == 3 else 0})
    state = bytearray(core.serialize())
    at = state.find(ram)
    if at < 0 or state.count(ram) != 1:
        raise ValueError("the work RAM isn't once in the savestate")
    for offset, value in poke.items():
        state[at + offset : at + offset + 2] = value.to_bytes(2, "little", signed=True)
    core.unserialize(bytes(state))
    got = words(core)
    if any(int(got[o // 2]) != v for o, v in poke.items()):
        raise ValueError("a change didn't take")


def toward(table, action, ram, on_screen):
    """``action`` with its direction turned to the nearest P; as it is when none is on screen."""
    ps = [(x, y) for _, kind, x, y in on_screen if kind == P]
    if not ps:
        return action
    x, y = min(ps, key=lambda p: max(abs(p[0] - ram["x"]), abs(p[1] - ram["y"])))
    up, down, left, right = (1 << b for b in (4, 5, 6, 7))
    pad = (right if x > ram["x"] + 8 else left if x < ram["x"] - 8 else 0) | (up if y > ram["y"] + 8 else down if y < ram["y"] - 8 else 0)
    keep = table[int(action)] & ~(up | down | left | right)
    return table.index(keep | pad)


def play(job):
    import games
    import jobs

    rows, items, make, values = [], [], games.evaluation_env, []
    policy, _ = jobs.policy_of(job)
    forward = policy.forward
    when, what = ARMS[job["arm"]] or (None, None)

    def valued(*args):
        out = forward(*args)
        values.append(float(out[1]))
        return out

    def watched(spec, record=None):
        env = make(spec, record=record)
        step = env.step
        entered, lost, done, steer, hold, seen = [None], [0], [when is None], [None], [None], [None]
        table = list(env.unwrapped.config.joypad_table())

        def look(action):
            if hold[0] is not None:
                now = seen[0][0]
                hold[0] = hold[0] if now["state"] == 17 and (len(rows) - hold[0] <= LATE if what.endswith("5s") else now["safe"] > 0) else None
                if hold[0] is not None:
                    action = table.index(table[int(action)] & ~BOMB)
            if steer[0] is not None:
                ram, on_screen = seen[0]
                if ram["power"] > 0 or ram["state"] != 17 or len(rows) - steer[0] > STEER:
                    steer[0] = None
                else:
                    action = toward(table, action, ram, on_screen)
            out = step(action)
            core = env.unwrapped._core
            ram, on_screen = read(words(core))
            i = len(rows)
            if entered[0] is None and ram["boss"] and ram["stage"] == 0:
                entered[0] = i
            if entered[0] is not None and rows and ram["lives"] < rows[-1][1]:
                lost[0] += 1
            now = not done[0] and entered[0] is not None and ram["stage"] == 0 and ((when == "first" and lost[0] == 0 and i - entered[0] == OPENING) or (when == "second" and lost[0] == 1 and ram["state"] == 17 and ram["lives"] > 0))
            if now:
                change(core, what)
                done[0] = True
                steer[0] = i if what in ("fetch", "fetch-safe", "fetch-5s") else None
                hold[0] = i if what in ("hold", "fetch-safe", "hold-5s", "fetch-5s") else None
            seen[0] = ram, on_screen
            row = {**ram, "reward": float(out[1]), "value": values[-1], "action": int(action), "changed": int(now)}
            rows.append([row[c] for c in COLUMNS])
            items.extend((i, *it) for it in on_screen)
            return out

        env.step = look
        return env

    games.evaluation_env, policy.forward = watched, valued
    try:
        got = jobs.play(job)
    finally:
        games.evaluation_env = make
        del policy.forward
    stored = job["stored"]
    same = all(got[k] == stored[k] for k in ("score", "frames", "ships", "bosses", "stage"))
    if job["arm"] == "as-played" and not same:
        raise ValueError("seed %d's game differs from the stored one" % job["seed"])
    save(job["out"], rows, items)
    return job["seed"], same


def save(out, rows, items):
    import numpy as np

    np.savez_compressed(out, steps=np.array(rows, dtype=np.float64).reshape(-1, len(COLUMNS)), items=np.array(items, dtype=np.int64).reshape(-1, 5))


def paths(repo):
    sys.path[:0] = [os.path.join(repo, *EXPERIMENT.split("/"), "src"), os.path.join(repo, "lib")]


def agent(repo, state, run, snapshot, arm, out, data, roms, workers, most=None):
    paths(repo)
    import context
    import games
    import settings
    import tasks

    spec = games.EnvSpec.of(games.GUNBIRD, games.PROTOCOL, data_dir=data, rom_dir=roms)
    mask = tuple(bool(x) for x in games.action_mask(games.game_config(spec)))
    rd, nominal = os.path.join(state, "runs", run), int(snapshot)
    folder = os.path.join(out, snapshot, arm)
    os.makedirs(folder, exist_ok=True)
    side = context.sidecar(rd, nominal)
    todo = [{
        "spec": spec, "network": settings.network(run.rsplit("-seed", 1)[0], "yes"), "obs_hwc": (*games.PROTOCOL["obs_size"], 1), "mask": mask, "snapshot": os.path.join(rd, "snapshots", side["file"]),
        "snapshot_id": side["snapshot_id"], "probe": os.path.join(state, "probe.npy"), "seed": seed, "record_dir": None, "player": None, "clip_out": None, "die": None, "stored": stored,
        "arm": arm, "out": os.path.join(folder, "%d.npz" % seed),
    } for seed, stored in list(context.played(rd, nominal, "final", settings.FULL.final_seeds).items())[:most]]
    if not todo:
        sys.exit("no stored games at %s" % snapshot)
    with ProcessPoolExecutor(int(workers), mp_context=multiprocessing.get_context("spawn"), initializer=tasks.init_policy_worker, initargs=(settings.FULL.eval_threads,)) as pool:
        ended = list(pool.map(play, todo))
    print("%s %s: %d games, %d end as stored" % (snapshot, arm, len(ended), sum(s for _, s in ended)))


def human(repo, recordings, out, data, roms):
    """Zoey's recordings: the emulator runs each one's inputs again, and every 4th frame gives a row. ``reward`` is what
    `gthrl.rewards.ScoreRiseReward` pays for those 4 frames; there is no critic, and the action isn't worked out."""
    paths(repo)
    import games
    import numpy as np
    import zstandard
    from gthrl.export_demos import read_masks

    os.makedirs(out, exist_ok=True)
    env = games.make_env(games.EnvSpec.of(games.GUNBIRD, games.PROTOCOL, data_dir=data, rom_dir=roms))
    env.reset(seed=0)
    core, skip = env._core, env.frameskip
    for folder, _, files in sorted(os.walk(recordings, followlinks=True)):
        if not {"meta.toml", "inputs.bin", "start.state"} <= set(files):
            continue
        masks = read_masks(folder).tolist()
        if len(masks) < 600:
            continue
        with open(os.path.join(folder, "start.state"), "rb") as f:
            core.unserialize(zstandard.ZstdDecompressor().decompressobj().decompress(f.read()))
        rows, items, before = [], [], None
        for i in range(len(masks) // skip):
            core.run_inputs([(m, 1) for m in masks[i * skip : (i + 1) * skip]])
            ram, on_screen = read(words(core))
            p = before or ram
            lost = p["playing"] and p["lives"] > ram["lives"]
            reward = -1.0 if lost else float(ram["score"] > p["score"]) + max(0, ram["stage"] - p["stage"])
            row = {**ram, "reward": reward, "value": np.nan, "action": -1, "changed": 0}
            rows.append([row[c] for c in COLUMNS])
            items.extend((i, *it) for it in on_screen)
            before = ram
        name = os.path.basename(folder).split(".")[0]
        save(os.path.join(out, name + ".npz"), rows, items)
        print(name, len(rows))
    env.close()


if __name__ == "__main__":
    kind, a = sys.argv[1], sys.argv[2:]
    if kind == "agent":
        agent(os.path.abspath(a[0]), os.path.abspath(a[1]), a[2], a[3], a[4], os.path.abspath(a[5]), os.path.abspath(a[6]), os.path.abspath(a[7]), a[8], *[int(x) for x in a[9:]])
    else:
        human(*[os.path.abspath(x) for x in a])
