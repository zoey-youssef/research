"""Every call that `run` makes to the world (the provider, ssh, scp, this computer's disk), failing once and
failing for good: what `run` does, and what is left billing. docs/pods.md, "When something keeps
failing", is this file in words. The provider under test is support.PROVIDER."""

import errno
import json
import os
import subprocess
import sys
import threading
import time
import unittest
from unittest import mock

from pods import cli, copies, joblist, money, remote, runner
from pods import state as S
from pods.tests.cloud import OPS
from pods.tests.support import PROVIDER, SLOW, CloudTest, FakeDeps, job, make_folder, a_list, run_args

DRIVE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "drive.py")
TIMER = 6 * SLOW
EVER = 10 ** 6
FULL = OSError(errno.ENOSPC, "No space left on device")
PHASES = ["creating", "starting", "setup", "running", "final", "deleting", "gone"]
LONG = ["1000", "--step-s", "0.05"]


class Failures(CloudTest):
    def phase(self, name="one"):
        pods = [p for p in (self.state() or {"pods": []})["pods"] if p["job"] == name]
        return pods[-1]["phase"] if pods else None

    def patch(self, *a, **k):
        p = mock.patch.object(*a, **k)
        p.start()
        self.addCleanup(p.stop)

    def short(self, jobs=None, **kw):
        """A list whose pods end by their own timer within seconds, and their stop time soon after."""
        self.patch(joblist, "STOP_AFTER_TIMER_S", 1)
        self.patch(PROVIDER, "stop_slack_s", 0.5)
        kw = dict({"replacements": 0, "start_minutes": 3 * SLOW / 60, "gpu_wait_minutes": 0}, **kw)
        self.write(jobs or [job(hours=TIMER / 1.5 / 3600)], **kw)

    def fail_while(self, ops, when, what="fail"):
        """The calls in `ops` fail whenever `when()`."""
        take = self.cloud.take
        self.cloud.take = lambda op: what if op in ops and when() else take(op)

    def seen(self, phase):
        """Whether the first pod has come as far as `phase`."""
        return lambda: self.phase() in PHASES[PHASES.index(phase):]

    def ends(self, code, made=1, deletes=None):
        """Runs the list: the exit code, the pods made, and how many deletes went through. None is
        ever left here; the last were ended by their own timer if not by us."""
        self.assertEqual(self.run_list(), code, self.out)
        self.assertEqual(len(self.cloud.made), made, self.out)
        self.assertEqual(len(self.cloud.deletes), made if deletes is None else deletes, self.out)
        self.cloud.tick()
        self.assertEqual(self.cloud.pods, {}, self.out)

    def disk_fails(self, when):
        """Writing state.json fails whenever `when(thread is the main one, what is written)`, which
        may say "for good"."""
        real, good = S.write_json, []

        def write(path, data):
            if "pods" in data:
                now = good or when(threading.current_thread() is threading.main_thread(), data)
                if now == "for good":
                    good.append(1)
                if now:
                    raise FULL
            real(path, data)
        self.patch(S, "write_json", write)


class TestOnce(Failures):
    def test_every_remote_call(self):
        """One failure costs nothing but time: one pod, one attempt, every result."""
        api = [(op, what) for op in OPS for what in ("drop before", "drop after", "busy")]
        api += [("get", "refused"), ("delete", "refused"), ("billed", "refused")]
        pod = [("ssh", "fail"), ("scp-put", "fail"), ("scp-put", "corrupt"), ("scp-get", "fail"), ("scp-get", "corrupt")]
        pod += [("agent-" + a, w) for a in ("probe", "poll", "have", "accept", "start", "stop", "snapshot") for w in ("fail", "lost answer")]
        for op, what in api + pod:
            with self.alone(op=op, what=what):
                self.write([job()], unreachable_minutes=1)
                self.cloud.fault(op, self.cloud.TRIES if op in OPS and op != "create" and what != "busy" else 1, what)
                self.ends(0)
                self.assertEqual(self.cloud.faults[0][1], 0, "the fault never came")
                self.assertEqual(self.result("one", "output/attempts.txt").splitlines(), ["1 start from 0"])

    def test_every_state_write(self):
        for n in range(1, 13):
            with self.alone(n=n):
                self.write([job()])
                left = [n]

                def when(main, data):
                    left[0] -= 1
                    return left[0] == 0
                self.disk_fails(when)
                self.ends(0)
                self.assertLessEqual(left[0], 0)

    def test_every_local_file(self):
        for what in ("job.json", "input", "copy", "old copy", "unpack"):
            with self.alone(what=what):
                self.write([job(args=["20", "--step-s", "0.05"])], copy_minutes=0.005)
                done = self.local_fails(what, 1)
                self.ends(0)
                self.assertTrue(done)

    def local_fails(self, what, times):
        mod, name, hit = {
            "job.json": (S, "write_json", lambda a: a[0].endswith("job.json")),
            "input": (copies, "sha256", lambda a: a[0].endswith("job.py")),
            "copy": (copies, "flush", lambda a: "incoming" in a[0]),
            "old copy": (copies, "drop_others", lambda a: True),
            "unpack": (copies, "unpack", lambda a: True)}[what]
        real, done = getattr(mod, name), []

        def f(*a):
            if hit(a) and len(done) < times:
                done.append(1)
                raise FULL
            return real(*a)
        self.patch(mod, name, f)
        return done


