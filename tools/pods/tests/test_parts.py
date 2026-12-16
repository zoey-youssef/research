"""The parts by themselves: the job list, copies, the agent, strays,
the state file and the money arithmetic."""

import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import unittest
from unittest import mock

from pods import agent, copies, joblist, money, provider, remote, runner, times
from pods import state as S
from pods.tests import cloud
from pods.tests.support import HERE, NAME, PROVIDER, CloudTest, StandIn, a_list, job, run_args

AGENT = os.path.join(os.path.dirname(os.path.abspath(agent.__file__)), "agent.py")


class Folder(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)

    def path(self, *p):
        return os.path.join(self.d, *p)

    def put(self, rel, data=b"x"):
        p = self.path(*rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)
        return p


class TestList(Folder):
    def load(self, **kw):
        jobs = kw.pop("jobs", [job()])
        with open(self.path("l.json"), "w") as f:
            json.dump(a_list(jobs, **kw), f)
        return joblist.load(self.path("l.json"))

    def bad(self, text, **kw):
        with self.assertRaisesRegex(joblist.ListError, text):
            self.load(**kw)

    def test_every_limit_is_required(self):
        for k in a_list([job()]):
            d = a_list([job()])
            del d[k]
            with self.assertRaisesRegex(joblist.ListError, "missing " + k):
                joblist.JobList(d, "l.json")

    def test_bad_lists(self):
        self.bad("unknown field max_pod", max_pod=3)
        self.bad("cap_usd", cap_usd=0)
        self.bad("cap_usd", cap_usd="10")
        self.bad("cap_usd", cap_usd=True)
        self.bad("cap_usd", cap_usd=float("nan"))
        self.bad("cap_usd", cap_usd=float("inf"))
        self.bad("max_pods", max_pods=1.5)
        self.bad("share a name", jobs=[job(), job()])
        self.bad("name must match", jobs=[job("a b")])
        self.bad("name must match", jobs=[job("../x")])
        for out in ("../x", "/x", "a//b", "a\\b", "C:x", "."):
            self.bad("output", jobs=[job(output=out)])
        for name in ("../x", "a/b", "x.part", "-x", "a b"):
            self.bad("input name", jobs=[job(inputs={name: "f"})])
        self.bad("command", jobs=[job(command="run.sh")])

    def test_the_provider(self):
        for name in ("nobody", "", None, NAME.upper(), "../" + NAME, [NAME]):
            self.bad("provider must be one of .*%s.*, not " % NAME, provider=name)

    def test_the_providers_own_fields(self):
        pod = a_list([])["pod"]
        for k in PROVIDER.fields:
            self.bad("pod: missing " + k, pod={x: v for x, v in pod.items() if x != k})
        self.bad("pod: unknown field no_such_field", pod=dict(pod, no_such_field="x"))

    def test_pod_names(self):
        lst = self.load(jobs=[job("a"), job("a-1")])
        self.assertEqual(lst.job_of_pod("test-a-1").name, "a")
        self.assertEqual(lst.job_of_pod("test-a-1-2").name, "a-1")
        for other in ("test-a", "test-b-1", "xtest-a-1", "test-a-1x", "", "1", "test-a-"):
            self.assertIsNone(lst.job_of_pod(other), other)

    def test_paths_are_relative_to_the_list(self):
        self.assertEqual(self.load(jobs=[job(inputs={"a": "x/../b"})]).jobs[0].inputs["a"], self.path("b"))


