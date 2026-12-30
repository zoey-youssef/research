"""The entry point behind run.sh for the experiment in plan.md: `--stage look` (the checks on the three real games, on the Mac: what is reproduced), `copy` (the copy test on the Mac, `copying`),
`pause`, `measure` (the speed test) and `train` on TheaterPC (`boss.stage`), `games` and `read` afterwards. The smoke does them on made-up games. From 2026-12-29-two-games-let-go."""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import argparse
import json
import os
import re
import subprocess
import sys
import time
import types

if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):  # unset or empty
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"  # gthrun.resume.CUBLAS_WORKSPACE
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
_SRC = os.path.dirname(os.path.abspath(__file__))
_LIB = os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))
sys.path[:0] = [_SRC, _LIB]

from gthrun import entry  # noqa: E402
from gthrun import results as RES  # noqa: E402

SCAFFOLD = False
_freeze = RES.pip_freeze
RES.pip_freeze = lambda python: [no_folder(x) for x in _freeze(python)]
REPO = os.path.dirname(_LIB)
RUNS = os.path.join(REPO, "runs", os.path.basename(os.path.dirname(_SRC)))
SEEDS = [0]  # the games' own are in boss.look
DEVICE = "cpu"
EXPECTED_WALL_S = 5 * 60  # of `look`, which is what is reproduced
NO_CHECKS_WHY = "src/checks/ has some"


def no_folder(line):
    """A `pip freeze` line without this machine's folders: a package built from a folder keeps the folder's name only."""
    return re.sub(r"file:\S*?([^/\\\s]+)[/\\]*(?=$|\s)", r"builds/\1", line)


def local_paths(folder, names=("results.json", "results.md")):
    """The places in the results' files that name a folder of this machine, which the repo may not have."""
    out, here = [], [p for p in (os.path.expanduser("~"), REPO) if len(p) > 3]
    for name in names:
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            text = f.read().replace("\\\\", "/").replace("\\", "/")
        found = re.findall(r"(?:file:|(?<![\w.])/(?:Users|home|private)/|\b[A-Za-z]:/)[^\s\"')`]*", text) + [p for p in here if p.replace("\\", "/") in text]
        out += ["%s: %s" % (name, x) for x in found]
    return out


def tell_paths(run, names):
    """Fails a smoke, and warns after a full run: its numbers are worth more than the line that needs an edit."""
    found = local_paths(run.out_dir, names)
    if found and run.smoke:
        raise AssertionError("the results name this machine's folders: %s" % found[:5])
    if found:
        print("WARNING: the results name this machine's folders, which CI refuses: %s" % found[:5], flush=True)


def run_checks(run):
    """The checks, in a process of their own: the training's scheduler stays in this one, without torch."""
    out = os.path.join(run.work, "checks.json")
    if os.path.exists(out):
        os.remove(out)
    code = subprocess.run([sys.executable, "-I", "-B", "-u", "-X", "utf8", os.path.abspath(__file__), "--checks", out] + (["--smoke"] if run.smoke else [])).returncode
    if code or not os.path.exists(out):
        sys.exit("the correctness checks failed (exit code %d)" % code)
    with open(out, encoding="utf-8") as f:
        return json.load(f)


def put_first(path, paragraphs):
    """Puts paragraphs under results.md's title."""
    with open(path, encoding="utf-8") as f:
        title, rest = f.read().split("\n", 1)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("%s\n\n%s\n%s" % (title, "\n\n".join("**%s**" % p for p in paragraphs), rest))


REPRODUCE = ["Only the checks on the real game are reproduced: `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`. On TheaterPC, with the arguments that `src/main.py` lists: `--stage pause`, `--stage measure`, then `--stage train --exploratory --gates-clear`."]


def write_look(run, found, checks):
    """The results of `look`."""
    control, stored, played = found["control"], found["stored"], [x for arm in found["gunhed"].values() for x in arm.values()]
    add = lambda k: sum(x[k] for x in played)  # noqa: E731
    metrics = {
        "two_game_differences": RES.metric(found["two_games"]["differences"], "values", found["two_games"]["iterations"]), "untaught_differences": RES.metric(found["untaught"]["differences"], "values", found["untaught"]["iterations"]), "single_game_differences": RES.metric(control["differences"], "values", control["games"]), "pay_on_covered_ground": RES.metric(add("paid_there") + add("over"), "steps", add("covered")),
        "reward_differences": RES.metric(add("different") + stored["different"], "steps", add("steps") + stored["credits"]), "entry_differences": RES.metric(add("read_otherwise"), "reads", add("steps")),
    }
    res = run.write(verdicts={}, metrics=metrics, seeds=SEEDS, device=DEVICE, checks=checks, expected_wall_s=EXPECTED_WALL_S, extra={"look": found}, other_commits=[harness_commit()], reproduce_extra=REPRODUCE)
    put_first(os.path.join(run.out_dir, "results.md"), ["The checks on the real game pass, and nothing has trained yet." if found["passed"] else "The checks on the real game don't pass: %s." % "; ".join(found["why"])])
    tell_paths(run, ("results.json", "results.md"))
    print("%s: %s; results in %s (%.1f s)" % (run.id, "passed" if found["passed"] else found["why"], run.out_dir, res["wall_clock_s"]))


