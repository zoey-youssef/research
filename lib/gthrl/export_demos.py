"""Exports a person's recordings of one game as a demo set for a policy trained in an
experiment's environment (README.md, "Demonstrations"; `gthrl.demos` reads it).

    python -I lib/gthrl/export_demos.py RECORDING.gthrec... --out runs/gunbird-demos \
        --env experiments/2026-12-09-first-loop/src/games.py --game gunbird \
        --data-dir <harness data> --rom-dir <ROMs> \
        --start-every-s 10 --boss-lead-s 2 --chunk-samples 256 --jobs 3

``--env`` is the experiment's torch-free environment module: its ``PROTOCOL``, ``EnvSpec`` and
``make_env`` are the training environment, so the set matches it by construction. Per
recording, in a process of its own (one core per process):

1. the harness's exporter replays it into a shard (and fails on a desync);
2. the environment's own core replays the same inputs, must give every observation of the shard
   byte for byte, and reads the RAM with today's ``game.toml`` (a recording keeps the one it was
   made with, whose RAM map may since have been corrected);
3. after the recordings are joined into sittings and cut into episodes, the core replays it
   again to save the start points, and the environment resets to each.

Writes ``shards/``, ``labels/``, ``starts/`` and ``manifest.json``, last. They are made from the
ROM: never commit them.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # lib/, for -I runs

import argparse  # noqa: E402
import dataclasses  # noqa: E402
import hashlib  # noqa: E402
import importlib.util  # noqa: E402
import multiprocessing  # noqa: E402
import tomllib  # noqa: E402
from collections import Counter  # noqa: E402
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

from gthrl import demos  # noqa: E402

SYSTEM_RAM = 2  # RETRO_MEMORY_SYSTEM_RAM
COIN_START = 1 << 2 | 1 << 3  # RetroPad select and start


def load_env(path):
    """The experiment's environment module, by its file."""
    spec = importlib.util.spec_from_file_location("demo_env", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["demo_env"] = module  # its dataclasses look themselves up there
    spec.loader.exec_module(module)
    return module


def unzstd(path):
    import zstandard

    return zstandard.ZstdDecompressor().decompressobj().decompress(Path(path).read_bytes())


def read_masks(recording):
    """Each frame's RetroPad mask (the harness's docs/recording-format.md, "inputs.bin")."""
    data = np.frombuffer(unzstd(Path(recording) / "inputs.bin"), dtype=np.uint8)
    if data[:8].tobytes() != b"GTHINPUT" or (len(data) - 8) % 3:
        raise ValueError("%s: not an inputs.bin" % recording)
    frames = data[8:].reshape(-1, 3)
    return frames[:, 0].astype(np.int64) | frames[:, 1].astype(np.int64) << 8


def ram_digest(core):
    return hashlib.sha256(core.memory(SYSTEM_RAM)).hexdigest()


def peak_rss_mb():
    if sys.platform == "win32":
        return None
    import resource

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(peak / (1 << 20 if sys.platform == "darwin" else 1 << 10), 1)


def env_spec(module, task):
    return module.EnvSpec.of(task["game"], task["protocol"], data_dir=task["data_dir"], rom_dir=task["rom_dir"], core_path=task["core_path"])


def open_env(task):
    """The training environment, in a worker: the spec is made here, since its class lives in a
    module loaded by its file, which can't be unpickled."""
    module = load_env(task["env"])
    return module.make_env(env_spec(module, task))


def replay(task):
    """Step 2 (above): checks the shard against the environment's core and returns the
    recording's per-frame RAM."""
    from gtharness.shards import Shard

    game = task["demo_game"]
    recording = Path(task["recording"])
    masks = read_masks(recording)
    env = open_env(task)
    try:
        # The environment's own core, with its core options, crop, resize, grey and max-pool.
        core, config, skip = env._core, env.config, env.frameskip
        core.unserialize(unzstd(recording / "start.state"))
        start_ram = ram_digest(core)
        names = list(config.ram_names)
        ram = np.empty((len(masks), len(names) + 2), dtype=np.int64)
        characters = np.empty(len(masks), dtype=np.int64)
        with Shard(task["shard"]) as shard:
            at = {int(f): i for i, f in enumerate(shard.label("episode_frame"))}
            compared, chunk, frames = 0, -1, None
            for f, mask in enumerate(masks.tolist(), start=1):
                if f % skip:
                    core.run_inputs([(mask, 1)])
                else:
                    obs = core.step(1, mask, 0.0)
                    if f in at:
                        c = at[f] // int(shard.meta["chunk_samples"])
                        if c != chunk:
                            chunk, frames = c, shard.frames(c)
                        if not np.array_equal(obs, frames[at[f] - shard.chunk_range(c).start]):
                            raise ValueError("the shard's observation at frame %d isn't the environment's" % f)
                        compared += 1
                values, _ = core.read_ram(config)
                memory = core.memory(SYSTEM_RAM)
                ram[f - 1] = [*(values[n] for n in names), memory[game.boss] if game.boss is not None else 0, mask & COIN_START != 0]
                characters[f - 1] = character_of(memory, game)
            if compared != len(shard):
                raise ValueError("compared %d of the shard's %d observations" % (compared, len(shard)))
        return {"names": [*names, "boss", "coin_start"], "ram": ram, "characters": characters, "start_ram": start_ram, "end_ram": ram_digest(core), "compared": compared, "peak_rss_mb": peak_rss_mb()}
    finally:
        env.close()


def character_of(memory, game):
    """The index of the character in RAM now, or -1 when its two bytes don't agree."""
    if game.character is None:
        return 0
    value = memory[game.character]
    if value >= len(game.characters):
        return -1
    if game.character_check is not None and memory[game.character_check[0]] != game.character_check[1][value]:
        return -1
    return value


def save_starts(task):
    """Step 3: saves the states after ``task["frames"]`` and tries each in the environment."""
    import zstandard

    recording, out = Path(task["recording"]), Path(task["out"])
    masks = read_masks(recording).tolist()
    game = task["demo_game"]
    env = open_env(task)
    try:
        core, config = env._core, env.config
        core.unserialize(unzstd(recording / "start.state"))
        states, done = [], 0
        for frame in task["frames"]:
            core.run_inputs([(m, 1) for m in masks[done:frame]])
            done = frame
            states.append((frame, core.serialize(), core.read_ram(config)[0]))
        points = []
        for frame, state, ram in states:
            # The longest no-op start the environment can draw, and its first observation.
            core.unserialize(state)
            core.run_inputs([(0, env.noop_max + env.frameskip)])
            after = core.read_ram(config)[0]
            survives = after["lives"] == ram["lives"] and (game.ship_y is None or after["y"] >= game.ship_y[0])
            obs, info = env.reset(seed=0, options={"state": state, "credit": 1})
            if obs.shape != env.observation_space.shape or info["ram"]["stage"] != ram["stage"] or info["ram"]["lives"] > ram["lives"]:
                raise ValueError("the environment doesn't start from the state at frame %d" % frame)
            name = "%s-f%06d.state.zst" % (recording.name.removesuffix(".gthrec"), frame)
            (out / name).write_bytes(zstandard.ZstdCompressor(level=9).compress(state))
            points.append({"frame": frame, "file": "starts/" + name, "sha256": hashlib.sha256(state).hexdigest(), "survives_noops": bool(survives)})
        return points
    finally:
        env.close()


def isolated(fn, tasks, jobs):
    """``fn(task)`` for each task in a fresh process (a core can't be loaded twice in one),
    ``jobs`` at a time: ``[(result, error)]``."""
    context = multiprocessing.get_context("spawn")

    def run(task):
        with ProcessPoolExecutor(1, mp_context=context) as pool:
            try:
                return pool.submit(fn, task).result(), None
            except Exception as error:  # One recording's failure is reported, not the set's.
                return None, "%s: %s" % (type(error).__name__, error)

    with ThreadPoolExecutor(jobs) as threads:
        return list(threads.map(run, tasks))


def sittings(entries):
    """Groups recordings, in the order they were made, into lists that join: each starts with
    the system RAM the one before it ended with (the recorder cuts a long sitting into parts,
    and the app resumes where it was closed)."""
    out = []
    for e in entries:
        if out and out[-1][-1]["replay"]["end_ram"] == e["replay"]["start_ram"]:
            out[-1].append(e)
        else:
            out.append([e])
    return out


def share(count, of):
    return round(float(count) / of, 4) if of else None


def export(recordings, out, *, env, game, demo_game=None, data_dir, rom_dir, core_path, start_every_s, boss_lead_s, chunk_samples, jobs, protocol=None, log=print):
    """Writes the demo set (module docstring) and returns its manifest. ``protocol`` defaults to
    ``env``'s ``PROTOCOL``; ``demo_game`` to ``gthrl.demos.GAMES[game]``."""
    from gtharness import _native
    from gtharness.shards import ShardOptions, export_shards
    from gthrun.jsonio import save_json

    out = Path(out)
    if out.exists() and any(out.iterdir()):
        raise SystemExit("%s isn't empty" % out)
    module = load_env(env)
    protocol = module.PROTOCOL if protocol is None else protocol
    where = {"env": str(env), "game": game, "protocol": dict(protocol), "data_dir": data_dir, "rom_dir": rom_dir, "core_path": core_path}
    spec = env_spec(module, where)
    config = module.game_config(spec)
    reward = module.reward_of(config)
    demo_game = demo_game or demos.GAMES[game]
    skip = protocol["frameskip"]
    for d in ("shards", "labels", "starts"):
        (out / d).mkdir(parents=True, exist_ok=True)

    entries = []
    play_buttons = int(np.bitwise_or.reduce(config.joypad_table()))
    for path in sorted((Path(r) for r in recordings), key=lambda p: p.name):
        meta = tomllib.loads((path / _native.META_TOML).read_text(encoding="utf-8"))
        recorded = _native.GameConfig.load(path / _native.GAME_TOML)
        entry = {"id": path.name.removesuffix(_native.RECORDING_SUFFIX), "path": path, "meta": meta, "error": None}
        masks = read_masks(path)
        if recorded.joypad_table() != config.joypad_table():
            entry["error"] = "its buttons map differs from the game's today"
        elif not (masks & play_buttons).any():
            entry["error"] = "nothing to learn from: no direction, shot or bomb in its %d frames" % len(masks)
        entries.append(entry)
    entries.sort(key=lambda e: (e["meta"]["created_unix"], e["id"]))

    def ready():
        return [e for e in entries if e["error"] is None]

    log("shards: %d recordings" % len(ready()))
    options = ShardOptions(
        obs_size=tuple(protocol["obs_size"]), crop="game", orientation="game", frameskip=skip, filter="all",
        chunk_samples=chunk_samples, interpolation=protocol["interpolation"], maxpool=protocol["maxpool"],
        grayscale=protocol["grayscale"], sprites=False, sprite_masks=False,
    )
    exported = ready()
    results = export_shards([e["path"] for e in exported], out / "shards", data_dir or out, options, jobs=jobs, rom_dir=rom_dir, core_path=core_path)
    for e, result in zip(exported, results):
        e["error"] = result.error

    def task(e, **more):
        return {"recording": str(e["path"]), "shard": str(out / "shards" / (e["id"] + ".npz")), "demo_game": demo_game, **where, **more}

    log("replaying through the environment's core")
    exported = ready()
    for e, (result, error) in zip(exported, isolated(replay, [task(e) for e in exported], jobs)):
        e["replay"], e["error"] = result, error
        if error:
            (out / "shards" / (e["id"] + ".npz")).unlink()

    from gtharness.shards import Shard

    episodes, events, starts, missing, games = [], [], {}, [], 0
    for number, sitting in enumerate(sittings(ready())):
        by_id = {e["id"]: e for e in sitting}
        names = sitting[0]["replay"]["names"]
        timeline = demos.Timeline(names, [(e["id"], e["replay"]["ram"]) for e in sitting])
        characters = np.concatenate([e["replay"]["characters"] for e in sitting])
        found, happened = demos.find_episodes(timeline, demo_game)
        indexed = []
        for e in found:
            seen = np.unique(characters[e.first - 1 : e.last])
            if len(seen) != 1 or seen[0] < 0:
                raise ValueError("the character isn't one through an episode: %s" % seen.tolist())
            start, end = timeline.locate(e.first), timeline.locate(e.last)
            in_play = [v for v in happened if v["game"] == e.game and v["credit"] == e.credit]
            last = dict(zip(timeline.names, timeline.ram[e.last - 1].tolist()))
            first = dict(zip(timeline.names, timeline.ram[e.first - 1].tolist()))
            row = {
                "index": len(episodes), "sitting": number, "game": games + e.game, "credit": e.credit, "character": demo_game.characters[int(seen[0])],
                "first": {"recording": start[0], "frame": start[1]}, "last": {"recording": end[0], "frame": end[1]}, "frames": e.last - e.first,
                "terminated": e.end is not None, "stage_first": first["stage"], "stage_last": last["stage"], "score_first": first["score"], "score_last": last["score"],
                "lives_lost": sum(v["kind"] in ("life_lost", "game_over") for v in in_play),
            }
            episodes.append(row)
            indexed.append((row["index"], e))
        for v in happened:
            rec, frame = timeline.locate(v["frame"])
            events.append({**v, "game": games + v["game"], "recording": rec, "frame": frame})
        points, gone = demos.start_frames(timeline, found, happened, demo_game, frameskip=skip, every=round(start_every_s * sitting[0]["meta"]["fps"]), boss_lead=round(boss_lead_s * sitting[0]["meta"]["fps"]))
        for frame, kinds in points.items():
            rec, local = timeline.locate(frame)
            index, e = next((i, e) for i, e in indexed if e.first <= frame < e.last)
            ram = dict(zip(timeline.names, timeline.ram[frame - 1].tolist()))
            starts.setdefault(rec, []).append({"recording": rec, "frame": local, "kinds": kinds, "episode": index, "character": episodes[index]["character"], "stage": ram["stage"], "lives": ram["lives"], "score": ram["score"], "credit": e.credit})
        for m in gone:
            rec, local = timeline.locate(max(1, m["frame"]))
            missing.append({"recording": rec, "frame": local, "kind": m["kind"]})
        games += max((v["game"] for v in happened), default=-1) + 1
        arrays, observations = {}, []
        for i, rec in enumerate(timeline.recordings):
            with Shard(out / "shards" / (rec + ".npz")) as shard:
                arrays[rec] = [shard.label(k) for k in ("episode_frame", "frame_direction", "frame_buttons", "frame_labelled")]
            observations.append(arrays[rec][0].astype(np.int64) + timeline.offsets[i])
        joined = np.concatenate(observations)
        rewards = demos.step_rewards(timeline, joined, indexed, frameskip=skip, reward=reward)
        demos.check_rewards(rewards, list(reward.weights), demos.episode_of(joined, indexed), joined, timeline, indexed, happened)
        at = 0
        for rec, mine in zip(timeline.recordings, observations):
            e = by_id[rec]
            labels = demos.label_steps(*arrays[rec], (names, e["replay"]["ram"]), demos.episode_of(mine, indexed), frameskip=skip, config=config)
            labels.update({k: v[at : at + len(mine)] for k, v in rewards.items()})
            at += len(mine)
            np.savez_compressed(out / "labels" / (rec + ".npz"), **labels)
            e["sitting"], e["labels"] = number, labels

    log("start points: %d" % sum(map(len, starts.values())))
    cut = [e for e in ready() if e["id"] in starts]
    saved = isolated(save_starts, [task(e, frames=[s["frame"] for s in starts[e["id"]]], out=str(out / "starts")) for e in cut], jobs)
    start_points = []
    for e, (result, error) in zip(cut, saved):
        if error:
            raise RuntimeError("%s: start points: %s" % (e["id"], error))
        start_points += [{**s, **r} for s, r in zip(starts[e["id"]], result)]

    terms = list(reward.weights)
    rows = [recording_row(e, events, episodes, terms) for e in entries]
    manifest = {
        "format_version": demos.FORMAT_VERSION,
        "game": game,
        "protocol": {k: list(v) if isinstance(v, tuple) else v for k, v in protocol.items()},
        "actions": {"n": config.n_actions, "mask": [int(a) for a in np.flatnonzero(module.action_mask(config))]},
        "ram_names": ready()[0]["replay"]["names"] if ready() else [],
        "reward_terms": terms,
        "reward_weights": reward.weights,
        "demo_game": dataclasses.asdict(demo_game),
        "start_every_s": start_every_s,
        "boss_lead_s": boss_lead_s,
        "harness": _native.build_info(),
        "recordings": rows,
        "episodes": episodes,
        "events": events,
        "start_points": start_points,
        "start_points_missing": missing,
    }
    manifest["totals"] = totals(ready(), episodes, start_points, rows)
    save_json(str(out / demos.MANIFEST), manifest)
    return manifest


def recording_row(e, events, episodes, terms):
    meta = e["meta"]
    row = {
        "id": e["id"], "exported": e["error"] is None, "reason": e["error"], "player": meta["player"], "license": meta["license"],
        "created_unix": meta["created_unix"], "frames": meta["frames"], "seconds": round(meta["frames"] / meta["fps"], 1),
    }
    if e["error"] is not None:
        return row
    labels = e["labels"]
    mine = [v for v in events if v["recording"] == e["id"]]
    in_it = np.unique(labels["episode"][labels["in_episode"]]).tolist()
    valid, ram = labels["valid"], labels["ram"]
    names = e["replay"]["names"]
    inside = labels["in_episode"]
    column = lambda n: ram[inside][:, names.index(n)]  # noqa: E731
    varies = labels["varies"][valid]
    n = int(valid.sum())
    count = Counter(v["kind"] for v in mine)
    row.update(
        sitting=e["sitting"], shard="shards/%s.npz" % e["id"], labels="labels/%s.npz" % e["id"],
        characters=sorted({episodes[i]["character"] for i in in_it}), episodes=in_it,
        play_starts=[v["frame"] for v in (episodes[i]["first"] for i in in_it) if v["recording"] == e["id"]],
        stages=sorted(set(column("stage").tolist())), score_first=int(column("score")[0]) if inside.any() else None, score_last=int(column("score")[-1]) if inside.any() else None,
        lives_lost=count["life_lost"] + count["game_over"], game_overs=count["game_over"], continues=count["continue"], stages_cleared=count["stage_clear"],
        samples=len(valid), steps=n, in_episode=int(inside.sum()), observations_checked=e["replay"]["compared"],
        varies={k: share(varies[:, i].sum(), n) for i, k in enumerate(("direction", "shot", "bomb"))}, varies_any=share(varies.any(1).sum(), n),
        reward_terms=dict(zip(terms, labels["reward_terms"].sum(0).tolist())), peak_rss_mb=e["replay"]["peak_rss_mb"],
    )
    return row


def totals(entries, episodes, start_points, rows):
    character, stage, both, n = Counter(), Counter(), Counter(), 0
    varies = np.zeros(4, dtype=np.int64)
    for e in entries:
        labels = e["labels"]
        valid = labels["valid"]
        n += int(valid.sum())
        v = labels["varies"][valid]
        varies += [*v.sum(0), v.any(1).sum()]
        s = labels["ram"][valid][:, e["replay"]["names"].index("stage")]
        for i, k in zip(labels["episode"][valid].tolist(), s.tolist()):
            character[episodes[i]["character"]] += 1
            stage[k] += 1
            both[episodes[i]["character"], k] += 1
    return {
        "recordings": len(rows), "exported": len(entries), "steps": n, "episodes": len(episodes), "games": len({e["game"] for e in episodes}),
        "steps_by_character": dict(character), "steps_by_stage": {str(k): stage[k] for k in sorted(stage)},
        "steps_by_character_and_stage": {c: {str(k): both[c, k] for k in sorted(stage) if both[c, k]} for c in character},
        "varies": {k: share(varies[i], n) for i, k in enumerate(("direction", "shot", "bomb", "any"))},
        "start_points": len(start_points), "start_points_by_kind": dict(Counter(k for s in start_points for k in s["kinds"])),
        "start_points_surviving_noops": sum(s["survives_noops"] for s in start_points),
    }


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("recordings", nargs="+", help=".gthrec directories; only read")
    p.add_argument("--out", required=True, help="an empty or new directory, outside git")
    p.add_argument("--env", required=True, help="the experiment's games.py")
    p.add_argument("--game", required=True, choices=sorted(demos.GAMES))
    p.add_argument("--data-dir", required=True, help="the harness's data dir (cores/, system/)")
    p.add_argument("--rom-dir", required=True)
    p.add_argument("--start-every-s", required=True, type=float, help="seconds of play between interval start points")
    p.add_argument("--boss-lead-s", required=True, type=float, help="seconds before a boss enters to cut its start point")
    p.add_argument("--chunk-samples", required=True, type=int)
    p.add_argument("--jobs", required=True, type=int, help="recordings at a time, each in its own process")
    a = p.parse_args(argv)
    manifest = export(
        a.recordings, a.out, env=a.env, game=a.game, data_dir=a.data_dir, rom_dir=a.rom_dir, core_path=None,
        start_every_s=a.start_every_s, boss_lead_s=a.boss_lead_s, chunk_samples=a.chunk_samples, jobs=a.jobs,
    )
    for r in manifest["recordings"]:
        if not r["exported"]:
            print("not exported: %s: %s" % (r["id"], r["reason"]))
    print(manifest["totals"])


if __name__ == "__main__":
    main()
