"""The process of one step (`chain` starts it): it does the step, or as much of it as it is let, and says by its exit code how it ended."""

from __future__ import annotations

import os
import signal
import time
import traceback

from . import plan

DONE, GUARD, NOT_FINITE, REFUSED, HALTED = 0, 3, 5, 6, 10
"""Exit codes; `GUARD` and `NOT_FINITE` are gthrun.memguard's. Any other is a crash."""
MPS_GB = 5.0
"""The most of the Mac's graphics memory that may be taken: over it an allocation fails."""


def logger(path):
    """Lines go to the file, and to the terminal as long as there is one."""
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


def listen(heard):
    """``heard(number)`` when this process is told to leave. What whoever began it wanted ignored (nohup), stays ignored."""
    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        if signal.getsignal(s) != signal.SIG_IGN:
            signal.signal(s, lambda number, _: heard(number))


def touch(path):
    with open(path, "a", encoding="utf-8"):
        os.utime(path)


def end_of(step, done, each, later_s, now):
    """When everything ends at the latest, from ``each`` seconds an update here: the later steps' planned time is stretched as this one's is."""
    planned = (step.seconds() - 60) / step.updates
    return now + (step.updates - done) * each + later_s * each / planned


def work(job, halt, log, beat):
    import torch
    from gthrun import memguard

    from boss import env, progress

    from . import prepare, teachers, train

    scale, device = plan.SCALES[job["scale"]], torch.device(job["device"])
    if job["threads"]:
        torch.set_num_threads(job["threads"])
    if device.type == "mps":
        torch.mps.set_per_process_memory_fraction(MPS_GB * 1e9 / torch.mps.recommended_max_memory())
    at = lambda *p: os.path.join(job["data"], *p)  # noqa: E731
    guard = memguard.MemoryGuard(int(job["ram_cap_gb"] * memguard.GB), log, job["device"]).start()
    try:
        data = prepare.Data({g: env.Spec.of(**s) for g, s in job["specs"].items()}, job["folders"], at, scale, device)
        if job["step"] is None:
            found = {g: x for g, x in teachers.find(job["teachers"], {g: tuple(x) for g, x in job["taught"].items()}).items()}

            def asked():
                beat()
                guard.check()
                if halt():
                    raise train.Halted(halt())

            out = prepare.run(data, found, job["stored"], job["yardstick"], log=log, beat=asked)
            progress.write_json(job["out"], {**out, "binding": job["binding"]})
            return
        step = plan.Step(**{**job["step"], "learners": tuple(map(tuple, job["step"]["learners"]))})
        folder, began = os.path.dirname(job["out"]), []

        def note(text):
            log(text)
            progress.publish_text(job["status"], text + "\n", log)

        def tell(done, seconds):
            beat()
            if not began:
                began.extend((done - 1, time.monotonic() - seconds))
            if done % scale.tell == 0 or done == step.updates:
                each = (time.monotonic() - began[1]) / (done - began[0])
                end = end_of(step, done, each, job["later_s"], time.time())
                text = "%s: %d of %d updates, %.0f%%, %.2f s each; everything ends %s at the latest" % (step.name, done, step.updates, 100 * done / step.updates, each, time.strftime("%a %d %b %H:%M", time.localtime(end)))
                note(text)

        train.run(step, data, lambda *p: os.path.join(folder, *p), job["yardstick"], job["binding"], log=log, guard=guard, halt=halt, tell=tell, note=note)
    finally:
        guard.stop()


def main(path):
    from boss import progress

    job, told, parent = progress.read_json(path), [], os.getppid()
    listen(lambda number: told.append("signal %d" % number))
    log = logger(job["log"])
    halt = lambda: told[0] if told else "asked to" if os.path.exists(job["halt"]) else "the process that began it is gone" if os.getppid() != parent else None  # noqa: E731
    name = job["step"]["name"] if job["step"] else "prepare"
    try:
        work(job, halt, log, lambda: touch(job["beat"]))
        return DONE
    except BaseException as e:  # noqa: BLE001: every end has its code
        from gthrun import memguard

        from . import prepare, train

        code = {train.Halted: HALTED, memguard.MemoryCapExceeded: GUARD, train.NotFinite: NOT_FINITE, prepare.Refused: REFUSED, SystemExit: REFUSED}.get(type(e), GUARD if "out of memory" in str(e) else 1)
        log("%s leaves, %s: %s" % (name, {HALTED: "saved", GUARD: "out of memory", NOT_FINITE: "not finite", REFUSED: "refused"}.get(code, "crashed"), e))
        if code == 1:
            log(traceback.format_exc())
        return code
