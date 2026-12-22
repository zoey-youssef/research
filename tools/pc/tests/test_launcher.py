"""Lifecycle tests of launcher.ps1, run against a temp -Root. They need Windows PowerShell 5.1
(CI's windows-latest, or TheaterPC by hand) and skip elsewhere."""

import ctypes
import glob
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LAUNCHER = os.path.join(os.path.dirname(HERE), "launcher.ps1")
PS = shutil.which("powershell.exe") if os.name == "nt" else None
PS_ARGS = ["-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass"]
BASH = r"C:\Program Files\Git\bin\bash.exe"
STATUS_CONTROL_C_EXIT = -1073741510  # 0xC000013A


def alive(pid):
    k32 = ctypes.windll.kernel32
    h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    code = ctypes.c_ulong()
    k32.GetExitCodeProcess(h, ctypes.byref(code))
    k32.CloseHandle(h)
    return code.value == 259  # STILL_ACTIVE


def start_key(pid):
    """The launcher's identity of a process: its start time, as Start-Key formats it."""
    return subprocess.run(
        [PS] + PS_ARGS + ["-Command",
                          "(Get-Process -Id %d).StartTime.ToUniversalTime().ToString('o')" % pid],
        check=True, capture_output=True, text=True).stdout.strip()


def wait_for(cond, timeout=60, what="condition"):
    end = time.time() + timeout
    while time.time() < end:
        v = cond()
        if v:
            return v
        time.sleep(0.2)
    raise AssertionError("timed out waiting for " + what)


def gated_job(gate, code):
    """A PowerShell command that runs until the file `gate` exists, then exits with `code`. The
    tests that adopt a live job hold it open this way: a fixed sleep raced the launcher's start
    (PowerShell cold-starts slowly on CI), and a job that ended first was settled as interrupted."""
    return ("while (-not (Test-Path -LiteralPath '%s')) { Start-Sleep -Milliseconds 200 }; exit %d"
            % (gate.replace("'", "''"), code))


def dead_pid():
    p = subprocess.Popen(["cmd", "/c", "exit 0"])
    p.wait()
    return p.pid


