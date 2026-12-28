"""The entry point behind run.sh for the experiment in plan.md: `--stage look` (the checks on the real game, on the Mac: what is reproduced), `measure` (the speed test) and `train` on
TheaterPC (`boss.stage`). The smoke does the last two on a made-up game. From 2026-12-24-long-run."""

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
EXPECTED_WALL_S = 3 * 60  # of `look`, which is what is reproduced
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


REPRODUCE = ["Only the checks on the real game are reproduced: `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs>`. On TheaterPC, with the arguments that `src/main.py` lists: `--stage measure --every <4 or 2>`, then `--stage train --every <4 or 2> --exploratory --gates-clear`."]


def write_look(run, found, checks):
    """The results of `look`."""
    control, paid = found["control"], found["points"].values()
    metrics = {
        "control_differences": RES.metric(control["differences"], "values", control["games"]), "points_term_differences": RES.metric(sum(x["different"] for x in paid), "steps", sum(x["steps"] for x in paid)),
        **{"%s_ships_given_a_level" % arm: RES.metric(sum(x["given"][1:]) / max(1, x["ships"]), "share", x["ships"]) for arm, x in found["levels"].items()},
        "test_games_levels_written": RES.metric(sum(x["writes"] for x in found["tests"].values()), "writes", sum(x["new"] for x in found["tests"].values())),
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
    from boss import stage

    exp_dir = os.path.dirname(_SRC)
    os.makedirs(RUNS, exist_ok=True)
    if args.stage == "measure":
        sys.exit(stage.measure(args, exp_dir, RUNS, harness_commit(), began))
    stage.refuse(args, exp_dir, RUNS, harness_commit())
    run = entry.Run(__file__, args)
    d = stage.context_dict(args, stage.state_of(run.work), "full-%d" % args.every)
    if not os.path.exists(os.path.join(d["state"], "checks.json")):  # once: a restart goes on with the training
        checks = run_checks(run)
        os.makedirs(d["state"], exist_ok=True)
        RES.save_json(os.path.join(d["state"], "checks.json"), checks)
    code = stage.schedule(d, run.invocations.beat)[2]
    run.invocations.end()
    sys.exit(code)


def main():
    began = time.time()
    p = entry.parser("Three changes to the colour agents' training, two agents each (run.sh's header lists the modes).")
    p.add_argument("--stage", choices=["look", "measure", "train", "games"], default="look", help="look: the checks on the real game (the Mac); measure: the speed test, and train: the runs (TheaterPC); games: the test games of the snapshots in --trained (the Mac)")
    p.add_argument("--every", type=int, choices=(4, 2), help="frames per decision, as Zoey picked (measure, train, games)")
    p.add_argument("--trained", help="the copied state folder of the training (games)")
    p.add_argument("--controls", help="the copied state folder of the colour runs, which are only read (games)")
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
    needs = ("data_dir", "rom_dir") + (() if args.stage == "look" else ("every", "controls") if args.stage == "games" else ("every", "device", "ram_cap_gb"))
    missing = [n for n in needs if not args.smoke and getattr(args, n) is None]
    if missing:
        p.error("--stage %s needs %s" % (args.stage, ", ".join("--" + n.replace("_", "-") for n in missing)))
    if not args.smoke and args.stage == "games":
        from boss import context, games

        state, prov = os.path.join(RUNS, "games-%d" % args.every), RES.provenance(os.path.dirname(_SRC))
        if prov[1]:
            sys.exit("the test games may not begin: there are uncommitted changes: %s" % "; ".join(prov[3][:5]))
        sys.exit(games.main(args, state, prov[2], context.logger(os.path.join(state, "log.txt"))))
    if not args.smoke and args.stage != "look":
        if args.stage == "train" and not args.exploratory:
            p.error("--stage train needs --exploratory: it isn't reproduced (plan.md, \"Tolerances\")")
        training(args, began)
        return
    run = entry.Run(__file__, args)
    checks = run_checks(run)
    entry.seed_all(SEEDS[0])
    from boss import env, look, settings

    if run.smoke:
        from boss import smoke as boss_smoke

        boss_smoke.run(run)
        found = boss_smoke.LOOKED
    else:
        found = look.run(env.Spec.of("gunbird", settings.PROTOCOL, os.path.abspath(args.data_dir), os.path.abspath(args.rom_dir)))
    write_look(run, found, checks)
    sys.exit(0 if found["passed"] else settings.LOOK_EXIT)


if __name__ == "__main__":
    main()
