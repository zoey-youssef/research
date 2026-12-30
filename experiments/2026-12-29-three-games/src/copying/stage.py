"""`--stage copy` (run.sh): the teachers play, then the copies train, then the marks are read. The Mac's GPU slot must be held (docs of the supervisor's ledger)."""

from __future__ import annotations

import json
import os
import time

import torch
from gthrun import memguard

from boss import env, progress, settings

from . import plan, smoke, teachers, train

MPS_GB = 5.0
"""The most of the Mac's graphics memory that may be taken: over it an allocation fails."""


def pairs(items, what):
    """{game: folder} of "game=folder" arguments, one for every game of the plan."""
    out = dict(x.split("=", 1) for x in items or [])
    if set(out) != set(plan.GAMES) or not all(os.path.isdir(p) for p in out.values()):
        raise SystemExit("%s: one game=folder for each of %s, and the folders must be there" % (what, ", ".join(plan.GAMES)))
    return {g: os.path.abspath(p) for g, p in out.items()}


def told(out):
    """The reading in words."""
    lines = ["%s: joint %.3f, alone %.3f" % (g, out["joint"][g], out["single"][g]) for g in out["joint"]]
    lines += ["%s %s by %.3f" % (g, "misses" if x < 0 else "meets it only", abs(x)) for g, x in out["tight"].items()]
    return ["The copy test: %s, after %d updates." % (out["reading"], out["rounds"][-1]["updates"]), *lines]


def main(args, runs, provenance, logger):
    began = time.time()
    if args.copy_scale == "smoke":
        print(smoke.run(os.path.join(runs, "copying", "smoke"), args.device), flush=True)
        return 0
    states, stored = pairs(args.copy_teachers, "--copy-teachers"), pairs(args.copy_stored, "--copy-stored")
    scale, at = plan.SCALES[args.copy_scale], lambda *p: os.path.join(runs, "copying", *p)
    log = logger(at("log.txt"))
    if provenance[1] and args.copy_scale == "full":
        raise SystemExit("the copy test may not begin: there are uncommitted changes: %s" % "; ".join(provenance[3][:5]))
    if args.device == "mps":
        torch.mps.set_per_process_memory_fraction(MPS_GB * 1e9 / torch.mps.recommended_max_memory())
    protocol = settings.PROTOCOL
    specs = [env.Spec.of(g, protocol, os.path.abspath(args.data_dir), os.path.abspath(args.rom_dir)) for g in plan.GAMES]
    found = teachers.find(states)
    guard = memguard.MemoryGuard(memguard.caps(args.device, args.ram_cap_gb)["ram_cap_bytes"], log, args.device).start()
    try:
        folders = {g: at("games", g) for g in plan.GAMES}
        for s in specs:
            train.disk_ok(at())
            played = teachers.play_all(s, found[s.game], folders[s.game], scale.games, log)
            other = teachers.differences(played, stored[s.game])
            if other:
                raise SystemExit("%s: %d of %d games differ from the stored ones" % (s.game, other, len(played)))
            log("%s: all %d games as stored, %d decisions" % (s.game, len(played), sum(x["decisions"] for x in played.values())))
        out = train.run(specs, found, folders, lambda *p: at(args.copy_scale, *p), scale, torch.device(args.device), log=log, guard=guard, code=provenance[2], rounds=2 if args.copy_scale == "full" else 1)
        out = {**out, "commit": provenance[0], "inputs": provenance[2], "teachers": {g: x["sha256"] for g, x in found.items()}, "peak_private_gb": guard.overall_peak / 1e9, "peak_resident_gb": guard.overall_peak_rss / 1e9, "wall_s": time.time() - began}
        if args.device == "mps":
            out["mps_gb_at_end"] = torch.mps.driver_allocated_memory() / 1e9
        progress.write_json(at(args.copy_scale, "read.json"), out)
        for line in told(out) if args.copy_scale == "full" else [json.dumps({k: out[k] for k in ("peak_private_gb", "peak_resident_gb", "wall_s")})]:
            log(line)
    finally:
        guard.stop()
    return 0
