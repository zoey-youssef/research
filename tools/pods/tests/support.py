"""What the tests share: a list on disk, the fake cloud, and `run` against it. The provider they run
against is the one that PODS_TEST_PROVIDER names."""

import _thread
import contextlib
import importlib
import io
import json
import os
import shutil
import signal
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from pods import cli, joblist, provider, runner
from pods import state as S
from pods.remote import Remote

NAME = os.environ.get("PODS_TEST_PROVIDER") or "runpod"
PROVIDER = provider.find(NAME)
StandIn = importlib.import_module("pods.tests.stand_ins." + NAME).StandIn
KEY = StandIn.KEY
HERE = os.path.dirname(os.path.abspath(__file__))
# The tests' pods have timers of seconds. A slow or busy computer needs longer ones, and Windows
# takes long to start a process.
SLOW = float(os.environ.get("PODS_TEST_SLOW") or (3 if os.name == "nt" else 1))


LIMIT_S = 150 * SLOW  # far more than any one command of a test takes


class Fast(runner.Timing):
    poll_s = 0.05
    start_poll_s = 0.05
    retry_s = 0.05
    gpu_retry_s = 0.05
    money_s = 0.2
    delete_report_s = 0.3
    give_up_s = 1.5


class FakeDeps(cli.Deps):
    timing = Fast

    def __init__(self, url):
        self.url = url
        os.environ["FAKE_CLOUD"] = url

    def account(self, provider, key_file):
        return StandIn.connect(key_file, self.url)

    def remote(self, key_file, state_dir):
        fake = [sys.executable, os.path.join(HERE, "fake_ssh.py")]
        return Remote(key_file, state_dir, ssh=fake + ["ssh"], scp=fake + ["scp"])


def job(name="one", args=("5",), hours=0.1, **kw):
    cmd = [sys.executable, "../in/job.py"] + list(args)
    return dict({"name": name, "hours": hours, "inputs": {"job.py": "job.py"}, "command": cmd, "resume_command": cmd, "output": "out/run"}, **kw)


def a_list(jobs, **kw):
    d = {"name": "test", "provider": NAME, "cap_usd": 10, "max_pods": 2, "replacements": 1, "max_resumes": 1, "copy_minutes": 60, "start_minutes": 0.5,
         "unreachable_minutes": 0.01, "gpu_wait_minutes": 1,
         "pod": dict(StandIn.OWN, max_price_per_hour=0.3, min_vcpus=8, min_ram_gb=24, min_cuda="12.8", disk_gb=40), "jobs": jobs}
    d.update(kw)
    return d


def make_folder(d, lst):
    """The files `run` needs, in folder `d`. Returns the list's path."""
    shutil.copy(os.path.join(HERE, "job.py"), d)
    for name, text in (("api-key", KEY + "\n"), ("id", "PRIVATE-KEY-CONTENT\n"), ("id.pub", "ssh-ed25519 AAAAfake someone@some-machine\n")):
        with open(os.path.join(d, name), "w") as f:
            f.write(text)
        os.chmod(os.path.join(d, name), 0o600)
    path = os.path.join(d, "list.json")
    with open(path, "w") as f:
        json.dump(lst, f)
    return path


def run_args(d, *more):
    return ["run", "--api-key-file", os.path.join(d, "api-key"), "--ssh-key", os.path.join(d, "id"), os.path.join(d, "list.json")] + list(more)


class CloudTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)
        os.mkdir(os.path.join(self.d, "cloud"))
        self.cloud = StandIn(os.path.join(self.d, "cloud"))
        self.addCleanup(self.end, self.cloud)
        self.cloud.on_delete = self.safe_now
        self.out = ""

    def end(self, cloud):
        cloud.close()
        if cloud.errors:  # in full: assertEqual would cut them short
            self.fail("the stand-in itself failed:\n" + "\n".join(cloud.errors))

    def safe_now(self):
        """What is on our disk, verified, at the moment a pod is deleted: {job: the bytes of its steps.txt}. A
        line is 2 bytes up to step 9."""
        out = {}
        jobs = os.path.join(self.d, "list", "jobs")
        for name in os.listdir(jobs) if os.path.isdir(jobs) else []:
            js = self.state()["jobs"][name]
            if js["copy"]:
                files = self.files_of(os.path.join(jobs, name), lambda name=name: self.state()["jobs"][name]["copy"]["n"])
                out[name] = files.get("output/steps.txt", [0])[0]
        return out

    @staticmethod
    def files_of(folder, number):
        """The files of the copy that the state names now (`number()`), from the list beside its tar, or
        from manifest.json once it is unpacked. Another job's thread may be at it: the list can be
        renamed between two looks, so manifest.json is looked at second, and once the list is seen
        without its tar. Looking again is only for when Windows refuses an open in the middle of a
        rename, and for when a newer copy took its place. Anything else is a moment without results."""
        for i in range(50):
            n, refused = number(), False
            copy = os.path.join(folder, "copy-%d" % n)
            for path, tar in ((copy + ".json", copy + ".tar"), (os.path.join(folder, "manifest.json"), None)):
                try:
                    with open(path) as f:
                        files = json.load(f)["files"]
                    if tar is None or os.path.exists(tar):
                        return files
                except FileNotFoundError:
                    pass
                except PermissionError:
                    refused = True
            if not refused and number() == n:
                break
            time.sleep(0.1)
        raise AssertionError("copy %d isn't in %s, which has %s" % (n, folder, os.listdir(folder)))

    def write(self, jobs, **kw):
        self.lst = make_folder(self.d, a_list(jobs, **kw))
        return joblist.load(self.lst)

    def cli(self, argv):
        buf, err, late, code = io.StringIO(), io.StringIO(), [], None
        timer = threading.Timer(LIMIT_S, lambda: (late.append(1), _thread.interrupt_main()))
        timer.daemon = True
        before = signal.signal(signal.SIGINT, signal.default_int_handler)  # a shell's background job ignores it, and then nothing interrupts
        timer.start()
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
                code = cli.main(argv, FakeDeps(self.cloud.url))
        except KeyboardInterrupt:
            if not late:
                raise
        finally:
            timer.cancel()
            signal.signal(signal.SIGINT, before)
        self.out = buf.getvalue() + err.getvalue()
        if late:  # a `run` that never ends fails its own test, not the whole suite
            self.fail("still going after %d s:\n%s" % (LIMIT_S, self.out[-3000:]))
        self.assertNotIn("FAULT in the tool", self.out)  # every failure has a rule of its own
        return code

    def run_list(self, *more):
        return self.cli(run_args(self.d, *more))

    def state(self):
        return S.read(os.path.join(self.d, "list", "state.json"))  # retries while Windows replaces it

    @contextlib.contextmanager
    def alone(self, *a, **kw):
        """A subtest with a folder and a cloud of its own, cleaned up also when it fails: what it
        patched would otherwise fail the ones after it."""
        with self.subTest(*a, **kw):
            self.setUp()
            try:
                yield
            finally:
                self.doCleanups()

    def pod_of(self, name):
        """The id of a job's first pod. The jobs' threads race, so a job's pod may have any number."""
        return next(p["id"] for p in self.state()["pods"] if p["job"] == name)

    def port_of(self, name):
        return self.cloud.pods[self.pod_of(name)]["port"]

    def created_late(self, name):
        """Delays the first create for a job's pod, so that the other jobs' pods come first."""
        real = runner.Runner.do_creating

        def create(r, job, pod, js):
            if pod["name"] == "test-%s-1" % name and not pod["sent"]:
                time.sleep(0.8)
            return real(r, job, pod, js)
        p = mock.patch.object(runner.Runner, "do_creating", create)
        p.start()
        self.addCleanup(p.stop)

    def result(self, name, rel):
        with open(os.path.join(self.d, "list", "jobs", name, *rel.split("/"))) as f:
            return f.read()

    def steps(self, name="one"):
        return [int(x) for x in self.result(name, "output/steps.txt").split()]
