"""The tables, readings and results.json entries of the three measurements."""

from __future__ import annotations

import os
import subprocess

import numpy as np

from gthrun import results as RES

from . import count, made_up, place
from . import run as R

B = count.bounds


def table(head, rows):
    return ["| %s |" % " | ".join(map(str, r)) for r in (head, ["---"] * len(head), *rows)]


def num(x, digits=1, unit=""):
    return "%.*f%s (%.*f to %.*f)" % (digits, x[0], unit, digits, B(x)[0], digits, B(x)[1])


def pct(x):
    return "%.0f%% (%.0f to %.0f)" % (100 * x[0], *(100 * v for v in B(x)))


def one(seen, w):
    """All rates and shares [draws] of one agent. ``seen``: {set: [`count.full_game` or `count.stage_two`]}."""
    out = {}
    for kind in (R.FULL, R.NO_BOMB):
        g = seen[kind]
        out[kind] = {"games": len(g), "past": count.share([x["past"] for x in g], w), "clean": count.share([x["clean"] for x in g], w), **{p: count.rate([x[p] for x in g], w) for p in ("way", "boss", "two")},
                     "minutes": {p: sum(x[p]["minutes"] for x in g) for p in ("way", "boss", "two")}, "lost": {p: sum(x[p]["lost"] for x in g) for p in ("way", "boss", "two")},
                     "ships_in": [x["ships_left"] for x in g if x["past"]], "bombs_in": [x["bombs_left"] for x in g if x["past"]], "first": count.median([x["first_lost"] for x in g], 1e9), "dropped": sum(x["dropped"] for x in g), "at_boss": [x["bombs_at_boss"] for x in g if x["at_boss"]]}
    for kind in (R.TWO, R.TWO_NO_BOMB):
        g = seen[kind]
        out[kind] = {"games": len(g), "two": count.rate([x["two"] for x in g], w), "way": count.rate([x["two_way"] for x in g], w), "boss": count.share([x["boss"] for x in g], w), "beyond": count.share([not x["over"] for x in g], w),
                     "seconds": w @ np.array([60 * x["two"]["minutes"] for x in g]) / w.sum(1), "first": count.median([x["first_lost"] for x in g], 1e9), "dropped": sum(x["dropped"] for x in g), "minutes": sum(x["two"]["minutes"] for x in g), "lost": sum(x["two"]["lost"] for x in g)}
    return out


def mark_of(who):
    return who.rsplit(" ", 1)


def bomb_readings(got):
    return {who: count.without_bombs(g[R.FULL]["past"], g[R.NO_BOMB]["past"], g[R.NO_BOMB]["boss"], got[mark_of(who)[0] + " start"][R.NO_BOMB]["boss"]) for who, g in got.items() if not who.endswith("start")}


def two_readings(got):
    return {who: count.why_two(g[R.TWO_NO_BOMB]["two"], g[R.NO_BOMB]["way"], g[R.FULL]["two"], g[R.TWO]["two"]) for who, g in got.items() if not who.endswith("start")}


def compared(a, b):
    """a over b as text: whether it counts as more, as less, or not."""
    r = count.ratio(a, b)
    low, high = B(r)
    word = "more" if count.more(a, b) else "fewer" if count.more(b, a) else "no difference that counts"
    return "%.1f times (%.1f to %.1f): %s" % (r[0], low, high, word)


def seconds(x):
    return "over half lose none" if x is None else "%.0f s" % x


def first_tables(got):
    read = bomb_readings(got)
    rows = []
    for who, g in got.items():
        for kind, word in ((R.FULL, "with"), (R.NO_BOMB, "without")):
            x = g[kind]
            two = num(x["two"]) if x["minutes"]["two"] else "never there"
            rows.append([who, word, pct(x["past"]), pct(x["clean"]), num(x["way"]), num(x["boss"]), two, read.get(who, "") if kind == R.NO_BOMB else ""])
    return table(["Agent", "Bombs", "Past the boss", "Past it with no ship and no bomb lost", "Ships lost per minute: before the boss", "at the boss", "in stage 2", "Reading"], rows)


