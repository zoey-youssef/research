"""What the tests share: a list on disk, the fake cloud, and `run` against it."""

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

from pods import cli, joblist
from pods import state as S
from pods.providers.runpod import Api, read_key
from pods.remote import Remote
from pods.runner import Timing
from pods.tests.cloud import KEY, Cloud

HERE = os.path.dirname(os.path.abspath(__file__))
# The tests' pods have timers of seconds. A slow or busy computer needs longer ones, and Windows
# takes long to start a process.
SLOW = float(os.environ.get("PODS_TEST_SLOW") or (3 if os.name == "nt" else 1))


class Fast(Timing):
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
        return Api(read_key(key_file), base=self.url, retry_s=0.01)

    def remote(self, key_file, state_dir):
        fake = [sys.executable, os.path.join(HERE, "fake_ssh.py")]
        return Remote(key_file, state_dir, ssh=fake + ["ssh"], scp=fake + ["scp"])


def job(name="one", args=("5",), hours=0.1, **kw):
    cmd = [sys.executable, "../in/job.py"] + list(args)
    return dict({"name": name, "hours": hours, "inputs": {"job.py": "job.py"}, "command": cmd, "resume_command": cmd, "output": "out/run"}, **kw)


def a_list(jobs, **kw):
    d = {"name": "test", "provider": "runpod", "cap_usd": 10, "max_pods": 2, "replacements": 1, "max_resumes": 1, "copy_minutes": 60, "start_minutes": 0.5,
         "unreachable_minutes": 0.01, "gpu_wait_minutes": 1,
         "pod": {"gpu": "NVIDIA RTX A5000", "max_price_per_hour": 0.3, "min_vcpus": 8, "min_ram_gb": 24, "min_cuda": "12.8", "disk_gb": 40,
                 "image": "runpod/pytorch:test-ubuntu2404"}, "jobs": jobs}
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
        self.cloud = Cloud(os.path.join(self.d, "cloud"))
        self.addCleanup(self.end, self.cloud)
        self.cloud.on_delete = self.safe_now
        self.out = ""

    def end(self, cloud):
        cloud.close()
        self.assertEqual(cloud.errors, [], "the stand-in itself failed")

    def safe_now(self):
        """What is on our disk, verified, at the moment a pod is deleted: {job: the bytes of its steps.txt}. A
        line is 2 bytes up to step 9."""
        out = {}
        jobs = os.path.join(self.d, "list", "jobs")
        for name in os.listdir(jobs) if os.path.isdir(jobs) else []:
            js = self.state()["jobs"][name]
            if js["copy"]:
                n = "copy-%d" % js["copy"]["n"]
                there = os.path.exists(os.path.join(jobs, name, n + ".tar"))
                with open(os.path.join(jobs, name, n + ".json" if there else "manifest.json")) as f:  # manifest: unpacked by now
                    files = json.load(f)["files"]
                out[name] = files.get("output/steps.txt", [0])[0]
        return out

    def write(self, jobs, **kw):
        self.lst = make_folder(self.d, a_list(jobs, **kw))
        return joblist.load(self.lst)

    def cli(self, argv):
        buf, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            code = cli.main(argv, FakeDeps(self.cloud.url))
        self.out = buf.getvalue() + err.getvalue()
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
        return self.cloud.pods[self.pod_of(name)]["_port"]

    def created_late(self, name):
        """Delays the first create for a job's pod, so that the other jobs' pods come first."""
        real = Api.create

        def create(a, body, key):
            if body["name"] == "test-%s-1" % name:
                time.sleep(0.8)
            return real(a, body, key)
        p = mock.patch.object(Api, "create", create)
        p.start()
        self.addCleanup(p.stop)

    def result(self, name, rel):
        with open(os.path.join(self.d, "list", "jobs", name, *rel.split("/"))) as f:
            return f.read()

    def steps(self, name="one"):
        return [int(x) for x in self.result(name, "output/steps.txt").split()]
