"""The entry point behind run.sh for the experiment in plan.md: stored pictures go through the stored networks on the CPU, two processes at most, and two measures say whether their games share units. The same
command goes on after a stop."""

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
EXPECTED_WALL_S = 60 * 60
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


def metrics_of(out):
    """results.json's metrics: the instrument test's numbers, and for each network the index and the carried share of every pair."""
    metrics = {}
    for r, t in out["instrument"].items():
        key = r.replace(" ", "_")
        nothing = [v for v in t["nothing"].values() if v is not None]
        halves = [x for gs in t["surely"].values() for v in gs.values() for x in v if x is not None]
        if nothing:
            metrics["instrument_nothing_shared_max_%s" % key] = RES.metric(max(nothing), "1", len(nothing))
        if halves:
            metrics["instrument_halves_min_%s" % key] = RES.metric(min(halves), "1", len(halves))
        metrics["instrument_passed_%s" % key] = RES.metric(float(t["passed"]), "1", 1)
    for name, n in out.get("networks", {}).items():
        for p, x in n["switching"][out["read_with"]].items():
            if x["index"] is not None:
                metrics["index_%s_%s" % (name, p.replace(" ", "_"))] = RES.metric(x["index"], "1", out["passes"][p.split(" to ")[1]]["kept"])
        for p, x in n["across"]["pairs"].items():
            metrics["carried_share_%s_%s" % (name, p.replace(" ", "_"))] = RES.metric(x["share"], "1", 1)
    return metrics


def write(run, out, checks):
    """results.json and results.md, from what `units.whole.run` found."""
    from units import page, plan

    told = page.top(out)
    sections = [("The instrument test", page.instrument_rows(out)), ("The made-up network at known shares", page.curve_rows(out))]
    if "networks" in out:
        sections += [("Switching off, ranking by %s" % out["read_with"], page.switching_rows(out)), ("Reading across", page.across_rows(out)), ("Beside", page.beside_rows(out))]
    sections.append(("What this doesn't show", page.NOT_SHOWN))
    reproduce = [
        "With `--teachers GAME=STATE ... --games <the teachers' stored games, a folder a game> --three-games STATE --pull-kept STATE --untaught STATE --data-dir <the harness's data folder> --rom-dir <the ROMs>`: none of it is in the repo. "
        "No second run is planned (plan.md, \"Tolerances\")."
    ]
    notes = ["%s: %d pictures of %d stored games, %d of them with a ship lost within 2 seconds." % (plan.WORDS.get(g, g), t["rows"], out["premise"][g][0], t["with_label"]) for g, t in out["passes"].items()]
    run.write(verdicts={}, metrics=metrics_of(out), seeds=[plan.SEED], device="cpu", checks=checks, expected_wall_s=EXPECTED_WALL_S, extra={"units": out}, other_commits=[harness_commit()], sections=sections, reproduce_extra=reproduce, notes=notes)
    put_first(os.path.join(run.out_dir, "results.md"), told)
    here = [name for name in ("results.json", "results.md") for text in [open(os.path.join(run.out_dir, name), encoding="utf-8").read()] if os.path.expanduser("~") in text or REPO in text]  # noqa: SIM115
    if here:
        message = "%s name this machine's folders" % here
        if run.smoke:
            raise AssertionError(message)
        print("WARNING: %s, which CI refuses" % message, flush=True)
    print(told, flush=True)


STATES = {"three-games": "three_games", "two-games-pull-stays": "pull_kept", "two-games": "untaught"}
"""{a kind of network: the argument that names its training's state folder}."""