class TestMoneyRules(Folder):
    def test_arithmetic(self):
        lst = joblist.JobList(a_list([job(hours=10)], start_minutes=30), "l.json")  # 0.5 h to start, a 15 h timer, 1 h more
        self.assertEqual(lst.lifetime_s(lst.jobs[0]), 16.5 * 3600)
        real, slack = PROVIDER.rate(0.27, 40), PROVIDER.stop_slack_s / 3600
        self.assertAlmostEqual(money.new_pod_cost(lst, lst.jobs[0]), PROVIDER.rate(0.3, 40) * (16.5 + slack))
        pod = {"opened": 0, "ended": None, "price": 0.27, "billed": 0.0, "stop_at": 16.5 * 3600}
        self.assertAlmostEqual(money.spent(lst, pod, 7200), 2 * real)
        self.assertAlmostEqual(money.committed(lst, pod, 7200), real * (16.5 + slack))
        self.assertAlmostEqual(money.committed(lst, pod, 20 * 3600), real * 20)  # it should be gone, but isn't
        pod["billed"] = 5.0
        self.assertEqual(money.spent(lst, pod, 7200), 5.0)
        pod["ended"] = 3600
        self.assertEqual(money.committed(lst, pod, 9e9), 5.0)

    def test_the_boundary(self):
        lst = joblist.JobList(a_list([job(hours=10)]), "l.json")
        new = money.new_pod_cost(lst, lst.jobs[0])
        lst.cap_usd = new
        self.assertIsNone(money.refusal(lst, {"pods": []}, lst.jobs[0], 0, new))
        self.assertIn("the credit", money.refusal(lst, {"pods": []}, lst.jobs[0], 0, new - 0.001))
        lst.cap_usd = new - 0.001
        self.assertIn("the cap", money.refusal(lst, {"pods": []}, lst.jobs[0], 0, 100))


class TestState(Folder):
    def test_a_change_that_fails_is_dropped(self):
        st = S.Store(self.path("s.json"), "x", "a")
        with st.change() as s:
            s["jobs"]["a"] = 1
        with self.assertRaises(ValueError):
            with st.change() as s:
                s["jobs"]["a"] = 2
                raise ValueError
        self.assertEqual(st.view()["jobs"], {"a": 1})
        self.assertEqual(S.read(self.path("s.json"))["jobs"], {"a": 1})

    def test_damaged_state_is_not_an_empty_one(self):
        self.put("s.json", b'{"version": 1, "jo')
        with self.assertRaisesRegex(S.StateError, "damaged"):
            S.Store(self.path("s.json"), "x", "a")

    def test_another_lists_state(self):
        with S.Store(self.path("s.json"), "x", "a").change():
            pass
        with self.assertRaisesRegex(S.StateError, "belongs to"):
            S.Store(self.path("s.json"), "y", "a")

    def test_another_providers_state(self):
        with S.Store(self.path("s.json"), "x", "a").change():
            pass
        with self.assertRaisesRegex(S.StateError, "pods at the provider 'a', and the list says 'b'"):
            S.Store(self.path("s.json"), "x", "b")


