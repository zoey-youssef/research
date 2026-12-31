"""The entry point behind run.sh for the experiment in plan.md: the stored copies play Gunhed on the CPU, two processes, at most two hours of play. The same command goes on after a stop."""

# lib/gthrun bootstrap: before importing torch, gthrun or anything from src/
import os
import re
import subprocess
import sys

if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):  # unset or empty
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"  # gthrun.resume.CUBLAS_WORKSPACE
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
_SRC = os.path.dirname(os.path.realpath(__file__))
_LIB = os.path.normpath(os.path.join(_SRC, "..", "..", "..", "lib"))
sys.path[:0] = [_SRC, _LIB]

from gthrun import entry  # noqa: E402
from gthrun import results as RES  # noqa: E402

SCAFFOLD = False
REPO = os.path.dirname(_LIB)
EXPECTED_WALL_S = 130 * 60
FULL = "full"

_freeze = RES.pip_freeze
RES.pip_freeze = lambda python: [re.sub(r"file:\S*?([^/\\\s]+)[/\\]*(?=$|\s)", r"builds/\1", x) for x in _freeze(python)]  # without this machine's folders


def harness_commit():
    """The harness that lib/gthrl/check.sh built."""
    folder = os.environ.get("GTHRL_HARNESS_DIR") or os.path.join(REPO, "runs", "gthrl", "harness")
    git = lambda *a: subprocess.run(["git", "-C", folder, *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    return {"repo": "game-transformer-harness", "sha": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}


def logger(path):
    """Lines go to the file and to the terminal."""
    import time

    os.makedirs(os.path.dirname(path), exist_ok=True)

    def log(msg):
        line = "%s %s" % (time.strftime("%m-%d %H:%M:%S"), msg)
        with open(path, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        try:
            print(line, flush=True)
        except OSError:  # whoever read it has gone
            pass

    return log


def put_first(path, text):
    """Puts the outcome under results.md's title."""
    with open(path, encoding="utf-8") as f:
        title, rest = f.read().split("\n", 1)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("%s\n\n%s\n%s" % (title, text.replace("\n", "\n\n"), rest))


def metrics_of(out, the):
    """results.json's metrics: ships a minute of every set that played, and the differences with their ranges."""
    metrics = {"ships_per_min_teacher": RES.metric(out["teacher"]["ships_per_min"], "1/min", out["teacher"]["games"])}
    for c in the.COPIES:
        r = out["rows"][c.name]
        metrics["closed_again_%s" % c.name] = RES.metric(out["numbers"][c.name]["again"], "1", 1)
        if r is not None:
            for key, unit in (("ships_per_min", "1/min"), ("still", "1"), ("most_used", "1"), ("places", "1"), ("return", "1")):
                metrics["%s_%s" % (key, c.name)] = RES.metric(r[key], unit, r["games"])
            metrics["reached_mini_%s" % c.name] = RES.metric(r["reached_mini"], "games", r["games"])
    for name, key in (("diff_pair", "pair"), ("diff_gap", "gap"), ("diff_stop", "stop"), ("diff_alike", "alike"), ("diff_pair_unseen", "pair_unseen"), ("diff_gap_unseen", "gap_unseen"), ("diff_stop_unseen", "stop_unseen")):
        d = out["read"][key]
        if d is not None:
            metrics[name] = RES.metric(d["value"], "1/min", d["starts"], (d["low"], d["high"], 0.95))
    return metrics


def write(run, out, the, checks, seeds):
    """results.json and results.md, from what `plays.whole.run` found."""
    from plays import page

    told = page.top(out, the)
    sections = [("The sets", page.table(out, the)), ("On the starts the copies never saw", page.unseen(out, the)), ("What this doesn't show", page.NOT_SHOWN)]
    reproduce = [
        "With `--teacher <the state folder of Gunhed's teacher> --games <its 100 stored games> --game-token-run <runs/2026-12-30-game-token of that run> --copy-rate-run <runs/2026-12-30-copy-rate of that run> --data-dir <the harness's data folder> --rom-dir <the ROMs>`: none of it is in the repo. "
        "The play's clock ends at 120 minutes. No second run is planned (plan.md, \"Tolerances\")."
    ]
    notes = ["%.1f minutes of play on the clock; sets: %s." % (out["spent_s"] / 60, ", ".join("%s %d of %d" % (n, s["games"], out["games"]) for n, s in out["sets"].items()))]
    run.write(verdicts={}, metrics=metrics_of(out, the), seeds=seeds, device="cpu", checks=checks, expected_wall_s=EXPECTED_WALL_S, extra={"plays": out}, other_commits=[harness_commit()], sections=sections, reproduce_extra=reproduce, notes=notes)
    put_first(os.path.join(run.out_dir, "results.md"), told)
    here = [name for name in ("results.json", "results.md") for text in [open(os.path.join(run.out_dir, name), encoding="utf-8").read()] if os.path.expanduser("~") in text or REPO in text]  # noqa: SIM115
    if here:
        message = "%s name this machine's folders" % here
        if run.smoke:
            raise AssertionError(message)
        print("WARNING: %s, which CI refuses" % message, flush=True)
    print(told, flush=True)


def real(args):
    import time

    from boss import env, settings, teaching
    from copying import plan as recipe
    from copying import prepare
    from plays import page, plan, whole

    REHEARSAL = plan.Scale(games=2, limit_s=900.0, draws=200)
    exp = os.path.dirname(_SRC)
    if not entry.plan_fields(exp).get("approved", "").strip():
        raise SystemExit("the run may not begin: plan.md's `approved` is empty")
    prov = RES.provenance(exp)
    if prov[1]:
        raise SystemExit("the run may not begin: there are uncommitted changes: %s" % "; ".join(prov[3][:5]))
    for name in ("teacher", "games", "game_token_run", "copy_rate_run", "data_dir", "rom_dir"):
        if not os.path.isdir(getattr(args, name)):
            raise SystemExit("--%s: %s isn't a folder" % (name.replace("_", "-"), getattr(args, name)))
    runs = os.path.join(REPO, "runs", os.path.basename(exp))
    root = os.path.join(runs, "rehearsal" if args.rehearse else FULL)
    log = logger(os.path.join(root, "log.txt"))
    checks, run = entry.run_checks(type("Checks", (), {"src": _SRC, "smoke": False})), None
    if not args.rehearse:
        args.resume = os.path.exists(os.path.join(runs, "invocations.jsonl"))
        run = entry.Run(__file__, args)
    run_, mark, sha = plan.TEACHER
    found = teaching.whole(os.path.abspath(args.teacher), run_, mark)
    if found is None or found["sha256"] != sha:
        raise SystemExit("the teacher, %s at %s, isn't in %s, or is another file" % (run_, mark, args.teacher))
    spec = env.Spec.of(plan.GAME, settings.PROTOCOL, os.path.abspath(args.data_dir), os.path.abspath(args.rom_dir))
    last = [time.time()]

    def beat():
        if run is not None and time.time() - last[0] > 300:
            last[0] = time.time()
            run.invocations.beat()

    out = whole.run(
        spec=spec, stored_games=os.path.abspath(args.games), found=found, stored=plan.STORED, yardstick=plan.YARDSTICK, runs={plan.GAME_TOKEN: os.path.abspath(args.game_token_run), plan.COPY_RATE: os.path.abspath(args.copy_rate_run)},
        shape=recipe.FULL, scale=REHEARSAL if args.rehearse else plan.FULL, work=root, log=log, must=None if args.rehearse else (plan.TEACHER_SHIPS, plan.TEACHER_FRAMES), beat=beat,
    )
    if args.rehearse:
        print("\n".join([page.top(out, plan), "", *page.table(out, plan), "", "seconds a game: %s" % {n: round(r["seconds"], 1) for n, r in out["rows"].items() if r}]), flush=True)
        return 0
    write(run, out, plan, checks, list(prepare.seeds_of(recipe.FULL)))
    return 0


def smoke(args):
    from copying import plan as recipe
    from copying import prepare
    from plays import smoke as made_up

    run = entry.Run(__file__, args)
    checks = entry.run_checks(run)
    out, the = made_up.run(os.path.join(run.work, "plays"))
    write(run, out, the, checks, list(prepare.seeds_of(recipe.SMOKE)))
    print("the smoke passed", flush=True)


def main():
    p = entry.parser("Whether stored copies of Gunhed's teacher play as their copy numbers say (plan.md).")
    p.add_argument("--teacher", metavar="STATE", help="the state folder of the training that made Gunhed's teacher")
    p.add_argument("--games", metavar="FOLDER", help="the teacher's 100 stored Gunhed games")
    p.add_argument("--game-token-run", metavar="FOLDER", help="runs/2026-12-30-game-token of the run that stored its copies")
    p.add_argument("--copy-rate-run", metavar="FOLDER", help="runs/2026-12-30-copy-rate of the run that stored its copies")
    p.add_argument("--rehearse", action="store_true", help="2 games of each copy on the real game, some minutes: the load checks and the speed; writes only under runs/<id>/rehearsal/, no results")
    p.add_argument("--data-dir", help="the harness's data folder: the cores")
    p.add_argument("--rom-dir", help="the ROMs' folder")
    args = p.parse_args()
    if args.smoke:
        return smoke(args)
    missing = [n for n in ("teacher", "games", "game_token_run", "copy_rate_run", "data_dir", "rom_dir") if not getattr(args, n)]
    if missing:
        p.error("it needs %s" % ", ".join("--" + n.replace("_", "-") for n in missing))
    sys.exit(real(args))


if __name__ == "__main__":
    main()
