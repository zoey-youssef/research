"""Pilot 3: lstm-kick with a longer, gentler phase 1, against the bar fixed in plan.md ("Plan
changes"): seeds 1 to 3, twice, and all 6 pass phase 1's check.

It trains with the code of the first nine runs (``SRC``, commit a5081b9) and replaces only the two
settings under test. It is outside src/ so that those runs' `inputs` stay HEAD's.

    python -I -B -u -X utf8 pilot3.py <a clone at a5081b9> <out> <demos> <harness data> <ROMs> [--test]

No phase 1 is ever trained twice: each leaves a mark when it starts and a verdict when it ends.

- One whose losses or weights stop being finite counts as failed, and the pilot goes on.
- One cut short by any other exception ends the pilot with 21, and so does every later start: going
  on could end differently, so a person decides. A killed process, a reboot or the memory guard's
  hard exit can't return 21 itself; only the next start does.
- ``<out>`` must be the one folder named pilot3, so that a new one can't start the six over.

Exit 0: the bar is met. 20: it isn't. 21: cut short. 1: refused or broken before that phase 1 began.
``--test`` runs 2 phase 1s of 8 updates on the CPU."""

import dataclasses
import os
import subprocess
import sys
import time
import traceback

os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
os.environ["OPENBLAS_NUM_THREADS"] = "1"

EXPERIMENT = "experiments/2026-12-12-gunbird-2x2"
SRC = "09d2ad4fd34f574823252d69157f18462a7f6092"
"""The git tree of src/ at a5081b9."""
PRETRAIN_STEPS, LEARNING_RATE = 1_500_000, 1.25e-4
REPEATS, SEEDS = (1, 2), (1, 2, 3)
TEST_STEPS, TEST_SEEDS = 2_048, (1,)
BAR_MET, BAR_MISSED, CUT_SHORT = 0, 20, 21


def git(repo, *a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, check=True).stdout.strip()


def train(run, plant):
    """One phase 1 and its blind control: the verdict."""
    import progress
    import trainer

    try:
        if plant == "nonfinite":
            raise trainer.NonFinite("planted")
        if plant == "raises":
            raise RuntimeError("planted")
        if plant == "killed":
            os._exit(99)
        run.go()
    except trainer.NonFinite as e:
        return {"passed": False, "not_finite": str(e)}
    rate = progress.read_jsonl(run.file("imitation.jsonl"))[0]["lr"]
    if rate != LEARNING_RATE:
        raise ValueError("it trained from a learning rate of %g" % rate)
    return {"passed": progress.read_json(run.file("phase1.json"))["passed"]}


def row(run, rep, seed, verdict):
    """The table's line."""
    import progress

    if "not_finite" in verdict:
        return "| %d | %d | FAILED: not finite (%s) |" % (rep, seed, verdict["not_finite"])
    p = progress.read_json(run.file("phase1.json"))
    h, lead = p["held_out"], p["against_blind"]
    ours, blind = (progress.read_jsonl(run.file(f)) for f in ("imitation.jsonl", "blind-imitation.jsonl"))
    gap = [b["ce"] - a["ce"] for a, b in zip(ours, blind)]
    began = next((i + 100 for i in range(0, len(gap) - 99, 50) if sum(gap[i : i + 100]) / 100 > 0.02), None)
    return "| %d | %d | %s | %d | %+.3f | %+.3f [%.3f, %.3f] | %s | %.1f |" % (
        rep, seed, "passed" if verdict["passed"] else "FAILED", p["picked"]["update"], h["ce_constant"] - h["ce"], lead["margin"], *lead["interval"], began, p["seconds"] / 60)