def harness_dir():
    return os.environ.get("GTHRL_HARNESS_DIR") or os.path.join(REPO, "runs", "gthrl", "harness")


def harness_commit():
    """The harness that lib/gthrl/check.sh built."""
    git = lambda *a: subprocess.run(["git", "-C", harness_dir(), *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    return {"repo": "game-transformer-harness", "sha": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}


def training(args, began):
    """`--stage measure` and `--stage train`, on TheaterPC."""
    from boss import progress, stage

    exp_dir = os.path.dirname(_SRC)
    os.makedirs(RUNS, exist_ok=True)
    if args.stage == "pause":
        sys.exit(stage.pause_check(args, exp_dir, RUNS))
    if args.stage == "memory":
        sys.exit(stage.memory(args, exp_dir, RUNS))
    if args.stage == "measure":
        sys.exit(stage.measure(args, exp_dir, RUNS, harness_commit(), began))
    files, live = stage.refuse(args, exp_dir, RUNS, harness_commit())
    run = entry.Run(__file__, args)
    d = stage.context_dict(args, stage.state_of(run.work), "full", files=files)
    if not os.path.exists(os.path.join(d["state"], "checks.json")):  # once: a restart goes on with the training
        checks = run_checks(run)
        os.makedirs(d["state"], exist_ok=True)
        RES.save_json(os.path.join(d["state"], "checks.json"), checks)
    d["work_s"] = stage.work_s(run.work, d["state"], began, args.spent_min)
    progress.append(os.path.join(d["state"], "live-pause-test.jsonl"), {"t": time.time(), "live_pause_test": live})  # at every start
    code = stage.schedule(d, run.invocations.beat)[2]
    run.invocations.end()
    sys.exit(code)


def main():
    began = min(time.time(), float(os.environ.get("RUN_BEGAN") or "inf"))  # run.sh's own start: its set-up counts too
    p = entry.parser("One network on Gunbird, Gunhed and Batsugun, taught by an agent of each game, two agents (run.sh's header lists the modes).")
    p.add_argument("--stage", choices=["look", "copy", "pause", "memory", "measure", "train", "games", "read"], default="look", help="look: the checks on the real game (the Mac); pause: whether the runs leave the card while the PC is used, before anything else there (TheaterPC); measure: the speed test, and train: the runs (TheaterPC); games: the test games of the last two networks in --trained; read: the plan's marks on them (the Mac)")
    p.add_argument("--copy-teachers", nargs="*", metavar="GAME=STATE", help="for each game the state folder of the training that made its teacher (copy)")
    p.add_argument("--copy-stored", nargs="*", metavar="GAME=FOLDER", help="for each game the teacher's stored test games, which the new ones must equal (copy)")
    p.add_argument("--copy-scale", choices=("full", "speed", "smoke"), default="full", help="speed: 60 updates at full size, for the time and the memory; smoke: made-up games, on --device (copy)")
    p.add_argument("--spent-min", type=float, metavar="MINUTES", help="what every other job of this experiment has taken on the PC, all earlier attempts included: chain/pc/submit.sh adds it up (train)")
    p.add_argument("--teach-gunbird", metavar="STATE", help="the state folder of the training that made Gunbird's teachers (measure)")
    p.add_argument("--teach-gunhed", metavar="STATE", help="the same for Gunhed's (measure)")
    p.add_argument("--teach-batsugun", metavar="STATE", help="the same for Batsugun's agents of 80M frames; 'none' if they don't teach by the plan's rule (measure)")
    p.add_argument("--teach-batsugun-else", metavar="STATE", help="the same for Batsugun's agents of 40M frames, if they teach by the plan's rule; else 'none' (measure)")
    p.add_argument("--trained", help="the copied state folder of the training (games, read)")
    p.add_argument("--stored", nargs="*", default=[], help="files of stored Gunbird games, to pay them again (look)")
    p.add_argument("--watcher", choices=("made-up", "live"), help="whose word on the PC's use: a made-up one's, or the PC's own (pause)")
    p.add_argument("--device", choices=("cpu", "cuda", "mps"), help="where it trains (measure, train)")
    p.add_argument("--data-dir", help="the harness's data folder: the cores")
    p.add_argument("--rom-dir", help="the ROMs' folder")
    p.add_argument("--ram-cap-gb", type=float, help="the most private memory all processes may take (measure, train; 24 on TheaterPC)")
    p.add_argument("--gates-clear", action="store_true", help="the supervisor has said that every gate before the runs is clear (train)")
    for hidden in ("--trainer", "--checks", "--device-check", "--scenario"):
        p.add_argument(hidden, help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.trainer:
        from boss import trainer

        sys.exit(trainer.main(args.trainer))
    if args.checks:
        with open(args.checks + ".part", "w", encoding="utf-8") as f:
            json.dump(entry.run_checks(types.SimpleNamespace(src=_SRC, smoke=args.smoke)), f)
        os.replace(args.checks + ".part", args.checks)
        return
    if args.device_check:
        from boss import device

        print("device check: %s" % device.run(args.device_check), flush=True)
        return
    if args.scenario:
        from boss import smoke as boss_smoke

        sys.exit(boss_smoke.scenario_process(args.scenario))
    needs = {"look": ("data_dir", "rom_dir"), "copy": ("device",) if args.copy_scale == "smoke" else ("data_dir", "rom_dir", "device", "ram_cap_gb", "copy_teachers", "copy_stored"), "pause": ("watcher", "device", "ram_cap_gb"), "games": ("data_dir", "rom_dir", "trained"), "read": ("trained",)}.get(args.stage, ("data_dir", "rom_dir", "device", "ram_cap_gb"))
    needs += ("teach_gunbird", "teach_gunhed", "teach_batsugun", "teach_batsugun_else") if args.stage in ("memory", "measure") else ()
    needs += ("spent_min",) if args.stage == "train" else ()
    missing = [n for n in needs if not args.smoke and getattr(args, n) is None]
    if missing:
        p.error("--stage %s needs %s" % (args.stage, ", ".join("--" + n.replace("_", "-") for n in missing)))
    if not args.smoke and args.stage == "games":
        from boss import context, games

        state, prov = os.path.join(RUNS, "games"), RES.provenance(os.path.dirname(_SRC))
        if prov[1]:
            sys.exit("the test games may not begin: there are uncommitted changes: %s" % "; ".join(prov[3][:5]))
        sys.exit(games.main(args, state, prov[2], context.logger(os.path.join(state, "log.txt"))))
    if not args.smoke and args.stage == "read":
        from boss import marks, progress

        found = marks.read_folders(os.path.join(RUNS, "games"), args.trained)
        progress.write_json(os.path.join(RUNS, "read.json"), {**found, "inputs": RES.provenance(os.path.dirname(_SRC))[2]})
        print("\n".join(marks.told(found)))
        return
    if not args.smoke and args.stage == "copy":
        from boss import context
        from copying import stage as copying

        run_checks(types.SimpleNamespace(work=RUNS, smoke=False))
        sys.exit(copying.main(args, RUNS, RES.provenance(os.path.dirname(_SRC)), context.logger))
    if not args.smoke and args.stage != "look":
        if args.stage == "train" and not args.exploratory:
            p.error("--stage train needs --exploratory: it isn't reproduced (plan.md, \"Tolerances\")")
        training(args, began)
        return
    run, before = entry.Run(__file__, args), RES.provenance(os.path.dirname(_SRC))
    checks = run_checks(run)
    entry.seed_all(SEEDS[0])
    from boss import env, look, settings, stage

    if run.smoke:
        from boss import smoke as boss_smoke

        boss_smoke.run(run)
        found = boss_smoke.LOOKED
    else:
        gunhed, gunbird, batsugun = (env.Spec.of(g, settings.PROTOCOL, os.path.abspath(args.data_dir), os.path.abspath(args.rom_dir)) for g in ("gunhed", "gunbird", "batsugunsp"))
        found = look.run(gunhed, gunbird, batsugun, stored=sorted(args.stored))
    if found["passed"]:
        stage.passed(RUNS, "smoke" if run.smoke else "look", before, RES.provenance(os.path.dirname(_SRC)))
    write_look(run, found, checks)
    sys.exit(0 if found["passed"] else settings.LOOK_EXIT)


if __name__ == "__main__":
    main()
