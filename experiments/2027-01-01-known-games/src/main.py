"""The entry point behind run.sh for the experiment in plan.md. By default the readings from the stored logs (`boss.answer`, src/stored/), which is what is reproduced; `--stage zero` (stage 0, on the
Mac) and `look` (the checks on the real game, on the Mac); `pause`, `card`, `measure`, `train` and `decide` on TheaterPC (`boss.stage`), a pair and a pass at a time (`--pair`, `--end`). The smoke trains on a
made-up game and reads made-up logs. From 2026-12-24-long-run, by way of 2026-12-31-far-rung."""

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
SEEDS = [11, 12, 13, 14, 15, 16, 17, 18, 21, 22, 23, 24, 25, 26, 27, 28]  # the sixteen agents' (boss.settings.PAIRS); stage 0's games have boss.zero.SEED
DEVICE = "cpu"
EXPECTED_WALL_S = 5 * 60  # of the default stage, which is what is reproduced: the checks and the readings
NO_CHECKS_WHY = "src/checks/ has some"
STORED = os.path.join(_SRC, "stored")
"""What the readings are of, once it is there: the agents' logs (`boss.answer.STORED`) and stage 0's numbers (`boss.zero.FOUND`), which analysis/collect.py writes from the copied folders."""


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


REPRODUCE = [
    "`./run.sh` runs the checks and reads the stored logs in `src/stored/` again; nothing is trained. The rest isn't reproduced: `./run.sh --stage zero --data-dir <the harness's data folder> --rom-dir <the ROMs> --sources <the stored networks' folder>` plays stage 0 on the Mac, `--stage look` the checks on the real game, and on TheaterPC `--stage pause`, `card`, `measure`, then `--stage train --pair <pair> --end <5M, 10M, 20M> --exploratory --gates-clear` and `--stage decide --end <the pass's end>` (chain/pc/job.sh.in has the order).",
]


def deviations(lasts):
    """What was done differently in the training that `src/stored/` holds; ``lasts``: whether the second question is read. Words about the run, which the logs don't hold; every number of the page comes
    from the logs."""
    return [
        "**The PC read a file wrongly three times, and each was caught before anything trained on it.** On 2027-01-01 the start of pair 2's second pass refused a stored Gunbird network, which ended the training's job; "
        "the file and every kept state were then read 451 times more, all right and all alike, and the same training was queued again at the same commit. It went on from the kept states and no pass was cut. "
        "Twice more, on the way to 20M, a run refused its own kept state at the start of a pass and loaded the same file rightly about 15 seconds after (both agents from nothing, in two pairs): "
        "no frame was lost: the start was repeated at a 5M mark, where every agent begins new games anyway. What such a fault might change inside a running process no check sees. Nothing ties it to a side, though the two later ones both met agents from nothing.",
        "**The training stopped at the break after 10M,** as the plan has it, and this page's first question was read and reviewed there. It waited there for 2.8 hours and went on to 20M on Zoey's decision, on 2027-01-01; every agent began new games at that mark as at every other. "
        + ("The second question is read from the same logs, by the same code." if lasts else "The second question, 18M to 20M, isn't read yet."),
        "**What was spent:** the training took about 850 minutes on the PC's card (442 to 10M in two jobs, 408 from 10M to 20M) against 840 planned, and the whole of this run's share about 1,110 minutes against 1,030: "
        "over the plan by a twelfth, mostly two full sets of checks on the PC after review fixes, and well under the twice at which the plan says to stop and ask. No downloads.",
        "**The section added after the numbers** is not in the plan: the supervisor asked for it once the first reading was known. It is marked as exploratory and no mark reads it.",
        "**Three measures were named for 18M to 20M after the approval** (plan.md, added on 2027-01-01), before any number past 10M was read. They have no mark.",
        "**The live test of the pause** on the PC was put off by Zoey on 2026-12-27 and hasn't run; the made-up one passed. No run was paused.",
    ]


NOTES = [
    "**Read the gain with its range, not the word \"no\":** the section added after the numbers says which true gains the range leaves.",
    "**Stage 0's parked ships** steer only the first ship of a game: the left place and the middle are the same frames in every game. Their rows are a yardstick for a ship that doesn't dodge, no more.",
    "**What held of the first page's later finds, and what didn't:** the three measures named for 18M to 20M are in their own section, which also says how many of the three show a difference and that none is corrected for three. A named measure that shows a difference again is a lead worth its own test, not yet a finding; one that doesn't show again was chance or a passing lead, and the logs can't say which.",
    "**What this says about agents that know two games:** nothing directly. One earlier game of the same maker gave no help of a tenth or more at either length, so a test of two earlier games needs at least this size to see the smaller gains that are left open, and a level result here doesn't say which way it would go.",
    "**Dodging** needs played games with the bullets stored, which training's logs don't hold.",
    "**On the real game, a run in passes isn't shown to equal the run straight through;** both sides ran in the same passes.",
]
TRAINED_ON = "NVIDIA GeForce RTX 3080 (the training, on TheaterPC; the rest of env is the Mac's, where the logs are read)"
"""results.json's env.gpu of a reading of the real logs: the read stage itself runs on the processor."""
FIGURES = (("answer.png", "Each agent's ships lost a minute in stage 1 over the frames, and the gain with its range"),)
"""(a file under figures/, what it shows): drawn by analysis/figures.py from src/stored/, and listed on the page when it is there."""