def pilot(repo, out, demo_dir, data, roms, test):
    import numpy as np
    from gthrun import memguard

    import context
    import games
    import main
    import progress
    import settings
    import trainer

    steps, seeds = (TEST_STEPS, TEST_SEEDS) if test else (PRETRAIN_STEPS, SEEDS)
    say = lambda line: print(line, flush=True)  # noqa: E731
    passed = []
    for rep in REPEATS:
        home = os.path.join(out, "repeat%d" % rep)
        ctx = context.Context({
            "id": "pilot3", "commit": git(repo, "rev-parse", "HEAD"), "scale": "full", "device": "cpu" if test else "cuda",
            "spec": dict(game=games.GUNBIRD, protocol=games.PROTOCOL, data_dir=data, rom_dir=roms), "state": os.path.join(home, "state"), "progress": os.path.join(home, "progress"), "games_dir": os.path.join(home, "games"),
            "demos": demo_dir, "demos_sha256": main.DEMOS_SHA256, "held_out": settings.HELD_OUT, "phase1_slack": 0.0, "lstm_norm": "yes", "hooks": {},
        })
        ctx.scale = dataclasses.replace(settings.FULL, pretrain_steps=steps, **({"imitation_save_every": 4} if test else {}))
        log = context.logger(ctx.path("log.txt"))
        if not os.path.exists(ctx.path("probe.npy")):
            np.save(ctx.path("probe.npy"), np.random.default_rng(1).integers(0, 256, (ctx.scale.probe_n + 3, *ctx.obs_hwc), dtype=np.uint8))
        guard = memguard.MemoryGuard(int(26e9), log, device="cpu", grace_s=settings.GUARD_GRACE_S).start()

        def check_guard(save, guard=guard):
            if guard.tripped is not None:
                raise RuntimeError("the memory guard tripped")

        for seed in seeds:
            run = trainer.Run(ctx, {"name": "lstm-kick-seed%d" % seed, "cell": "lstm-kick", "seed": seed, "throwaway": False, "stop_steps": None, "pretrain_steps": None, "phase1_only": True, "gpu_cap_gb": 8.5, "beside": [], "scheduler": None}, log)
            run.check_stop = check_guard
            run.ppo = dataclasses.replace(run.ppo, learning_rate=LEARNING_RATE)  # phase 1's alone: no PPO runs here
            if (run.network, run.length.updates) != ("lstm-norm", steps // 2048 * 8):
                raise ValueError("the run would be %s for %d updates" % (run.network, run.length.updates))
            os.makedirs(run.rd, exist_ok=True)
            mark, path = run.file("pilot-started.json"), run.file("pilot-verdict.json")
            if not os.path.exists(path):
                if os.path.exists(mark):
                    say("CUT SHORT: repeat %d seed %d started %s and has no verdict; nothing more is trained" % (rep, seed, progress.read_json(mark)["utc"]))
                    return CUT_SHORT
                progress.write_json(mark, {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
                try:
                    planted = os.environ.get("PILOT3_PLANT", "").split(":") if test else []  # "<repeat>:<what>"
                    progress.write_json(path, train(run, planted[1] if planted[:1] == [str(rep)] else None))
                except BaseException:  # Ctrl-C too
                    traceback.print_exc()
                    say("CUT SHORT: repeat %d seed %d, by the error above; nothing more is trained" % (rep, seed))
                    return CUT_SHORT
            verdict = progress.read_json(path)
            passed.append(verdict["passed"])
            say(row(run, rep, seed, verdict))
        guard.stop()
    met = len(passed) == len(REPEATS) * len(seeds) and all(passed)
    say("columns: repeat, seed, check, best update, over the best constant guess, over the blind control [95%], update where the lead in training passed 0.02, minutes")
    say("BAR %s: %d of %d passed" % ("MET" if met else "NOT MET", sum(passed), len(passed)))
    return BAR_MET if met else BAR_MISSED


if __name__ == "__main__":
    test = sys.argv[6:] == ["--test"]
    if len(sys.argv) != 6 and not test:
        sys.exit(__doc__)
    repo, out, *rest = [os.path.abspath(a) for a in sys.argv[1:6]]
    if os.path.basename(out) != ("pilot3-test" if test else "pilot3"):
        sys.exit("<out> must be the one folder named pilot3")
    if git(repo, "rev-parse", "HEAD:%s/src" % EXPERIMENT) != SRC or git(repo, "status", "--porcelain", "--", EXPERIMENT + "/src", "lib"):
        sys.exit("%s doesn't have a5081b9's src/, or has changes" % repo)
    sys.path[:0] = [os.path.join(repo, *EXPERIMENT.split("/"), "src"), os.path.join(repo, "lib")]
    sys.exit(pilot(repo, out, *rest, test))