class TestForGood(Failures):
    """What never works again. Where results may be on the pod it is never deleted (deletes=0): its
    own timer ends it."""

    local_fails = TestOnce.local_fails

    # The provider's calls.

    def test_list(self):
        for what, code in (("busy", 2), ("refused", 2)):
            with self.alone(what=what):
                self.short()
                self.cloud.fault("list", EVER, what)
                self.ends(code, made=0)

    def test_list_once_a_pod_is_there(self):
        # It can't be confirmed that the pod is gone, so 4, though the delete went through.
        self.short()
        self.fail_while(["list"], self.seen("running"), "busy")
        self.ends(4)
        self.assertEqual(self.state()["jobs"]["one"]["status"], "succeeded")

    def test_balance(self):
        for what in ("busy", "refused"):
            with self.alone(what=what):
                self.short()
                self.cloud.fault("balance", EVER, what)
                self.ends(3, made=0)

    def test_billing(self):
        for what in ("busy", "refused"):
            with self.alone(what=what):
                self.short([job()])
                self.cloud.fault("billed", EVER, what)
                self.ends(0)

    def test_create(self):
        for what, code in (("busy", 4), ("refused", 3), ("no machine", 3)):
            with self.alone(what=what):
                self.short()
                self.cloud.fault("create", EVER, what)
                self.ends(code, made=0)

    def test_look_while_starting(self):
        for what in ("busy", "refused"):
            with self.alone(what=what):
                self.short()
                self.cloud.fault("get", EVER, what)
                self.ends(4)

    def test_delete(self):
        for what in ("busy", "refused", "ignored"):
            with self.alone(what=what):
                self.write([job()])
                self.cloud.fault("delete", EVER, what)
                if what == "busy":  # no refusal: tried until its stop time
                    self.short()
                    self.ends(0, deletes=0)
                else:
                    self.assertEqual(self.run_list(), 4, self.out)
                    self.assertIn("PODS MAY STILL BE BILLING: test-one-1", self.out)
                    self.assertEqual(self.state()["jobs"]["one"]["status"], "succeeded")

    def test_everything_at_the_provider_while_running(self):
        self.short()
        self.fail_while(["list", "get", "delete", "billed"], self.seen("running"), "drop before")
        self.ends(4, deletes=0)  # the results are here, the pod went by its timer, and nobody can confirm it
        self.assertEqual(self.state()["jobs"]["one"]["status"], "succeeded")
        self.assertTrue(self.safe_now()["one"])

    # ssh and scp.

    def test_nothing_gets_through_while_starting(self):
        for op in ("ssh", "scp", "scp-put", "agent-probe"):
            with self.alone(op=op):
                self.short()
                self.cloud.fault(op, EVER)
                self.ends(3)
                self.assertIn("didn't come up", self.out)

    def test_setup(self):
        # Nothing has run, so the pod goes soon, not at its timer.
        for op in ("agent-poll", "agent-have", "agent-accept"):
            with self.alone(op=op):
                self.write([job()], replacements=0)
                self.cloud.fault(op, EVER)
                self.ends(3)
                self.assertIn("can't be started", self.out)

    def test_start(self):
        # An answer that never comes may hide a running job, so it is copied back first.
        for what in ("fail", "lost answer"):
            with self.alone(what=what):
                self.write([job()], replacements=0, unreachable_minutes=1)
                self.cloud.fault("agent-start", EVER, what)
                self.ends(3 if what == "fail" else 0)
                self.assertIn("one", self.cloud.deletes[0][1])

    def test_restore(self):
        self.write([job(args=["6", "--exit-first", "75"])])
        self.cloud.fault("agent-restore", EVER)
        self.ends(3, made=2)
        self.assertIn("out of replacements", self.state()["jobs"]["one"]["why"])
        self.assertEqual([d[1]["one"] for d in self.cloud.deletes], [12, 12])  # the copy from before stays

    def test_while_running(self):
        for op in ("ssh", "agent-poll"):
            with self.alone(op=op):
                self.short()
                self.fail_while([op], self.seen("running"))
                self.ends(3, deletes=0)

    def test_ssh_goes_from_this_computer(self):
        self.short()
        on = self.seen("running")
        call = remote.Remote._call
        self.patch(remote.Remote, "_call", staticmethod(lambda cmd, *a: call(["/nonexistent/ssh"] if on() else cmd, *a)))
        self.ends(3, deletes=0)
        self.assertIn("didn't start", self.out)

    def test_copying_back(self):
        for op in ("scp-get", "agent-snapshot"):
            with self.alone(op=op):
                self.short()
                self.cloud.fault(op, EVER)
                self.ends(3, deletes=0)
                self.assertIn("NOT SAFE", self.out)

    def test_stop_of_a_job_that_is_over(self):
        self.short([job()])
        self.cloud.fault("agent-stop", EVER)
        self.ends(0)

    def test_stop_of_a_job_that_runs(self):
        self.short([job(args=LONG, hours=TIMER / 1.5 / 3600)])
        self.cloud.fault("agent-stop", EVER)
        self.ends(3, deletes=0)

    def test_a_pod_that_outlives_its_timer_and_its_stop_time(self):
        for op in ("scp-get", "ssh", "agent-poll"):
            with self.alone(op=op):
                self.short()
                add = self.cloud.add

                def immortal(*a, **k):
                    i = add(*a, **k)
                    self.cloud.pods[i].update(timer_s=1e9, stop_at=1e12)
                    return i
                self.cloud.add = immortal
                self.fail_while([op], self.seen("running"))
                self.ends(3)
                self.assertGreater(time.time(), self.state()["pods"][0]["stop_at"])

    # This computer.

    def test_state(self):
        """(when its writes start to fail) -> exit code, pods made, deletes."""
        def phase(*names):
            return lambda main, data: any(p["phase"] in names for p in data["pods"])
        for name, when, code, made, deletes in (
                ("from the start", lambda main, data: True, 3, 0, 0),
                ("opening a pod", lambda main, data: bool(data["pods"]), 3, 0, 0),
                ("asking for it", lambda main, data: any(p["sent"] for p in data["pods"]), 3, 0, 0),
                ("hearing of it", phase("starting"), 4, 1, 1),
                ("setting it up", phase("setup"), 4, 1, 1),
                ("running", phase("running"), 4, 1, 0),
                ("the job's end", phase("final"), 4, 1, 0),
                ("after the last copy", phase("deleting"), 4, 1, 0),
                ("the pod's end", phase("gone"), 4, 1, 1)):
            with self.alone(name):
                # Ten slow failures after `start_minutes` must fit in the timer where the pod is deleted.
                self.short([job(hours=3 * TIMER / 1.5 / 3600)] if name in ("hearing of it", "setting it up") else None)
                self.disk_fails(lambda main, data, when=when: when(main, data) and "for good")
                self.ends(code, made, deletes)

    def test_files(self):
        for what, code, made, deletes in (("job.json", 3, 1, 1), ("input", 3, 0, 0), ("copy", 3, 1, 0), ("old copy", 0, 1, 1), ("unpack", 1, 1, 1)):
            with self.alone(what=what):
                self.short()
                self.local_fails(what, EVER)
                self.ends(code, made, deletes)

    def test_an_input_that_is_gone_holds_no_other_job_back(self):
        self.write([job(), job("two", inputs={"job.py": "gone.py"})], max_pods=1)
        self.assertEqual(self.run_list(), 3, self.out)
        self.assertEqual({n: j["status"] for n, j in self.state()["jobs"].items()}, {"one": "succeeded", "two": "queued"})

    def test_log(self):
        # Review 1, H1: a log that can't be written ended the threads, the main one included.
        self.write([job()])
        os.makedirs(os.path.join(self.d, "list", "run.log"))  # opening it fails
        self.ends(0)

    def test_stdout(self):
        self.write([job()])
        out = mock.Mock(write=mock.Mock(side_effect=BrokenPipeError()))
        with mock.patch.object(sys, "stdout", out):
            code = cli.main(run_args(self.d), FakeDeps(self.cloud.url))
        self.assertEqual((code, self.cloud.pods), (0, {}))

    def test_lock(self):
        self.write([job()])
        with mock.patch.object(S, "RunLock", side_effect=S.StateError("another `run` of this list is going")):
            self.ends(2, made=0)


