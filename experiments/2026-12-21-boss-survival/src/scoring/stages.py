"""Runs the stages: worker processes under a watch on memory, disk and time, the two harness
builds, and what is carried from one stage to the next."""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import time

GB = 1e9
START_FREE_GB = 4.0
"""The supervisor's figure for this run (plan.md said 5.5; results.md says so)."""
STOP_FREE_GB = 3.0
MEMORY_GB = 16.0
POLL_S = 2.0
WORKERS = 3


class Stopped(RuntimeError):
    """A limit was reached: nothing is wrong with what is done, and --resume goes on."""


class StageFailed(RuntimeError):
    pass


def free_gb(path):
    return shutil.disk_usage(path).free / GB


def memory_gb():
    """The private memory of this process and all it started."""
    import psutil
    from gthrun import memguard

    return memguard.tree_memory(psutil.Process())[0] / GB


class Watchdog:
    """``limit_s``: the most the run may take over all its invocations. ``free`` and ``memory``
    are replaced by the smoke."""

    def __init__(self, folder, *, spent, limit_s, free=free_gb, memory=memory_gb):
        self.folder, self.spent, self.limit_s, self.free, self.memory = folder, spent, limit_s, free, memory
        self.peak = 0.0

    def before_start(self):
        free = self.free(self.folder)
        if free < START_FREE_GB:
            raise Stopped("%.1f GB of disk free: the run needs %.1f to start" % (free, START_FREE_GB))

    def look(self):
        free, used = self.free(self.folder), self.memory()
        self.peak = max(self.peak, used)
        if free < STOP_FREE_GB:
            raise Stopped("%.1f GB of disk free: the run stops at %.1f" % (free, STOP_FREE_GB))
        if used > MEMORY_GB:
            raise Stopped("%.1f GB of memory in use: the run stops at %.0f" % (used, MEMORY_GB))
        if self.spent() > self.limit_s:
            raise Stopped("the run has taken %.0f min, twice its share of the budget" % (self.spent() / 60))


class Stages:
    """``ctx``: what every job gets ({"game", "where", "data", "events"}); ``path``: the folders to
    put first on the workers' sys.path; ``beat``: called now and then while a stage runs."""

    def __init__(self, work, watchdog, *, beat, workers=WORKERS):
        self.work, self.watchdog, self.beat, self.workers = work, watchdog, beat, workers
        self.seconds = {}
        self.data = os.path.join(work, "data")
        os.makedirs(self.data, exist_ok=True)

    def done_dir(self, name):
        return os.path.join(self.work, "done", name)

    def run(self, name, fn, jobs, *, ctx, path, threads=0, workers=None, die_on=None):
        """Runs the jobs that aren't done; returns {id: result} of all of them. ``threads``: torch's
        in each worker; 0: the workers don't need torch."""
        ids = [j["id"] for j in jobs]
        if len(set(ids)) != len(ids):
            raise ValueError("%s: two jobs of one name" % name)
        done = self.done_dir(name)
        t0 = time.time()
        if any(not os.path.exists(os.path.join(done, i + ".json")) for i in ids):
            spec = os.path.join(self.work, name + ".json")
            with open(spec, "w", encoding="utf-8") as f:
                json.dump({"fn": fn, "jobs": jobs, "ctx": ctx, "path": path, "threads": threads, "workers": min(workers or self.workers, len(jobs)), "done": done, "die_on": die_on}, f)
            print("stage %s: %d jobs" % (name, len(jobs)), flush=True)
            here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "worker.py")
            self.watched([sys.executable, "-I", "-B", "-u", "-X", "utf8", here, spec], "stage %s" % name)
        self.seconds[name] = round(time.time() - t0, 1)
        out = {}
        for i in ids:
            with open(os.path.join(done, i + ".json"), encoding="utf-8") as f:
                out[i] = json.load(f)
        return out

    def watched(self, command, what, *, env=None, cwd=None):
        """Runs a command in a process group of its own, and kills the group when a limit is
        reached or this process is interrupted."""
        p = subprocess.Popen(command, start_new_session=True, env=env, cwd=cwd, stderr=subprocess.STDOUT, stdout=None)
        last = time.time()
        try:
            while True:
                try:
                    code = p.wait(POLL_S)
                    break
                except subprocess.TimeoutExpired:
                    self.watchdog.look()
                    if time.time() - last > 30:
                        self.beat()
                        last = time.time()
        except BaseException:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass  # it ended by itself; macOS says EPERM for a group of unreaped processes
            finally:
                p.wait()
            raise
        self.beat()
        if code:
            raise StageFailed("%s ended with exit code %d" % (what, code))

    def once(self, name, make, *, folder=None):
        """``make()`` unless its done file exists (in ``folder``: a build's, which a fresh start
        keeps); returns its JSON result."""
        p = os.path.join(folder or self.done_dir("once"), name + ".json")
        if not os.path.exists(p):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            t0 = time.time()
            result = make()
            self.seconds[name] = round(time.time() - t0, 1)
            with open(p + ".part", "w", encoding="utf-8") as f:
                json.dump(result, f)
            os.replace(p + ".part", p)
        with open(p, encoding="utf-8") as f:
            return json.load(f)

    # --- Builds --------------------------------------------------------------------------------

    def harness(self, source, commit):
        """The harness at ``commit``, cloned from the local checkout ``source`` and built into its
        own python/ folder, offline. Returns the clone."""
        clone = os.path.join(self.work, "builds", "harness-" + commit[:7])

        def build():
            shutil.rmtree(clone, ignore_errors=True)
            os.makedirs(os.path.dirname(clone), exist_ok=True)
            self.watched(["git", "clone", "--quiet", "--no-checkout", source, clone], "cloning the harness")
            self.watched(["git", "-C", clone, "checkout", "--quiet", "--detach", commit], "checking out the harness")
            bin_dir = os.path.dirname(sys.executable)
            env = {
                **os.environ, "VIRTUAL_ENV": os.path.dirname(bin_dir), "PATH": bin_dir + os.pathsep + os.environ["PATH"],
                "CARGO_TARGET_DIR": os.path.join(self.work, "builds", "target"), "CARGO_NET_OFFLINE": "true", "UV_OFFLINE": "1",
            }
            self.watched([os.path.join(bin_dir, "maturin"), "develop", "--quiet", "--release", "--uv"], "building the harness", env=env, cwd=clone)
            return {"commit": commit}

        self.once("harness-" + commit[:7], build, folder=os.path.join(self.work, "builds", "done"))
        return clone

    def old_code(self, repo, commit, folders):
        """The research repo's ``folders`` as they were at ``commit``. Returns their parent."""
        out = os.path.join(self.work, "builds", "research-" + commit[:7])

        def extract():
            shutil.rmtree(out, ignore_errors=True)
            os.makedirs(out)
            archive = out + ".tar"
            self.watched(["git", "-C", repo, "archive", "-o", archive, commit, *folders], "reading the old code")
            self.watched(["tar", "-xf", archive, "-C", out], "unpacking the old code")
            os.remove(archive)
            return {"commit": commit}

        self.once("research-" + commit[:7], extract, folder=os.path.join(self.work, "builds", "done"))
        return out
