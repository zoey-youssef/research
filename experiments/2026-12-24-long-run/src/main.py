"""The entry point behind run.sh for the experiment in plan.md: `--stage before` (what is reproduced), `first`, `shake`, `train`, `along` (while it trains) and `grade`, in this
order (`boss.stage`). The smoke does all of it on a made-up game. From 2026-12-24-boss-longer."""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import argparse
import json
import os
import re
import subprocess
import sys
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
SEEDS = [0]  # the games' own seeds are in boss.games
DEVICE = "cpu"
EXPECTED_WALL_S = 13 * 60  # of `before`, which is what is reproduced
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


REPRODUCE = ["Only the starting agents' 600 games are reproduced: `./run.sh --stage before`. The rest, with the arguments that `src/main.py` lists: `--stage first` on the Mac, `--stage shake` and `--stage train --exploratory --gates-clear` on TheaterPC, `--stage along` on the Mac while it trains, and `--stage grade --exploratory` there at the end."]


def write_before(run, reach, checks):
    """The results of `before`: how often the starting agents reach the last form."""
    from boss import report as R

    res = run.write(verdicts={}, metrics=R.metrics({"start": reach}, RES.metric), seeds=SEEDS, device=DEVICE, checks=checks, expected_wall_s=EXPECTED_WALL_S, sections=[("The starting agents", R.start_table(reach))], extra={"before": {n: R.G.reached(g) for n, g in reach.items()}}, other_commits=[harness_commit()], reproduce_extra=REPRODUCE)
    put_first(os.path.join(run.out_dir, "results.md"), ["The starting agents have played, and nothing has trained yet."])
    tell_paths(run, ("results.json", "results.md"))
    print("%s: %s; results in %s (%.1f s)" % (run.id, {n: R.G.reached(g)[0] for n, g in reach.items()}, run.out_dir, res["wall_clock_s"]))


def write_training(run, ctx, of, reach, checks):
    """The whole experiment's results. ``ctx``: over the Mac's games; ``of``: over the training's copied state folder; ``reach``: the starting agents' games."""
    from boss import report as R

    found = R.gather(ctx, of)
    res = run.write(
        verdicts={}, metrics=R.metrics({"start": reach, **found}, RES.metric), seeds=sorted(of.runs.values()), device=DEVICE, checks=checks, expected_wall_s=EXPECTED_WALL_S,
        sections=R.sections(found), extra=R.extra(found), other_commits=[harness_commit()], reproduce_extra=REPRODUCE,
    )
    put_first(os.path.join(run.out_dir, "results.md"), R.opening(found))
    tell_paths(run, ("results.json", "results.md"))
    print("%s: results in %s (%.1f s)" % (run.id, run.out_dir, res["wall_clock_s"]))
    return found


def harness_dir():
    return os.environ.get("GTHRL_HARNESS_DIR") or os.path.join(REPO, "runs", "gthrl", "harness")


