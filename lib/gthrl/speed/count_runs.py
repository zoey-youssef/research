"""How many runs to start side by side on this machine, by trying (README.md, "How many runs"):

    python -I -B -u -X utf8 lib/gthrl/speed/count_runs.py --cells stack-kick --cache D:/x/counts --margin 0.12 \\
        --take-turns --scale full --data-dir D:/research/gth/data --rom-dir D:/research/roms \\
        --networks D:/x/networks --at checkpoint --ram-cap-gb 26 --card-cap-gb 9

It measures a run of each cell alone, works out a first guess from what they need (`share`), and then tries
one more and one fewer until the total speed stops rising, a few minutes each with `profile_run`. The last line
printed is the answer (`count`), kept in the cache for the same key (`what`): the machine, the game, the core's
build, the networks, the code and every option that isn't a path. Needs an NVIDIA card, and a machine that does
nothing else. Torch-free.

Exit codes: 0 with an answer to rely on, 3 with one that isn't and wasn't kept (its "doubts" say why), 1
without one: the machine was busy before it began, or a trial failed for another reason than memory.

With several ``--cells`` the runs are of each in turn. It is advice: what is run is for the experiment's plan to
say. The number of runs changes none of them."""

from __future__ import annotations

import argparse
import glob
import hashlib
import importlib.metadata
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_LIB = os.path.dirname(os.path.dirname(_HERE))
if __name__ == "__main__":
    sys.path.insert(0, _LIB)

from gthrl.speed import profile_run, share  # noqa: E402

WORTH = 0.03
"""One more run must make the total this much faster: under that it is within what two measurements of the same
runs differ by, and fewer runs each finish sooner and leave memory free."""
IDLE = {"gpu_bytes": 1.5e9, "gpu_busy_share": 0.15, "cpu_share": 0.10}
"""What others may have in use: a desktop takes 0.8 GB and 5% of TheaterPC's card, and a few threads now and then."""
DOUBTFUL = 3
NOT_IN_KEY = {"cache", "again", "max_minutes", "out", "cases", "needs", "gpu_cap_gb", "stop_with", "phases", "device", "data_dir", "rom_dir", "testcore", "networks", "demos"}
"""The options that don't change the answer, and the paths, of which `what` takes the contents."""


def search(guess, top, speed):
    """The number of runs, from 1 to ``top``, where the total ``speed(n)`` (None: they don't fit) stops
    rising, looking outwards from ``guess``; 0 if not even one fits."""
    better = lambda more, fewer: more is not None and (fewer is None or more > fewer * (1 + WORTH))  # noqa: E731
    n = guess
    while n < top and speed(n) is not None and better(speed(n + 1), speed(n)):
        n += 1
    if n == guess:
        while n > 1 and not better(speed(n), speed(n - 1)):
            n -= 1
    return n if speed(n) is not None else 0


def digest(paths):
    h = hashlib.sha256()
    for p in paths:
        with open(p, "rb") as f:
            h.update(hashlib.sha256(f.read()).digest())
    return h.hexdigest()


def code_files():
    """Everything of ours that runs in a trial: this library (its kernels' source too), gthrun, the experiment and the harness."""
    harness = os.path.dirname(importlib.util.find_spec("gtharness").origin)
    folders = [os.path.join(_LIB, "gthrl"), _HERE, os.path.join(_LIB, "gthrun"), profile_run._SRC, harness]
    return [p for d in folders for p in sorted(glob.glob(os.path.join(glob.escape(d), "*"))) if p.endswith((".py", ".cu", ".so", ".pyd"))]


