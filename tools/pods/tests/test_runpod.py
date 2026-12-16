"""Runpod's own side: the exact requests it is sent, how its answers are read, and its key."""

import json
import os
import stat
import time
import unittest
from unittest import mock

from pods import joblist, provider
from pods.provider import KeyFileError, NoAnswer
from pods.providers import runpod
from pods.times import parse_time
from pods.tests import support
from pods.tests.stand_ins.runpod import StandIn
from pods.tests.support import CloudTest, a_list, job

KEY = StandIn.KEY

# What a 9-hour job asks for, byte by byte. A change here is a change of what is rented.
CREATE = (
    '{"cloud": "SECURE", "cmd": ["/start.sh & sleep 48600; exit 0"], "disk": 40, '
    '"entrypoint": ["/usr/bin/env", "-u", "RUNPOD_API_KEY", "/bin/bash", "-c"], "env": {"PUBLIC_KEY": "ssh-ed25519 AAAAfake"}, '
    '"gpu": {"count": 1, "id": "NVIDIA RTX A5000", "minCudaVersion": "12.8", "minRamPerGpu": 24, "minVcpuCountPerGpu": 8}, '
    '"image": "runpod/pytorch:test-ubuntu2404", "name": "test-one-1", "ports": ["22/tcp"], '
    '"restarts": {"policy": "NEVER", "terminateOnExit": true}, "stopAt": "2096-10-02T07:06:40Z"}')


class RunpodTest(CloudTest):
    def setUp(self):
        for k, v in (("NAME", "runpod"), ("PROVIDER", provider.find("runpod")), ("StandIn", StandIn), ("KEY", KEY)):
            p = mock.patch.object(support, k, v)  # whatever provider the other files are run against
            p.start()
            self.addCleanup(p.stop)
        super().setUp()


class TestRequests(RunpodTest):
    def test_the_create_request(self):
        lst = joblist.JobList(a_list([job(hours=9)]), "l.json")
        body = lst.provider.request(lst.pod, "test-one-1", "ssh-ed25519 AAAAfake", lst.timer_s(lst.jobs[0]), 4e9 + 0.7)
        body = json.loads(json.dumps(body))  # as it comes back from the state file
        runpod.Api(KEY, base=self.cloud.url).create(body, "k")
        self.assertEqual(self.cloud.requests, [("POST", "/v2/pods", CREATE)])

    def test_what_is_asked_of_runpod(self):
        lst = self.write([job(hours=2)])
        before = time.time()
        self.assertEqual(self.run_list(), 0, self.out)
        b = next(json.loads(r[2]) for r in self.cloud.requests if r[0] == "POST")
        self.assertEqual(b["cloud"], "SECURE")
        self.assertEqual(b["restarts"], {"policy": "NEVER", "terminateOnExit": True})
        self.assertEqual(b["env"], {"PUBLIC_KEY": "ssh-ed25519 AAAAfake"})  # and not someone@some-machine
        self.assertEqual(b["ports"], ["22/tcp"])
        self.assertNotIn("mounts", b)
        self.assertEqual(b["entrypoint"], ["/usr/bin/env", "-u", "RUNPOD_API_KEY", "/bin/bash", "-c"])
        self.assertIn("sleep 10800;", b["cmd"][0])  # 1.5 times 2 hours
        self.assertAlmostEqual(parse_time(b["stopAt"]), before + lst.lifetime_s(lst.jobs[0]), delta=20)

    def test_the_gpu_and_the_image_are_checked(self):
        d = a_list([job()])
        for k in ("gpu", "image"):
            for v in ("", "  ", 3, None):
                with self.assertRaisesRegex(joblist.ListError, "pod: %s must be a non-empty string" % k):
                    joblist.JobList(dict(d, pod=dict(d["pod"], **{k: v})), "l.json")

    def test_how_long_a_create_may_be_repeated(self):
        self.assertEqual(runpod.PROVIDER.repeat_s, 24 * 3600)

    def test_how_late_a_stop_may_be(self):
        self.assertEqual(runpod.PROVIDER.stop_slack_s, 300)  # in what the cap reserves, and the last moment results are waited for

    def test_the_disk_is_billed_by_the_gb(self):
        self.assertAlmostEqual(runpod.PROVIDER.rate(0.27, 40), 0.27 + 40 * 0.10 / 720)

    def test_start_command(self):
        c = runpod.start_command(1.5 * 3600)
        self.assertEqual(c["cmd"], ["/start.sh & sleep 5400; exit 0"])