@unittest.skipUnless(PS, "needs Windows PowerShell")
class LauncherTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="launcher-root-")
        self.out = tempfile.mkdtemp(prefix="launcher-out-")
        self.runs = 0
        # Registered first, so it runs last: after the cleanups that kill processes and close
        # the output files.
        self.addCleanup(shutil.rmtree, self.out, ignore_errors=True)
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

    def cmd(self, *args, delay=0, save=60):
        return [PS] + PS_ARGS + ["-File", LAUNCHER, "-Root", self.root,
                                 "-ExitDelay", str(delay), "-SaveFor", str(save)] + list(args)

    def output(self):
        self.runs += 1
        return open(os.path.join(self.out, "launcher-%d.log" % self.runs), "w")

    def launch(self, *args, delay=0):
        """Runs the launcher to completion; its output goes to a file, since its pipes would be
        inherited by the wrapper and the job."""
        with self.output() as f:
            res = subprocess.run(self.cmd(*args, delay=delay), stdout=f, stderr=f, timeout=180)
        self.assertEqual(res.returncode, 0, self.diag())
        return res

    def popen(self, delay=0, save=60):
        f = self.output()
        self.addCleanup(f.close)
        p = subprocess.Popen(self.cmd(delay=delay, save=save), stdout=f, stderr=f)
        self.addCleanup(lambda: p.poll() is None and p.kill())
        return p

    def gate(self):
        """The path of a file whose creation releases a gated_job; made here when the test ends
        too, so a job left behind by a failure doesn't outlive it."""
        path = os.path.join(self.out, "gate-%d" % self.runs)
        self.runs += 1
        self.addCleanup(lambda: open(path, "w").close())
        return path

    def finished(self, launcher):
        """The launcher's exit code, with the logs in the failure when it hangs."""
        try:
            return launcher.wait(timeout=60)
        except subprocess.TimeoutExpired:
            self.fail("the launcher didn't exit\n" + self.diag())

    def release_once_adopted(self, gate, launcher):
        """Waits for the launcher to log that it adopted the live job, then lets the job exit."""
        def adopted():
            log = os.path.join(self.root, "launcher.log")
            if launcher.poll() is not None:
                raise AssertionError("the launcher exited before adopting the job\n" + self.diag())
            if not os.path.exists(log):
                return False
            with open(log, errors="replace") as f:
                return "adopting" in f.read()
        wait_for(adopted, what="the launcher to adopt the job")
        open(gate, "w").close()

    def diag(self):
        text = []
        for base, _, files in os.walk(self.out):
            for n in files:
                with open(os.path.join(base, n), errors="replace") as f:
                    text.append(n + ":\n" + f.read())
        log = os.path.join(self.root, "launcher.log")
        if os.path.exists(log):
            with open(log, errors="replace") as f:
                text.append("launcher.log:\n" + f.read())
        return "\n".join(text)

    def job(self, name, command, folder="queue", state=None, **extra):
        d = os.path.join(self.root, folder, name)
        os.makedirs(d)
        job = dict(extra)
        if command is not None:
            job["command"] = command
        job.setdefault("resume", "resume_command" in job)
        with open(os.path.join(d, "job.json"), "w") as f:
            json.dump(job, f)
        if state is not None:
            self.write(name, "state.json", state, folder)
        return d

    def write(self, name, file, obj, folder="running"):
        with open(os.path.join(self.root, folder, name, file), "w") as f:
            json.dump(obj, f)

    def read(self, name, file="state.json", folder="done"):
        with open(os.path.join(self.root, folder, name, file), encoding="utf-8") as f:
            return f.read() if file.endswith(".log") else json.loads(f.read())

    def folders(self):
        return {d: sorted(os.listdir(os.path.join(self.root, d)))
                for d in ("incoming", "queue", "running", "done")}

    def interrupted_state(self, **kw):
        st = {"status": "running", "attempts": 1, "resumes": 0, "pid": dead_pid(),
              "proc_start": "2000-01-01T00:00:00.0000000Z",
              "history": [{"attempt": 1, "kind": "start", "started": "2026-01-01T00:00:00Z"}]}
        st.update(kw)
        return st

    # -- start and exit -------------------------------------------------------------------

    def test_success_records_exit_logs_and_env(self):
        self.job("a", ["cmd", "/c", "echo %LAUNCH_KIND% %LAUNCH_ATTEMPT%"])
        self.launch()
        st = self.read("a")
        self.assertEqual((st["status"], st["exit_code"], st["attempts"]), ("succeeded", 0, 1), self.diag())
        self.assertEqual(self.read("a", "stdout-1.log").strip(), "start 1")
        self.assertEqual(self.read("a", "exit-1.json")["exit_code"], 0)
        self.assertEqual(self.folders()["done"], ["a"])

    def test_nonzero_exit_fails_and_is_not_resumed(self):
        self.job("a", ["cmd", "/c", "exit 3"], resume_command=["cmd", "/c", "exit 0"], max_resumes=2)
        self.launch()
        st = self.read("a")
        self.assertEqual((st["status"], st["exit_code"], st["attempts"]), ("failed", 3, 1))

    def test_program_that_does_not_start(self):
        self.job("a", ["no-such-program-c0ffee.exe"])
        self.launch()
        st = self.read("a")
        self.assertEqual(st["status"], "failed")
        self.assertIn("did not start", st["error"])

    def test_invalid_jobs(self):
        self.job("a", None)
        self.job("b", ["cmd", "/c", "exit 0"], resume=True, max_resumes=1)  # no resume_command
        self.launch()
        for name in "ab":
            self.assertEqual(self.read(name)["status"], "invalid", name)
        self.assertIn("resume_command", self.read("b")["error"])

    def test_jobs_run_in_submit_order(self):
        for name in ("20261130T000002Z-b", "20261130T000001Z-a"):
            self.job(name, ["cmd", "/c", "exit 0"])
        self.launch()
        a = self.read("20261130T000001Z-a")["started"]
        b = self.read("20261130T000002Z-b")["started"]
        self.assertLessEqual(a, b)

    # -- interruption and resume -------------------------------------------------------------

    def test_gone_and_not_resumable_is_interrupted(self):
        self.job("a", ["cmd", "/c", "exit 0"], folder="running", state=self.interrupted_state())
        self.launch()
        st = self.read("a")
        self.assertEqual((st["status"], st["attempts"]), ("interrupted", 1))
        self.assertIn("not resumable", st["error"])

    def test_gone_and_resumable_resumes(self):
        self.job("a", ["cmd", "/c", "exit 9"], folder="running", state=self.interrupted_state(),
                 resume_command=["cmd", "/c", "echo %LAUNCH_KIND% %LAUNCH_ATTEMPT%"], max_resumes=2)
        self.launch()
        st = self.read("a")
        self.assertEqual((st["status"], st["attempts"], st["resumes"]), ("succeeded", 2, 1), self.diag())
        self.assertEqual(self.read("a", "stdout-2.log").strip(), "resume 2")

    def test_resumes_used_up_is_interrupted(self):
        self.job("a", ["cmd", "/c", "exit 0"], folder="running",
                 state=self.interrupted_state(attempts=3, resumes=2),
                 resume_command=["cmd", "/c", "exit 0"], max_resumes=2)
        self.launch()
        st = self.read("a")
        self.assertEqual((st["status"], st["attempts"]), ("interrupted", 3))
        self.assertIn("all 2 resumes used", st["error"])

    def test_exit_record_without_a_launcher_is_used(self):
        """The job ended while no launcher was attached: its recorded code counts, no resume."""
        self.job("a", ["cmd", "/c", "exit 0"], folder="running", state=self.interrupted_state(),
                 resume_command=["cmd", "/c", "exit 0"], max_resumes=2)
        self.write("a", "exit-1.json", {"exit_code": 0, "ended": "2026-01-01T00:01:00Z"})
        self.launch()
        st = self.read("a")
        self.assertEqual((st["status"], st["attempts"], st["exit_code"]), ("succeeded", 1, 0))

    def test_termination_code_resumes_only_resumable_jobs(self):
        code = "exit %d" % STATUS_CONTROL_C_EXIT
        self.job("a", ["cmd", "/c", code], resume_command=["cmd", "/c", "exit 0"], max_resumes=1)
        self.job("b", ["cmd", "/c", code])
        self.launch()
        a, b = self.read("a"), self.read("b")
        self.assertEqual((a["status"], a["attempts"], a["resumes"]), ("succeeded", 2, 1), self.diag())
        self.assertEqual((b["status"], b["exit_code"]), ("failed", STATUS_CONTROL_C_EXIT))

    def test_adopts_a_live_job_whose_wrapper_is_gone(self):
        gate = self.gate()
        job = subprocess.Popen([PS] + PS_ARGS + ["-Command", gated_job(gate, 4)])
        self.addCleanup(lambda: job.poll() is None and job.kill())
        self.job("a", ["cmd", "/c", "exit 0"], folder="running", state=self.interrupted_state(),
                 resume_command=["cmd", "/c", "exit 0"], max_resumes=2)
        self.write("a", "attempt-1.json", {"pid": job.pid, "proc_start": start_key(job.pid)})
        launcher = self.popen()
        self.release_once_adopted(gate, launcher)
        self.assertEqual(self.finished(launcher), 0, self.diag())
        st = self.read("a")
        self.assertEqual((st["status"], st["attempts"], st["exit_code"]), ("failed", 1, 4), self.diag())

    def killed_launcher(self, wait_for_exit):
        gate = self.gate()
        self.job("a", [PS, "-NoProfile", "-Command", gated_job(gate, 4)],
                 resume_command=["cmd", "/c", "exit 0"], max_resumes=2)
        first = self.popen()
        attempt = os.path.join(self.root, "running", "a", "attempt-1.json")
        wait_for(lambda: os.path.exists(attempt), what="attempt-1.json")
        first.kill()
        first.wait()
        if wait_for_exit:
            open(gate, "w").close()
            wait_for(lambda: os.path.exists(os.path.join(self.root, "running", "a", "exit-1.json")),
                     what="exit-1.json")
            self.launch()
        else:
            second = self.popen()
            self.release_once_adopted(gate, second)
            self.assertEqual(self.finished(second), 0, self.diag())
        st = self.read("a")
        self.assertEqual((st["status"], st["attempts"], st["exit_code"]), ("failed", 1, 4), self.diag())

    def test_killed_launcher_job_still_running_is_adopted(self):
        self.killed_launcher(wait_for_exit=False)

    def test_killed_launcher_job_ended_meanwhile_keeps_its_code(self):
        self.killed_launcher(wait_for_exit=True)

    def test_shutdown_race_is_an_interruption_not_a_failure(self):
        """The job dies, then its wrapper is killed during the exit delay (a shutdown): no exit
        record, so the launcher leaves the job in running\\ and the next one resumes it."""
        self.job("a", ["cmd", "/c", "exit 5"], resume_command=["cmd", "/c", "exit 0"], max_resumes=1)
        first = self.popen(delay=60)
        attempt = os.path.join(self.root, "running", "a", "attempt-1.json")
        wait_for(lambda: os.path.exists(attempt), what="attempt-1.json")
        with open(attempt, encoding="utf-8") as f:
            child = json.load(f)["pid"]
        wait_for(lambda: not alive(child), what="the job to exit")
        with open(os.path.join(self.root, "running", "a", "state.json"), encoding="utf-8") as f:
            wrapper = json.load(f)["pid"]
        os.kill(wrapper, signal.SIGTERM)  # TerminateProcess
        self.assertEqual(first.wait(timeout=60), 0, self.diag())
        self.assertEqual(self.folders()["running"], ["a"])
        self.assertFalse(os.path.exists(os.path.join(self.root, "running", "a", "exit-1.json")))
        self.launch()
        st = self.read("a")
        self.assertEqual((st["status"], st["attempts"], st["resumes"]), ("succeeded", 2, 1), self.diag())

    def test_move_to_done_blocked_leaves_the_job_in_running(self):
        """A process holding a file in the job folder (an orphaned child's log) blocks the move:
        the launcher settles the job, leaves it in running\\ and exits 0; a later one moves it."""
        self.job("a", ["cmd", "/c", "exit 0"], folder="running", state=self.interrupted_state(),
                 resume_command=["cmd", "/c", "exit 0"], max_resumes=2)
        self.write("a", "exit-1.json", {"exit_code": 0, "ended": "2026-01-01T00:01:00Z"})
        self.job("b", ["cmd", "/c", "exit 0"])
        with open(os.path.join(self.root, "running", "a", "held.log"), "w"):
            self.launch()
            self.assertEqual(self.read("a", folder="running")["status"], "succeeded")
            self.assertEqual((self.folders()["running"], self.folders()["queue"]), (["a"], ["b"]))
            with open(os.path.join(self.root, "launcher.log"), encoding="utf-8") as f:
                self.assertIn("can't move to done", f.read())
        self.launch()
        self.assertEqual(self.folders()["done"], ["a", "b"])
        st = self.read("a")
        self.assertEqual((st["status"], st["attempts"], st["exit_code"]), ("succeeded", 1, 0))

    def test_state_write_waits_for_a_reader(self):
        """A reader holding state.json (as -Status does) when the launcher replaces it: the
        write retries instead of failing the launcher."""
        self.job("a", ["cmd", "/c", "exit 0"], folder="running", state=self.interrupted_state(),
                 resume_command=["cmd", "/c", "exit 0"], max_resumes=2)
        self.write("a", "exit-1.json", {"exit_code": 0, "ended": "2026-01-01T00:01:00Z"})
        state = os.path.join(self.root, "running", "a", "state.json")
        reader = open(state)  # no FILE_SHARE_DELETE, so Replace fails while it's open
        self.addCleanup(reader.close)
        tmp = state + ".*.tmp"

        def release():
            try:
                wait_for(lambda: glob.glob(tmp), what="the launcher's state write")
                time.sleep(1)  # a few failed Replace attempts
            finally:
                reader.close()
        t = threading.Thread(target=release)
        t.start()
        self.launch()
        t.join()
        st = self.read("a")
        self.assertEqual((st["status"], st["exit_code"]), ("succeeded", 0), self.diag())

    # -- crash windows and collisions ---------------------------------------------------------

    def test_settled_job_left_in_running_is_moved_as_is(self):
        self.job("a", ["cmd", "/c", "exit 0"], folder="running",
                 state={"status": "succeeded", "attempts": 1, "resumes": 0, "exit_code": 0},
                 resume_command=["cmd", "/c", "exit 0"], max_resumes=2)
        self.launch()
        st = self.read("a")
        self.assertEqual((st["status"], st["attempts"]), ("succeeded", 1))
        self.assertFalse(os.path.exists(os.path.join(self.root, "done", "a", "stdout-1.log")))

    def test_never_started_job_in_running_starts_fresh(self):
        self.job("a", ["cmd", "/c", "echo %LAUNCH_KIND%"], folder="running")
        self.launch()
        st = self.read("a")
        self.assertEqual((st["status"], st["attempts"], st["resumes"]), ("succeeded", 1, 0))
        self.assertEqual(self.read("a", "stdout-1.log").strip(), "start")

    def test_name_collision_moves_as_dup(self):
        os.makedirs(os.path.join(self.root, "done", "a"))
        self.job("a", ["cmd", "/c", "exit 0"])
        self.launch()
        self.assertEqual(self.folders()["done"], ["a", "a-dup1"])
        self.assertEqual(self.read("a-dup1")["status"], "succeeded")
        self.assertEqual(os.listdir(os.path.join(self.root, "done", "a")), [])

    def test_lock_keeps_a_second_launcher_out(self):
        os.makedirs(self.root, exist_ok=True)
        with open(os.path.join(self.root, "launcher.lock"), "a"):
            self.job("a", ["cmd", "/c", "exit 0"])
            self.launch()
            self.assertEqual(self.folders()["queue"], ["a"])

    def test_status_lists_every_folder(self):
        self.job("i", ["x"], folder="incoming")
        self.job("q", ["x"])
        self.job("d", ["x"], folder="done", state={"status": "failed", "attempts": 1, "exit_code": 3})
        res = subprocess.run(self.cmd("-Status"), capture_output=True, text=True, timeout=60)
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertFalse(data["launcher_running"])
        rows = {j["id"]: j for j in data["jobs"]}
        self.assertEqual({k: (v["folder"], v["status"]) for k, v in rows.items()},
                         {"i": ("incoming", "incoming"), "q": ("queue", "queued"), "d": ("done", "failed")})
        self.assertEqual(rows["d"]["exit_code"], 3)


    # -- requests: cancel and prune -------------------------------------------------------------

    def request(self, *args):
        """Runs a request mode; returns (exit code, parsed stdout or stderr)."""
        res = subprocess.run(self.cmd(*args), capture_output=True, text=True, timeout=120)
        return res.returncode, (json.loads(res.stdout) if res.returncode == 0 else res.stderr)

    def handled(self):
        d = os.path.join(self.root, "requests", "done")
        out = []
        for n in sorted(os.listdir(d)):
            with open(os.path.join(d, n), encoding="utf-8") as f:
                out.append(json.load(f))
        return out

    def test_cancel_queued_job(self):
        self.job("a", ["cmd", "/c", "echo ran"])
        code, data = self.request("-Cancel", "a")
        self.assertEqual((code, data["folder"]), (0, "queue"), data)
        self.assertEqual(len(os.listdir(os.path.join(self.root, "requests"))), 2)  # the request, done\
        self.launch()
        st = self.read("a")
        self.assertEqual((st["status"], st["attempts"]), ("cancelled", 0), self.diag())
        self.assertFalse(os.path.exists(os.path.join(self.root, "done", "a", "stdout-1.log")))
        [h] = self.handled()
        self.assertEqual((h["request"]["job"], h["result"]), ("a", "cancelled while queued"))
        self.assertEqual(os.listdir(os.path.join(self.root, "requests")), ["done"])

    def test_cancelled_job_left_in_queue_is_never_run(self):
        """Cancelled while queued, but the move to done failed: the next launcher moves it to done
        instead of running it."""
        self.job("a", ["cmd", "/c", "echo ran"],
                 state={"status": "cancelled", "attempts": 0, "ended": "2026-01-01T00:00:00Z"})
        self.launch()
        st = self.read("a")
        self.assertEqual((st["status"], st["attempts"]), ("cancelled", 0), self.diag())
        self.assertFalse(os.path.exists(os.path.join(self.root, "done", "a", "stdout-1.log")))
        self.assertEqual(os.listdir(os.path.join(self.root, "queue")), [])

    def test_cancel_refuses_what_it_cannot_cancel(self):
        self.job("d", ["x"], folder="done", state={"status": "failed", "attempts": 1})
        for jid in ("nope", "d", "a b", "..\\done\\d"):
            code, err = self.request("-Cancel", jid)
            self.assertEqual(code, 2, jid)
        self.assertEqual(os.listdir(os.path.join(self.root, "requests")), ["done"])

    def test_cancel_kills_the_running_tree_and_never_resumes(self):
        """A launcher waiting on job a acts on requests: it cancels queued b at once, then a,
        killing a's wrapper, its process and the grandchild a started."""
        grandchild = ("$c = Start-Process -PassThru -NoNewWindow powershell -ArgumentList "
                      "'-NoProfile','-Command','Start-Sleep 120'; "
                      "[IO.File]::WriteAllText('child.pid', [string]$c.Id); Start-Sleep 120")
        self.job("a", [PS, "-NoProfile", "-Command", grandchild],
                 resume_command=["cmd", "/c", "exit 0"], max_resumes=2)
        self.job("b", ["cmd", "/c", "exit 0"])
        first = self.popen()
        pidfile = os.path.join(self.root, "running", "a", "child.pid")
        wait_for(lambda: os.path.exists(pidfile) and os.path.getsize(pidfile), what="child.pid")
        with open(pidfile) as f:
            child = int(f.read())
        self.addCleanup(lambda: alive(child) and os.kill(child, signal.SIGTERM))
        with open(os.path.join(self.root, "running", "a", "attempt-1.json"), encoding="utf-8") as f:
            job_pid = json.load(f)["pid"]
        with open(os.path.join(self.root, "running", "a", "state.json"), encoding="utf-8") as f:
            wrapper = json.load(f)["pid"]

        self.assertEqual(self.request("-Cancel", "b")[0], 0)
        wait_for(lambda: os.path.exists(os.path.join(self.root, "done", "b")), what="b cancelled")
        self.assertTrue(alive(job_pid))
        self.assertEqual(self.request("-Cancel", "a")[0], 0)
        self.assertEqual(first.wait(timeout=90), 0, self.diag())

        st = self.read("a")
        self.assertEqual((st["status"], st["attempts"], st["resumes"]), ("cancelled", 1, 0), self.diag())
        self.assertNotIn("error", st)
        self.assertIn("cancelled", st["history"][-1])
        self.assertEqual(self.read("b")["status"], "cancelled")
        for pid in (wrapper, job_pid, child):
            self.assertFalse(alive(pid), pid)
        self.assertEqual([h["result"] for h in self.handled()], ["cancelled while queued", "cancelling"])

    def scheduler_job(self, trainer, python):
        """A job as an experiment's: Git Bash runs a script that runs a scheduler, which starts a
        trainer (``trainer``: its code, with `boss_gone`) and writes both pids. Returns them."""
        d = self.job("a", None, folder="incoming")
        with open(os.path.join(d, "trainer.py"), "w") as f:
            f.write("""import ctypes, os, sys, time
def boss_gone():
    k32 = ctypes.windll.kernel32
    h = k32.OpenProcess(0x1000, False, int(sys.argv[1]))
    code = ctypes.c_ulong()
    ok = h and k32.GetExitCodeProcess(h, ctypes.byref(code)) and code.value == 259
    if h: k32.CloseHandle(h)
    return not ok
""" + trainer)
        with open(os.path.join(d, "scheduler.py"), "w") as f:
            f.write("""import os, subprocess, sys, time
p = subprocess.Popen([sys.executable, "trainer.py", str(os.getpid())])
with open("pids.tmp", "w") as f: f.write("%d %d" % (os.getpid(), p.pid))
os.rename("pids.tmp", "pids")
time.sleep(120)
""")
        with open(os.path.join(d, "run.sh"), "w", newline="\n") as f:
            f.write('"$1" scheduler.py\n"$1" -c "open(\'went-on\', \'w\')"\n')
        with open(os.path.join(d, "job.json"), "w") as f:
            json.dump({"command": [BASH, "run.sh", python.replace("\\", "/")], "resume": False}, f)
        os.rename(d, os.path.join(self.root, "queue", "a"))
        return os.path.join(self.root, "running", "a", "pids")

    def start_scheduler_job(self, trainer, save, python):
        """(the launcher, [the scheduler's pid, the trainer's])."""
        if not os.path.exists(BASH):
            self.skipTest("needs Git Bash")
        for folder in ("incoming", "queue"):
            os.makedirs(os.path.join(self.root, folder), exist_ok=True)
        pidfile = self.scheduler_job(trainer, python)
        launcher = self.popen(save=save)
        try:
            wait_for(lambda: os.path.exists(pidfile), what="the scheduler")
        except AssertionError as e:
            self.fail("%s\n%s" % (e, self.diag()))
        with open(pidfile) as f:
            pids = [int(x) for x in f.read().split()]
        for pid in pids:
            self.addCleanup(lambda pid=pid: alive(pid) and os.kill(pid, signal.SIGTERM))
        time.sleep(2)  # the trainer is up
        return launcher, pids

    def cancel_scheduler_job(self, trainer, save, python):
        launcher, pids = self.start_scheduler_job(trainer, save, python)
        self.assertEqual(self.request("-Cancel", "a")[0], 0)
        self.assertEqual(launcher.wait(timeout=120), 0, self.diag())
        st = self.read("a")
        self.assertEqual(st["status"], "cancelled", self.diag())
        self.assertNotIn("error", st)
        self.assertNotIn("left", st)
        self.assertFalse(os.path.exists(os.path.join(self.root, "done", "a", "went-on")))
        for pid in pids:
            self.assertFalse(alive(pid), self.diag())

    SAVES = """
while not boss_gone(): time.sleep(0.1)
time.sleep(1)
open("saved", "w").close()
"""

    def test_cancel_reaches_git_bashs_children_and_lets_them_save(self):
        self.cancel_scheduler_job(self.SAVES, 60, sys.executable)
        self.assertTrue(os.path.exists(os.path.join(self.root, "done", "a", "saved")), self.diag())

    def test_cancel_with_a_venvs_python(self):
        """Its python.exe is a stub with the real Python below it, as in TheaterPC's runs."""
        venv = os.path.join(self.out, "venv")
        subprocess.run([sys.executable, "-m", "venv", "--without-pip", venv], check=True)
        self.cancel_scheduler_job(self.SAVES, 60, os.path.join(venv, "Scripts", "python.exe"))
        self.assertTrue(os.path.exists(os.path.join(self.root, "done", "a", "saved")), self.diag())

    def test_cancel_kills_what_does_not_leave(self):
        self.cancel_scheduler_job("time.sleep(120)\n", 2, sys.executable)

    def test_cancel_requested_job_is_ended_by_the_next_launcher(self):
        """A launcher took the cancel but died before ending the job: the next one kills the job
        (here adopted from attempt-1.json) and ends it cancelled, not resumed."""
        job = subprocess.Popen([PS] + PS_ARGS + ["-Command", "Start-Sleep 120"])
        self.addCleanup(lambda: job.poll() is None and job.kill())
        self.job("a", ["cmd", "/c", "exit 0"], folder="running",
                 state=self.interrupted_state(cancel_requested="2026-01-01T00:00:00Z"),
                 resume_command=["cmd", "/c", "exit 0"], max_resumes=2)
        self.write("a", "attempt-1.json", {"pid": job.pid, "proc_start": start_key(job.pid)})
        self.job("b", ["cmd", "/c", "exit 0"], folder="running",
                 state=self.interrupted_state(cancel_requested="2026-01-01T00:00:00Z"),
                 resume_command=["cmd", "/c", "exit 0"], max_resumes=2)
        self.launch()
        job.wait(timeout=30)  # killed by the launcher, or this times out
        for name in "ab":
            st = self.read(name)
            self.assertEqual((st["status"], st["attempts"]), ("unknown", 1), self.diag())  # the wrapper was gone
            self.assertIn("none that was is still running", st["error"])

    def test_cancel_leaves_a_reused_pid_alone(self):
        """A pid on record that another process has now (its start time differs) isn't touched."""
        other = subprocess.Popen([PS] + PS_ARGS + ["-Command", "Start-Sleep 120"])
        self.addCleanup(lambda: other.poll() is None and other.kill())
        self.job("a", ["cmd", "/c", "exit 0"], folder="running", state=self.interrupted_state(
            cancel_requested="2026-01-01T00:00:00Z",
            left=[{"pid": other.pid, "proc_start": "2000-01-01T00:00:00.0000000Z", "name": "python"}]))
        self.write("a", "attempt-1.json", {"pid": other.pid, "proc_start": "2000-01-01T00:00:00.0000000Z"})
        self.launch()
        self.assertIsNone(other.poll())
        self.assertEqual(self.read("a")["status"], "unknown", self.diag())

    def test_a_launcher_that_dies_during_the_cancel(self):
        """While the trainer has time to save, the launcher is killed. The next one finds the trainer on
        record, though its parents and the job object's name are gone, stops it, and doesn't say cancelled."""
        first, (scheduler, trainer) = self.start_scheduler_job("time.sleep(120)\n", save=60, python=sys.executable)
        self.assertEqual(self.request("-Cancel", "a")[0], 0)
        wait_for(lambda: not alive(scheduler), what="the scheduler to be stopped")
        self.assertTrue(alive(trainer), self.diag())
        first.kill()
        first.wait()
        self.assertEqual(self.popen(save=1).wait(timeout=120), 0, self.diag())
        self.assertFalse(alive(trainer), self.diag())
        self.assertEqual(self.read("a")["status"], "unknown", self.diag())

    def done_job(self, name, ended):
        state = {"status": "succeeded", "attempts": 1}
        if ended:
            state["ended"] = ended
        d = self.job(name, ["x"], folder="done", state=state)
        with open(os.path.join(d, "stdout-1.log"), "w") as f:
            f.write("log")
        return d

    def test_prune_deletes_old_done_jobs_only(self):
        outside = tempfile.mkdtemp(prefix="launcher-outside-")
        self.addCleanup(shutil.rmtree, outside, ignore_errors=True)
        with open(os.path.join(outside, "keep.txt"), "w") as f:
            f.write("keep")
        with open(os.path.join(outside, "state.json"), "w") as f:
            json.dump({"status": "succeeded", "ended": "2000-01-01T00:00:00Z"}, f)
        old = self.done_job("20000101T000000Z-old", "2000-01-01T00:01:00Z")
        os.makedirs(os.path.join(old, "sub", "deeper"))
        subprocess.run(["cmd", "/c", "mklink", "/J", os.path.join(old, "sub", "link"), outside],
                       check=True, capture_output=True)
        self.done_job("20000101T000001Z-old2", "2000-01-01T00:02:00Z")
        self.done_job("20990101T000000Z-new", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        self.done_job("20000101T000002Z-undated", None)
        subprocess.run(["cmd", "/c", "mklink", "/J",
                        os.path.join(self.root, "done", "20000101T000003Z-link"), outside],
                       check=True, capture_output=True)
        self.job("20000101T000004Z-queued", ["cmd", "/c", "exit 0"],
                 state={"status": "queued", "ended": "2000-01-01T00:00:00Z"})
        os.makedirs(os.path.join(self.root, "requests", "done"))
        stale = os.path.join(self.root, "requests", "done", "20000101T000000000Z-1-cancel.json")
        with open(stale, "w") as f:
            json.dump({"result": "x"}, f)
        os.utime(stale, (946684800, 946684800))

        code, data = self.request("-Prune", "7", "-DryRun")
        self.assertEqual(code, 0, data)
        self.assertIsNone(data["request"])
        ids = ["20000101T000000Z-old", "20000101T000001Z-old2"]
        self.assertEqual([c["id"] for c in data["candidates"]], ids)
        self.assertEqual(os.listdir(os.path.join(self.root, "requests")), ["done"])

        code, data = self.request("-Prune", "7")
        self.assertEqual((code, [c["id"] for c in data["candidates"]]), (0, ids))
        self.launch()
        self.assertEqual(self.folders()["done"], ["20000101T000002Z-undated", "20000101T000003Z-link",
                                                  "20000101T000004Z-queued", "20990101T000000Z-new"])
        self.assertEqual(sorted(os.listdir(outside)), ["keep.txt", "state.json"])
        [h] = self.handled()
        self.assertEqual((h["result"]["deleted"], h["result"]["failed"]), (ids, []))
        self.assertFalse(os.path.exists(stale))

    def test_prune_needs_a_day(self):
        self.assertEqual(self.request("-Prune", "0")[0], 2)

    def test_bad_requests_are_recorded_not_fatal(self):
        reqs = os.path.join(self.root, "requests")
        os.makedirs(reqs, exist_ok=True)
        for name, body in (("1-a.json", '{"action": "explode"}'), ("2-b.json", "not json"),
                           ("3-c.json", '{"action": "prune", "older_than_days": "x; rm"}'),
                           ("4-d.json", '{"action": "cancel", "job": "..\\\\done"}')):
            with open(os.path.join(reqs, name), "w") as f:
                f.write(body)
        self.job("a", ["cmd", "/c", "exit 0"])
        self.launch()
        self.assertEqual(self.read("a")["status"], "succeeded")
        results = [h["result"] for h in self.handled()]
        self.assertIn("unknown action", results[0])
        self.assertIn("error", results[1])
        self.assertIn("whole number", results[2])
        self.assertIn("not a job id", results[3])

    def test_status_lists_pending_requests(self):
        self.job("q", ["x"])
        self.assertEqual(self.request("-Cancel", "q")[0], 0)
        res = subprocess.run(self.cmd("-Status"), capture_output=True, text=True, timeout=60)
        data = json.loads(res.stdout)
        reqs = data["requests"] if isinstance(data["requests"], list) else [data["requests"]]
        self.assertEqual(len(reqs), 1)
        self.assertTrue(reqs[0].endswith("-cancel.json"))


if __name__ == "__main__":
    unittest.main()
