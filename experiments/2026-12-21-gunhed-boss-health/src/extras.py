"""What plan.md asks beside the shared steps: how Area 1's boss leaves, what a lost ship does, the mini-bosses, the frames to look
at, and whether the search was repeatable."""

import hashlib
import os
import struct
import zlib
from dataclasses import replace

import numpy as np

import gunhed as g
from bosshealth import report
from bosshealth.memory import Var
from bosshealth.measures import follow
from bosshealth.pipeline import follows, slim
from bosshealth.search import search
from bosshealth.store import LimitReached

SOURCE_COMMIT = "b1a46b4"
SOURCE_TREE = "b14f87d2d4d9a0707a6ee28a3f3fd20c187dd417"
"""`src/bosshealth` of 2026-12-21-gunbird-boss-health at that commit, of which the folder here is a copy."""
SRC = os.path.dirname(os.path.abspath(__file__))
MINI = replace(g.GUNHED, name="gunhed-mini", boss=Var(g.V_MINI), stage=Var(g.V_MINIS))
"""The same settings, with a mini-boss's fight in place of the area boss's."""
LONG = 12_000
BRIEFLY = 500
"""Frames, so 8 s: on seeds 300 to 309 no part of Area 1's boss was gone before frame 503 of its fight."""


def reported(failed, name, step, log, before=False):
    """What ``step`` gives, or None when it fails, with the reason added to ``failed``: it is only reported, so the search goes on. A limit
    reached ``before`` the search ends the run, which then resumes."""
    try:
        return step()
    except InterruptedError:
        raise
    except Exception as e:
        if before and isinstance(e, LimitReached):
            raise
        failed.append([name, "%s: %s" % (type(e).__name__, e)])
        log("%s failed: %s: %s" % (name, type(e).__name__, e))
        return None


def tree_id(folder):
    """git's id of a folder of plain files, without folders in it."""
    rows = []
    for name in sorted(n for n in os.listdir(folder) if n != "__pycache__"):
        with open(os.path.join(folder, name), "rb") as f:
            data = f.read()
        rows.append(b"100644 %s\0" % name.encode() + hashlib.sha1(b"blob %d\0" % len(data) + data).digest())
    body = b"".join(rows)
    return hashlib.sha1(b"tree %d\0" % len(body) + body).hexdigest()


def holdings(ram):
    return {"lives": int(ram[g.LIVES]), "bombs": int(ram[g.BOMBS]), "points": g.points(ram)}


def parked():
    """Stays in the lower left corner: the invincible ship hurts some bosses by touching them."""
    while True:
        yield g.DOWN | g.LEFT


def unshot(machine, rec, player, shots=None):
    """The fight of a recording from the boss's approach, invincible and without a shot, or with shots for ``shots`` frames of the
    fight, or with "part" until the first part is gone: when it ends, how, and what the game gives for it."""
    machine.load(rec.start)
    moves, shooting, first, last = player, shots is not None, None, None
    for n in range(1, LONG + 1):
        machine.run(next(moves) & (~0 if shooting else ~g.GUNHED.fires()) | g.HOLD)
        ram = machine.work()
        if ram[g.PHASE] == 5 and first is None:
            first, last = n, holdings(ram)
            parts = int(ram[g.PARTS])
        if first is None:
            continue
        gone = int(ram[g.PARTS]) < parts
        shooting = shooting and not (gone if shots == "part" else n - first >= shots)
        if ram[g.PHASE] == 5 and not machine.watch.left:
            last["parts"] = int(ram[g.PARTS])
        if ram[g.PHASE] == 6 and "ends" not in last:
            last["ends"], last["left"] = n - first, bool(machine.watch.left)
        if ram[g.PHASE] == 0:
            now = holdings(ram)
            return {"rec": rec.id, "frames": last["ends"], "left": last["left"], "parts": last["parts"], "had": parts, **{k: now[k] - last[k] for k in now}}
    return {"rec": rec.id, "frames": None, "left": False, "parts": last["parts"], "had": parts}


def ship_lost(machine, rec, player, most=3000):
    """Area 1's boss with a ship to spare and no invincibility: what happens to the fight when a ship is lost."""
    machine.load(rec.start)
    while machine.work()[g.PHASE] != 5:
        machine.run(next(player) | g.HOLD)
    machine.poke(machine.save(), [(g.SHIELD, b"\0"), (g.LIVES, b"\5")])
    hit = ends = None  # both stay None when the boss is beaten first
    for n in range(1, most + 1):
        machine.run(next(player))
        ram = machine.work()
        if hit is None and ram[g.SHIP] != g.FLIES:
            hit = n
        if hit is not None and ram[g.PHASE] == 0:
            ends = n
            break
    return {"rec": rec.id, "hit": hit, "fight_ends": ends, "lives": int(machine.work()[g.LIVES])}


