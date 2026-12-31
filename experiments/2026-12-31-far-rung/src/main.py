"""The entry point behind run.sh for the experiment in plan.md: `--stage look` (the checks on the real game, on the Mac: what is reproduced), `measure` (the speed test) and `train` on
TheaterPC (`boss.stage`), a pair at a time (`--pair`). The smoke does the last two on a made-up game. From 2026-12-24-long-run, by way of 2026-12-29-batsugun-longer."""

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
    from boss import records

    with open(os.path.join(run.out_dir, "results.json"), encoding="utf-8") as f:
        said = records.private(json.load(f))
    if said:
        raise AssertionError("somebody's own words are in the results: %s" % said)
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


REPRODUCE = ["Only the checks on the real game are reproduced: `./run.sh --stage look --data-dir <the harness's data folder> --rom-dir <the ROMs> --old-harness <a built checkout of the harness at 993122e2>`. On TheaterPC, with the arguments that `src/main.py` lists: `--stage measure`, then `--stage train --exploratory --gates-clear`."]


def write_look(run, found, checks):
    """The results of `look`."""
    control, played = found["control"], found["batsugun"].values()
    add = lambda k: sum(x[k] for x in played)  # noqa: E731
    metrics = {
        "single_game_differences": RES.metric(control["differences"], "values", control["games"]),
        "reward_differences": RES.metric(add("different"), "steps", add("steps")), "entry_differences": RES.metric(add("read_otherwise"), "values", add("reads")),
    }
    res = run.write(verdicts={}, metrics=metrics, seeds=SEEDS, device=DEVICE, checks=checks, expected_wall_s=EXPECTED_WALL_S, extra={"look": found}, other_commits=[harness_commit()], reproduce_extra=REPRODUCE)
    put_first(os.path.join(run.out_dir, "results.md"), ["The checks on the real game pass, and nothing has trained yet." if found["passed"] else "The checks on the real game don't pass: %s." % "; ".join(found["why"])])
    tell_paths(run, ("results.json", "results.md"))
    print("%s: %s; results in %s (%.1f s)" % (run.id, "passed" if found["passed"] else found["why"], run.out_dir, res["wall_clock_s"]))


def settings_pairs():
    """The pairs' names; `boss.settings` needs nothing but the standard library."""
    from boss import settings

    return settings.PAIRS


def harness_dir():
    return os.environ.get("GTHRL_HARNESS_DIR") or os.path.join(REPO, "runs", "gthrl", "harness")