class TestApi(RunpodTest):
    def client(self, key=KEY):
        self.slept = []
        return runpod.Api(key, base=self.cloud.url, sleep=self.slept.append)

    def test_the_key_goes_only_over_https(self):
        for base in ("http://api.runpod.io", "http://localhost.example.com"):
            with self.assertRaises(ValueError):
                runpod.Api(KEY, base=base)

    def test_redirects_are_not_followed(self):
        other = self.client()
        self.cloud.fault("list", 1, (302, "moved", {"Location": self.cloud.url + "/stolen"}))
        with self.assertRaises(runpod.ApiError) as c:
            other.list()
        self.assertEqual(c.exception.status, 302)
        self.assertFalse([r for r in self.cloud.requests if "stolen" in r[1]])

    def test_errors_do_not_hold_the_key(self):
        bad = self.client("rpa_OTHERKEY")
        with self.assertRaises(runpod.ApiError) as c:
            bad.list()  # the stand-in repeats the header it got
        self.assertIn("[key]", str(c.exception))
        self.assertNotIn("rpa_OTHERKEY", str(c.exception) + repr(c.exception) + repr(vars(c.exception)) + repr(bad))

    def test_pages(self):
        for i in range(5):
            self.cloud.add("p%d" % i)
        self.assertEqual(sorted(p.name for p in self.client().list()), ["p0", "p1", "p2", "p3", "p4"])

    def test_reads_are_repeated_and_creates_are_not(self):
        c = self.client()
        self.cloud.fault("list", 2, (429, "slow down", {"Retry-After": "7"}))
        self.assertEqual(c.list(), [])
        self.assertEqual(self.slept, [7.0, 7.0])
        self.cloud.fault("create", 1, "busy")
        with self.assertRaises(NoAnswer):
            c.create({}, "k")
        self.assertEqual(sum(r[0] == "POST" for r in self.cloud.requests), 1)

    def test_an_answer_of_another_shape_is_no_answer(self):
        self.cloud.route = lambda *a: (200, {"pod": 1}, {})
        c = self.client()
        for f in (c.list, c.balance, lambda: c.get("x"), lambda: c.billed(0), lambda: c.create({}, "k")):
            with self.assertRaises(NoAnswer):
                f()

    def test_what_a_status_means(self):
        """(no answer, worth asking again later, the key's pod is gone) for a create."""
        c = self.client()
        for status, want in ((400, (False, True, False)), (409, (False, True, True)), (401, (False, False, False)), (402, (False, False, False)),
                             (403, (False, False, False)), (422, (False, False, False)), (429, (True,)), (500, (True,)), (503, (True,))):
            self.cloud.fault("create", 1, (status, "x"))
            try:
                c.create({}, "k")
                self.fail(status)
            except NoAnswer:
                got = (True,)
            except runpod.ApiError as e:
                got = (False, e.later, e.used)
            self.assertEqual(got, want, status)

    def test_what_a_pods_status_means(self):
        self.cloud.add("p")
        c = self.client()
        for status, state in (("RUNNING", "running"), ("EXITED", "stopped"), ("ERROR", "stopped"), ("TERMINATED", "gone"), ("PROVISIONING", "starting"),
                              ("SOMETHING NEW", "starting")):
            self.cloud.answer = {"status": status}
            self.assertEqual([(p.state, p.said) for p in c.list() + [c.get("pod0001")]], [(state, status)] * 2)

    def test_an_odd_field_of_a_pod_is_an_unknown_one(self):
        self.cloud.add("p")
        c = self.client()
        for odd in ("x", "0000-00-00T00:00:00Z", 3, [], {}, None, {"direct": "x"}, {"direct": {"host": "h"}}):
            self.cloud.answer = {"ssh": odd, "createdAt": odd, "cost": odd if odd != 3 else "3"}
            p = c.get("pod0001")
            self.assertEqual((p.ssh, p.made, p.price), (None, None, None))

    ODD = ("0000-00-00T00:00:00Z", "2026-12-31T23:59:60Z", "2026-01-01T00:00:00+99:00")

    def test_an_impossible_time_on_our_own_pod(self):
        """Its id is learned all the same, and it is deleted at once, not left to its timer."""
        for odd in self.ODD:
            with self.alone(odd=odd):
                self.write([job()], replacements=0)
                self.cloud.answer = {"createdAt": odd}
                self.assertEqual(self.run_list(), 3, self.out)
                self.assertIn("the time it was made can't be read", self.out)
                self.assertEqual((self.state()["pods"][0]["id"], self.cloud.made, self.cloud.pods), ("pod0001", ["pod0001"], {}))
                self.assertEqual([i for i, _ in self.cloud.deletes], ["pod0001"])

    def test_an_impossible_time_on_a_strangers_pod(self):
        for odd in self.ODD:
            with self.alone(odd=odd):
                self.write([job()])
                other, show = self.cloud.add("someone-elses"), self.cloud.show
                self.cloud.show = lambda p, one: dict(show(p, one), **({"createdAt": odd} if p["id"] == other else {}))
                self.assertEqual(self.run_list(), 0, self.out)
                self.assertEqual(list(self.cloud.pods), [other])
                self.assertEqual(self.cli(["strays", self.lst, "--api-key-file", os.path.join(self.d, "api-key")]), 1)
                self.assertIn("not one of this list's", self.out)

    def test_a_list_cut_short_is_no_answer(self):
        for i in range(5):
            self.cloud.add("p%d" % i)
        route = self.cloud.route
        self.cloud.route = lambda m, path, q, *a: self.cloud.says("busy") if "cursor" in q else route(m, path, q, *a)
        with self.assertRaises(NoAnswer):
            self.client().list()

    def test_refusals_stop_at_once(self):
        for status in (401, 402, 403, 422):
            with self.alone(status=status):
                self.write([job("one"), job("two")], max_pods=1)
                self.cloud.fault("create", 10 ** 6, (status, "no"))
                self.assertEqual(self.run_list(), 3, self.out)
                self.assertLessEqual(self.cloud.calls.count("create"), 2)

    def test_key_file(self):
        p = os.path.join(self.d, "k")
        for text in ("", "two words", "a\nb\n"):
            with open(p, "w") as f:
                f.write(text)
            os.chmod(p, 0o600)
            with self.assertRaises(KeyFileError) as c:
                runpod.read_key(p)
            self.assertNotIn("two words", str(c.exception))
        with open(p, "w") as f:
            f.write(KEY + "\r\n")
        self.assertEqual(runpod.read_key(p), KEY)
        if os.name != "nt":
            os.chmod(p, stat.S_IRUSR | stat.S_IRGRP)
            with self.assertRaisesRegex(KeyFileError, "other users"):
                runpod.read_key(p)


if __name__ == "__main__":
    unittest.main()
