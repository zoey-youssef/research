"""Makes games.csv, pairs.csv and training.json from the stored test games and the copied training logs. Needs numpy (the experiment's own venv).

    python analysis/collect.py <test games folder> <the arms' trained folder> <the controls' trained folder> <the look's folder> <the games in between>

The games in between are those of between.py: levels4's networks at 25M, 27.8M, 30M and 35M frames, normal games only. It only reads what is there: nothing plays or trains. It stands outside `src/`, so the code that trained and played stays as reviewed."""

import csv
import glob
import json
import os
import statistics as st
import sys

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, os.path.join(HERE, "src"))
from boss import strength as S  # noqa: E402

A = S.A
OUT, M = os.path.join(HERE, "analysis"), 1_000_000
SETS = [("four-seed%d" % s, m) for s in (1, 2) for m in ("20M", "40M", "80M")] + [("levels4-seed%d" % s, m) for s in (1, 2) for m in ("20M", "40M")] + [("%s4-seed%d" % (a, s), "20M") for a in ("points", "free") for s in (1, 2)]
BETWEEN = [("levels4-seed%d" % s, m) for s in (1, 2) for m in ("25M", "27.8M", "30M", "35M")]
GAME = ("run", "mark", "seed", "return", "score", "distance", "past_stage1", "bombs", "frames_before", "frames_at", "frames_stage1", "ships_before", "ships_at", "ships_stage1", "ships", "frames", "rows_before", "levels_before", "rows_at", "levels_at", "level_entrance", "ps_seen", "ps_taken", "new_ships_before", "got_before")
"""``rows_*``: rows of the trace (4 frames) in which a ship plays in that part of stage 1; ``levels_*``: the shot levels of those rows summed, so that their ratio is the mean level. ``ps_*``: power-ups that appear before the
boss, by themselves. ``new_ships_before``: ships that play at all before the boss; ``got_before``: Ps of any origin picked up there."""
PAIR = ("run", "mark", "seed", "reward_0", "reward_2", "first_ship_s_0", "first_ship_s_2", "critic_1s_0", "critic_1s_2", "critic_5s_0", "critic_5s_2")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def feed(trained, run):
    with open(os.path.join(trained, "runs", run, "feed.jsonl"), encoding="utf-8") as f:
        return [r for r in map(json.loads, f) if r["frames"] <= 40.1 * M]


def write(name, head, rows):
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)


def game_row(run, mark, seed, g, t):
    n, before, at = g["terms"], S.plays(t) & ~t.at, S.plays(t) & t.at
    seen = [i for i in t.items if i.kind == A.P and t.stage[i.start] == 0 and A.where(t, i) == "before the boss"]
    new, begin = 0, 0
    for h in [*t.hits, None]:
        end = t.n if h is None else h
        new, begin = new + int(before[begin:end].any()), end
    got = sum(i.kind == A.P and i.how == "picked" and bool(before[max(0, i.end - 1) : i.end + 1].any()) for i in t.items)
    return [run, mark, seed, round(g["return"], 3), g["score"], round(g["distance"], 3), int(g["stage"] > 0), n["bombs_used"], n["frames_before"], n["frames_at"], n["frames_stage1"], n["ships_before"], n["ships_at"], n["ships_stage1"], n["ships_before"] + n["ships_at"] + n["ships_after"],
            n["frames_before"] + n["frames_at"] + n["frames_after"], int(before.sum()), int(t.power[before].sum()), int(at.sum()), int(t.power[at].sum()), "" if t.entrance is None else int(t.power[t.entrance]), len(seen), sum(i.how == "picked" for i in seen), new, got]


def pair_rows(run, mark, same, strong):
    """Per seed what `powerups.analyze.paired` averages."""
    for seed in sorted(set(same) & set(strong)):
        got = A.paired({seed: same[seed]}, {seed: strong[seed]})
        if not got:
            continue
        cell = lambda k: ["", ""] if k not in got else [got[k]["control"], got[k]["changed"]]  # noqa: E731
        ship = [round(x / A.SECOND, 3) for x in cell(S.PAIRED["first_ship_rows"])]
        yield [run, mark, seed, *cell(S.PAIRED["reward"]), *ship, *cell(S.PAIRED["critic_1s"]), *cell(S.PAIRED["critic_5s"])]


def curve(rows):
    """Training in a stretch: games that ended in it, ships lost, and where ships are logged by level (not in the controls' runs) the mean level before the boss of the ships that were given none."""
    n, count = sum(r["games"]["games"] for r in rows), lambda k: sum(r["counted"].get(k, 0) for r in rows)
    own = {k: count("ship_frames:own:%d:before" % k) for k in range(4)}
    return {
        "games": n, "return": round(sum(r["games"]["return"] for r in rows) / n, 2), "score": round(sum(r["games"]["score"] for r in rows) / n), "ships_per_min": round(count("lost") / (sum(count("frames_" + p) for p in ("before", "at", "after")) / 59.29 / 60), 3),
        "ps_per_game": round(sum(r["games"]["terms"].get("got_p", 0) for r in rows) / n, 2), "ps_per_min": round(count("got_p") / (sum(count("frames_" + p) for p in ("before", "at", "after")) / 59.29 / 60), 3), "level_own_before": round(sum(k * v for k, v in own.items()) / sum(own.values()), 3) if sum(own.values()) else None,
        "explained": round(st.mean(r["explained_variance"] for r in rows), 4), "entropy": round(st.mean(r["entropy_move_shot"] for r in rows), 3), "kl": round(st.mean(r["approx_kl"] for r in rows), 5),
    }