class TestReview1(Failures):
    """Each is a sequence that went wrong at first."""

    def test_the_disk_fills_under_the_main_thread(self):  # H1
        self.write([job(args=["40", "--step-s", "0.05"])])
        self.disk_fails(lambda main, data: main and any(p["phase"] == "running" for p in data["pods"]))
        self.ends(0)
        self.assertIn("No space left", self.out)

    def test_an_unexpected_error_with_a_pod_up_is_exit_4(self):  # H1
        self.write([job(args=LONG)])
        join, on = threading.Thread.join, self.seen("running")

        def boom(t, timeout=None):
            if t.name == "one" and on():
                raise RuntimeError("boom")
            join(t, timeout)
        real, dead = runner.Runner.step, []
        with mock.patch.object(threading.Thread, "join", boom), mock.patch.object(runner.Runner, "step", lambda *a: runner.OVER if dead else real(*a)):
            self.assertEqual(self.run_list(), 4, self.out)
            dead.append(1)  # the end of a process takes its threads along: here they are told to
            for t in threading.enumerate():
                if t.name == "one":
                    join(t)
        self.assertIn("PODS MAY STILL BE BILLING", self.out)
        self.assertEqual(len(self.cloud.pods), 1)
        self.assertEqual(self.run_list("--stop"), 3, self.out)
        self.assertEqual(self.cloud.pods, {})

    def test_the_replacement_of_a_pod_that_scp_cannot_reach(self):  # H2
        self.write([job()], start_minutes=0.05 * SLOW)
        self.fail_while(["scp-put"], lambda: len(self.cloud.made) == 1)
        self.ends(0, made=2)

    def test_another_folders_pods_of_the_same_name(self):  # H3
        self.write([job()])
        self.ends(0)
        other = self.cloud.add("test-one-1")
        self.assertEqual(self.run_list(), 2, self.out)
        self.assertIn("doesn't know it", self.out)
        self.assertEqual(list(self.cloud.pods), [other])

    def test_our_own_pod_back_from_the_dead(self):  # H3: by its id it is ours to delete
        self.write([job()])
        keep = {}
        self.cloud.on_delete = lambda: keep.update(self.cloud.pods) or self.safe_now()
        self.ends(0)
        self.cloud.pods.update(keep)
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual(self.cloud.pods, {})

    def test_another_runs_pod_is_not_taken_for_a_lost_answer(self):  # H3
        self.write([job()], gpu_wait_minutes=0)
        self.cloud.fault("create", 1, "drop before")
        self.cloud.fault("create", 1, "no machine")
        self.cloud.fault("create", EVER, "no machine")
        take = self.cloud.take

        def add(op):
            if op == "create" and not self.cloud.made:
                self.cloud.add("test-one-1")
            return take(op)
        self.cloud.take = add
        self.run_list()
        self.assertEqual(len(self.cloud.pods), 1, self.out)
        self.assertNotIn("attempt 1 started", self.out)

    def test_a_resume_that_never_works_keeps_the_results(self):  # H4
        self.write([job(args=["6", "--die-first"])])
        starts, take = [], self.cloud.take

        def second_fails(op):
            if op == "agent-start":
                starts.append(1)
                if 1 < len(starts) <= 11:
                    return "fail"
            return take(op)
        self.cloud.take = second_fails
        self.ends(0, made=2)
        self.assertTrue(self.cloud.deletes[0][1]["one"] > 0)  # copied before the first was deleted
        self.assertEqual(self.result("one", "output/attempts.txt").splitlines(), ["1 start from 0", "3 resume from 4"])

    def test_a_finished_job_is_kept_while_ssh_is_out(self):  # M1
        self.write([job(), job("two", ["200", "--step-s", "0.05"])])  # `two` answers all the time
        on, since, port = self.seen("final"), [], []

        def out():
            if not since and not on():
                return False
            since.append(time.time())
            return time.time() < since[0] + 3  # unreachable_minutes is 0.6 s
        call = remote.Remote._call

        def cut(cmd, *a):
            if out():
                port.append(port[0] if port else str(self.port_of("one")))
            if port and port[0] in cmd and time.time() < since[0] + 3:
                return subprocess.CompletedProcess(cmd, 255, b"", b"no route")
            return call(cmd, *a)
        self.patch(remote.Remote, "_call", staticmethod(cut))
        self.ends(0, made=2)
        self.assertIn("one: its pod doesn't answer", self.out)
        self.assertNotIn("two: its pod doesn't answer", self.out)
        self.assertEqual(self.result("one", "output/attempts.txt").splitlines(), ["1 start from 0"])

    def test_a_finished_job_is_kept_in_the_other_order(self):  # review 2, M4
        self.created_late("one")
        self.test_a_finished_job_is_kept_while_ssh_is_out()
        self.assertNotEqual(self.pod_of("one"), "pod0001")

    def test_another_ssh_key_is_refused_while_a_pod_lives(self):  # M1
        self.write([job(args=LONG)])
        self.drive("after save job=running attempts=1 copy=None unpacked=False pods=[('running', 1, 1)] #1")
        pub = os.path.join(self.d, "id.pub")
        with open(pub) as f:
            old = f.read()
        with open(pub, "w") as f:
            f.write("ssh-ed25519 AAAAother\n")
        self.assertEqual(self.run_list("--stop"), 4, self.out)
        self.assertIn("another ssh key", self.out)
        self.assertEqual(len(self.cloud.pods), 1)
        with open(pub, "w") as f:
            f.write(old)
        self.assertEqual(self.run_list("--stop"), 3, self.out)
        self.assertEqual(self.cloud.pods, {})
        with open(pub, "w") as f:
            f.write("ssh-ed25519 AAAAother\n")
        self.assertEqual(self.run_list("--stop"), 3, self.out)  # none lives: any key will do

    def drive(self, kill, *more):
        r = subprocess.run([sys.executable, DRIVE, self.cloud.url, kill, os.path.join(self.d, "steps")] + run_args(self.d, *more),
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=dict(os.environ, FAKE_CLOUD=self.cloud.url))
        self.assertEqual(r.returncode, 99, r.stdout.decode("utf-8", "replace"))

    def test_deleting_goes_on_while_another_job_runs(self):  # M2
        self.write([job(), job("two", ["200", "--step-s", "0.05"])])
        first = []

        def refused():
            first.append(time.time())
            return time.time() < first[0] + 3  # giving up is after 1.5 s
        self.fail_while(["delete"], refused, "refused")
        self.ends(0, made=2)

    def test_a_place_held_by_a_pod_that_stays(self):  # M2: the job that waits for it can't wait forever
        self.write([job(), job("two")], max_pods=1)
        self.cloud.fault("delete", EVER, "refused")
        self.assertEqual(self.run_list(), 4, self.out)
        self.assertEqual(len(self.cloud.made), 1)

    START = "after ssh python3 pods-job/agent.py start 1 start #1"

    def test_stop_after_the_job_finished(self):  # M3
        self.write([job()])
        self.drive(self.START)
        self.until_over()
        self.assertEqual(self.run_list("--stop"), 0, self.out)
        self.ends(0)

    def test_over_its_time_after_the_job_finished(self):  # M3
        timer = 20 * SLOW
        self.write([job(hours=timer / 3600 / 1.5)])
        self.drive(self.START)
        self.until_over()
        real = time.time
        ahead = self.state()["pods"][0]["timer_end"] - 1 - real()  # the margin is a tenth: 2 s
        self.patch(joblist, "STOP_AFTER_TIMER_S", 3600)
        init = runner.Runner.__init__

        def later(r, *a, **k):
            init(r, *a, **dict(k, clock=lambda: real() + ahead))
        self.patch(runner.Runner, "__init__", later)
        self.ends(0)

    def until_over(self):
        path = os.path.join(self.cloud.home("pod0001"), "pods-job", "run", "attempt-1", "exit.json")
        end = time.time() + 60
        while not os.path.exists(path):
            self.assertLess(time.time(), end)
            time.sleep(0.05)

    def test_a_pod_that_comes_late_is_given_back(self):  # M4
        self.write([job()], start_minutes=0.05 * SLOW, replacements=0)
        first = []

        def down():
            first.append(time.time())
            return time.time() < first[0] + 4 * SLOW
        self.fail_while(["create"], down, "drop before")
        self.ends(0, made=2)
        a, b = self.state()["pods"]
        self.assertEqual((a["why"], a["lost"], b["attempt"]), ("made too late", False, 1))
        self.assertGreater(b["stop_at"], a["stop_at"])

    def test_a_job_cut_short_by_the_timer_goes_on_elsewhere(self):  # M4
        self.write([job(args=["100", "--step-s", str(0.05 * SLOW)], hours=8 * SLOW / 3600)], start_minutes=1)  # a 12 s timer
        boot = [8 * SLOW]  # so late that 8 s of its own aren't left
        add = self.cloud.add

        def slow_first(*a, **k):
            self.cloud.boot_s = boot.pop() if boot else 0
            return add(*a, **k)
        self.cloud.add = slow_first
        self.run_list()
        js = self.state()["jobs"]["one"]
        self.assertEqual((js["status"], len(self.cloud.made)), ("succeeded", 2), self.out)
        self.assertEqual(self.steps(), list(range(100)))

    def test_a_stop_time_or_clock_that_is_wrong(self):  # L2
        for wrong in ("stops at another time", "doesn't say when it stops", "made long ago"):
            with self.alone(wrong=wrong):
                self.write([job()], replacements=0)
                self.cloud.answer = self.cloud.WRONG[wrong]
                self.ends(3)
                self.assertIn("not what was asked for", self.out)

    def test_a_bad_start_with_a_pod_up_is_exit_4(self):  # L4
        self.write([job(args=LONG)])
        self.drive("after save job=running attempts=1 copy=None unpacked=False pods=[('running', 1, 1)] #1")
        key = os.path.join(self.d, "api-key")
        os.rename(key, key + "2")
        self.assertEqual(self.run_list("--stop"), 4, self.out)
        with open(self.lst, "w") as f:
            f.write("{")
        self.assertEqual(self.run_list("--stop"), 4, self.out)
        os.rename(key + "2", key)
        make_folder(self.d, a_list([job(args=LONG)]))
        self.assertEqual(self.run_list("--stop"), 3, self.out)
        self.assertEqual(self.cloud.pods, {})

    def test_stopping_before_the_restore_keeps_the_last_copy(self):
        # Found while fixing: the "final copy" of a pod that had nothing yet replaced the good one.
        self.write([job(args=["6", "--exit-first", "75"])])
        self.fail_while(["agent-have"], lambda: len(self.cloud.made) == 2)
        init = runner.Runner.__init__

        def keep(r, *a, **k):
            init(r, *a, **k)
            threading.Thread(target=stop, args=(r,), daemon=True).start()

        def stop(r):
            while "step on the pod failed (2" not in str(self.logged):
                time.sleep(0.01)
            r.stopping = "stopped with --stop"
        self.logged = []
        call = cli.Log.__call__
        self.patch(cli.Log, "__call__", lambda log, text: (self.logged.append(text), call(log, text))[1])
        with mock.patch.object(runner.Runner, "__init__", keep):
            self.ends(3, made=2)
        self.assertEqual(self.safe_now()["one"], 12)
        self.cloud.take = type(self.cloud).take.__get__(self.cloud)
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual(self.steps(), list(range(6)))