def what(a, has):
    """The answer's key: all that it was measured with. ``has``: `profile_run.machine`'s. An option of
    `profile_run` is in it unless `NOT_IN_KEY` names it, so that a new one is too."""
    if profile_run._SRC not in sys.path:
        sys.path.insert(0, profile_run._SRC)
    import games
    import settings

    if a.scale == "smoke":
        game, protocol, core, file = games.TESTCORE, games.SMOKE_PROTOCOL, a.testcore, None  # its file's text is in games.py
    else:
        from gtharness.env import GAMES_DIR, core_library

        from gthrl.envs import game_config

        game, protocol = games.GUNBIRD, games.PROTOCOL
        core, file = core_library(a.data_dir, game_config(game, GAMES_DIR).core), os.path.join(GAMES_DIR, game, "game.toml")
    has = dict(has)
    has["ram_gb"] = round(has.pop("ram_bytes") / share.GB)  # it differs by a little from boot to boot
    copied = sorted(p for c in set(a.cells) for p in glob.glob(os.path.join(glob.escape(a.networks), c + "-seed*", "*.pt"))) if a.networks else None
    return {
        "machine": has, "torch": importlib.metadata.version("torch"), "game": game, "game_file_sha256": file and digest([file]), "protocol": protocol, "core_sha256": digest([core]),
        "networks": [settings.network(c, "yes") for c in a.cells], "checkpoints_sha256": copied and digest(copied),
        "demos_sha256": digest(sorted(glob.glob(os.path.join(glob.escape(a.demos), "*.json")))) if a.demos else None,
        "code_sha256": digest(code_files()), "options": {k: v for k, v in vars(a).items() if k not in NOT_IN_KEY},
    }


def in_use():
    """What others have in use now, over three seconds: {"gpu_bytes", "gpu_busy_share", "cpu_threads",
    "ram_free_bytes"}. ``cpu_threads`` is None where this process may use only some of the machine's: there the
    rest are other people's, and busy ones among them don't tell."""
    from gthrun.memguard import machine_memory

    sampler = profile_run.Sampler(0.25, True)
    sampler.start()
    time.sleep(1.0)
    t = time.time()
    time.sleep(3.0)
    r = sampler.report(t, time.time())
    sampler.stop()
    gpu = r.get("gpu", {})
    whole = share.usable_cpus() >= r["cpu"]["logical_cores"]
    return {"gpu_bytes": gpu.get("memory_peak_bytes"), "gpu_busy_share": gpu.get("busy_share"), "cpu_threads": r["cpu"]["busy_cores_mean"] if whole else None, "ram_free_bytes": machine_memory()[1]}


def busy(used, a, has):
    """Why a machine with ``used`` in use by others can't be measured: a list, empty if it can."""
    out, cpus = [], has["usable_cpus"]
    if used["gpu_bytes"] is None or used["gpu_busy_share"] is None:
        out.append("nvidia-smi doesn't say what is in use on the GPU")
    else:
        if used["gpu_bytes"] > IDLE["gpu_bytes"]:
            out.append("%.1f GB of GPU memory are in use by others, over %.1f" % (used["gpu_bytes"] / share.GB, IDLE["gpu_bytes"] / share.GB))
        if used["gpu_busy_share"] > IDLE["gpu_busy_share"]:
            out.append("others keep the GPU %.0f%% busy, over %.0f%%" % (100 * used["gpu_busy_share"], 100 * IDLE["gpu_busy_share"]))
    if used["cpu_threads"] is not None and used["cpu_threads"] > max(1.0, IDLE["cpu_share"] * cpus):
        out.append("others keep %.1f of %g CPU threads busy, over %.1f" % (used["cpu_threads"], cpus, max(1.0, IDLE["cpu_share"] * cpus)))
    if used["ram_free_bytes"] < a.ram_cap_gb * share.GB:
        out.append("%.1f GB of RAM are free, under --ram-cap-gb %g" % (used["ram_free_bytes"] / share.GB, a.ram_cap_gb))
    return out


def outgrown(found, used, a):
    """Why a known answer's runs no longer fit beside ``used``, a list as `busy`'s. Their caps share out what was free
    when they were measured, so a little more in use by others is enough."""
    if used["gpu_bytes"] is None:
        return []  # `busy` says so
    try:
        with open(found["needs"], encoding="utf-8") as f:
            needs = json.load(f)
    except OSError:
        return ["%s is gone, so whether the runs still fit can't be told" % found["needs"]]
    free, cells = a.card_cap_gb * share.GB - used["gpu_bytes"], [x["cell"] for x in found["start"]]
    try:
        caps, _, _ = share.shares(needs, cells, gpu_free=free, ram_free=a.ram_cap_gb * share.GB, margin=a.margin)
    except share.DoesntFit as e:
        return ["%d runs no longer fit: %s" % (len(cells), e)]
    takes = sum((x["gpu_cap_gb"] * share.GB or needs["cells"][x["cell"]]["gpu_reserved_bytes"]) + needs["cells"][x["cell"]]["gpu_outside_bytes"] for x in found["start"])
    if takes <= free + 1e6:  # nvidia-smi counts in MiB
        return []
    return ["with these caps the runs may take %.2f GB of GPU memory and %.2f are free; they still fit with caps of %s GB" % (takes / share.GB, free / share.GB, ", ".join("%.2f" % ((x or 0) / share.GB) for x in caps))]


