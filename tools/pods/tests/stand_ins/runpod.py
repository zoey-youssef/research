"""Stands in for Runpod: its REST API v2 in front of the machines in cloud.py.

It checks what it is sent against the parts of the spec that the tool uses (field names, types,
the rules between fields), so a request that the real API would answer with 422 fails here too."""

import datetime
import json
import re
import time

from pods.providers import runpod
from pods.tests.cloud import Cloud

BODY = {"name": str, "cloud": str, "image": str, "gpu": dict, "disk": int, "ports": list, "env": dict, "stopAt": str,
        "restarts": dict, "entrypoint": list, "cmd": list}
GPU = {"id": str, "count": int, "minCudaVersion": str, "minRamPerGpu": int, "minVcpuCountPerGpu": int}
OPS = {("POST", "/v2/pods"): "create", ("GET", "/v2/pods"): "list", ("GET", "/v2/billing/balance"): "balance", ("GET", "/v2/billing/pods"): "billed"}
STATUS = {"starting": "PROVISIONING", "running": "RUNNING", "stopped": "EXITED"}


def rfc(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def unrfc(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc).timestamp()


def problems(b):
    """What the spec's CreatePodRequest says against a body."""
    out = ["$: additional properties %r not allowed" % k for k in b if k not in BODY]
    out += ["$.%s: wrong type" % k for k, t in BODY.items() if k in b and not isinstance(b[k], t)]
    out += ["$: missing %s" % k for k in ("name", "image", "gpu") if k not in b]
    if not out:
        out += ["$.gpu: %s" % k for k, v in b["gpu"].items() if k not in GPU or not isinstance(v, GPU[k])]
        out += ["$.env.%s" % k for k, v in b["env"].items() if not isinstance(v, str)]
        out += ["$.restarts: %s" % k for k in b["restarts"] if k not in ("policy", "max", "terminateOnExit")]
        out += ["$.restarts: 'not' failed"] if b["restarts"].get("policy") == "NEVER" and "max" in b["restarts"] else []
        out += ["$.stopAt"] if not re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\Z", b["stopAt"]) else []
        out += ["$.ports"] if not all(re.match(r"\d+/(tcp|http)\Z", p) for p in b["ports"]) else []
    return out


def no(status, text):
    return status, {"title": text, "status": status, "detail": text}, {}


class StandIn(Cloud):
    KEY = "rpa_TESTKEY0123456789SECRET"
    POD_ENV = {"RUNPOD_API_KEY": "rpa_PODSOWNKEY9876543210"}  # what Runpod puts into every pod
    OWN = {"gpu": "NVIDIA RTX A5000", "image": "runpod/pytorch:test-ubuntu2404"}
    TRIES = runpod.RETRIES
    DENIED = "HTTP 401"
    WRONG = {
        "not private": {"cloud": "COMMUNITY"},
        "too dear": {"cost": 0.31},
        "too small": {"gpu": {"id": "NVIDIA RTX A5000", "vcpuCount": 4, "memory": 25}},
        "another GPU": {"gpu": {"id": "NVIDIA RTX A4000", "vcpuCount": 9, "memory": 25}},
        "has a volume": {"mounts": {"persistent": {"size": 20, "path": "/workspace"}}},
        "not deleted by its timer": {"restarts": {"policy": "ALWAYS", "terminateOnExit": False}},
        "stops at another time": {"stopAt": "2036-01-01T00:00:00Z"},
        "doesn't say when it stops": {"stopAt": None},
        "made long ago": {"createdAt": "2020-01-01T00:00:00Z"},
    }

    @staticmethod
    def connect(key_file, url):
        return runpod.Api(runpod.read_key(key_file), base=url, retry_s=0.01)

    @staticmethod
    def wrap_requests(around):
        def name(self, method, path, *a, **k):
            return " ".join(x for x in StandIn.call(method, path.split("?")[0]) if x)
        runpod.Api._once = around(runpod.Api._once, name)

    @staticmethod
    def call(method, path):
        m = re.match(r"/v2/pods/([^/]+)\Z", path)
        return (method.lower(), m.group(1)) if m else (OPS.get((method, path)), None)

    @staticmethod
    def says(what, text=None):
        return no(*{"busy": (503, text or "busy"), "refused": (403, text or "no"), "no machine": (400, text or "no capacity")}[what])

    def denied(self, headers):
        sent = headers.get("Authorization")
        return None if sent == "Bearer " + self.KEY else no(401, "bad token " + str(sent))

    def show(self, p, one):
        """A pod as the API gives it. Only a look at `one` says where its ssh is."""
        b = p["asked"] or {"image": "x", "gpu": {"id": "G"}, "stopAt": rfc(p["stop_at"]), "restarts": {}, "disk": 1}
        d = {"id": p["id"], "name": p["name"], "status": STATUS[p["state"]], "cloud": "SECURE", "cost": p["price"], "image": b["image"],
             "disk": b["disk"], "gpu": {"id": b["gpu"]["id"], "count": 1, "vcpuCount": 9, "memory": 25}, "mounts": {}, "cudaVersion": "12.8",
             "env": self.POD_ENV, "createdAt": rfc(p["made"]), "stopAt": None if p["state"] == "stopped" else b["stopAt"],  # "Any stop clears `stopAt`"
             "restarts": dict({"max": None, "count": 0, "lastExitCode": None}, **b["restarts"])}
        d["ssh"] = {"proxy": None, "direct": dict(self.address(p), command="") if one and p["state"] == "running" else None}
        d.update(self.answer)
        return d

    def route(self, method, path, q, headers, raw, ignored):
        op, pod_id = self.call(method, path)
        if op == "create":
            b = json.loads(raw)
            bad = problems(b)
            if bad:
                return 422, {"title": "Unprocessable", "status": 422, "detail": "Request validation failed.", "errors": bad}, {}
            key = headers.get("Idempotency-Key")
            if key in self.keys:
                old, pod_id = self.keys[key]
                if old != raw:
                    return no(409, "the key was used with another body")
                if pod_id not in self.pods:
                    return no(409, "what the key created has been deleted")
                return 201, self.show(self.pods[pod_id], True), {}
            if unrfc(b["stopAt"]) <= time.time():
                return no(400, "stopAt is in the past")
            # `restarts` is what makes the end of the main process delete the pod.
            ends = b["restarts"] == {"policy": "NEVER", "terminateOnExit": True}
            timer = float(re.search(r"sleep (\d+)", b["cmd"][-1]).group(1)) if ends else 9e9
            pod_id = self.add(b["name"], "starting", timer_s=timer, stop_at=unrfc(b["stopAt"]), asked=b)
            self.keys[key] = (raw, pod_id)
            return 201, self.show(self.pods[pod_id], True), {}
        if op == "list":
            ids = sorted(self.pods, reverse=True)
            at = int(q.get("cursor", "0"))
            more = at + 2 < len(ids)  # small pages, so that paging is always tested
            return 200, {"pods": [self.show(self.pods[i], False) for i in ids[at:at + 2]],
                         "pagination": {"nextCursor": str(at + 2) if more else None, "hasNextPage": more}}, {}
        if op == "balance":
            return 200, {"balanceAmount": self.balance, "billingMode": "PREPAID"}, {}
        if op == "billed":
            if not re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\Z", q["startTime"]) or q["bucketSize"] != "hour":
                return no(422, "bad query")
            return 200, {"records": [{"podId": i, "totalAmount": v / 2} for i, v in self.billed.items() for _ in (0, 1)], "metadata": {}}, {}
        if pod_id in self.pods:
            if op == "get":
                return 200, self.show(self.pods[pod_id], True), {}
            if op == "delete":
                if not ignored:
                    self.delete(pod_id)
                return 204, None, {}
        return no(404, "resource not found")