class TestCopies(Folder):
    def tar(self, files):
        p = self.path("c.tar")
        with tarfile.open(p, "w") as t:
            for name, data in files.items():
                m = tarfile.TarInfo(name)
                m.size = len(data)
                t.addfile(m, io.BytesIO(data))
        return p

    def manifest(self, files):
        import hashlib

        return {"files": {n: [len(d), hashlib.sha256(d).hexdigest()] for n, d in files.items()}, "others": []}

    def test_verify(self):
        good = {"output/a": b"one", "logs/b": b"two"}
        copies.verify(self.tar(good), self.manifest(good))
        for have, text in (({"output/a": b"one"}, "missing"), (dict(good, c=b"3"), "unexpected"),
                           ({"output/a": b"onE", "logs/b": b"two"}, "another hash")):
            with self.assertRaisesRegex(copies.BadCopy, text):
                copies.verify(self.tar(have), self.manifest(good))
        p = self.tar(good)
        with open(p, "r+b") as f:
            f.truncate(700)
        with self.assertRaises(copies.BadCopy):
            copies.verify(p, self.manifest(good))

    def test_fetch_checks_the_files_and_not_only_the_package(self):
        # The package arrives as the pod made it, but the pod made it wrong.
        want = {"output/a": b"one", "output/b": b"two"}
        tar = self.tar({"output/a": b"one"})
        with open(self.path("m"), "w") as f:
            json.dump(self.manifest(want), f)

        class Pod:
            def agent(self, pod, *a, **k):
                return {"sha256": copies.sha256(tar), "manifest_sha256": copies.sha256(m), "bytes": 1, "files": 2, "others": [], "vanished": []}

            def get(self, pod, rel, local, size):
                shutil.copy(tar if rel.endswith(".tar") else m, local)
        m = self.path("m")
        with self.assertRaisesRegex(copies.BadCopy, "missing"):
            copies.fetch(Pod(), {}, self.path("job"), 1, True)
        self.assertFalse(os.path.exists(self.path("job", "copy-1.tar")))

    def test_the_old_copy_goes_only_once_the_new_one_is_recorded(self):
        lst = joblist.JobList(a_list([job()]), self.path("l.json"))
        st = S.Store(self.path("s.json"), "test", NAME)
        r = runner.Runner(lst, st, None, None, "", lambda text: None, clock=lambda: 0.0)
        folder = r.job_dir(lst.jobs[0])
        os.makedirs(folder)

        def fetch(remote, pod, job_dir, k, final, pattern=None):
            open(os.path.join(job_dir, "copy-%d.tar" % k), "w").close()
            return {"n": k, "files": 1, "bytes": 1, "others": [], "vanished": [], "checkpoints": None, "final": final}

        def full_disk(*a, **k):
            raise OSError("no space left")
        pod, js = {"name": "test-one-1", "attempt": 1}, {"copy": {"n": 1, "checkpoints": None, "matched": False}, "newer": None}
        fetch(None, pod, folder, 1, False)
        with mock.patch.object(copies, "fetch", fetch):
            with mock.patch.object(r, "update_job", full_disk), self.assertRaises(OSError):
                r.copy(lst.jobs[0], pod, js, False)
            self.assertIn("copy-1.tar", os.listdir(folder))
            with mock.patch.object(r, "update_job", lambda *a, **k: None):
                r.copy(lst.jobs[0], pod, js, False)
        self.assertEqual(os.listdir(folder), ["copy-2.tar"])

    def test_unpack_stays_in_its_folder(self):
        for name in ("output/../../x", "/output/x", "other/x", "output//x", "output/a\\b"):
            files = {name: b"1"}
            os.replace(self.tar(files), self.path("copy-1.tar"))
            with open(self.path("copy-1.json"), "w") as f:
                json.dump(self.manifest(files), f)
            with self.assertRaises(copies.BadCopy):
                copies.unpack(self.d, 1)
            self.assertTrue(os.path.exists(self.path("copy-1.tar")))  # still the results

    def test_unpack_refuses_names_that_would_overwrite_each_other(self):
        files = {"output/Best.pt": b"1", "output/best.pt": b"2"}
        os.replace(self.tar(files), self.path("copy-1.tar"))
        with open(self.path("copy-1.json"), "w") as f:
            json.dump(self.manifest(files), f)
        with self.assertRaisesRegex(copies.BadCopy, "only in case"):
            copies.unpack(self.d, 1)


class TestFilesOf(Folder):
    """What the tests themselves read at each delete, while another job's copy may be being unpacked."""

    def files(self, *there, numbers=(1,)):
        for name in os.listdir(self.d):
            os.remove(self.path(name))
        for name in there:
            self.put(name, json.dumps({"files": {name: [1]}}).encode())
        numbers, self.slept = list(numbers), []
        with mock.patch.object(time, "sleep", self.slept.append):
            return list(CloudTest.files_of(self.d, lambda: numbers.pop(0) if len(numbers) > 1 else numbers[0]))

    def test_every_moment_of_unpacking(self):
        self.assertEqual(self.files("copy-1.json", "copy-1.tar"), ["copy-1.json"])
        self.assertEqual(self.files("manifest.json", "copy-1.tar"), ["manifest.json"])
        self.assertEqual(self.files("manifest.json"), ["manifest.json"])

    def test_windows_refuses_during_the_rename(self):
        real, refused = open, []

        def busy(path, *a, **k):
            if str(path).endswith("copy-1.json") and len(refused) < 3 and not a:
                refused.append(1)
                raise PermissionError(13, "Permission denied")
            return real(path, *a, **k)
        with mock.patch("builtins.open", busy):
            self.assertEqual(self.files("copy-1.json", "copy-1.tar"), ["copy-1.json"])
        self.assertEqual(len(refused), 3)

    def test_results_that_are_not_there(self):
        for there in ((), ("copy-1.json",), ("copy-1.tar",), ("copy-2.json", "copy-2.tar")):
            with self.assertRaisesRegex(AssertionError, "copy 1 isn't in"):
                self.files(*there)
            self.assertEqual(self.slept, [])  # no second look: a gap that closes a moment later is one too

    def test_a_newer_copy_took_its_place(self):
        self.assertEqual(self.files("copy-2.json", "copy-2.tar", numbers=(1, 2)), ["copy-2.json"])