def others_during(r, has):
    """The CPU threads that others kept busy during a trial, or None where it can't be told (`in_use`)."""
    plain = r.get("plain") or {}
    if "cpu" not in plain or has["usable_cpus"] < plain["cpu"]["logical_cores"]:
        return None
    return max(0.0, plain["cpu"]["busy_cores_mean"] - sum(x["busy_cores"] for x in plain["processes"].values()))


def row(r, alone):
    """What a case's report says about its number of runs. ``alone``: {cell: steps/s of one run by itself};
    ``worth`` is the total in such runs, so that slow and fast cells count alike. The CPU threads are those of its
    own processes: in a container the machine's other users are busy too. ``gpu_caps_gb`` are the caps it
    ran with, 0 for none."""
    its = [i for x in r["runs"] for i in x.get("iterations") or []]
    sps, plain = [x.get("sps") for x in r["runs"]], r.get("plain") or {}
    part = lambda k: sum(i[k] for i in its) / sum(i["rollout_s"] + i["turn_wait_s"] + i["update_s"] for i in its) if its else None  # noqa: E731
    return {
        "runs": len(r["cells"]), "cells": r["cells"], "sps": sps, "sps_total": sum(sps) if r["fits"] else None, "worth": sum(s / alone[c] for s, c in zip(sps, r["cells"])) if r["fits"] else None,
        "out_of": r.get("limit"), "why_not": r.get("why_not"), "gpu_caps_gb": [(x or 0) / share.GB for x in r.get("gpu_caps_bytes") or []],
        "gpu_busy_share": plain.get("gpu", {}).get("busy_share"), "cpu_threads_busy": sum(x["busy_cores"] for x in plain["processes"].values()) if plain else None, "usable_cpus": r["usable_cpus"],
        "waiting_for_games_share": part("env_wait_s"), "waiting_for_turns_share": part("turn_wait_s"),
    }


def sentence(m):
    if m["sps_total"] is None:
        return "%d didn't fit (%s)" % (m["runs"], m["why_not"])
    share_of = lambda x: "-" if x is None else "%.0f%%" % (100 * x)  # noqa: E731
    return "%d made %.0f steps/s in all (GPU busy %s, %.1f of %g CPU threads busy, %s of the time waiting for games, %s for turns)" % (
        m["runs"], m["sps_total"], share_of(m["gpu_busy_share"]), m["cpu_threads_busy"], m["usable_cpus"], share_of(m["waiting_for_games_share"]), share_of(m["waiting_for_turns_share"]))


def limit_of(n, top, top_limit, measured):
    """What keeps more than ``n`` runs from being faster: the memory that has run out, or else whichever of
    the GPU and the CPU was the busier with them."""
    if n == top:
        return top_limit
    m = measured.get(n + 1) or measured[n]
    if m["sps_total"] is None:
        return m["out_of"]
    return "GPU" if (m["gpu_busy_share"] or 0.0) >= m["cpu_threads_busy"] / m["usable_cpus"] else "CPU"


class OutOfTime(Exception):
    pass