def real(args):
    from boss import env, settings, teaching
    from units import plan, whole

    REHEARSAL = plan.Scale(games=4, kept=100, draws=100)
    exp = os.path.dirname(_SRC)
    if not entry.plan_fields(exp).get("approved", "").strip():
        raise SystemExit("the run may not begin: plan.md's `approved` is empty")
    prov = RES.provenance(exp)
    if prov[1] and not args.rehearse:
        raise SystemExit("the run may not begin: there are uncommitted changes: %s" % "; ".join(prov[3][:5]))
    states = dict(x.split("=", 1) for x in args.teachers)
    if set(states) != set(plan.GAMES):
        raise SystemExit("--teachers: one game=folder for each of %s" % ", ".join(plan.GAMES))
    folders = [*states.values(), args.games, args.three_games, args.pull_kept, args.untaught, args.data_dir, args.rom_dir]
    for f in folders:
        if not os.path.isdir(f):
            raise SystemExit("%s isn't a folder" % f)
    runs = os.path.join(REPO, "runs", os.path.basename(exp))
    root = os.path.join(runs, "rehearsal" if args.rehearse else FULL)
    log = logger(os.path.join(root, "log.txt"))
    checks, run = entry.run_checks(type("Checks", (), {"src": _SRC, "smoke": False})), None
    if not args.rehearse:
        args.resume = os.path.exists(os.path.join(runs, "invocations.jsonl"))
        run = entry.Run(__file__, args)
    teachers = {}
    for g, (name, mark, sha) in plan.TEACHERS.items():
        teachers[g] = teaching.whole(os.path.abspath(states[g]), name, mark)
        if teachers[g] is None or teachers[g]["sha256"] != sha:
            raise SystemExit("%s's teacher, %s at %s, isn't in %s, or is another file" % (g, name, mark, states[g]))
    networks = [(n, teaching.whole(os.path.abspath(getattr(args, STATES[n.kind])), n.run, n.mark)) for n in plan.NETWORKS]
    setup = whole.Setup(
        plan.GAMES, {g: env.Spec.of(g, settings.PROTOCOL, os.path.abspath(args.data_dir), os.path.abspath(args.rom_dir)) for g in plan.GAMES}, {g: os.path.join(os.path.abspath(args.games), g) for g in plan.GAMES}, plan.STORED, teachers, networks,
        plan.UNTRAINED, REHEARSAL if args.rehearse else plan.FULL,
    )

    def told(msg):
        log(msg)
        if run is not None:
            run.invocations.beat()

    if args.rehearse:
        whole.run(setup, root, told, processes=1, only_instrument=True)
        return 0
    out = whole.run(setup, root, told)
    write(run, out, checks)
    return 0


def smoke(args):
    from units import smoke as made_up

    run = entry.Run(__file__, args)
    checks = entry.run_checks(run)
    write(run, made_up.run(os.path.join(run.work, "units")), checks)
    print("the smoke passed", flush=True)


def main():
    p = entry.parser("Whether the stored three-game and two-game networks use the same units for their games (plan.md).")
    p.add_argument("--teachers", nargs="*", metavar="GAME=STATE", help="for each game the state folder of the training that made its teacher")
    p.add_argument("--games", metavar="FOLDER", help="the teachers' stored games, a folder for each game")
    p.add_argument("--three-games", metavar="STATE", help="the state folder of 2026-12-29-three-games' training")
    p.add_argument("--pull-kept", metavar="STATE", help="the state folder of 2026-12-28-two-games-pull-stays' training")
    p.add_argument("--untaught", metavar="STATE", help="the state folder of 2026-12-27-two-games' training")
    p.add_argument("--rehearse", action="store_true", help="4 stored games a game through every network, in one process, up to the instrument test and no further: the files, the load checks and the speed; writes only under runs/<id>/rehearsal/, no results")
    p.add_argument("--data-dir", help="the harness's data folder: the cores")
    p.add_argument("--rom-dir", help="the ROMs' folder")
    args = p.parse_args()
    if args.smoke:
        return smoke(args)
    missing = [n for n in ("teachers", "games", "three_games", "pull_kept", "untaught", "data_dir", "rom_dir") if not getattr(args, n)]
    if missing:
        p.error("it needs %s" % ", ".join("--" + n.replace("_", "-") for n in missing))
    sys.exit(real(args))


if __name__ == "__main__":
    main()