class TestAgent(Folder):
    def setUp(self):
        super().setUp()
        shutil.copy(AGENT, self.d)
        self.env = dict(os.environ, PODS_STALE_S="2.4")
        self.job([sys.executable, "-c", "import time; time.sleep(60)"])
        self.addCleanup(self.call, "stop", 1)

    def job(self, cmd):
        with open(self.path("job.json"), "w") as f:
            json.dump({"command": cmd, "resume_command": cmd, "output": "out"}, f)

    def call(self, *a, ok=True):
        r = subprocess.run([sys.executable, self.path("agent.py")] + [str(x) for x in a], env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(r.returncode == 0, ok, r.stderr.decode())
        return json.loads(r.stdout) if ok else r.stderr.decode()

    def until(self, state, n=1):
        end = time.time() + 30
        while time.time() < end:
            s = self.call("poll", n)
            if s["state"] != "running":
                break
            time.sleep(0.05)
        self.assertEqual(s["state"], state)
        return s

    def test_start_once(self):
        self.assertEqual(self.call("poll", 1), {"state": "none"})
        self.assertTrue(self.call("start", 1, "start")["started"])
        self.assertFalse(self.call("start", 1, "start")["started"])
        self.assertEqual(self.call("poll", 1), {"state": "running"})

    def test_a_long_job_stays_running_and_stop_ends_it(self):
        self.job([sys.executable, "-c", "import os, time; open('pid', 'w').write(str(os.getpid())); time.sleep(60)"])
        self.call("start", 1, "start")
        time.sleep(3.5)  # past the age at which a heartbeat is stale
        self.assertEqual(self.call("poll", 1), {"state": "running"})
        self.call("stop", 1)
        self.until("gone")
        if os.name != "nt":
            with open(self.path("work", "pid")) as f:
                self.assertRaises(ProcessLookupError, os.kill, int(f.read()), 0)  # the job too, not only its wrapper

    def test_a_pid_that_went_to_another_process(self):
        """The attempt is dead, without an exit code, and its pid is another process's by now."""
        other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)
        self.addCleanup(other.wait)
        self.addCleanup(other.kill)
        d = self.path("run", "attempt-1")
        os.makedirs(d)
        with open(os.path.join(d, "alive"), "w"):
            pass
        os.utime(os.path.join(d, "alive"), (1, 1))
        p = mock.patch.object(agent, "ROOT", self.d)
        p.start()
        self.addCleanup(p.stop)
        if agent.started(other.pid) is None:  # macOS doesn't say
            p = mock.patch.object(agent, "started", lambda pid: 7)
            p.start()
            self.addCleanup(p.stop)
        mine = agent.started(other.pid)
        agent.write_json(os.path.join(d, "pid.json"), {"pid": other.pid, "started": mine - 1})
        self.assertEqual(agent.poll(1), {"state": "gone"})  # not "running" until the pod's timer
        agent.stop(1)
        cloud.end_attempts(os.path.dirname(self.pod_folder()))
        time.sleep(0.3)
        self.assertIsNone(other.poll())
        agent.write_json(os.path.join(d, "pid.json"), {"pid": other.pid, "started": mine})
        threading.Thread(target=other.wait, daemon=True).start()  # collects it, as `stop` waits for that
        agent.stop(1)
        self.assertIsNotNone(other.wait(30))

    def pod_folder(self):
        """This folder as a pod's `pods-job`."""
        pod = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, pod, ignore_errors=True)
        shutil.copytree(self.path("run"), os.path.join(pod, "pods-job", "run"))
        return os.path.join(pod, "pods-job")

    def test_exit_code(self):
        self.job([sys.executable, "-c", "raise SystemExit(9)"])
        self.call("start", 1, "start")
        self.assertEqual(self.until("exited")["code"], 9)

    def test_no_secrets_for_the_job(self):
        self.env.update({k: "k0" for k in StandIn.POD_ENV}, SOME_API_KEY="k1", JUPYTER_PASSWORD="k2", HF_TOKEN="k3", KEEP_ME="yes")
        self.job([sys.executable, "-c", "import os; print(dict(os.environ))"])
        self.call("start", 1, "start")
        self.until("exited")
        with open(self.path("logs", "stdout-1.log")) as f:
            text = f.read()
        self.assertIn("KEEP_ME", text)
        for k in ("k0", "k1", "k2", "k3"):
            self.assertNotIn("'%s'" % k, text)

    def test_inputs(self):
        self.put("in/a.part", b"data")
        self.assertIn("another hash", self.call("accept", "in/a", "0" * 64, ok=False))
        self.assertEqual(os.listdir(self.path("in")), [])
        p = self.put("in/a.part", b"data")
        h = copies.sha256(p)
        self.call("accept", "in/a", h)
        self.assertEqual(self.call("have")["inputs"], {"a": h})

    def test_snapshot_and_restore(self):
        self.put("work/out/ckpt-1.pt", b"w" * 3000)
        self.put("work/out/deep/er/x", b"1")
        self.put("logs/stdout-1.log", b"log")
        os.makedirs(self.path("work", "out", "empty"))
        links = os.name != "nt"
        if links:
            os.symlink("ckpt-1.pt", self.path("work", "out", "latest.pt"))
            os.symlink("deep", self.path("work", "out", "deeplink"))
        r = self.call("snapshot", 1, "final")
        self.assertEqual(r["files"], 4 if links else 3)
        self.assertEqual(r["others"], ["output/deeplink"] if links else [])  # named, so it can be reported
        with open(self.path("copies", "copy-1.json")) as f:
            copies.verify(self.path("copies", "copy-1.tar"), json.load(f))
        os.rename(self.path("copies", "copy-1.tar"), self.path("restore.tar"))
        for x in ("work", "logs"):
            shutil.rmtree(self.path(x))
        os.rename(self.path("restore.tar"), self.path("copies", "restore.tar"))
        self.call("restore", "0" * 64, ok=False)
        self.call("restore", r["sha256"])
        self.call("restore", r["sha256"])  # again: nothing to do
        with open(self.path("work", "out", "ckpt-1.pt"), "rb") as f:
            self.assertEqual(f.read(), b"w" * 3000)
        self.assertTrue(os.path.isdir(self.path("work", "out", "empty")))

    def test_restore_stays_in_its_folders(self):
        os.makedirs(self.path("copies"))
        with tarfile.open(self.path("copies", "restore.tar"), "w") as t:
            m = tarfile.TarInfo("output/../../agent.py")
            t.addfile(m, io.BytesIO(b""))
        self.assertIn("holds", self.call("restore", copies.sha256(self.path("copies", "restore.tar")), ok=False))

    def rotating(self):
        """Each time the big file is copied, the job writes its next checkpoint and deletes the last."""
        self.put("work/out/a-big.bin", b"0" * 1000)
        self.put("work/out/ckpt-0.pt", b"0")
        real, n = agent.copy_hashed, [0]

        def copy(src, dest):
            r = real(src, dest)
            if src.endswith("a-big.bin"):
                n[0] += 1
                self.put("work/out/ckpt-%d.pt" % n[0], b"%d" % n[0])
                os.remove(self.path("work", "out", "ckpt-%d.pt" % (n[0] - 1)))
            return r
        for p in (mock.patch.object(agent, "ROOT", self.d), mock.patch.object(agent, "copy_hashed", copy)):
            p.start()
            self.addCleanup(p.stop)

    def test_a_checkpoint_that_moves_on_during_every_pass(self):  # review 2, M2
        self.rotating()
        r = agent.snapshot(1, False)
        with open(self.path("copies", "copy-1.json")) as f:
            m = json.load(f)
        self.assertEqual(sorted(m["files"]), ["output/a-big.bin", "output/ckpt-5.pt"])  # the one there is now
        copies.verify(self.path("copies", "copy-1.tar"), m)
        self.assertEqual(r["vanished"], ["output/ckpt-%d.pt" % i for i in range(5)][-1:])

    @unittest.skipIf(os.name == "nt", "Windows locks open files; a pod is Linux")
    def test_snapshot_while_files_come_and_go(self):
        # A checkpoint written the usual way (a temporary file, then a rename), as fast as it can.
        self.job([sys.executable, "-c", "import os, time\ne = time.time() + 20\ni = 0\nwhile time.time() < e:\n"
                  " i += 1\n open('out/c.tmp', 'wb').write(b'%06d' % i * 2000)\n"
                  " try: os.replace('out/c.tmp', 'out/c.pt')\n except PermissionError: pass\n"])
        self.call("start", 1, "start")
        time.sleep(0.3)
        for k in range(1, 8):
            self.call("snapshot", k, "running")
            with open(self.path("copies", "copy-%d.json" % k)) as f:
                m = json.load(f)
            copies.verify(self.path("copies", "copy-%d.tar" % k), m)
            self.assertEqual(m["files"]["output/c.pt"][0], 12000)