def place_tables(facts):
    head = ["Games", "Number", "Best 48 x 48 square holds", "with a square per snapshot", "Five commonest 16 x 16 squares hold", "Two games' ships apart at the same second", "two games of one snapshot", "at unrelated seconds", "Path?", "Place?", "Moves?", "Reading"]
    yes = lambda b: "yes" if b else "no"  # noqa: E731
    where, moves = [], []
    for who, f in facts.items():
        r = place.reading(f)
        where.append([who, f["games"], pct(f["square"]), pct(f["square_each"]), pct(f["five"]), num(f["same"], 0, " px"), num(f["each"], 0, " px"), num(f["other"], 0, " px"), yes(r["path"]), yes(r["place"]), yes(r["moves"]), "**%s**" % r["reading"]])
        moves.append([who, f["moments"], pct(f["close"]), pct(f["close_borrowed"]), num(f["closer"], 2), num(f["moved"], 0, " px"), num(f["moved_free"], 0, " px"), pct(f["matched"])])
    boss = [[who, "%d, %d" % (f["corner"][0] + 24, f["corner"][1] + 24), num(f["across"], 0, " px"), pct(f["line"]), pct(f["shot_line"]), num(f["points_line"], 0), num(f["points_off"], 0)] for who, f in facts.items()]
    return (table(head, where), table(["Games", "Moments with a ball near", "A ball came within 12 px", "It would have, moving as without a ball", "The first over the second", "Moved in half a second, ball near", "no ball near, same place", "Moments that could be matched"], moves),
            table(["Games", "Middle of the best square (across, down)", "Distance to the boss across", "Time in line with the boss", "Shots fired in line", "Points per shot in line", "out of line"], boss))


def two_tables(got):
    read = two_readings(got)
    rows, more = [], []
    for who, g in got.items():
        for kind, word in ((R.TWO, "with"), (R.TWO_NO_BOMB, "without")):
            x = g[kind]
            rows.append([who, word, num(x["two"]), num(g[R.FULL if kind == R.TWO else R.NO_BOMB]["way"]), num(x["way"]), seconds(x["first"]), num(x["seconds"], 0, " s"), pct(x["boss"]), pct(x["beyond"]), read.get(who, "") if kind == R.TWO_NO_BOMB else ""])
        start = got[mark_of(who)[0] + " start"]
        if g is not start:
            natural = compared(g[R.FULL]["two"], g[R.TWO]["two"]) if g[R.FULL]["minutes"]["two"] else "never there"
            more.append([who, compared(g[R.TWO_NO_BOMB]["two"], g[R.NO_BOMB]["way"]), natural, compared(g[R.TWO_NO_BOMB]["two"], g[R.TWO]["two"]), compared(g[R.TWO]["two"], start[R.TWO]["two"]), compared(g[R.TWO_NO_BOMB]["two"], start[R.TWO_NO_BOMB]["two"]), compared(g[R.NO_BOMB]["way"], start[R.NO_BOMB]["way"])])
    return (table(["Agent", "Bombs", "Ships lost per minute in stage 2", "in stage 1 before the boss (full games)", "in stage 2 before its boss", "First ship lost after (median)", "Lasts, or until stage 3 (mean)", "Reaches stage 2's boss", "Reaches stage 3", "Reading"], rows),
            table(["Agent", "Stage 2 over stage 1's way, without bombs", "Stage 2 as it arrives over equal starts, with bombs", "Without over with bombs", "Against the starting agent, with bombs", "the same without", "the same on stage 1's way, without"], more))


def arrival_table(got):
    mean = lambda x: "%.1f" % np.mean(x) if x else "-"  # noqa: E731
    return table(["Agent", "Games that reach stage 2", "Ships on arrival", "Bombs on arrival", "Bombs dropped", "Games that come to the first boss with 0, 1, 2 or more bombs", "Minutes seen: before the boss", "at the boss", "in stage 2"],
                 [[who, len(g[R.FULL]["ships_in"]), mean(g[R.FULL]["ships_in"]), mean(g[R.FULL]["bombs_in"]), g[R.FULL]["dropped"], ", ".join(str(sum(min(b, 2) == k for b in g[R.FULL]["at_boss"])) for k in range(3)), *("%.0f" % g[R.FULL]["minutes"][p] for p in ("way", "boss", "two"))] for who, g in got.items()])