def leaving(store, games):
    """Step 1's facts, on the search games."""
    recs, _ = games.set("search")
    m = games.machine
    return {
        "unshot": [store.json("facts/unshot-%s" % r.id, lambda r=r: unshot(m, r, g.sweeper(0))) for r in recs],
        "briefly": [store.json("facts/briefly-%s" % r.id, lambda r=r: unshot(m, r, g.sweeper(0), BRIEFLY)) for r in recs],
        "stopped": [store.json("facts/stopped-%s" % r.id, lambda r=r: unshot(m, r, g.sweeper(0), "part")) for r in recs],
        "ship": store.json("facts/ship", lambda: next((s for s in (ship_lost(m, recs[0], g.wanderer(seed)) for seed in range(20)) if s["fight_ends"]), None)),
    }


def png(path, picture):
    h, w, _ = picture.shape
    raw = b"".join(b"\0" + row.tobytes() for row in picture)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def look(machine, rec, folder, every=300):
    """Frames of a fight, to look for a health bar. They go to figures/local/, which git ignores."""
    os.makedirs(folder, exist_ok=True)
    machine.load(rec.start)
    n = 0
    for i, mask in enumerate(rec.masks):
        machine.run(mask)
        if i % every == every - 1:
            png(os.path.join(folder, "%s-%05d.png" % (rec.id, i + 1)), machine.picture())
            n += 1
    return n


LATER = ("sweeper", 0), ("sweeper", 1)
LAST_AREA = 4
"""Two search games, played on to the end of Area 4."""


def later_games(games):
    return [games.game(player, seed, areas=LAST_AREA, most=200_000) for player, seed in LATER]


def areas(games):
    """The bosses of Areas 2 to 4 in those games, by name: recordings for the shared pipeline."""
    out = {}
    for got in later_games(games):
        for (area, foe), (rec, facts) in got.items():
            if (area, foe) in g.BOSSES and area > 1 and facts["result"] == "killed":
                out["area%d/%s" % (area, rec.id)] = rec
    return out


def halts(games):
    """For each fight up to Area 4 in the games played on: how long it took, and the frames from its end to the approach of the next. The first
    varies and the second doesn't when the screen stands still until the fight is over."""
    rows = {}
    for got in later_games(games):
        fights = [(foe, f) for foe, (_, f) in got.items()]
        for (foe, f), after in zip(fights, [f["approach"] for _, f in fights[1:]] + [None]):
            r = rows.setdefault(foe, {"area": foe[0], "foe": foe[1], "mini": foe in g.MINIS, "took": [], "to_next": [], "results": []})
            r["took"].append(f["end"] and f["end"] - f["fight"])
            r["to_next"].append(after and f["end"] and after - f["end"])
            r["results"].append(f["result"])
    return list(rows.values())


def minis(store, machine, games, proto, bars, parts, log=print):
    """The first mini-boss: the boss's readout on it, then a search of its own. And every fight up to Area 4 without a shot."""
    recs = [games.game(player, seed)[g.MINI][0] for seed, player, why in games.set("search")[1] if why == "used"]
    out = {"halts": halts(games), "alone": [], "readout": [], "search": None, "parts": None}
    for (area, foe), (rec, _) in later_games(games)[0].items():
        got = store.json("facts/alone-%d-%d" % (area, foe), lambda rec=rec: unshot(machine, rec, parked()))
        out["alone"].append({"area": area, "foe": foe, "mini": (area, foe) in g.MINIS, **got})
    if parts:
        for rec in recs:
            f = follow(store, machine, MINI, proto, rec, parts, "mini-first")[0]
            out["readout"].append({"rec": rec.id, "follows": follows(f, proto, bars), **slim(f)})
    out["parts"], out["search"] = store.json("mini-search", lambda: search(store, machine, MINI, proto, recs, 0, log, later=True))
    return out


NEW_CODE = {"gunhed.py": "settings, files, adapter and scripted players", "extras.py": "reported extras", "main.py": "entry point", "smoke.py": "smoke"}


def lines_of(name):
    with open(os.path.join(SRC, name), encoding="utf-8") as f:
        return sum(1 for s in f if s.strip() and not s.lstrip().startswith("#"))


def repeatable(outcome, added):
    """plan.md, "Is it repeatable?". ``added``: what the search needed beside settings and a scripted player."""
    if outcome == "not found":
        return "not shown"
    return "repeatable as it is" if outcome == "found" and not added else "repeatable with work"


ADDED = ("`Watch` and `GunhedMachine` in gunhed.py: an adapter that remembers whether a boss was killed or left, since no single byte says so once the area ends",)
SETTINGS = (
    ("Score, ships, stage, mode, buttons, reset", "in the harness"),
    ("Invincibility byte (a timer that must be refilled)", "in the harness; that it is a timer was found here"),
    ("Phase of a fight, parts left, leaving flag, which boss it is, ship hit", "found here"),
    ("Panels hidden from the picture test, number formats, frame rate", "found here, or from the console"),
)