def count(a, key, has, profile, look):
    """The answer:

    - "runs", and "start": one {"cell", "gpu_cap_gb"} for each, as a trainer's job takes them (0: no cap).
      The number holds only with these caps;
    - "limit" and "why", "guess", "measured" (`row`), "margin", "needs" (the path of the needs.json);
    - "in_use": what others had in use before the first trial; "doubts": why it can't be relied on, or [];
    - "key".

    ``profile(name, cases, *more arguments)`` runs `profile_run` and returns ({case: report}, the needs, the path
    of the needs); ``look()`` is `in_use`."""
    began, doubts, used = time.monotonic(), [], look()
    if busy(used, a, has):
        raise SystemExit("the machine is busy, so nothing was measured: " + "; ".join(busy(used, a, has)))

    def trial(name, cases, *more):
        """Measures ``cases``, a failed one once more: only running out of memory says that runs don't fit."""
        failed = []
        for again in ("", "-again"):
            try:
                reports, needs, path = profile(name + again, cases, *more)
            except subprocess.CalledProcessError as e:  # the RAM guard's last resort too, which leaves no report
                failed = ["profile_run ended with exit code %d" % e.returncode]
                continue
            failed = ["%s: %s" % (k, r.get("stopped") or r.get("why_not") or "no speed") for k, r in reports.items() if r["fits"] is None or (r["fits"] and None in [x.get("sps") for x in r["runs"]])]
            if len(reports) == len(cases) and not failed:
                break
        else:
            raise SystemExit("a trial failed twice without reporting that memory ran out, so there is no answer: " + ("; ".join(failed) or "no report"))
        for k, r in reports.items():
            threads = others_during(r, has)
            if threads is not None and threads > max(1.0, IDLE["cpu_share"] * has["usable_cpus"]):
                doubts.append("others kept %.1f CPU threads busy during %s" % (threads, k))
        doubts.extend("after %s: %s" % (name, x) for x in busy(look(), a, has))
        return reports, needs, path

    cells = list(dict.fromkeys(a.cells))
    reports, needs, path = trial("alone", cells, "--gpu-cap-gb", "0")
    for cell in cells:
        if cell not in needs["cells"]:
            raise SystemExit("one %s doesn't fit: %s" % (cell, reports[cell].get("why_not")))
    alone = {c: needs["cells"][c]["sps_alone"] for c in cells}
    machine = {"gpu_free": a.card_cap_gb * share.GB - used["gpu_bytes"], "ram_free": a.ram_cap_gb * share.GB, "margin": a.margin}
    top, top_limit = share.most(needs, *a.cells, **machine)
    if not top:
        raise SystemExit("not even one run fits: %s, with %.1f GB of GPU memory in use by others" % (top_limit, used["gpu_bytes"] / share.GB))
    measured = {}
    if reports[a.cells[0]]["fits"]:  # else one takes too much without a cap, and is tried with one
        measured[1] = row(reports[a.cells[0]], alone)
    fed = share.cpu_feeds(needs, a.cells, has["usable_cpus"])
    guess = max(1, min(top, fed))
    print("guess: %d runs; at most %d fit (%s) and the CPU feeds %d at full speed; each trial takes some minutes" % (guess, top, top_limit, fed), flush=True)

    def speed(n):
        if n not in measured:
            if a.max_minutes is not None and time.monotonic() - began >= 60 * a.max_minutes:
                raise OutOfTime
            reports, _, _ = trial("%d" % n, ["+".join(share.mix(a.cells, n))], "--needs", path, "--margin", str(a.margin))
            (r,) = reports.values()
            measured[n] = row(r, alone)
            print(sentence(measured[n]), flush=True)
        return measured[n]["worth"]

    try:
        n = search(guess, top, speed)
    except OutOfTime:
        n = max((k for k, m in measured.items() if m["worth"] is not None), key=lambda k: measured[k]["worth"], default=0)
        doubts.append("unfinished: --max-minutes %g had passed, so this is the best of those tried" % a.max_minutes)
        if not n:
            raise SystemExit("--max-minutes %g had passed before any number of runs was found to fit" % a.max_minutes) from None
    if not n:
        raise SystemExit("none of the numbers tried fits: " + "; ".join(sentence(m) for m in measured.values()))
    limit = limit_of(n, top, top_limit, measured)
    return {
        "runs": n, "start": [{"cell": c, "gpu_cap_gb": x} for c, x in zip(measured[n]["cells"], measured[n]["gpu_caps_gb"])],
        "limit": limit, "why": "; ".join(sentence(measured[k]) for k in sorted(measured)) + ". %s is the limit." % limit,
        "guess": {"runs": guess, "memory_fits": top, "memory_limit": top_limit, "cpu_feeds": fed}, "measured": [measured[k] for k in sorted(measured)],
        "margin": a.margin, "needs": path, "in_use": used, "doubts": list(dict.fromkeys(doubts)), "key": key,
    }