def metrics(got, facts):
    out = {}

    def put(key, x, unit, n):
        if np.isfinite(x[0]):
            low, high = B(x)
            out[key.replace(" ", "_").replace(",", "").replace("-", "_")] = RES.metric(float(x[0]), unit, n, (low, high, 0.95) if np.isfinite([low, high]).all() else None)

    for who, g in got.items():
        for kind in (R.FULL, R.NO_BOMB):
            put("%s %s past_share" % (who, kind), g[kind]["past"], "1", g[kind]["games"])
            for p in ("way", "boss", "two"):
                put("%s %s %s_lost_per_min" % (who, kind, p), g[kind][p], "1/min", g[kind]["games"])
        for kind in (R.TWO, R.TWO_NO_BOMB):
            put("%s equal_%s lost_per_min" % (who, kind), g[kind]["two"], "1/min", g[kind]["games"])
            put("%s equal_%s boss_share" % (who, kind), g[kind]["boss"], "1", g[kind]["games"])
    for who, f in facts.items():
        for k, unit in (("square", "1"), ("square_each", "1"), ("each", "px"), ("five", "1"), ("same", "px"), ("other", "px"), ("across", "px"), ("line", "1"), ("closer", "1"), ("moved", "px"), ("moved_free", "px")):
            put("%s place_%s" % (who, k), f[k], unit, f["games"])
    return out


def picture(heats, path):
    """Where the ship was, one panel per agent: the more time, the darker. Plain PNG, no game picture in it."""
    import struct
    import zlib

    k, gap, panels = 3, 8, []
    for h in heats.values():
        x = h.sum(0)
        x = np.sqrt(x / max(np.percentile(x[x > 0], 99), 1)) if x.any() else x
        shade = np.clip(1 - x, 0, 1)[..., None]
        rgb = (shade * 255 + (1 - shade) * np.array([20, 60, 130])).astype(np.uint8).repeat(k, 0).repeat(k, 1)
        rgb[[0, -1]] = rgb[:, [0, -1]] = 120
        panels += [rgb, np.full((rgb.shape[0], gap, 3), 255, np.uint8)]
    a = np.concatenate(panels[:-1], 1)
    raw = b"".join(b"\0" + r.tobytes() for r in a)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))  # noqa: E731
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", a.shape[1], a.shape[0], 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def finish(run, got, facts, heats, checks, log, seeds, device, wall, other=(), notes=()):
    readings = {"bombs": bomb_readings(got), "place": {who: place.reading(f) for who, f in facts.items()}, "stage 2": two_readings(got)}
    where, moves, boss = place_tables(facts)
    two, over = two_tables(got)
    sections = [("1. Full games with and without bombs", first_tables(got)), ("What the agents bring to the first boss and to stage 2 (full games with bombs)", arrival_table(got)), ("2. Where the ship sits during the boss fight", where), ("Does it move out of the way of balls?", moves),
                ("The ship and the boss", boss), ("3. Stage 2 from equal starts", two), ("Stage 2: what is compared", over)]
    figure = os.path.join(run.out_dir, "figures", "places.png")
    picture(heats, figure)
    run.write(verdicts={}, metrics=metrics(got, facts), seeds=seeds, device=device, checks=checks, expected_wall_s=wall, sections=sections, figures=[("figures/places.png", "Where the ship was during the boss fight, darker for more time: %s" % ", ".join(heats))], extra={"readings": readings}, other_commits=list(other), notes=list(notes))
    log("readings: %s" % readings)
    return readings


def clean_notes(seen):
    """What the clean games had to clean with: the bombs at the boss's entrance."""
    of = lambda some: ", ".join("%d with %d" % (sum(g["bombs_at_boss"] == k for g in some), k) for k in sorted({g["bombs_at_boss"] for g in some})) or "none"  # noqa: E731
    clean, rest = [g for g in seen if g["clean"]], [g for g in seen if g["past"] and not g["clean"]]
    return ["C-seed1 at 60M, bombs in hand when the boss came: clean games: %s; other games past the boss: %s. Touching an enemy took a bomb in %d of the clean fights." % (of(clean), of(rest), sum(g["touched_at_boss"] > 0 for g in clean))]


def subsets(who, seen, fights):
    """{name: games' numbers}: the clean games beside the rest, where there are enough."""
    clean = [i for i, g in enumerate(seen) if g["clean"] and fights[i]]
    past = [i for i, g in enumerate(seen) if g["past"] and not g["clean"] and fights[i]]
    rest = [i for i, g in enumerate(seen) if not g["clean"] and fights[i]]
    return {} if len(clean) < 10 else {"%s, clean" % who: clean, "%s, past but not clean" % who: past, "%s, all not clean" % who: rest}