def worked():
    """Minutes of work by kind, from src/worklog.tsv: each line lasts until the next, and waiting isn't work."""
    import datetime

    rows = []
    with open(os.path.join(SRC, "worklog.tsv"), encoding="utf-8") as f:
        for s in f:
            t, kind, what = s.rstrip("\n").split("\t")
            rows.append((datetime.datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ"), kind, what))
    out = {}
    for (a, kind, _), (b, _, _) in zip(rows, rows[1:]):
        if kind != "waiting":
            out[kind] = out.get(kind, 0) + (b - a).total_seconds() / 60
    return {**out, "all": sum(out.values())}


def seconds(frames):
    return "never" if frames is None else "%.0f" % (frames / g.GUNHED.fps)


def sections(r, proto, facts, logs, small, shown, to_readout_s):
    fps = g.GUNHED.fps
    out = [("Is it repeatable?", ["**%s**, by the rule in plan.md." % repeatable(r["outcome"], ADDED), "", "Added beside settings and players:", *["- %s" % a for a in ADDED], "", "The shared code is a copy of `src/bosshealth` at %s, unchanged (`check_shared`)." % SOURCE_COMMIT])]
    lines = report.table(["Work", "Minutes"], [[k, "%.0f" % v] for k, v in worked().items()])
    lines += ["", "The work was done by an AI agent: a person would take longer. From src/worklog.tsv, up to the last code change, with the smokes and the fixes after review and without the wait for a reviewer. The run then took %.0f minutes to the frozen readout." % (to_readout_s / 60), ""]
    lines += report.table(["Setting", "Where it came from"], SETTINGS) + [""] + report.table(["New file", "What it holds", "Lines"], [[n, w, lines_of(n)] for n, w in NEW_CODE.items()])
    out.append(("What this game cost", lines))
    rows = [[kind, seed, player, why] for kind, log in logs.items() for seed, player, why in log]
    out.append(("The games played", report.table(["Set", "Seed", "Player", "Result"], rows) + ["", "The savestates of the held-out changes are at %s of each fight." % " and ".join("%.2f" % a for a in proto.at), "", "A win is a game in which the player won, so the random player's wins are its better games: the shares over the held-out windows describe won and lost fights, not all random play."]))
    head = ["Game", "Seconds until it ends", "The boss", "Parts left of", "Lives gained", "Bombs gained", "Points gained"]

    def told(q):
        return [q["rec"], seconds(q["frames"]), "left" if q["left"] else "stayed" if q["frames"] is None else "ended without the leaving mark", "%d of %d" % (q["parts"], q["had"]), q.get("lives", ""), q.get("bombs", ""), q.get("points", "")]

    ship = facts and facts["ship"]
    lines = ["The steps that show this failed: see \"Outcome\"."] if not facts else ["Never shot, in the search games:", ""] + report.table(head, [told(q) for q in facts["unshot"]])
    if facts:
        lines += ["", "Shot at for the first %.0f s, then left alone:" % (BRIEFLY / fps), ""] + report.table(head, [told(q) for q in facts["briefly"]])
        lines += ["", "Shot until its first part was gone, then left alone:", ""] + report.table(head, [told(q) for q in facts["stopped"]])
        if ship:
            lines += ["", "**A lost ship ends the fight:** hit at frame %s of the fight, the game went back to a checkpoint %d frames later. A game without a known invincibility byte would need another way to stay alive." % (ship["hit"], ship["fight_ends"] - ship["hit"])]
        else:
            lines += ["", "No ship was lost in 20 tries, so what that does wasn't seen."]
    out.append(("How Area 1's boss leaves", lines + ["", "%s frames of its fight were written to figures/local/ to look for a health bar." % ("No" if shown is None else shown)]))
    if small:
        lines = ["Up to Area 4. A fight halts the scroll if its length varies between games while the time from its end to the next approach doesn't.", ""]
        lines += report.table(["Area", "Kind", "Seconds it took", "Frames from its end to the next", "Results"], [[h["area"], "mini-boss" if h["mini"] else "boss", ", ".join(map(seconds, h["took"])), ", ".join("-" if x is None else str(x) for x in h["to_next"]), ", ".join(h["results"])] for h in small["halts"]])
        lines += ["", "Each left alone for up to %d frames (%.0f s), the ship in a corner:" % (LONG, LONG / fps), ""] + report.table(["Area", "Kind", *head[1:]], [[q["area"], "mini-boss" if q["mini"] else "boss", *told(q)[1:]] for q in small["alone"]])
        if small["readout"]:
            lines += ["", "The boss's readout on the first mini-boss:", ""] + report.table([*report.FIGHT_HEAD, "Follows"], report.fight_rows(small["readout"], fps, ("follows",)))
        lines += ["", "A search of its own on the first mini-boss:", ""] + report.search_lines(small["search"]) + [""]
        lines += report.parts_lines(small["parts"], small["search"]) if small["parts"] else ["It left no number that passes."]
        out.append(("Mini-bosses that halt the scroll", lines))
    return out