class TestUnreachable(Folder):
    def test_which_time_counts(self):
        lst = joblist.JobList(a_list([job()], unreachable_minutes=30), self.path("l.json"))
        st = S.Store(self.path("s.json"), "test", NAME)
        pod = {"name": "test-one-1", "job": "one", "id": "x", "phase": "running", "ssh": None, "started": True, "stop_at": 1e9, "unreachable": None}
        with st.change() as s:
            s["pods"].append(pod)
        now, answers = [0.0], []

        class Account:
            def get(self, i):
                a = answers.pop(0)
                if a is None:
                    raise provider.NoAnswer("no network")
                return provider.Machine(i, "", a, a, None, None, None, {})

        r = runner.Runner(lst, st, Account(), None, "", lambda text: None, clock=lambda: now[0])
        r.sleep = lambda s: None

        def fail(after_minutes, answer, error=remote.Unreachable("refused"), others=True):
            now[0] += 60 * after_minutes
            if others:
                r.answered["two"] = now[0]
            answers.append(answer)
            try:
                r.not_reached(lst.jobs[0], pod, error)
            except provider.NoAnswer:
                pass
            return S.pod_state(st.view(), "test-one-1")["phase"]

        for _ in range(29):
            self.assertEqual(fail(1, provider.RUNNING), "running")
        self.assertEqual(fail(1, None), "running")  # our own network goes: the count starts again
        self.assertEqual(fail(600, provider.RUNNING), "running")
        self.assertEqual(fail(600, provider.RUNNING), "running")  # this computer slept for 10 hours
        for _ in range(100):  # ssh can't work here
            self.assertEqual(fail(1, provider.RUNNING, error=remote.NotHere("no key")), "running")
        for _ in range(100):  # no other pod answers either: 4 minutes count, until that shows
            self.assertEqual(fail(1, provider.RUNNING, others=False), "running")
        for _ in range(19):
            self.assertEqual(fail(1, provider.RUNNING), "running")
        pod["phase"] = "final"  # its job is over: it is kept for the results, however long
        with st.change() as s:
            S.pod_state(s, "test-one-1")["phase"] = "final"
        for _ in range(100):
            self.assertEqual(fail(1, provider.RUNNING), "final")
        pod["phase"] = "running"
        self.assertEqual(fail(1, provider.RUNNING), "deleting")

    def test_since_when(self):  # review 2, M3: whatever the error, and whoever asks
        lst = joblist.JobList(a_list([job()]), self.path("l.json"))
        st = S.Store(self.path("s.json"), "test", NAME)
        with st.change() as s:
            s["pods"].append({"name": "test-one-1", "job": "one", "id": "x", "unreachable": None})
        now = [100.0]

        def note(error):  # each time by a new `run`
            r = runner.Runner(lst, st, None, None, "", lambda text: None, clock=lambda: now[0])
            r.note_answer(lst.jobs[0], S.pod_state(st.view(), "test-one-1"), error)
            now[0] += 60
            return S.pod_state(st.view(), "test-one-1")["unreachable"]
        self.assertEqual(note("refused"), {"since": 100.0, "error": "refused"})
        self.assertEqual(note("timed out"), {"since": 100.0, "error": "timed out"})
        self.assertIsNone(note(None))
        self.assertEqual(note("refused")["since"], 280.0)


