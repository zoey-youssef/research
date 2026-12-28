"""What is left of a run that was ended from outside."""

import json
import multiprocessing as mp
import os
import signal
import subprocess
import sys
import tempfile
import time

from retriescopy import jobs

KIND = "examples"
WHAT = "after SIGTERM and after SIGKILL no process of a run writes on, not even one started by a job; a second run beside the first is refused; a start over old results is refused and touches nothing"
SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def tick(folder, name, under):
    """A job that writes until it is stopped; with ``under`` it has a process of its own, as a training has."""
    if under:
        jobs.process(mp.get_context("spawn"), tick, (folder, name + "-under", False), daemon=True).start()
    with open(os.path.join(folder, name), "w") as f:
        f.write("%d\n" % os.getpid())
        while True:
            f.write(".")
            f.flush()
            time.sleep(0.02)


def a_run(folder):
    jobs.stop_on_term()
    jobs.claim(folder)
    jobs.run([("a", tick, (folder, "a", True)), ("b", tick, (folder, "b", False))])


def start(folder):
    """A run in ``folder``. Its errors go to a file: jobs left behind would keep a pipe open, and the check would hang instead of failing."""
    code = "import sys; sys.path[:0] = [%r]; from checks import check_stops; check_stops.a_run(%r)" % (SRC, folder)
    with open(os.path.join(folder, "errors"), "w") as f:
        return subprocess.Popen([sys.executable, "-I", "-B", "-c", code], stderr=f)


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


def ended_by(how):
    with tempfile.TemporaryDirectory() as folder:
        files = [os.path.join(folder, n) for n in ("a", "a-under", "b")]
        p = start(folder)
        try:
            end = time.time() + 60
            while not all(os.path.exists(f) and os.path.getsize(f) > 20 for f in files):
                if p.poll() is not None or time.time() > end:
                    raise AssertionError("the run didn't start: %s" % p.poll())
                time.sleep(0.05)
            second = start(folder)
            second.wait(60)
            said = open(os.path.join(folder, "errors")).read()
            if second.returncode == 0 or "another run is at work" not in said:
                raise AssertionError("a second run beside the first: %s %s" % (second.returncode, said[-300:]))
            p.send_signal(how)
            give_up = jobs.claim(folder, 10.0)  # what a resume does first
            sizes = [os.path.getsize(f) for f in files]
            pids = [int(open(f).readline()) for f in files]
            time.sleep(0.5)
            if any(alive(q) for q in pids) or sizes != [os.path.getsize(f) for f in files]:
                raise AssertionError("jobs work on after %s" % how.name)
            give_up()
        finally:
            p.kill()
            p.wait()
            for f in files:
                if os.path.exists(f) and os.path.getsize(f) and alive(int(open(f).readline())):
                    os.kill(int(open(f).readline()), signal.SIGKILL)


def run(smoke):
    ended_by(signal.SIGTERM)
    ended_by(signal.SIGKILL)
    code = "import sys; sys.path[:0] = [%r]; from retriescopy import jobs; jobs.begin(%r, ('test',), %r, False)"
    with tempfile.TemporaryDirectory() as folder:
        os.makedirs(os.path.join(folder, "test"))
        ledger = os.path.join(folder, "invocations.jsonl")
        with open(ledger, "w") as f:
            f.write(json.dumps({"id": "1"}))
        for resume in (False, True):
            r = subprocess.run([sys.executable, "-I", "-B", "-c", code % (SRC, folder, resume)], capture_output=True, text=True, timeout=60)
            if (r.returncode == 0) != resume or not resume and "--resume goes on" not in r.stderr:
                raise AssertionError("a start over old results, resume=%s: %s %s" % (resume, r.returncode, r.stderr[-300:]))
            if open(ledger).read() != json.dumps({"id": "1"}) or not os.path.isdir(os.path.join(folder, "test")):
                raise AssertionError("a refused start changed the folder")
    return "both signals, a second run and a refused start"