def bins(rows, width):
    return {"%g" % (e / M): curve(part) for e in range(width, 40 * M + 1, width) for part in [[r for r in rows if e - width < r["frames"] <= e]] if part and part[-1]["frames"] > e - width / 4}


def restart(rows):
    """levels' training log around its restart: three rows of 0.4M frames up to it (the last one holds it), three after it, and the three after those. ``given``: share of the new ships that were given a level, from 20M frames up to it and after it."""
    at = next(i for i, r in enumerate(rows) if r["frames"] > 27.77 * M) + 1
    parts = {"before": rows[at - 3:at], "after": rows[at:at + 3], "then": rows[at + 3:at + 6]}
    count = lambda part, k: sum(r["counted"].get(k, 0) for r in part)  # noqa: E731
    given = lambda part: round(sum(count(part, "given_level%d" % k) for k in (1, 2, 3)) / count(part, "new_ships"), 4)  # noqa: E731
    return {**{k: {"to": v[-1]["frames"], "level_own_before": curve(v)["level_own_before"]} for k, v in parts.items()}, "given": [given([r for r in rows[:at] if r["frames"] > 20 * M]), given(rows[at:])]}


def games_of(folder, name):
    stored = {os.path.basename(p)[:-5]: load(p) for p in glob.glob(os.path.join(folder, "*.json"))}
    traces = S.load(folder)
    if len(stored) != 100 or set(stored) != set(traces):
        raise SystemExit("%s has %d games and %d traces" % (name, len(stored), len(traces)))
    return stored, traces


def main(games, trained, controls, look, between):
    table, pairs, measured, paired, ids = [], [], {}, {}, set()
    for run, mark in SETS:
        name = "%s-%s" % (run, mark)
        folder = lambda kind="": os.path.join(games, "games", name + kind)  # noqa: E731
        stored, traces = games_of(folder(), name)
        table += [game_row(run, mark, int(s), stored[s], traces[s]) for s in sorted(stored)]
        rows = list(pair_rows(run, mark, S.load(folder("-same")), S.load(folder("-strong"))))
        if len(rows) != 100:
            raise SystemExit("%s has %d pairs" % (name, len(rows)))
        pairs += rows
        s = load(os.path.join(games, "measured", name + ".json"))
        x, b = s["strength"], s["by"]
        measured["%s, %s" % (run, mark)] = {**{k: s[k] for k in ("ships_per_min", "stage1_ships_per_min", "distance", "past_stage1", "bombs_per_game", "truncated", "games", "snapshot_id")}, "strength": {k: x[k] for k in ("level_before", "level_entrance", "level_at", "level_stage1", "share_taken", "bombs")}, "ps_before": x["ps"]["before"], "before": b["before"]["ships_per_min"], "at": b["at"]["ships_per_min"]}
        p = load(os.path.join(games, "paired", name + ".json"))
        paired["%s, %s" % (run, mark)] = {k: p[k] for k in ("reward", "critic_1s", "critic_5s", "first_ship_s")}
        ids.add(s["about"]["inputs"]["src"])
        print(name, flush=True)
    for run, mark in BETWEEN:
        name = "%s-%s" % (run, mark)
        stored, traces = games_of(os.path.join(between, "state", "games", name), name)
        table += [game_row(run, mark, int(s), stored[s], traces[s]) for s in sorted(stored)]
        s = load(os.path.join(between, name + ".json"))
        measured["%s, %s" % (run, mark)] = {k: s[k] for k in ("ships_per_min", "stage1_ships_per_min", "distance", "past_stage1", "truncated", "games")} | {"strength": {"level_before": s["strength"]["level_before"], "share_taken": s["strength"]["share_taken"]}}
        print(name, flush=True)
    write("games.csv", GAME, table)
    write("pairs.csv", PAIR, pairs)
    looked, status = load(os.path.join(look, "results.json")), load(os.path.join(trained, "status.json"))
    with open(os.path.join(look, "results.md"), encoding="utf-8") as f:
        checks = [x.rstrip("\n") for x in f if x.startswith("- checks.")]
    about = load(os.path.join(games, "measured", "levels4-seed1-40M.json"))["about"]
    runs = {r: controls if r.startswith("four") else trained for r in dict.fromkeys(r for r, _ in SETS)}
    out = {
        "schema": looked["schema"], "experiment": looked["experiment"], "env": looked["env"], "inputs": about["inputs"], "src_of_the_test_games": sorted(ids), "look": {k: looked[k] for k in ("metrics", "commits", "inputs")}, "checks": checks,
        "worked_min": status["worked_min"], "began": round(min(feed(trained, "levels4-seed1")[0]["t"] - feed(trained, "levels4-seed1")[0]["wall_s"], status["t"])), "ended": round(status["t"]), "ended_at": {r["run"]: r["frames"] for r in status["runs"]}, "readings": {os.path.basename(p)[:-5]: {k: v for k, v in load(p).items() if k != "of"} for p in sorted(glob.glob(os.path.join(games, "read", "*.json")))},
        "measured": measured, "paired": paired, "curves_4M": {r: bins(feed(d, r), 4 * M) for r, d in runs.items()}, "curves_2M": {r: bins(feed(d, r), 2 * M) for r, d in runs.items()}, "restart": {r: restart(feed(trained, r)) for r in ("levels4-seed1", "levels4-seed2")},
    }
    with open(os.path.join(OUT, "training.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