class TestStrays(CloudTest):
    def strays(self):
        code = self.cli(["strays", self.lst, "--api-key-file", os.path.join(self.d, "api-key"), "--json"])
        return code, {d["name"]: d["why"] for d in json.loads(self.out)} if code < 2 else self.out

    def test_old_and_unknown(self):
        self.write([job("one", hours=10), job("two", hours=10)])
        self.assertEqual(self.strays(), (0, {}))
        self.cloud.add("test-one-1")
        self.assertEqual(self.strays(), (0, {}))
        self.cloud.add("test-two-1", born=time.time() - 17 * 3600)  # it may live 16 h
        self.cloud.add("other")
        code, found = self.strays()
        self.assertEqual((code, sorted(found)), (1, ["other", "test-two-1"]))
        self.assertIn("hours old", found["test-two-1"])

    def test_stopped_and_doubled(self):
        self.write([job()])
        self.cloud.stop(self.cloud.add("test-one-1"))
        self.assertIn("stopped", self.strays()[1]["test-one-1"])
        self.cloud.add("test-one-2")
        self.cloud.add("test-one-3")
        self.assertEqual(len(self.strays()[1]), 3)

    def test_not_being_able_to_look_is_not_none(self):
        self.write([job()])
        self.cloud.fault("list", 10 ** 6, "drop before")
        self.assertEqual(self.strays()[0], 2)

    def test_times(self):
        self.assertEqual(times.parse_time("1970-01-01T00:01:00Z"), 60)
        self.assertEqual(times.parse_time("1970-01-01T01:01:00.123456789+01:00"), 60)
        self.assertIsNone(times.parse_time(None))
        for odd in ("0000-00-00T00:00:00Z", "2026-02-30T00:00:00Z", "2026-12-31T23:59:60Z", "2026-01-01T00:00:00+99:00", "soon", ""):
            self.assertIsNone(times.parse_time(odd), odd)
        times.parse_time("0001-01-01T00:00:00+23:00")  # the edges of what can be
        times.parse_time("9999-12-31T23:59:59-23:00")
        self.assertEqual(times.parse_time(times.rfc3339(1e9)), 1e9)


