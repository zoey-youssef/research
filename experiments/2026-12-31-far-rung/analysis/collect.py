"""Gathers what reading.py and figures.py need out of the folders that the chain copied, which aren't in git: python3 analysis/collect.py <the chain's folder> <the stored fresh agents' copied state folder, of
2026-12-28-batsugun-alone> <a folder with each speed test's measured-<pair>.json> <the smoke's results.json> [<a folder with the control's and the stored agents' whole training logs, as new<seed>/curve.jsonl
and old<seed>/curve.jsonl: how far the control repeats the stored run is then counted iteration by iteration>]. With the experiment's own Python. Writes curves.json (every agent's training log, as the reading
takes it) and facts.json here. Only its output is needed afterwards."""

import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "src")
sys.path[:0] = [SRC, os.path.join(SRC, "checks"), os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "lib")]
sys.dont_write_bytecode = True
import check_longer  # noqa: E402
from boss import marks, progress, reference, settings, shared, start  # noqa: E402
from gthrun import results  # noqa: E402

KEEP = ("entropy", "entropy_move_shot", "entropy_bomb", "commonest_action", "lr", "explained_variance")
KINDS = {"taught": "taught", "untaught": "untaught", "fresh": "fresh", "again": "fresh"}
STORED = "stored"
"""The name, in curves.json, of the pair of the stored fresh agents."""


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def agent(folder, name, game=settings.GAME):
    """What the reading and the graphs take of one run's folder: its log's stretches, some of its lines, its drift, how it began."""
    feed = progress.read_jsonl(os.path.join(folder, "feed.jsonl"))
    opt = lambda f: os.path.join(folder, f)  # noqa: E731
    total = lambda r, k: sum(r["counted"].get(k + "_" + p, 0) for p in shared.PARTS)  # noqa: E731
    return {
        "number": marks.number(feed), "early": marks.number(feed, marks.EARLY), "stretches": shared.stretches(progress.of_game(feed, game), shared.FPS[game]),
        "lines": [{"frames": r["frames"], **{k: r[k] for k in KEEP}, "ships": total(r, "ships"), "played": total(r, "frames"), "games": r["games"]["games"], "return": r["games"]["return"], "score": r["games"].get("score"),
                   "reached": r["counted"].get("bosses_reached"), "kills": r["counted"].get("kills"), "bombs": r["counted"].get("bombs_used"), "points": r["counted"].get("points"),
                   **{"%s_%s" % (k, p): r["counted"].get("%s_%s" % (k, p), 0) for k in ("ships", "frames") for p in ("before", "at")}} for r in feed if r["frames"] <= settings.FULL.ends_at + settings.PER],
        "drift": progress.read_jsonl(opt("drift.jsonl")) if os.path.exists(opt("drift.jsonl")) else [], "began": read(opt("started.json")) if os.path.exists(opt("started.json")) else None,
        "resumes": progress.read_jsonl(opt("resumes.jsonl")) if os.path.exists(opt("resumes.jsonl")) else [],
    }


def same_until(new, old):
    """The last iteration up to which the control's log rows ``new`` equal the stored run's ``old`` in every field but the clock's, counted from the first; 0 when the first differs."""
    was, n = {r["iteration"]: r for r in old}, 0
    for row in sorted(new, key=lambda r: r["iteration"]):
        cut = lambda r: {k: v for k, v in r.items() if k not in (*reference.CLOCK, "sps_recent")}  # noqa: E731
        if row["iteration"] != n + 1 or row["iteration"] not in was or reference.differ(cut(was[row["iteration"]]), cut(row)):
            break
        n = row["iteration"]
    return n


def course(folder, stored):
    """{seed: {"same_until", "of": the control's iterations, "stored_stops": [the iterations at which the stored run was stopped and went on]}} from the whole logs in ``folder``."""
    out = {}
    for seed in (1, 2):
        new = progress.read_jsonl(os.path.join(folder, "new%d" % seed, "curve.jsonl"))
        old = []
        with open(os.path.join(folder, "old%d" % seed, "curve.jsonl"), encoding="utf-8") as f:  # the stored log is long: only as far as the control went
            for line in f:
                old.append(json.loads(line))
                if old[-1]["iteration"] > len(new):
                    break
        stops = [r["iteration"] for r in progress.read_jsonl(os.path.join(stored, "runs", "four-seed%d" % seed, "resumes.jsonl"))]
        out[str(seed)] = {"same_until": same_until(new, old), "of": len(new), "stored_stops": stops}
    return out


def machine(folder):
    """What the control's first agent wrote about the PC at its start, in the checkout that trained all pairs: the system, PyTorch, the card and its driver, the harness."""
    head = [r for r in progress.read_jsonl(os.path.join(folder, "new1", "times.jsonl")) if r.get("kind") == "header"][0]
    return {k: head[k] for k in ("system", "device", "torch", "gpu", "harness")}


def main(chain, stored, measured, smoke, courses=None):
    control = read(os.path.join(chain, "control", "control.json"))
    pairs = ["taught", "untaught", "fresh"] + ([] if control["counts"] else ["again"])
    curves, status = {}, {}
    for pair in pairs:
        about = settings.PAIRS[pair]
        status[pair] = read(os.path.join(chain, pair, "trained", "status.json"))
        assert status[pair]["stage"] == "done" and status[pair]["pair"] == pair, "%s isn't at its end" % pair
        for (_, seed), name in zip(about.runs, settings.SCALES["full-" + pair].names):
            got = agent(os.path.join(chain, pair, "trained", "runs", name), name)
            source = about.start_of(name)
            assert (got["began"]["source"], got["began"]["carry"]) == (source, about.carry) and (source is None or got["began"]["carried_differences"] == 0 and got["began"]["from"] == start.SOURCES[source].snapshot_id), "%s began otherwise: %s" % (name, got["began"])
            curves["%s seed %d" % (pair, seed)] = {"pair": pair, "kind": KINDS[pair], "seed": seed, "source": source, **got}
    for seed in (1, 2):  # always shown; whether they count is the control's word
        got = agent(os.path.join(stored, "runs", "four-seed%d" % seed), "four-seed%d" % seed)
        curves["%s seed %d" % (STORED, seed)] = {"pair": STORED, "kind": "fresh", "seed": seed, "source": None, **got}
    check_longer.same()  # stops at a changed setting or file
    ran = read(smoke)
    assert results.provenance(os.path.dirname(SRC))[2] == ran["inputs"], "the smoke was of other code"
    facts = {
        "control": control, "status": status, "speed": {p: read(os.path.join(measured, "measured-%s.json" % p))["arms"]["four"] for p in ("taught", "fresh")},
        "changed": check_longer.changed(settings, sys.modules["alone_settings"]), "inputs": ran["inputs"], "env": ran["env"], "commits": ran["commits"], "control_course": course(courses, stored) if courses else None, "pc": machine(courses) if courses else None,
    }
    for name, x in (("curves.json", curves), ("facts.json", facts)):
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
            json.dump(x, f, separators=(",", ":"), sort_keys=True)
            f.write("\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
