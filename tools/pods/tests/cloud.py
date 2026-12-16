"""A local stand-in for Runpod: its API as a small HTTP server, and its pods as folders. The
stand-ins for ssh and scp (fake_ssh.py, fake_scp.py) ask it which folder a port belongs to.

It checks what it is sent against the parts of the spec that the tool uses (field names, types,
the rules between fields), so a request that the real API would answer with 422 fails here too."""

import datetime
import json
import os
import re
import shutil
import signal
import threading
import time
import traceback
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from pods import agent

KEY = "rpa_TESTKEY0123456789SECRET"
POD_KEY = "rpa_PODSOWNKEY9876543210"  # what Runpod puts into every pod

BODY = {"name": str, "cloud": str, "image": str, "gpu": dict, "disk": int, "ports": list, "env": dict, "stopAt": str,
        "restarts": dict, "entrypoint": list, "cmd": list}
GPU = {"id": str, "count": int, "minCudaVersion": str, "minRamPerGpu": int, "minVcpuCountPerGpu": int}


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


def end_attempts(home):
    """Ends what runs on the pod in folder `home`, and nothing else: an attempt may be long over, and
    its pid another process's, such as the `run` of a test beside this one."""
    run = os.path.join(home, "pods-job", "run")
    for d in os.listdir(run) if os.path.isdir(run) else []:
        rec = agent.read_json(os.path.join(run, d, "pid.json"))
        if rec and os.name == "nt":
            agent.windows_end(os.path.join(run, d))
        elif rec and not agent.reused(rec):
            try:
                os.killpg(rec["pid"], signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass


class Cloud:
    def __init__(self, root, price=0.27):
        self.root = root
        self.price = price
        self.lock = threading.RLock()
        self.pods, self.keys, self.requests, self.ports = {}, {}, [], {}
        self.made, self.deletes = [], []  # every pod ever made; (pod id, what `on_delete` said)
        self.errors = []
        self.balance, self.billed = 100.0, {}
        self.boot_s = 0.0
        self.faults = []  # [op, how many times, what]; an op's first one applies
        self.answer = {}  # fields to change in every pod's answer
        self.on_delete = lambda: None
        cloud = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):
                pass

            def go(self):
                n = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(n) if n else b""
                try:
                    status, out, headers = cloud.handle(self.command, self.path, self.headers, body)
                except Exception as e:
                    if not isinstance(e, Drop):
                        cloud.errors.append(traceback.format_exc())
                    self.close_connection = True
                    self.connection.close()
                    return
                raw = b"" if out is None else json.dumps(out).encode()
                self.send_response(status)
                for k, v in headers.items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            do_GET = do_POST = do_DELETE = go

        class Server(ThreadingHTTPServer):
            daemon_threads = True

            def handle_error(self, *a):
                pass  # a caller that was killed

        self.server = Server(("127.0.0.1", 0), Handler)
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()

    def close(self):
        for p in list(self.pods):
            self.wipe(p)
        self.server.shutdown()
        self.server.server_close()

    # Faults.

    def fault(self, op, times=1, what="fail"):
        self.faults.append([op, times, what])

    def take(self, op):
        with self.lock:
            for f in self.faults:
                if f[0] == op and f[1] > 0:
                    f[1] -= 1
                    return f[2]
        return None

    # Pods.

    def home(self, pod_id):
        return os.path.join(self.root, pod_id)

    def wipe(self, pod_id):
        """The container's disk and processes go."""
        home = self.home(pod_id)
        end_attempts(home)
        for _ in range(50):
            shutil.rmtree(home, ignore_errors=True)
            if not os.path.exists(home):
                return
            time.sleep(0.1)

    def wipe_work(self, pod_id):
        """What the job had goes, and the job with it. The agent stays."""
        end_attempts(self.home(pod_id))
        for x in ("run", "work", "logs"):
            shutil.rmtree(os.path.join(self.home(pod_id), "pods-job", x), ignore_errors=True)

    def lose(self, pod_id):
        """The pod vanishes: a host failure, or its own timer."""
        with self.lock:
            self.pods.pop(pod_id, None)
        self.wipe(pod_id)

    def stop(self, pod_id, status="EXITED"):
        self.pods[pod_id].update(status=status, stopAt=None)  # "Any stop clears `stopAt`"
        self.wipe(pod_id)

    def tick(self):
        now = time.time()
        for i, p in list(self.pods.items()):
            if p["status"] == "PROVISIONING" and now >= p["_born"] + self.boot_s:
                p["status"] = "RUNNING"
            if p["status"] == "RUNNING" and now >= p["_born"] + self.boot_s + p["_timer"]:
                self.lose(i)  # the container exited: policy NEVER, terminateOnExit
            elif p["status"] == "RUNNING" and now >= p["_stop"]:
                self.stop(i)

    def add(self, name, status="RUNNING", born=None, body=None):
        pod_id = "pod%04d" % (len(self.made) + 1)
        port = 20001 + len(self.made)
        os.makedirs(self.home(pod_id))
        body = body or {"image": "x", "gpu": {"id": "G"}, "stopAt": rfc(time.time() + 9e5), "restarts": {}, "cmd": ["sleep 900000"], "disk": 1}
        self.pods[pod_id] = {
            "id": pod_id, "name": name, "status": status, "cloud": "SECURE", "cost": self.price, "image": body["image"], "disk": body["disk"],
            "gpu": {"id": body["gpu"]["id"], "count": 1, "vcpuCount": 9, "memory": 25}, "mounts": {}, "cudaVersion": "12.8",
            "env": {"RUNPOD_API_KEY": POD_KEY}, "createdAt": rfc(born or time.time()), "stopAt": body["stopAt"],
            "restarts": dict({"max": None, "count": 0, "lastExitCode": None}, **body["restarts"]),
            "_born": time.time(), "_stop": unrfc(body["stopAt"]), "_port": port, "_body": body,
            "_timer": float(re.search(r"sleep (\d+)", body["cmd"][-1]).group(1))}
        self.ports[port] = pod_id
        self.made.append(pod_id)
        return pod_id

    def show(self, p, one):
        d = {k: v for k, v in p.items() if not k.startswith("_")}
        up = one and p["status"] == "RUNNING"
        d["ssh"] = {"proxy": None, "direct": {"host": "127.0.0.1", "port": p["_port"], "username": "root", "command": ""} if up else None}
        d.update(self.answer)
        return d

    # The API.

    def handle(self, method, path, headers, raw):
        u = urllib.parse.urlsplit(path)
        q = dict(urllib.parse.parse_qsl(u.query))
        if u.path == "/_test/pod":  # the ssh and scp stand-ins
            with self.lock:
                self.tick()
                p = self.pods.get(self.ports.get(int(q["port"])))
                fault = self.take(q["op"])
                return 200, {"home": self.home(p["id"]) if p and p["status"] == "RUNNING" else None, "fault": fault}, {}
        with self.lock:
            self.requests.append((method, path, raw.decode()))
            self.tick()
            if headers.get("Authorization") != "Bearer " + KEY:
                return 401, {"title": "Unauthorized", "status": 401, "detail": "bad token " + str(headers.get("Authorization"))}, {}
            op = "%s %s" % (method, re.sub(r"^/v2/pods/.+", "/v2/pods/id", u.path))
            fault = self.take(op)
            if fault == "drop before":
                raise Drop()
            if isinstance(fault, tuple):
                return fault[0], {"title": "x", "status": fault[0], "detail": fault[1]}, fault[2] if len(fault) > 2 else {}
            out = self.route(method, u.path, q, headers, raw, fault)
            if fault == "drop after":
                raise Drop()
            return out

    def route(self, method, path, q, headers, raw, fault):
        no = lambda s, t: (s, {"title": t, "status": s, "detail": t}, {})  # noqa: E731
        if (method, path) == ("POST", "/v2/pods"):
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
            pod_id = self.add(b["name"], "PROVISIONING", body=b)
            self.keys[key] = (raw, pod_id)
            return 201, self.show(self.pods[pod_id], True), {}
        if (method, path) == ("GET", "/v2/pods"):
            ids = sorted(self.pods, reverse=True)
            at = int(q.get("cursor", "0"))
            more = at + 2 < len(ids)  # small pages, so that paging is always tested
            return 200, {"pods": [self.show(self.pods[i], False) for i in ids[at:at + 2]],
                         "pagination": {"nextCursor": str(at + 2) if more else None, "hasNextPage": more}}, {}
        if path == "/v2/billing/balance":
            return 200, {"balanceAmount": self.balance, "billingMode": "PREPAID"}, {}
        if path == "/v2/billing/pods":
            if not re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\Z", q["startTime"]) or q["bucketSize"] != "hour":
                return no(422, "bad query")
            return 200, {"records": [{"podId": i, "totalAmount": v / 2} for i, v in self.billed.items() for _ in (0, 1)], "metadata": {}}, {}
        m = re.match(r"/v2/pods/([^/]+)\Z", path)
        if m and m.group(1) in self.pods:
            if method == "GET":
                return 200, self.show(self.pods[m.group(1)], True), {}
            if method == "DELETE":
                if fault != "ignored":
                    self.deletes.append((m.group(1), self.on_delete()))
                    self.lose(m.group(1))
                return 204, None, {}
        return no(404, "resource not found")


class Drop(Exception):
    """Close the connection without an answer."""
