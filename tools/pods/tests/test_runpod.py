"""Runpod's own side: the exact requests it is sent."""

import json
import unittest

from pods import joblist, runner
from pods.api import Api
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
        body = runner.create_body(lst, lst.jobs[0], "test-one-1", "ssh-ed25519 AAAAfake", 4e9 + 0.7)
        body = json.loads(json.dumps(body))  # as it comes back from the state file
        Api(KEY, base=self.cloud.url).create_pod(body, "k")
        self.assertEqual(self.cloud.requests, [("POST", "/v2/pods", CREATE)])


if __name__ == "__main__":
    unittest.main()
