"""Runpod's own side: the exact requests it is sent, how its answers are read, and its key."""

import json
import os
import stat
import unittest

from pods import joblist
from pods.provider import KeyFileError, NoAnswer
from pods.providers import runpod
from pods.tests.cloud import KEY
from pods.tests.support import CloudTest, a_list, job

# What a 9-hour job asks for, byte by byte. A change here is a change of what is rented.
CREATE = (
    '{"cloud": "SECURE", "cmd": ["/start.sh & sleep 48600; exit 0"], "disk": 40, '
    '"entrypoint": ["/usr/bin/env", "-u", "RUNPOD_API_KEY", "/bin/bash", "-c"], "env": {"PUBLIC_KEY": "ssh-ed25519 AAAAfake"}, '
    '"gpu": {"count": 1, "id": "NVIDIA RTX A5000", "minCudaVersion": "12.8", "minRamPerGpu": 24, "minVcpuCountPerGpu": 8}, '
    '"image": "runpod/pytorch:test-ubuntu2404", "name": "test-one-1", "ports": ["22/tcp"], '
    '"restarts": {"policy": "NEVER", "terminateOnExit": true}, "stopAt": "2096-10-02T07:06:40Z"}')


class TestRequests(CloudTest):
    def test_the_create_request(self):
        lst = joblist.JobList(a_list([job(hours=9)]), "l.json")
        body = lst.provider.request(lst.pod, "test-one-1", "ssh-ed25519 AAAAfake", lst.timer_s(lst.jobs[0]), 4e9 + 0.7)
        body = json.loads(json.dumps(body))  # as it comes back from the state file
        runpod.Api(KEY, base=self.cloud.url).create(body, "k")
        self.assertEqual(self.cloud.requests, [("POST", "/v2/pods", CREATE)])

    def test_start_command(self):
        c = runpod.start_command(1.5 * 3600)
        self.assertEqual(c["cmd"], ["/start.sh & sleep 5400; exit 0"])


class TestApi(CloudTest):
    def client(self, key=KEY):
        self.slept = []
        return runpod.Api(key, base=self.cloud.url, sleep=self.slept.append)

    def test_the_key_goes_only_over_https(self):
        for base in ("http://api.runpod.io", "http://localhost.example.com"):
            with self.assertRaises(ValueError):
                runpod.Api(KEY, base=base)

    def test_redirects_are_not_followed(self):
        other = self.client()
        self.cloud.fault("GET /v2/pods", 1, (302, "moved", {"Location": self.cloud.url + "/stolen"}))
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
        self.cloud.fault("GET /v2/pods", 2, (429, "slow down", {"Retry-After": "7"}))
        self.assertEqual(c.list(), [])
        self.assertEqual(self.slept, [7.0, 7.0])
        self.cloud.fault("POST /v2/pods", 1, (503, "busy"))
        with self.assertRaises(NoAnswer):
            c.create({}, "k")
        self.assertEqual(sum(r[0] == "POST" for r in self.cloud.requests), 1)

    def test_an_answer_of_another_shape_is_no_answer(self):
        self.cloud.route = lambda *a: (200, {"pod": 1}, {})
        c = self.client()
        for f in (c.list, c.balance, lambda: c.get("x"), lambda: c.billed(0), lambda: c.create({}, "k")):
            with self.assertRaises(NoAnswer):
                f()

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