def full(run, args, checks, log, seeds, device, wall):
    starts = cut_starts(args, run.work, log)
    git = lambda *a: subprocess.run(["git", "-C", os.path.join(os.path.dirname(os.path.dirname(run.runs)), "runs", "gthrl", "harness"), *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    other = [{"repo": "game-transformer-harness", "sha": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}]
    measure(run, args, run.work, starts, checks, log, seeds, device, wall, other)


def measure(run, args, work, starts, checks, log, seeds, device, wall, other=(), do=R.work_on, processes=R.WORKERS):
    """Plays what is missing, checks every game, and writes the results."""
    if getattr(args, "games_min", None):
        R.GAMES_MIN = args.games_min
    marks, notes, look = list(R.MARKS), [], R.Look(args)
    todo = R.jobs(args, work, marks, starts)
    look.all(todo)
    try:
        R.play_all(todo, work, log, processes, do, look=look)
    except R.OutOfTime as e:
        notes.append("Fewer games than planned: the time for games was over (%s)." % e)
    look.all(todo)
    n = R.whole(todo)
    if not n:
        raise R.OutOfTime("not one round of games is whole")
    late = [m for m in R.LATE if all(R.there(args, a, m) for a in R.AGENTS)]
    if late and n == R.GAMES:
        more = R.jobs(args, work, late, starts)
        look.all(more)
        try:
            R.play_all(more, work, log, processes, do, look=look)
            marks += late
        except R.OutOfTime as e:
            notes.append("80M is left out: the time for games was over (%s)." % e)
    else:
        notes.append("80M is left out: %s." % ("no time was left" if late else "its snapshots weren't there"))
    w, got, facts, heats, two, new = count.draws(n), {}, {}, {}, {}, {}
    touched, without = np.zeros(2, int), 0
    for agent in R.AGENTS:
        for mark in marks:
            who, seen, fights = R.name(agent, mark), {}, []
            for kind in R.SETS:
                games = R.load(work, kind, agent, mark, n)
                is_new = kind in (R.FULL, R.NO_BOMB)
                (new if is_new else two)[who, kind] = [{"begin": g["begin"], "rows": g["rows"][:1]} for g in games]
                if kind in (R.NO_BOMB, R.TWO_NO_BOMB):
                    touched += R.no_bomb_dropped(games)
                    without += len(games)
                seen[kind] = [(count.full_game if is_new else count.stage_two)(g["rows"]) for g in games]
                if kind == R.FULL:
                    fights = [place.of_game(g["rows"], g["balls"], g["boss"], 0 if mark == "start" else i % R.SHARES) for i, g in enumerate(games)]
                    if who == "C-seed1 60M":
                        notes += clean_notes(seen[kind])
            got[who] = one(seen, w)
            some = [f for f in fights if f]
            facts[who], heats[who] = place.facts(some, count.draws(len(some))), place.heat(some)
            if who == "C-seed1 60M":
                for label, i in subsets(who, seen[R.FULL], fights).items():
                    facts[label] = place.facts([fights[k] for k in i], count.draws(len(i)))
            log("%s: read" % who)
    checks = [*checks, "- in the run: %d full games with bombs came out exactly as the long run stored them (steps, frames, points, ships and bombs lost at the boss, seconds there)" % look.stored,
              "- in the run: in %d games without bombs none was pressed or dropped; touching an enemy took %d bombs, %d of them while the ship had power" % (without, *touched),
              "- in the run: game i of stage 2 began with the same memory for all %d agents and both kinds, from %d places, with 3 ships, 2 bombs and power 0; so did the full games (%d)" % (R.equal_starts(two) // 2, len(starts), R.equal_starts(new) // 2)]
    notes.append("Games: %.0f minutes with %d processes." % (R.spent(work), processes))
    return finish(run, got, facts, heats, checks, log, seeds, device, wall, other, notes)


def cut_starts(args, work, log):
    """The stage 2 starts, cut once."""
    import json

    from . import game as G

    out = os.path.join(work, "starts")
    path = os.path.join(out, "starts.json")
    if not os.path.exists(path):
        wins = []
        with open(os.path.join(args.starts, "starts.json"), encoding="utf-8") as f:
            wins = json.load(f)["wins"]
        found = G.cut_all(args.data_dir, args.rom_dir, args.games_dir, args.recordings, wins, out)
        log("stage 2 starts: %d of %d recorded wins; what was there: %s" % (len(found), len(wins), [s["had"] for s in found]))
    with open(path, encoding="utf-8") as f:
        found = json.load(f)
    if len(found) < 8:
        raise AssertionError("only %d stage 2 starts" % len(found))
    return found


def smoke(run, checks, log, seeds, device, wall):
    """All of `measure` on made-up games (`made_up.game`), without the emulator or a network: the pool, going on after a stop, the time's end, the checks on the games and the tables."""
    import json
    import shutil
    import types

    R.GAMES, R.ROUND, R.GAMES_MIN = 16, 8, 60
    work = os.path.join(run.work, "made-up")
    shutil.rmtree(work, ignore_errors=True)
    args = types.SimpleNamespace(start_agents=os.path.join(work, "agents"), snapshots=os.path.join(work, "agents"), stored=os.path.join(work, "stored"), probe="", data_dir="", rom_dir="")
    starts = [{"file": "%02d.state" % k, "sha256": ""} for k in range(3)]
    for agent in R.AGENTS:
        folder = os.path.join(args.snapshots, agent + "-long", "snapshots")
        os.makedirs(folder)
        for path in [os.path.join(args.start_agents, "start-%s.pt" % agent)] + [os.path.join(folder, "%dM-x.pt" % m) for ms in (*R.MARKS.values(), *R.LATE.values()) if ms for m in ms]:
            open(path, "w").close()
    todo = R.jobs(args, work, list(R.MARKS), starts)
    try:
        R.play_all(todo, work, log, 2, made_up.write, most=0.0)
        raise AssertionError("the time's end didn't stop the games")
    except R.OutOfTime as e:
        log("stopped as it should: %s" % e)
    first = [j["out"] for j in todo if os.path.exists(j["out"])]
    assert 0 < len(first) < len(todo)
    stamps = [os.stat(p).st_mtime_ns for p in first]
    R.play_all(todo, work, log, 2, made_up.write)
    assert stamps == [os.stat(p).st_mtime_ns for p in first], "a game was played twice"
    for agent in R.AGENTS:
        for mark in R.MARKS:
            for i, g in enumerate(R.load(work, R.FULL, agent, mark)):
                have, path = count.full_game(g["rows"]), R.stored_path(args, agent, mark, i)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    json.dump({"snapshot_id": str(g["snapshot"]), "length": have["length"], "frames": int(g["end"]), "score": have["score"], "stage": have["stage"], "cleared": have["past"], "lost_at_boss": have["boss"]["lost"], "bombs_dropped": have["dropped_at_boss"], "boss_seconds": have["boss"]["minutes"] * 60}, f)
    games = R.load(work, R.FULL, "C-seed1", "60M")
    for spoil, refuse in ((lambda r: r[-1].__setitem__(count.C["score"], 5), lambda g: R.as_stored(args, "C-seed1", "60M", 0, g[0])), (lambda r: r[50].__setitem__(count.C["bomb"], 1), lambda g: R.no_bomb_dropped(g[:1]))):
        bad = [{**g, "rows": g["rows"].copy()} for g in games]
        spoil(bad[0]["rows"])
        try:
            refuse(bad)
        except AssertionError:
            continue
        raise AssertionError("a changed game passed")
    # The time ends in the last round: the whole ones are reported.
    gone = [j["out"] for j in todo[-9:]]
    for p in gone:
        os.rename(p, p + ".away")
    R.GAMES_MIN = 0
    part = measure(run, args, work, starts, checks, log, seeds, device, wall, do=made_up.write, processes=1)
    assert R.whole(todo) == 8 and set(part["bombs"]) == {"C-seed1 40M", "C-seed1 60M", "GLR-seed3 40M", "GLR-seed3 60M"}
    for p in gone:
        os.replace(p + ".away", p)
    R.GAMES_MIN = 60
    readings = measure(run, args, work, starts, checks, log, seeds, device, wall, do=made_up.write, processes=2)
    want = {"C-seed1 60M": "Dodging", "C-seed1 start": "Neither shown", "GLR-seed3 60M": "Dodging", "GLR-seed3 start": "Neither shown"}
    assert {k: readings["place"][k]["reading"] for k in want} == want, readings
    assert "C-seed1 60M, clean" in readings["place"], "the clean games weren't looked at"