class TestReview2(Failures):
    drive = TestReview1.drive

    def log_of(self, needle):
        return [x for x in self.out.splitlines() if needle in x]

    def test_output_that_never_stops_changing(self):  # M1
        self.short([job(args=["5", "--leave-writer"], hours=2 * TIMER / 1.5 / 3600)], replacements=1)
        seen = []

        def status():
            end = time.time() + 60
            while time.time() < end and not seen:
                try:
                    s = self.state()
                    if s["jobs"]["one"]["copy"] and "no strict copy yet" in (s["pods"][0]["why"] or ""):
                        seen.append(cli.problem(joblist.load(self.lst), s["pods"][0], time.time()))
                except (OSError, TypeError, KeyError, IndexError):
                    pass
                time.sleep(0.02)
        t = threading.Thread(target=status, daemon=True)
        t.start()
        self.ends(0, deletes=0)  # one pod, kept until its timer; the job isn't run again
        t.join()
        self.assertIn("ITS JOB IS OVER, and no strict copy yet, only an ordinary one", seen[0])
        self.assertIn("STILL BILLING", seen[0])
        self.assertEqual(len(self.log_of("NOT SAFE YET")), 2)  # the third failure brings the ordinary copy
        self.assertGreater(len(self.log_of("its results are here as an ORDINARY COPY")), 3)  # and the strict one is still tried
        self.assertIn("helper-", self.log_of("ORDINARY COPY")[0])  # which file it is
        self.assertEqual(len(self.log_of("one: copied back")), 1)  # not a download a minute
        self.assertIn("one: succeeded; its results are an ORDINARY COPY", self.out)
        self.assertEqual(self.steps(), [0, 1, 2, 3, 4])
        c = self.state()["jobs"]["one"]["copy"]
        self.assertEqual((c["final"], c["after"]), (False, True))
        self.cli(["status", self.lst])
        self.assertIn("ORDINARY COPY", json.loads(self.out)["jobs"][0]["last_copy"])

    def test_output_that_stops_changing_after_a_while(self):  # M1: a strict copy still replaces the ordinary one
        self.write([job()])
        self.fail_strict(5)
        self.ends(0)
        self.assertIn("ORDINARY COPY", self.out)
        self.assertIn("one: succeeded; its results are a strict copy", self.out)
        self.assertTrue(self.state()["jobs"]["one"]["copy"]["final"])

    def fail_strict(self, times):
        agent, left = remote.Remote.agent, [times]

        def f(r, pod, *a, **k):
            if a[0] == "snapshot" and a[2] == "final" and left[0]:
                left[0] -= 1
                raise remote.AgentError("the output changed")
            return agent(r, pod, *a, **k)
        self.patch(remote.Remote, "agent", f)

    def test_a_failed_job_with_an_ordinary_copy_is_failed(self):  # M1: the exit code is known, so it isn't run again
        self.short([job(args=["5", "--leave-writer", "--exit", "7"], hours=2 * TIMER / 1.5 / 3600)], replacements=1)
        self.ends(1, deletes=0)
        self.assertIn("one: failed (exit code 7); its results are an ORDINARY COPY", self.out)

    def test_the_exit_code_is_kept_with_an_ordinary_copy(self):  # M1: the job ended just as it was being stopped
        self.write([job(args=["5", "--wait-for", "go"])])
        agent = remote.Remote.agent

        def f(r, pod, *a, **k):
            if a[0] == "snapshot" and a[2] == "final":
                if (self.state()["jobs"]["one"]["copy"] or {}).get("after"):
                    self.cloud.lose("pod0001")
                raise remote.AgentError("the output changed")
            if a[0] == "poll" and self.phase() == "final":
                return {"state": "exited", "code": 0}
            return agent(r, pod, *a, **k)
        self.patch(remote.Remote, "agent", f)
        due = runner.Runner.due_to_stop

        def stop(r, j, pod):
            if pod["phase"] == "running" and pod["attempt"]:
                r.stopping = "a test"
            return due(r, j, pod)
        self.patch(runner.Runner, "due_to_stop", stop)
        self.ends(0, deletes=0)
        self.assertIn("one: succeeded; its results are an ORDINARY COPY", self.out)

    def test_stopping_keeps_the_copy_with_the_checkpoint(self):  # M2: a stopped job goes on later
        self.lose_checkpoint(lambda: None)
        self.drive("after save job=running attempts=1 copy=None unpacked=False pods=[('running', 1, 1)] #1")
        real = runner.Runner.copy

        def copy(r, j, pod, js, **k):
            real(r, j, pod, js, **k)
            if S.job_state(r.store.view(), j.name)["newer"]:
                r.stopping = "a test"
        self.patch(runner.Runner, "copy", copy)
        self.assertEqual(self.run_list(), 3, self.out)
        js = self.state()["jobs"]["one"]
        self.assertEqual((js["copy"]["n"], js["copy"]["checkpoints"]), (1, 1))
        self.assertTrue(js["newer"]["final"])
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertEqual(self.result("one", "output/ckpt.pt"), "a checkpoint")
        self.assertEqual(self.steps(), list(range(60)))

    def test_a_pattern_that_matches_nothing_says_so(self):
        for pattern, warns in (("chkpt*.pt", True), ("ckpt*.pt", False), (None, False)):
            with self.alone(pattern=pattern):
                extra = {"checkpoint": pattern} if pattern else {}
                self.write([job(args=["10", "--step-s", "0.05", "--checkpoint"], **extra)], copy_minutes=0.005)
                self.ends(0)
                text = "no file matches the checkpoint pattern chkpt*.pt yet"
                self.assertEqual(len(self.log_of(text)), len(self.log_of("copied back")) if warns else 0)
                self.assertNotIn("no file matches", self.out if not warns else "")
                self.cli(["status", self.lst])
                d = json.loads(self.out)
                self.assertEqual(d["problems"], [])
                (self.assertIn if warns else self.assertNotIn)(text, d["jobs"][0]["checkpoint_warning"] or "")

    def lose_checkpoint(self, then):
        """Copy 1 has the checkpoint. It is gone from the pod before copy 2, and `then` comes with copy 3."""
        self.write([job(args=["60", "--step-s", "0.05", "--checkpoint"], checkpoint="ckpt*.pt")], copy_minutes=0.005)
        n, take = [0], self.cloud.take

        def f(op):
            if op == "agent-snapshot":
                n[0] += 1
                if n[0] == 2:
                    os.remove(os.path.join(self.cloud.home("pod0001"), "pods-job", "work", "out", "run", "ckpt.pt"))
                if n[0] == 4:
                    then()
            return take(op)
        self.cloud.take = f

    def test_a_copy_without_a_checkpoint_replaces_none_with_one(self):  # M2
        folder, seen = os.path.join(self.d, "list", "jobs", "one"), []

        def lose():
            js = self.state()["jobs"]["one"]
            seen.append((js["copy"]["n"], js["newer"]["n"], sorted(x for x in os.listdir(folder) if x.endswith(".tar"))))
            threading.Thread(target=self.cloud.lose, args=("pod0001",), daemon=True).start()
        self.lose_checkpoint(lose)
        self.ends(0, made=2, deletes=1)
        self.assertEqual(seen, [(1, 3, ["copy-1.tar", "copy-3.tar"])])  # the one to resume from, and the latest
        self.assertIn("NO CHECKPOINT (ckpt*.pt) in copy 2: copy 1, which has one, is kept", self.out)
        self.assertEqual(self.result("one", "output/ckpt.pt"), "a checkpoint")  # the second pod got it back
        self.assertEqual(self.steps(), list(range(60)))

    def test_a_copy_with_a_checkpoint_again_replaces_both(self):  # M2
        seen = []

        def back():
            with open(os.path.join(self.cloud.home("pod0001"), "pods-job", "work", "out", "run", "ckpt.pt"), "w") as f:
                f.write("the next one")
            seen.append(self.state()["jobs"]["one"]["newer"]["n"])
        self.lose_checkpoint(back)
        self.ends(0)
        self.assertEqual(seen, [3])
        self.assertEqual(self.result("one", "output/ckpt.pt"), "the next one")
        self.assertIsNone(self.state()["jobs"]["one"]["newer"])

    def test_a_job_that_ends_without_its_checkpoint_is_done(self):  # M2: it is over, so nothing resumes from it
        self.lose_checkpoint(lambda: None)
        self.ends(0)
        self.assertEqual(self.steps(), list(range(60)))
        self.assertNotIn("no file matches", self.out)  # an older copy had one
        self.cli(["status", self.lst])
        self.assertIsNone(json.loads(self.out)["jobs"][0]["checkpoint_warning"])
        self.assertFalse(os.path.exists(os.path.join(self.d, "list", "jobs", "one", "output", "ckpt.pt")))

    def test_what_vanished_is_logged(self):  # M2
        agent = remote.Remote.agent
        self.patch(remote.Remote, "agent", lambda r, pod, *a, **k: dict(agent(r, pod, *a, **k), **({"vanished": ["output/x.pt"]} if a[0] == "snapshot" else {})))
        self.write([job()])
        self.ends(0)
        self.assertIn("NOT copied, having vanished meanwhile: output/x.pt", self.out)

    def wipe(self, phase):
        """Deletes the attempt's folder and the output from the first pod once two copies are here and it
        is in `phase`. Returns what was safe then."""
        safe = []

        def when():
            js = (self.state() or {"jobs": {}})["jobs"].get("one") or {}
            return js.get("copy") and js["copy"]["n"] >= 2 and self.phase() == phase

        take = self.cloud.take

        def f(op):
            if op == "agent-poll" and not safe and when():
                safe.append(self.safe_now()["one"])
                self.cloud.wipe_work("pod0001")
            return take(op)
        self.cloud.take = f
        return safe

    def test_the_jobs_folder_is_gone_while_it_runs(self):  # L1
        self.write([job(args=["100", "--step-s", "0.05"])], copy_minutes=0.005)
        safe = self.wipe("running")
        self.ends(0, made=2)
        self.assertGreaterEqual(self.cloud.deletes[0][1]["one"], safe[0])
        self.assertGreater(safe[0], 0)
        self.assertRegex(self.result("one", "output/attempts.txt"), r"^1 start from 0\n2 resume from [1-9]")

    def test_the_jobs_folder_is_gone_once_it_is_over(self):  # L1
        self.short([job(args=["40", "--step-s", "0.05"], hours=2 * TIMER / 1.5 / 3600)], copy_minutes=0.005)
        safe = self.wipe("final")
        self.ends(3, deletes=0)  # no copy of nothing: the pod stays until its timer
        self.assertIn("folder is gone", self.out)
        self.assertGreaterEqual(self.safe_now()["one"], safe[0])
        self.assertGreater(safe[0], 0)

    def test_a_second_run_while_the_first_works(self):  # L2
        self.write([job(args=LONG)])
        self.drive("after save job=running attempts=1 copy=None unpacked=False pods=[('running', 1, 1)] #1")
        lock = S.RunLock(os.path.join(self.d, "list", "lock"))
        self.assertEqual(self.run_list(), 2, self.out)
        self.assertIn("looks after its pods", self.out)
        self.assertNotIn("BILLING", self.out)
        lock.close()
        self.assertEqual(self.run_list("--stop"), 3, self.out)

    def test_our_pod_stopped_before_we_heard_of_it(self):  # L3: a stop clears stopAt
        for op, code in (("--stop", 3), (None, 0)):
            with self.alone(op=op):
                self.write([job()])
                self.drive("after create #1")
                self.cloud.stop("pod0001")
                self.assertEqual(self.run_list(*[op] if op else []), code, self.out)
                self.assertEqual(self.cloud.pods, {})

    def test_anothers_stopped_pod_is_still_refused(self):  # L3
        self.write([job()])
        self.drive("after create #1")
        self.cloud.lose("pod0001")
        self.cloud.stop(self.cloud.add("test-one-1", born=time.time() - 3600))
        self.assertEqual(self.run_list("--stop"), 4, self.out)
        self.assertIn("doesn't know it", self.out)
        self.assertEqual(len(self.cloud.pods), 1)