def harness_commit():
    """The harness that lib/gthrl/check.sh built."""
    git = lambda *a: subprocess.run(["git", "-C", harness_dir(), *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    return {"repo": "game-transformer-harness", "sha": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}


def training(args, began):
    """`--stage measure` and `--stage train`, on TheaterPC."""
    from boss import control, progress, settings, stage

    exp_dir = os.path.dirname(_SRC)
    os.makedirs(RUNS, exist_ok=True)
    if args.stage == "pause":
        sys.exit(stage.pause_check(args, exp_dir, RUNS))
    if args.stage == "card":
        sys.exit(stage.card(args, exp_dir, RUNS))
    if args.stage == "measure":
        sys.exit(stage.measure(args, exp_dir, RUNS, harness_commit()))
    control.at_work(RUNS, None)  # one that was cut off: the PC does one job at a time
    live = stage.refuse(args, exp_dir, RUNS, harness_commit())
    path, state = os.path.join(RUNS, "invocations-%s.jsonl" % args.pair), stage.state_of(RUNS, args.pair)
    fresh = not args.resume or stage.unbegun(path, state)
    ledger = RES.Invocations(path, exp_dir, fresh=fresh, exploratory=True).start()
    d = {**stage.context_dict(args, state, "full-" + args.pair), "folder": RUNS}
    if not os.path.exists(os.path.join(d["state"], "checks.json")):  # once: a restart goes on with the training
        checks = run_checks(types.SimpleNamespace(work=RUNS, smoke=False))
        os.makedirs(d["state"], exist_ok=True)
        RES.save_json(os.path.join(d["state"], "checks.json"), checks)
    d["work_s"] = stage.work_s(d["state"], args.pair)
    progress.append(os.path.join(d["state"], "live-pause-test.jsonl"), {"t": time.time(), "live_pause_test": live})  # at every start
    code = stage.schedule(d, ledger.beat)[2]
    ledger.end()
    if args.pair == "control" and not code:
        found = stage.controlled(d, harness_commit())
        progress.write_json(os.path.join(RUNS, stage.CONTROL), found)
        print("the control: %d of %d fields in %d rows differ from the stored agents'; %d differences in what it stood on; the stored fresh agents %s" % (found["control_differences"], found["fields"], found["rows"], len(found["surroundings"]), "count" if found["counts"] else "don't count: %s" % "; ".join((found["differ"] + found["surroundings"] + found["course"])[:8])), flush=True)
    if not code:  # the job on the PC goes on to the next pair, and leaves this one alone at a later start
        progress.write_json(os.path.join(RUNS, "done-%s.json" % args.pair), {"t": time.time(), "pair": args.pair})
    sys.exit(code)


def main():
    began = time.time()
    p = entry.parser("Stored two-game networks and agents from nothing learn Batsugun Special Version, 10M frames each, a pair at a time (run.sh's header lists the modes).")
    p.add_argument("--stage", choices=["look", "pause", "card", "measure", "train", "games"], default="look", help="look: the checks on the real game (the Mac); pause: whether the runs leave the card while the PC is used, before anything else there (TheaterPC); card: the checks on the card and on the real stored networks, without any training of a game (TheaterPC); measure: the speed test, and train: the runs (TheaterPC); games: the test games of the snapshots in --trained (the Mac)")
    p.add_argument("--every", type=int, choices=(4,), default=4, help="frames per decision")
    p.add_argument("--slow-agreed", action="store_true", help="the supervisor has said that it may train although the speed test was under 70%% of the stored Batsugun pair's speed (train)")
    p.add_argument("--pair", choices=tuple(settings_pairs()), help="which two runs: taught and untaught begin from the stored two-game networks, fresh and again from nothing, control repeats the stored fresh agents' first 100 iterations (measure, train)")
    p.add_argument("--sources", metavar="FOLDER", help="the folder of the stored networks, one folder a network with its file and its pictures (boss.start); it is only read (measure, train)")
    p.add_argument("--trained", help="the copied state folder of the training (games)")
    p.add_argument("--without-looking", metavar="MARK", help="also play the snapshots of this mark, such as 80M, without looking (games; plan.md, \"Kept as a tool\")")
    p.add_argument("--old-harness", help="a built checkout of the harness that Gunbird's and Gunhed's agents were trained on, 993122e2 (look)")
    p.add_argument("--watcher", choices=("made-up", "live"), help="whose word on the PC's use: a made-up one's, or the PC's own (pause)")
    p.add_argument("--device", choices=("cpu", "cuda", "mps"), help="where it trains (measure, train)")
    p.add_argument("--data-dir", help="the harness's data folder: the cores")
    p.add_argument("--rom-dir", help="the ROMs' folder")
    p.add_argument("--ram-cap-gb", type=float, help="the most private memory all processes may take (measure, train; 24 on TheaterPC)")
    p.add_argument("--gates-clear", action="store_true", help="the supervisor has said that every gate before the runs is clear (train)")
    for hidden in ("--trainer", "--checks", "--device-check", "--scenario"):
        p.add_argument(hidden, help=argparse.SUPPRESS)
    args = p.parse_args()
    if args.without_looking and (args.stage != "games" or args.without_looking not in ("79500000", "80M")):
        p.error("--without-looking is for --stage games, with 79500000 or 80M")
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
        if args.sources:
            from boss import starts

            print("the stored networks: %s" % starts.real(args.device_check, os.path.abspath(args.sources)), flush=True)
        return
    if args.scenario:
        from boss import smoke as boss_smoke

        sys.exit(boss_smoke.scenario_process(args.scenario))
    needs = ("watcher", "device", "ram_cap_gb") if args.stage == "pause" else ("device", "sources") if args.stage == "card" else ("data_dir", "rom_dir") + ({"look": ("old_harness",), "games": ("trained",)}.get(args.stage, ("device", "ram_cap_gb", "sources", "pair")))
    missing = [n for n in needs if not args.smoke and getattr(args, n) is None]
    if missing:
        p.error("--stage %s needs %s" % (args.stage, ", ".join("--" + n.replace("_", "-") for n in missing)))
    if not args.smoke and args.stage == "games":
        from boss import context, games, settings

        state, prov = os.path.join(RUNS, "games-" + settings.PAIR), RES.provenance(os.path.dirname(_SRC))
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
        spec = lambda g: env.Spec.of(g, settings.PROTOCOL, os.path.abspath(args.data_dir), os.path.abspath(args.rom_dir))  # noqa: E731
        found = look.run(spec(settings.GAME), [spec(g) for g in settings.GAMES if g != settings.GAME], os.path.abspath(args.old_harness))
    write_look(run, found, checks)
    sys.exit(0 if found["passed"] else settings.LOOK_EXIT)


if __name__ == "__main__":
    main()