class TestStatus(CloudTest):
    def while_out(self, phase, text):
        """`status` for a list's only pod whose ssh is out from `phase` on: what it says, also after
        `run` was started again, and once the pod answers."""
        self.write([job(args=["60", "--step-s", "0.05"])])
        out, seen, take = [True], [], self.cloud.take

        def down(op):
            if op == "ssh" and out[0] and self.state()["pods"][0]["phase"] == phase:
                return "fail"
            return take(op)
        self.cloud.take = down
        argv = [sys.executable, os.path.join(HERE, "drive.py"), self.cloud.url, "", os.path.join(self.d, "steps")] + run_args(self.d)
        for _ in range(2):
            r = subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=dict(os.environ, FAKE_CLOUD=self.cloud.url))
            self.addCleanup(r.wait)
            self.addCleanup(r.kill)
            end = time.time() + 60
            logged = self.log().count("doesn't answer")
            while self.log().count("doesn't answer") < logged + 3:
                self.assertLess(time.time(), end)
                time.sleep(0.05)
            self.assertEqual(self.cli(["status", self.lst]), 0)
            seen.append((json.loads(self.out), self.state()["pods"][0]["unreachable"]["since"]))
            r.kill()
            r.wait()
        for d, _ in seen:
            self.assertIn("test-one-1: ", d["problems"][0])
            self.assertEqual(d["problems"], ["test-one-1: " + d["pods"][0]["problem"]])
            for x in ("UNREACHABLE since 20", "STILL BILLING at $%.2f an hour, until 20" % PROVIDER.rate(self.cloud.price, 40), text):
                self.assertIn(x, d["problems"][0])
        self.assertEqual(seen[0][1], seen[1][1])  # `run` started again knows since when
        out[0] = False
        self.assertEqual(self.run_list(), 0, self.out)
        self.assertIsNone(self.state()["pods"][0]["unreachable"])
        self.cli(["status", self.lst])
        self.assertEqual(json.loads(self.out)["problems"], [])

    def log(self):
        try:
            with open(os.path.join(self.d, "list", "run.log")) as f:
                return f.read()
        except FileNotFoundError:
            return ""

    def test_unreachable_while_running(self):  # review 2, M3
        self.while_out("running", "")

    def test_unreachable_with_its_job_over(self):  # review 2, M3
        self.while_out("final", "ITS JOB IS OVER")

    def test_not_deleted(self):
        self.write([job()])
        self.cloud.fault("delete", 10 ** 6, "refused")
        self.assertEqual(self.run_list(), 4, self.out)
        self.cli(["status", self.lst])
        self.assertRegex(json.loads(self.out)["problems"][0], "NOT DELETED, though asked since 20.* STILL BILLING at ")

    def test_status(self):
        self.write([job(), job("two")])
        self.assertEqual(self.cli(["status", self.lst]), 0)  # before any run
        self.assertIn("queued", self.out)
        self.assertEqual(self.run_list(), 0, self.out)
        self.cloud.billed = {"pod0001": 0.5, "someone-elses": 99.0}
        before = self.state()
        self.assertEqual(self.cli(["status", self.lst, "--api-key-file", os.path.join(self.d, "api-key")]), 0)
        d = json.loads(self.out)
        self.assertEqual([j["status"] for j in d["jobs"]], ["succeeded", "succeeded"])
        self.assertAlmostEqual(d["billed_usd"], 0.5)
        self.assertEqual(self.state(), before)  # looking changes nothing


