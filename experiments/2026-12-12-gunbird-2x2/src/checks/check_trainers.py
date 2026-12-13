"""The trainers' processes as the scheduler handles them, with small scripts in the trainers' place."""

import json
import os
import subprocess
import sys
import tempfile
import time
import types

KIND = "assertion"
WHAT = "a trainer that ends, dies, falls silent or ignores a stop is seen as what it is and leaves no process behind, its own children included; one left by an earlier scheduler is killed before its run starts again; a trainer whose scheduler is gone knows it"

SCRIPT = r"""
import json, os, subprocess, sys, time
job = json.load(open(sys.argv[1]))["job"]
rd = os.path.dirname(sys.argv[1])
child = subprocess.Popen([sys.executable, "-I", "-c", "import time; time.sleep(600)"])
open(os.path.join(rd, "child.json"), "w").write(str(child.pid))
print("up", flush=True)
if job["do"] == "end":
    child.kill(); sys.exit(job["code"])
while job["do"] == "ignore" or not os.path.exists(os.path.join(rd, "stop")):
    time.sleep(0.02)
    if job["do"] != "silent":
        print(".", flush=True)
child.kill(); sys.exit(12)
"""


def run(smoke):
    import psutil

    import trainer
    from trainers import Trainers, kill_tree, record_death

    def gone(pid):
        for _ in range(200):
            if not psutil.pid_exists(pid) or psutil.Process(pid).status() == psutil.STATUS_ZOMBIE:
                return True
            time.sleep(0.02)
        return False

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        script = os.path.join(d, "stand-in.py")
        with open(script, "w", encoding="utf-8") as f:
            f.write(SCRIPT)
        lines = []
        ctx = types.SimpleNamespace(d={}, log=lines.append, run_dir=lambda name: os.path.join(d, name))
        make = lambda silence_s: Trainers(ctx, silence_s=silence_s, command=lambda path: [sys.executable, "-I", script, path])  # noqa: E731

        def up(*names):
            for n in names:
                for _ in range(1000):
                    p = os.path.join(d, n, "trainer.log")
                    if os.path.exists(p) and os.path.getsize(p):
                        break
                    time.sleep(0.02)
                else:
                    raise AssertionError("%s didn't start" % n)

        def child(name):
            with open(os.path.join(d, name, "child.json"), encoding="utf-8") as f:
                return int(f.read())

        def wait(t):
            out, end = [], time.time() + 60
            while t.running:
                assert time.time() < end, "still running: %s" % list(t.running)
                out += t.poll()
                time.sleep(0.02)
            return dict(out)

        t = make(60.0)
        for name, job in {"ends": ("end", 0), "dies": ("end", 41)}.items():
            t.start({"name": name, "do": job[0], "code": job[1]})
        assert wait(t) == {"ends": 0, "dies": 41}
        assert [record_death(os.path.join(d, "dies"), {"exit_code": 41}) for _ in range(2)] == [1, 2]

        quick = make(1.0)
        quick.start({"name": "silent", "do": "silent"})
        assert wait(quick) == {"silent": None} and gone(child("silent")) and "logged nothing" in lines[-1], lines

        t.start({"name": "obeys", "do": "obey"})
        t.start({"name": "ignores", "do": "ignore"})
        up("obeys", "ignores")
        assert dict(t.stop(1.0)) == {"obeys": 12, "ignores": None} and gone(child("ignores")) and not t.running

        t.start({"name": "left", "do": "obey"})
        up("left")
        left = t.running["left"]["popen"]
        t.start({"name": "other", "do": "obey"})
        again = make(60.0)  # the next scheduler, on the same run
        again.start({"name": "left", "do": "obey"})
        assert left.wait(timeout=30) != 12 and any("earlier scheduler" in x for x in lines), "the trainer left behind lives on"
        assert not os.path.exists(os.path.join(d, "left", "stop"))
        assert t.running["other"]["popen"].poll() is None, "another run's trainer was killed"
        up("left", "other")
        again.stop(10.0), t.stop(10.0)

        p = subprocess.Popen([sys.executable, "-I", "-c", "import time; time.sleep(600)"])
        born = psutil.Process(p.pid).create_time()
        assert trainer.alive(p.pid, born) and not trainer.alive(p.pid, born - 100), "a process with a reused pid counts as the scheduler"
        kill_tree(psutil.Process(p.pid))
        p.wait()
        assert not trainer.alive(p.pid, born)
        json.dumps(lines)
    return "an end, a death, silence, a stop obeyed and ignored, an orphan and a dead scheduler"
