"""The job the tests run: counts to `steps`, one line a step, carrying on from the lines that are
there. `--exit N` ends it with N; `--exit-first N` only on its first attempt; `--die-first` kills
the attempt and its wrapper on the first attempt, so no exit code is left."""

import argparse
import json
import os
import signal
import sys
import time

ap = argparse.ArgumentParser()
ap.add_argument("steps", type=int)
ap.add_argument("--step-s", type=float, default=0.0)
ap.add_argument("--exit", type=int, default=0)
ap.add_argument("--exit-first", type=int)
ap.add_argument("--die-first", action="store_true")
ap.add_argument("--checkpoint", action="store_true", help="the first attempt leaves ckpt.pt")
ap.add_argument("--leave-writer", action="store_true", help="leave processes, each in a session of its own, that go on writing")
a = ap.parse_args()

out = os.environ["PODS_OUT"]
first = os.environ["PODS_ATTEMPT"] == "1"
path = os.path.join(out, "steps.txt")
done = sum(1 for _ in open(path)) if os.path.exists(path) else 0
with open(os.path.join(out, "attempts.txt"), "a") as f:
    f.write("%s %s from %d\n" % (os.environ["PODS_ATTEMPT"], os.environ["PODS_KIND"], done))
with open(os.path.join(out, "env.json"), "w") as f:
    json.dump(dict(os.environ), f)
if a.checkpoint and first:
    with open(os.path.join(out, "ckpt.pt"), "w") as f:
        f.write("a checkpoint")
print("hello from attempt", os.environ["PODS_ATTEMPT"], flush=True)
for i in range(done, a.steps):
    with open(path, "a", newline="\n") as f:  # the tests count its bytes, on Windows too
        f.write("%d\n" % i)
    time.sleep(a.step_s)
    if a.die_first and first and i >= a.steps // 2:
        if os.name == "nt":
            import subprocess

            subprocess.run(["taskkill", "/F", "/PID", str(os.getppid())])
        else:
            os.kill(os.getppid(), signal.SIGKILL)
        os._exit(1)
if a.leave_writer and first:
    import subprocess

    # Several, beside a file that takes a while to copy, so that every copy sees a change also on a busy
    # computer. They end with their folder.
    with open(os.path.join(out, "big.bin"), "wb") as f:
        f.write(b"0" * 30_000_000)
    for i in range(4):
        subprocess.Popen([sys.executable, "-c", "import sys, time\nend = time.time() + 120\nwhile time.time() < end:\n"
                          " with open(sys.argv[1], 'a') as f: f.write('x')\n time.sleep(0.001)\n", os.path.join(out, "helper-%d.log" % i)],
                         start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.makedirs(os.path.join(out, "sub", "empty"), exist_ok=True)
with open(os.path.join(out, "sub", "model.bin"), "wb") as f:
    f.write(bytes(range(256)) * 2000)
sys.exit(a.exit_first if first and a.exit_first is not None else a.exit)