def check_caps(a, has):
    """Windows spills what a card can't hold into RAM instead of failing, so too high a limit would look as if it fit."""
    if a.card_cap_gb * share.GB > has["gpu_bytes"]:
        raise SystemExit("--card-cap-gb %g is more than the card's %.1f GB" % (a.card_cap_gb, has["gpu_bytes"] / share.GB))
    if a.ram_cap_gb * share.GB > has["ram_bytes"]:
        raise SystemExit("--ram-cap-gb %g is more than the %.1f GB there are" % (a.ram_cap_gb, has["ram_bytes"] / share.GB))


def parse(argv):
    p = argparse.ArgumentParser(description="How many runs to start side by side on this machine (the module's docstring). The options it doesn't name are `profile_run`'s.")
    p.add_argument("--cells", nargs="+", required=True)
    p.add_argument("--cache", required=True, help="a folder for the answers and what they were measured from")
    p.add_argument("--margin", type=float, required=True)
    p.add_argument("--again", action="store_true", help="measure even if the answer is known")
    p.add_argument("--max-minutes", type=float, help="start no other trial after this long, and answer with the best so far, which isn't kept")
    a, rest = p.parse_known_args(argv)
    for mine in ("--out", "--cases", "--device", "--phases", "--needs", "--gpu-cap-gb", "--update-share", "--stop-with"):
        if any(x.split("=")[0] == mine for x in rest):
            p.error("%s isn't for this command" % mine)
    rest = ["--device", "cuda", "--phases", "plain", *rest]
    for k, v in vars(profile_run.parse([*rest, "--out", "-", "--cases", *a.cells, "--gpu-cap-gb", "0"])).items():
        if not hasattr(a, k):
            setattr(a, k, v)
    return a, rest


def run_profile(rest, out, cases, *more):
    """`profile_run` in a process that ends with this one: ({case: report}, the needs, the path of the needs)."""
    subprocess.run([sys.executable, "-I", "-B", "-u", "-X", "utf8", os.path.join(_HERE, "profile_run.py"), *rest, *more, "--stop-with", str(os.getpid()), "--out", out, "--cases", *cases], check=True)
    reports = {}
    for path in glob.glob(os.path.join(glob.escape(out), "*", "report.json")):
        with open(path, encoding="utf-8") as f:
            reports[os.path.basename(os.path.dirname(path))] = json.load(f)
    needs = os.path.join(out, "needs.json")
    with open(needs, encoding="utf-8") as f:
        return reports, json.load(f), needs


def main(argv):
    a, rest = parse(argv)
    from gthrun.jsonio import save_json

    has = profile_run.machine(True)
    check_caps(a, has)
    key = json.loads(json.dumps(what(a, has)))
    folder = os.path.join(os.path.abspath(a.cache), hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()[:16])
    answer = os.path.join(folder, "runs.json")
    if os.path.exists(answer) and not a.again:
        with open(answer, encoding="utf-8") as f:
            found = json.load(f)
        print("known since %s (%s), measured with:" % (time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(answer))), answer))
        for k, v in found["key"].items():
            print("  %s: %s" % (k, json.dumps(v)))
        used = in_use()
        found["doubts"] = ["now: " + x for x in busy(used, a, has) + outgrown(found, used, a)]  # it holds for an idle machine
        print(json.dumps(found))
        return DOUBTFUL if found["doubts"] else 0
    os.makedirs(folder, exist_ok=True)
    work = tempfile.mkdtemp(prefix=time.strftime("%Y%m%dT%H%M%S-"), dir=folder)
    found = count(a, key, has, lambda name, cases, *more: run_profile(rest, os.path.join(work, name), cases, *more), in_use)
    if not found["doubts"]:
        save_json(answer, found)
    print(json.dumps(found))
    return DOUBTFUL if found["doubts"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
