"""`run` killed at every step and started again. Whatever the step: one pod is made for the job,
it runs the job once, its results are here before it is deleted, and no pod is left."""

import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

from pods import state as S
from pods.tests.cloud import Cloud
from pods.tests.support import a_list, job, make_folder, run_args

HERE = os.path.dirname(os.path.abspath(__file__))
KILLED = 99


def scenario(kills):
    """Runs the list, killed at each of `kills` (step names) in turn, then to its end. Returns
    (how many kills were reached, what went wrong or None, the steps of the last run)."""
    d = tempfile.mkdtemp()
    os.mkdir(os.path.join(d, "cloud"))
    cloud = Cloud(os.path.join(d, "cloud"))
    try:
        make_folder(d, a_list([job()]))
        deleted_with = []

        def on_delete():
            jobs = os.path.join(d, "list", "jobs", "one")
            js = S.read(os.path.join(d, "list", "state.json"))["jobs"]["one"]
            tar = os.path.join(jobs, "copy-%d.tar" % js["copy"]["n"])
            deleted_with.append(js["copy"]["final"] and os.path.getsize(tar) == js["copy"]["bytes"])
        cloud.on_delete = on_delete
        reached = 0
        for i, k in enumerate(list(kills) + [""]):
            steps = os.path.join(d, "steps-%d" % i)
            r = subprocess.run([sys.executable, os.path.join(HERE, "drive.py"), cloud.url, k, steps] + run_args(d), stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, env=dict(os.environ, FAKE_CLOUD=cloud.url), timeout=300)
            code, out = r.returncode, r.stdout.decode("utf-8", "replace")
            with open(steps, encoding="utf-8") as f:
                taken = f.read().splitlines()
            reached += code == KILLED
            if k and code not in (0, KILLED):
                return reached, "exit code %d at a kill\n%s" % (code, out), taken
        bad = []
        if code != 0:
            bad.append("exit code %d" % code)
        if cloud.made != ["pod0001"]:
            bad.append("pods made: %s" % cloud.made)
        if cloud.pods:
            bad.append("pods left: %s" % list(cloud.pods))
        if deleted_with != [True]:
            bad.append("deleted with its results here: %s" % deleted_with)
        if cloud.errors:
            bad.append("the stand-in failed: %s" % cloud.errors)
        if not bad:
            jobs = os.path.join(d, "list", "jobs", "one", "output")
            with open(os.path.join(jobs, "steps.txt")) as f:
                steps = f.read().split()
            with open(os.path.join(jobs, "attempts.txt")) as f:
                attempts = f.read().splitlines()
            if steps != list("01234") or attempts != ["1 start from 0"]:
                bad.append("the job ran as %s, steps %s" % (attempts, steps))
        return reached, "; ".join(bad) + "\n" + out if bad else None, taken
    finally:
        cloud.close()
        shutil.rmtree(d, ignore_errors=True)


class TestKill(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """The steps of a run that nothing disturbs. Repeats past the second (polls, reads of the
        billing record) are the same step again."""
        _, bad, taken = scenario([])
        assert bad is None, bad
        cls.steps = sorted({s for s in taken if s.endswith(("#1", "#2"))})

    def check(self, all_kills):
        with ThreadPoolExecutor(max(2, min(8, os.cpu_count() or 2))) as ex:
            done = list(zip(all_kills, ex.map(scenario, all_kills)))
        for kills, (_, bad, _) in done:
            self.assertIsNone(bad, "killed at %s: %s" % (kills, bad))
        return done

    def test_the_steps_are_all_there(self):
        text = "\n".join(self.steps)
        for s in ("after POST /v2/pods #1", "after DELETE /v2/pods/pod0001 #1", "after ssh python3 pods-job/agent.py start 1 start #1",
                  "after scp get pods-job/copies/copy-1.tar #1", "after scp put pods-job/in/job.py.part #1", "after rename manifest.json #1"):
            self.assertIn(s, text)
        for phase in ("creating", "starting", "setup", "running", "final", "deleting", "gone"):
            self.assertIn("before save job=", text)
            self.assertIn("pods=[('%s'" % phase, text)

    def test_at_every_step(self):
        done = self.check([(s,) for s in self.steps])
        missed = [k[0] for k, (reached, _, _) in done if not reached]
        # A second poll or billing read may not happen in a quicker run; everything else must.
        self.assertFalse([s for s in missed if s.endswith("#1")])
        self.assertGreater(len(done) - len(missed), 80)

    def test_twice(self):
        rng = random.Random(1)
        self.check([(rng.choice(self.steps), rng.choice(self.steps)) for _ in range(24)])


if __name__ == "__main__":
    unittest.main()