def beside(run, lasts):
    """What a page of the real logs carries beside its numbers, as `run.write` takes it: the deviations, the notes, the figure when it is drawn, and the card that trained in env.gpu."""
    figures = [("figures/%s" % name, words) for name, words in FIGURES if os.path.exists(os.path.join(run.exp_dir, "figures", name))]
    return {"deviations": deviations(lasts), "notes": NOTES, "figures": figures, "extra": {"env": {**RES.env_block(DEVICE, None, RES.pip_freeze(sys.executable)), "gpu": TRAINED_ON}}}


def stored(name):
    path = os.path.join(STORED, name)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_read(run, checks, agents, played, seen=None):
    """The results of the default stage: the readings of ``agents`` (`boss.answer`'s, or None before the training) and stage 0's numbers ``played`` (`boss.zero.found`'s, or None)."""
    from boss import answer, zero

    metrics, lead, sections = {}, [], []
    if played:
        r = played["readings"]
        lead.append("Stage 0, untrained: %s." % played["said"])
        sections += zero.page(played)
        metrics.update({
            "stage0_source_under_twin": RES.metric(r["source_under_twin"], "1 minus the sources' ships lost a minute in stage 1 over their blind twins', means of logarithms, %d games a player" % played["games"], 16),
            "stage0_twin_under_random": RES.metric(r["twin_under_random"], "1 minus the blind twins' over random play's", 9), "stage0_source_over_random": RES.metric(r["source_over_random"], "the sources' over random play's, minus 1", 9),
        })
    if agents:
        wrong = answer.began_right(agents)
        if wrong:
            sys.exit("the logs aren't of runs that began as the plan has it: %s" % "; ".join(wrong))
        got = answer.answers(agents)
        if seen is None:
            try:
                seen = answer.look(agents)
            except answer.NotYet:
                seen = None
        metrics.update(answer.metrics(agents, got))
        first, tables = answer.page(agents, got, seen)
        if got["faster"]:
            from boss import more

            tables.insert(1, more.page(more.found(agents, got["faster"])))
            if got["lasts"]:
                tables.insert(3, more.named_page(agents, got["lasts"]))  # after the second question's own table
        lead, sections = first + lead, tables + sections
    else:
        lead.insert(0, "Nothing has trained yet.")
    words = beside(run, bool(agents) and bool(got["lasts"]))  # built in a smoke too, so that its code runs there; a smoke's page doesn't carry the real training's words
    if run.smoke or not agents:
        words = {"deviations": (), "notes": (), "figures": (), "extra": None}
    res = run.write(verdicts={}, metrics=metrics, seeds=SEEDS, device=DEVICE, checks=checks, expected_wall_s=EXPECTED_WALL_S, other_commits=[harness_commit()], reproduce_extra=REPRODUCE, sections=sections, **words)
    put_first(os.path.join(run.out_dir, "results.md"), lead)
    tell_paths(run, ("results.json", "results.md"))
    print("%s: %s results in %s (%.1f s)" % (run.id, " ".join(lead)[:600], run.out_dir, res["wall_clock_s"]))


def played_zero(args):
    """`--stage zero`, on the Mac: stage 0's games, into the runs folder; they go on where they were cut off."""
    from boss import env, progress, settings, zero

    spec = env.Spec.of(settings.GAME, settings.PROTOCOL, os.path.abspath(args.data_dir), os.path.abspath(args.rom_dir))
    folder = os.path.join(RUNS, "zero")
    got = zero.run(folder, spec, os.path.abspath(args.sources), processes=args.processes)
    progress.write_json(os.path.join(folder, zero.FOUND), got)
    print("stage 0: %s; %s" % (got["said"], json.dumps(got["readings"])), flush=True)
    return settings.LOOK_EXIT if got["readings"]["starts_worse"] else 0


def played_known(args):
    """`--stage known`, on the Mac: the Gunbird test's games (`boss.known`), into the runs folder; they go on where they were cut off."""
    from boss import env, known, progress, settings

    spec = env.Spec.of(known.GAME, settings.PROTOCOL, os.path.abspath(args.data_dir), os.path.abspath(args.rom_dir))
    folder = os.path.join(RUNS, "known")
    got = known.run(folder, spec, known.nets(os.path.abspath(args.sources)), processes=args.processes)
    progress.write_json(os.path.join(folder, known.FOUND), {**got, "harness": harness_commit()})
    print("the Gunbird test: %s; %s" % (json.dumps(got["reading"]), json.dumps(got["ranges"])), flush=True)
    return 0