class TestCommands(Folder):
    def test_ssh_command(self):
        r = remote.Remote(self.put("my id"), self.path("a b"))
        seen = []
        r._call = lambda cmd, timeout, cwd=None: seen.append((cmd, cwd)) or subprocess.CompletedProcess(cmd, 0, b"{}\n", b"")
        pod = {"name": "p", "ssh": {"host": "203.0.113.5", "port": 34446, "username": "root"}}
        r.agent(pod, "poll", 1)
        r.put(pod, self.put("x/in put"), "in/a.part")
        ssh, scp = seen[0][0], seen[1]
        self.assertEqual(ssh[:3], ["ssh", "-F", "none"])
        self.assertEqual(ssh[-4:], ["-p", "34446", "root@203.0.113.5", "python3 pods-job/agent.py poll 1"])
        self.assertIn("ForwardAgent=no", ssh)
        hosts = next(x for x in ssh if x.startswith("UserKnownHostsFile="))
        self.assertTrue(hosts.startswith('UserKnownHostsFile="') and hosts.endswith('a b/known_hosts-p"'), hosts)
        self.assertEqual(scp[0][-2:], ["./in put", "root@203.0.113.5:pods-job/in/a.part"])
        self.assertEqual(scp[1], self.path("x"))

    @unittest.skipUnless(shutil.which("ssh"), "no ssh here")
    def test_the_real_ssh_takes_our_options(self):
        # `ssh -G` prints the settings it would use, and connects to nothing.
        r = remote.Remote(self.put("id"), self.path("a b"))
        pod = {"name": "p", "ssh": {"host": "203.0.113.5", "port": 34446, "username": "root"}}
        got = subprocess.run(["ssh", "-G"] + r._options(pod) + ["-p", "34446", r._target(pod)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(got.returncode, 0, got.stderr)
        s = {k.lower(): v for k, _, v in (x.partition(" ") for x in got.stdout.decode().splitlines())}
        self.assertEqual((s["user"], s["port"], s["batchmode"], s["identitiesonly"]), ("root", "34446", "yes", "yes"))
        self.assertIn(s["stricthostkeychecking"], ("accept-new",))
        self.assertTrue(s["userknownhostsfile"].strip('"').endswith("/a b/known_hosts-p"), s["userknownhostsfile"])  # one path, not two

    def test_main_runs_as_a_folder(self):
        r = subprocess.run([sys.executable, os.path.dirname(AGENT), "run", "--help"], stdout=subprocess.PIPE)
        self.assertEqual(r.returncode, 0)
        self.assertIn(b"--api-key-file", r.stdout)


if __name__ == "__main__":
    unittest.main()