class TestOldCreate(Failures):
    """A create without an answer, found again when its key may have run out: to repeat it could rent a
    second machine. The job is long enough for its first machine to be up still."""

    drive = TestReview1.drive
    LIMIT = PROVIDER.repeat_s
    HOURS = max(20, LIMIT / 3600)

    def asked(self, kill, **kw):
        self.write([job(hours=self.HOURS)], cap_usd=900, **kw)
        self.cloud.balance = 900
        self.drive(kill)
        self.sent = self.cloud.calls.count("create")

    def later(self, s):
        """It is `s` seconds later than at the create, here and at the provider."""
        real, self.ahead = time.time, [s]
        self.patch(time, "time", lambda: real() + self.ahead[0])
        init = runner.Runner.__init__
        self.patch(runner.Runner, "__init__", lambda r, *a, **k: init(r, *a, **dict(k, clock=lambda: time.time())))
        if s > self.LIMIT:
            self.cloud.forget_keys()

    def creates(self):
        """How many creates were sent since."""
        return self.cloud.calls.count("create") - self.sent

    def test_within_the_limit_it_is_repeated(self):
        self.asked("after create #1")
        self.later(self.LIMIT - 3600)
        self.ends(0, made=2)
        self.assertEqual(self.creates(), 2)  # the same once more, which gives the same machine, and the new one
        self.assertEqual([p["id"] for p in self.state()["pods"]], ["pod0001", "pod0002"])

    def test_its_machine_is_taken_over(self):
        """And then given back, like any that comes too late for its job: its timer is near."""
        self.asked("after create #1")
        self.later(self.LIMIT + 3600)
        self.ends(0, made=2)
        self.assertEqual(self.creates(), 1)  # for the new one only
        a, b = self.state()["pods"]
        self.assertEqual((a["id"], a["why"], a["lost"], a["phase"]), ("pod0001", "made too late", False, "gone"))
        self.assertEqual((b["id"], b["name"], b["attempt"]), ("pod0002", "test-one-2", 1))

    def test_its_machine_is_taken_over_by_stop(self):
        self.asked("after create #1")
        self.later(self.LIMIT + 3600)
        self.assertEqual(self.run_list("--stop"), 3, self.out)
        self.assertEqual((self.creates(), self.cloud.made, self.cloud.pods), (0, ["pod0001"], {}))

    def test_no_machine_so_a_new_one_is_asked_for(self):
        self.asked("before create #1")
        key = self.state()["pods"][0]["key"]
        self.later(self.LIMIT + 3600)
        self.ends(0, made=1)
        a, b = self.state()["pods"]
        self.assertEqual((a["id"], a["phase"], a["lost"], b["name"], self.creates()), (None, "gone", False, "test-one-2", 1))
        self.assertNotEqual(b["key"], key)
        # It may have been made and billed: it counts up to now, as its stop time is still to come.
        self.assertGreater(money.spent(joblist.load(self.lst), a, time.time()), self.LIMIT / 3600 * 0.3)

    def test_what_it_may_have_cost_stays_within_the_cap(self):
        self.asked("before create #1")
        lst, jobs = joblist.load(self.lst), [job(hours=self.HOURS)]
        cap = money.new_pod_cost(lst, lst.jobs[0]) + self.LIMIT / 3600 * 0.3 / 2  # enough for one, and not for another after it
        make_folder(self.d, a_list(jobs, cap_usd=cap))
        self.later(self.LIMIT + 3600)
        self.ends(3, made=0)
        self.assertIn("the cap", self.state()["jobs"]["one"]["why"])

    def test_a_list_that_cannot_be_read_waits(self):
        for what in ("busy", "refused", "drop after"):
            for kill, made in (("after create #1", 2), ("before create #1", 1)):
                with self.alone(what=what, kill=kill):
                    self.asked(kill)
                    self.later(self.LIMIT + 3600)
                    n, seen, take = [0], [], self.cloud.take

                    def f(op):
                        n[0] += op == "list"
                        if op == "list" and 1 < n[0] <= 2 + 2 * self.cloud.TRIES:  # `run` reads it once at its start
                            seen.append(self.creates())
                            return what
                        return take(op)
                    self.cloud.take = f
                    self.ends(0, made=made)
                    self.assertGreater(len(seen), 1)
                    self.assertEqual((set(seen), self.creates()), ({0}, 1))

    def test_a_list_that_can_never_be_read_asks_for_nothing(self):
        for kill, made in (("after create #1", 1), ("before create #1", 0)):
            with self.alone(kill=kill):
                self.asked(kill)
                self.later(self.LIMIT + 3600)
                n, take = [0], self.cloud.take

                def f(op):
                    n[0] += op == "list"
                    if n[0] > 3 * self.cloud.TRIES:
                        self.ahead[0] = (1.5 * self.HOURS + 3) * 3600  # and its stop time has passed
                    return "busy" if op == "list" and n[0] > 1 else take(op)
                self.cloud.take = f
                self.assertEqual(self.run_list(), 4, self.out)
                self.assertIn("PODS MAY STILL BE BILLING: test-one-1", self.out)
                self.assertEqual((self.creates(), len(self.cloud.made)), (0, made))

    def test_just_before_the_limit_it_looks_and_waits(self):
        """No repeat, and no new request either: the last one may still be on its way."""
        for comes in (True, False):
            with self.alone(comes=comes):
                self.asked("after create #1" if comes else "before create #1")
                hidden = dict(self.cloud.pods)
                self.cloud.pods.clear()
                self.later(self.LIMIT - 300)
                n, take = [0], self.cloud.take

                def f(op):
                    n[0] += op == "list"
                    if n[0] == 5 and op == "list":
                        self.assertEqual(self.creates(), 0)
                        self.assertEqual(self.phase(), "creating")
                        self.cloud.pods.update(hidden)
                        self.ahead[0] += 0 if comes else 600
                    return take(op)
                self.cloud.take = f
                self.ends(0, made=2 if comes else 1)
                self.assertEqual(self.state()["pods"][0]["id"], "pod0001" if comes else None)
                self.assertEqual(self.creates(), 1)

    def test_another_runs_machine_of_the_same_name_is_not_taken(self):
        self.asked("before create #1")
        self.later(self.LIMIT + 3600)
        n, take = [0], self.cloud.take

        def f(op):
            n[0] += op == "list"
            if n[0] == 2 and not self.cloud.made:
                self.cloud.add("test-one-1")
            return take(op)
        self.cloud.take = f
        self.assertEqual(self.run_list(), 4, self.out)  # it is on the account, and not ours to delete
        self.assertEqual((list(self.cloud.pods), self.state()["pods"][0]["id"]), (["pod0001"], None))

if __name__ == "__main__":
    unittest.main()
