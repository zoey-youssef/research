"""The entry point behind run.sh for the experiment in plan.md. The search is bosshealth/, copied from the Gunbird experiment; what
is Gunhed's own is in gunhed.py, and what is only reported in extras.py. The frame comes from lib/gthrun (`gthrun.entry`): the options, the
checks in src/checks/, the invocations ledger, provenance, and results.json and results.md."""

# lib/gthrun bootstrap: before importing gthrun or anything from src/
import os
import shutil
import sys

_SRC = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_SRC, os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))]

import psutil  # noqa: E402

import extras  # noqa: E402
import gunhed  # noqa: E402
import smoke  # noqa: E402
from bosshealth import pipeline, report  # noqa: E402
from bosshealth.store import Limits, Store  # noqa: E402
from gthrun import entry, memguard  # noqa: E402
from gthrun import results as RES  # noqa: E402

SEEDS = [*range(5), *range(100, 108), *range(200, 208)]
DEVICE = "cpu"
EXPECTED_WALL_S = 3300
LIMITS = {"ram_gb": 4, "min_free_gb": 3, "start_free_gb": 4, "minutes": 220}
"""plan.md, "Budget"; the run stops and reports at `minutes`, twice its share of 110."""
UNITS = {"kills_sooner": "savestates", "falls_without_shots": "share", "falls_with_shots": "share", "wins_emptied": "fights", "losses_not_emptied": "fights", "leaving_counted": "fights", "pixel_rate_without_shots": "ratio", "pixel_losses_below": "fights", "pixel_longest_flat_s": "s"}


def metrics(r):
    """results.json's metrics, by plan.md's names. A measure with nothing to measure is left out, and named in the notes."""
    n = r["n"] or {}
    of = {"kills_sooner": n.get("states"), "falls_without_shots": n.get("windows"), "falls_with_shots": n.get("windows"), "wins_emptied": n.get("wins"), "losses_not_emptied": n.get("losses"), "leaving_counted": n.get("wins")}
    out = {k: RES.metric(v, UNITS[k], of[k]) for k, v in (r["measures"] or {}).items() if v is not None}
    p = r["picture"]
    if p and p["measures"]:
        won = sum(f["won"] for f in p["fights"])
        of = {"pixel_rate_without_shots": p["windows"], "pixel_losses_below": len(p["fights"]) - won, "pixel_longest_flat_s": won}
        out.update({k: RES.metric(v, UNITS[k], of[k]) for k, v in p["measures"].items() if v is not None})
    tried = sum(len(s["tried"]) for s in r["search"]["passes"])
    out["readout_parts"] = RES.metric(len(r["parts"]), "addresses", tried)
    return out


def full(run, store, log):
    """The whole experiment on the real game: (the pipeline's result, the protocol, results.md's sections of our own)."""
    machine = gunhed.machine(run.runs)
    games = gunhed.Games(store, machine)
    recs, _ = games.set("search")
    proto = gunhed.protocol(games.facts("search"))
    log("search fights: %s; changes at %s" % ([f["end"] - f["fight"] for f in games.facts("search")], proto.at))
    failed = []
    shown = extras.reported(failed, "frames to look at", lambda: extras.look(machine, recs[0], os.path.join(run.exp_dir, "figures", "local")), log, before=True)
    facts = extras.reported(failed, "how the boss leaves", lambda: extras.leaving(store, games), log, before=True)
    log("left alone: %s" % (facts and facts["unshot"]))
    later = extras.reported(failed, "later areas", lambda: extras.areas(games), log, before=True) or {}

    def noted(s):
        log(s)
        if s.startswith("readout:"):
            store.json("to-readout", lambda: run.invocations.total_s())

    r = pipeline.run(store, machine, gunhed.GUNHED, proto, gunhed.BARS, gunhed.data(games, later), noted)
    small = extras.reported(failed, "mini-bosses", lambda: extras.minis(store, machine, games, proto, gunhed.BARS, r["parts"], log), log)
    r["failed"] += failed
    logs = {"search": games.set("search")[1]}
    if r["parts"] or r["picture"]:
        logs.update({k: games.set(k)[1] for k in ("win", "loss")})
    r["games"] = logs  # with the replacements, which SEEDS can't name
    return r, proto, extras.sections(r, proto, facts, logs, small, shown, store.json("to-readout", None))


def main():
    args = entry.parser("Finds the health of Area 1's boss in Gunhed's memory and tests it (run.sh's header lists the modes).").parse_args()
    run = entry.Run(__file__, args)
    gunhed.FOLDER = run.runs
    folder = os.path.join(run.work, "store")
    if run.smoke or not args.resume:  # a smoke stops and resumes by itself
        shutil.rmtree(folder, ignore_errors=True)
    limits = Limits(run.work, **LIMITS, peak_bytes=lambda: memguard.peak_private_bytes(psutil.Process()), spent_s=run.invocations.total_s()) if not run.smoke else None
    checks = entry.run_checks(run)
    entry.seed_all(SEEDS[0])
    if run.smoke:
        r, other, game, proto, notes, own = smoke.run(folder, full, metrics, run)
        metrics(other)  # the not-found branch, whose numbers aren't kept
    else:
        game = gunhed.GUNHED
        r, proto, own = full(run, Store(folder, limits, run.invocations.beat), lambda s: print(s, flush=True))
        notes = ["Peak memory %.2f GB." % limits.peak_gb()]
    found = metrics(r)
    for k in [k for k in (r["measures"] or {}) if k not in found]:
        notes.append("%s has no value: there was nothing to measure." % k)
    if r["n"]:
        notes.append("%d held-out windows were dropped because the ship was hit. In the others without shots, %d parts left; that isn't counted as damage." % (r["n"]["dropped"], r["n"]["left_in_windows"]))
    shared = [s for s in report.sections(r, game, proto) if s[0] != "What agents leave"]
    res = run.write(
        verdicts={}, metrics=found, seeds=SEEDS, device=DEVICE, checks=checks, expected_wall_s=EXPECTED_WALL_S, notes=notes,
        sections=[shared[0], *own, *shared[1:]], reproduce_extra=["With `UV_OFFLINE=1` it fails rather than download a package that isn't cached. The inputs' places are in src/gunhed.py (`PATHS`)."],
        extra={"outcome": r["outcome"], "repeatable": extras.repeatable(r["outcome"], extras.ADDED), "readout": r["parts"], "games": r.get("games")},
        other_commits=[] if gunhed.missing() else [{"repo": "game-transformer-harness", "sha": gunhed.HARNESS_COMMIT, "dirty": False}],
    )  # fmt: skip
    print("%s: %s; results in %s (%.1f s over %d invocation(s))" % (run.id, r["outcome"], run.out_dir, res["wall_clock_s"], len(res["invocations"])))


if __name__ == "__main__":
    main()