def harness_commit():
    """The harness that lib/gthrl/check.sh built."""
    git = lambda *a: subprocess.run(["git", "-C", harness_dir(), *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    return {"repo": "game-transformer-harness", "sha": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}


def training(args):
    """`--stage shake` and `--stage train`, on TheaterPC."""
    from boss import settings, stage

    exp_dir = os.path.dirname(_SRC)
    os.makedirs(RUNS, exist_ok=True)
    if args.stage == "shake":
        if stage.run_main("--checks", os.path.join(RUNS, "shake-checks.json")):
            sys.exit("the correctness checks failed")
        sys.exit(stage.shake(args, exp_dir, RUNS, harness_commit()))
    stage.refuse(args, exp_dir, RUNS, harness_commit())
    run = entry.Run(__file__, args)
    d = stage.context_dict(args, stage.state_of(run.work), "full", settings.BUDGET_MIN)
    if not os.path.exists(os.path.join(d["state"], "checks.json")):  # once: a restart goes on with the training
        checks = run_checks(run)
        os.makedirs(d["state"], exist_ok=True)
        RES.save_json(os.path.join(d["state"], "checks.json"), checks)
    code = stage.schedule(d, run.invocations.beat)[2]
    run.invocations.end()
    sys.exit(code)


def before(args, run, checks):
    """`--stage before`, on the Mac."""
    from boss import stage

    code, reach = stage.before(args, os.path.dirname(_SRC), RUNS, harness_commit())
    if code:
        run.invocations.end()
        sys.exit(code)
    checks.append("- in the run: the starting agents reached the last form in as many of the 300 games as when it was first measured")
    write_before(run, reach, checks)


def grade(args):
    """`--stage grade`, on the Mac: what is still missing is measured, and the whole experiment's results are written."""
    from boss import context, games, settings, stage

    exp_dir = os.path.dirname(_SRC)
    code = stage.along(args, exp_dir, RUNS, harness_commit())
    if code:
        sys.exit(code)
    run = entry.Run(__file__, args)
    checks = run_checks(run)
    ctx = context.Context(stage.context_dict(args, os.path.join(RUNS, stage.GAMES), "full", 0))
    of = context.Context({**ctx.d, "state": os.path.abspath(args.trained)})
    reach = {p.name: games.played(ctx, p, games.REACH) for p in (games.starting(ctx, a) for a in settings.AGENTS)}
    write_training(run, ctx, of, reach, checks)


def main():
    p = entry.parser("Two agents trained for 200M steps side by side (run.sh's header lists the modes).")
    p.add_argument("--stage", choices=["before", "first", "shake", "train", "along", "grade"], default="before", help="before: the starting agents' 600 games, and first: all their games and probes (the Mac); shake: the shake-down, and train: the runs (TheaterPC); along: every stage that was copied so far, while it trains, and grade: the results (the Mac)")
    p.add_argument("--device", choices=("cpu", "cuda", "mps"), help="where it trains (shake, train)")
    p.add_argument("--data-dir", help="the harness's data folder: the cores")
    p.add_argument("--rom-dir", help="the ROMs' folder")
    p.add_argument("--agents", help="the gamma run's runs, with <agent>/checkpoint.pt")
    p.add_argument("--form", help="the picture of the boss's last form, a .npy outside the repo (the Mac's stages)")
    p.add_argument("--starts", help="the start points' folder, outside the repo: they hold the game's memory")
    p.add_argument("--held", help="the same of the three wins that no practice starts from (the Mac's stages)")
    p.add_argument("--trained", help="the copy of the training's state folder: its snapshots, feeds and probe.npy (along, grade)")
    p.add_argument("--until", type=int, help="train on to so many steps of the policy's training, past the planned end (train)")
    p.add_argument("--ram-cap-gb", type=float, help="the most private memory all processes may take (shake, train; 24 on TheaterPC)")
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
    always = ("data_dir", "rom_dir", "starts", "agents")
    pc, mac = ("device", *always, "ram_cap_gb"), (*always, "form", "held")
    needs = {"before": mac, "first": mac, "shake": pc, "train": pc, "along": (*mac, "trained"), "grade": (*mac, "trained")}
    missing = [n for n in needs[args.stage] if not args.smoke and getattr(args, n) is None]
    if missing:
        p.error("--stage %s needs %s" % (args.stage, ", ".join("--" + n.replace("_", "-") for n in missing)))
    if not args.smoke and args.stage != "before":
        if args.stage in ("first", "along"):
            from boss import stage

            sys.exit(getattr(stage, args.stage)(args, os.path.dirname(_SRC), RUNS, harness_commit()))
        if args.stage in ("train", "grade") and not args.exploratory:
            p.error("--stage %s needs --exploratory: it isn't reproduced (plan.md, \"Tolerances\")" % args.stage)
        {"grade": grade}.get(args.stage, training)(args)
        return
    run = entry.Run(__file__, args)
    checks = run_checks(run)
    entry.seed_all(SEEDS[0])
    if run.smoke:
        from boss import smoke as boss_smoke

        boss_smoke.run(run, checks, write_before, write_training)
        return
    before(args, run, checks)


if __name__ == "__main__":
    main()