def looked(args):
    """`--stage look`, on the Mac: lib/gthrl's checks of Strikers 1945 on the real game, with this experiment's code and settings."""
    from boss import progress, settings
    from gthrl import strikers_look

    # Every part but "train": that one trains several games in one network (`boss.look.together`), which this experiment's code doesn't have and its plan doesn't do. Strikers 1945's own
    # training on the real game is first run by the speed test on the PC (--stage measure).
    parts = tuple(p for p in strikers_look.PARTS if p != "train")
    found = strikers_look.look(_SRC, {"data_dir": os.path.abspath(args.data_dir), "rom_dir": os.path.abspath(args.rom_dir)}, parts=parts)
    found["parts"] = list(parts)
    os.makedirs(RUNS, exist_ok=True)
    progress.write_json(os.path.join(RUNS, "look.json"), found)
    print("the checks on the real game: %s" % ("passed" if found["passed"] else "FAILED: " + "; ".join(found["why"])), flush=True)
    return 0 if found["passed"] else settings.LOOK_EXIT


def decided(args):
    """`--stage decide`, on TheaterPC at the end of a pass: the look and the game check after the first, the break after 10M; the exit code tells the job whether it goes on."""
    from boss import answer, progress, settings, stage

    late = [p for p in settings.PAIRS if not os.path.exists(os.path.join(RUNS, stage.DONE % (p, args.end)))]
    if late:
        sys.exit("nothing is decided before every pair is at %d frames: %s aren't" % (args.end, ", ".join(late)))
    code, found = answer.decide(answer.gather(lambda pair: stage.state_of(RUNS, pair)), args.end)
    progress.write_json(os.path.join(RUNS, "decided-%d.json" % args.end), {"t": time.time(), "exit": code, **found})
    print("after %dM frames: %s" % (args.end // 1_000_000, found["stop"] or found["note"] or "it goes on"), flush=True)
    return code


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
    # --made-up, the smoke's: the same steps in a folder of its own on the made-up game, without the speed test and the checks' second run
    toy = args.made_up is not None
    runs = os.path.abspath(args.made_up) if toy else RUNS
    os.makedirs(runs, exist_ok=True)
    scale = stage.MADE_UP % args.end if toy else settings.full(args.pair, args.end)
    control.at_work(runs, None)  # one that was cut off: the PC does one job at a time
    live = stage.refuse(args, exp_dir, runs, harness_commit, scale if toy else None)
    path, state = os.path.join(runs, "invocations-%s.jsonl" % args.pair), stage.state_of(runs, args.pair)
    fresh = not args.resume or stage.unbegun(path, state)
    ledger = RES.Invocations(path, exp_dir, fresh=fresh, exploratory=True).start()
    d = {**stage.context_dict(args, state, scale, made_up=toy), "folder": runs}
    if not os.path.exists(os.path.join(d["state"], "checks.json")):  # once: a restart goes on with the training
        checks = {"made up": True} if toy else run_checks(types.SimpleNamespace(work=runs, smoke=False))
        os.makedirs(d["state"], exist_ok=True)
        RES.save_json(os.path.join(d["state"], "checks.json"), checks)
    d["work_s"] = stage.work_s(d["state"], args.pair, args.end, stage.MADE_UP_HOURS if toy else stage.hours(runs, args.pair))
    progress.append(os.path.join(d["state"], "live-pause-test.jsonl"), {"t": time.time(), "live_pause_test": live})  # at every start
    code = stage.schedule(d, ledger.beat, **({"free_fn": lambda _: 500.0} if toy else {}))[2]  # the smoke's disk is a made-up number, as in its other scenarios
    ledger.end()
    if not code:  # the job on the PC goes on to the next pair or pass, and leaves this one alone at a later start
        progress.write_json(os.path.join(runs, stage.DONE % (args.pair, args.end)), {"t": time.time(), "pair": args.pair, "end": args.end})
    sys.exit(code)


def frames(text):
    """A number of frames: "5M", or the frames themselves."""
    return int(text[:-1]) * 1_000_000 if text.endswith("M") else int(text)


def main():
    began = time.time()
    p = entry.parser("Eight stored Gunbird networks and eight agents from nothing learn Strikers 1945, a pair and a pass at a time; by default the readings from the stored logs (run.sh's header lists the modes).")
    p.add_argument("--stage", choices=["read", "known", "zero", "look", "pause", "card", "measure", "train", "decide"], default="read", help="read: the checks and the readings from the stored logs, which is what is reproduced; zero: stage 0, the stored networks play the game untrained (the Mac); look: the checks on the real game (the Mac); pause: whether the runs leave the card while the PC is used, before anything else there (TheaterPC); card: the checks on the card and on the real stored networks, without a game (TheaterPC); measure: the speed test (TheaterPC); train: a pair's pass (TheaterPC); decide: what the job does at a pass's end (TheaterPC)")
    p.add_argument("--every", type=int, choices=(4,), default=4, help="frames per decision")
    p.add_argument("--slow-agreed", action="store_true", help="the supervisor has said that it may train although the speed test was under 70%% of the stored Batsugun pair's speed (train)")
    p.add_argument("--pair", choices=tuple(settings_pairs()), help="which two runs: each pair is one run that begins from a stored Gunbird network and one from nothing (measure, train)")
    p.add_argument("--end", type=frames, help="the frame that the pass ends at, such as 5M, 10M or 20M; a later one, a multiple of 5M, takes the runs on from their kept states (train, decide)")
    p.add_argument("--sources", metavar="FOLDER", help="the folder of the stored networks, one folder a network with its file and its pictures (boss.start); it is only read (zero, card, measure, train)")
    p.add_argument("--processes", type=int, default=2, help="how many games are played at a time (zero)")
    p.add_argument("--watcher", choices=("made-up", "live"), help="whose word on the PC's use: a made-up one's, or the PC's own (pause)")
    p.add_argument("--device", choices=("cpu", "cuda", "mps"), help="where it trains (measure, train)")
    p.add_argument("--data-dir", help="the harness's data folder: the cores")
    p.add_argument("--rom-dir", help="the ROMs' folder")
    p.add_argument("--ram-cap-gb", type=float, help="the most private memory all processes may take (measure, train; 24 on TheaterPC)")
    p.add_argument("--gates-clear", action="store_true", help="the supervisor has said that every gate before the runs is clear (train)")
    for hidden in ("--trainer", "--checks", "--device-check", "--scenario", "--made-up"):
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
        if args.sources:
            from boss import starts

            print("the stored networks: %s" % starts.real(args.device_check, os.path.abspath(args.sources)), flush=True)
        return
    if args.scenario:
        from boss import smoke as boss_smoke

        sys.exit(boss_smoke.scenario_process(args.scenario))
    needs = {"read": (), "pause": ("watcher", "device", "ram_cap_gb"), "card": ("device", "sources"), "zero": ("data_dir", "rom_dir", "sources"), "known": ("data_dir", "rom_dir", "sources"), "look": ("data_dir", "rom_dir"), "decide": ("end",),
             "measure": ("data_dir", "rom_dir", "device", "ram_cap_gb", "sources", "pair"), "train": ("data_dir", "rom_dir", "device", "ram_cap_gb", "sources", "pair", "end")}[args.stage]
    if args.made_up is not None:  # the smoke's own start of `--stage train`, in the folder it names (boss.smoke.by_main)
        from boss import settings, stage

        if args.stage != "train":
            p.error("--made-up goes with --stage train alone")
        if args.end is None or stage.MADE_UP % args.end not in settings.SCALES or os.path.abspath(args.made_up) == os.path.abspath(RUNS):  # before anything is made or written
            p.error("--made-up is the smoke's: a folder of its own, not the runs' folder, and an end that the made-up game has a scale for")
        needs = tuple(n for n in needs if n not in ("data_dir", "rom_dir", "sources"))
    missing = [n for n in needs if not args.smoke and getattr(args, n) is None]
    if missing:
        p.error("--stage %s needs %s" % (args.stage, ", ".join("--" + n.replace("_", "-") for n in missing)))
    if args.smoke and args.stage != "read":
        p.error("--smoke takes no --stage: it runs every stage's code on a made-up game")
    if args.stage in ("known", "zero", "look", "decide"):
        sys.exit({"known": played_known, "zero": played_zero, "look": looked, "decide": decided}[args.stage](args))
    if args.stage != "read":
        if args.stage == "train" and not args.exploratory:
            p.error("--stage train needs --exploratory: it isn't reproduced (plan.md, \"Tolerances\")")
        training(args, began)
        return
    run = entry.Run(__file__, args)
    checks = run_checks(run)
    entry.seed_all(SEEDS[0])
    if run.smoke:
        from boss import smoke as boss_smoke

        boss_smoke.run(run)
        agents, played, seen = boss_smoke.agents(), boss_smoke.played(), None
    else:
        agents, played, seen = stored("agents.json"), stored("zero.json"), None
        if agents is None and played is None:
            sys.exit("there is nothing to read yet: src/stored/ holds neither the agents' logs nor stage 0's numbers (analysis/collect.py writes them)")
    write_read(run, checks, agents, played, seen)


if __name__ == "__main__":
    main()
