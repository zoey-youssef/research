"""A local stand-in for a provider: its machines, which are folders, behind a small HTTP server. The
stand-ins for ssh and scp (fake_ssh.py) ask it which folder a port belongs to.

How a provider's own API looks is in stand_ins/<name>.py, a `StandIn` made from `Cloud` below. The
tests name calls as provider.Account does (OPS) and faults by what they mean (`fault`), so they are
the same for every provider."""

import json
import os
import shutil
import signal
import threading
import time
import traceback
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from pods import agent

OPS = ("create", "get", "list", "delete", "balance", "billed")
# The ways a machine can be another than the one asked for. `Provider.wrong` must notice each.
WRONG = ("not private", "too dear", "too small", "another GPU", "has a volume", "not deleted by its timer", "stops at another time",
         "doesn't say when it stops", "made long ago")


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
    # What a provider's StandIn says of itself.
    KEY = None  # the account's key
    POD_ENV = {}  # the variables that the provider puts into every machine
    OWN = {}  # its own fields in the job list's `pod`
    TRIES = 1  # how often its module sends a call, other than a create, that gets no answer
    DENIED = None  # what the message for a wrong key has in it
    WRONG = {}  # each of WRONG above -> what `answer` must be for it

    @staticmethod
    def connect(key_file, url):
        """The provider's Account, talking to `url` and not waiting long between its tries."""
        raise NotImplementedError

    @staticmethod
    def wrap_requests(around):
        """Puts `around(function, its name for the arguments)` around whatever sends one request. The
        name is the call's, with the machine's id if it has one: "delete pod0001"."""
        raise NotImplementedError

    @staticmethod
    def call(method, path):
        """(which of OPS a request is, the machine's id or None)."""
        raise NotImplementedError

    @staticmethod
    def says(what, text=None):
        """The answer (status, body, headers) that means "busy", "refused" or "no machine"."""
        raise NotImplementedError

    def denied(self, headers):
        """The answer to a request without the right key, or None if it has it."""
        raise NotImplementedError

    def route(self, method, path, q, headers, raw, ignored):
        """The answer to a request, done with `add`, `delete` and `pods`. `ignored`: say yes to a
        delete and don't do it."""
        raise NotImplementedError

    def __init__(self, root, price=0.27):
        self.root = root
        self.price = price
        self.lock = threading.RLock()
        self.pods, self.keys, self.ports = {}, {}, {}
        self.requests, self.calls = [], []  # (method, path, body); which of OPS
        self.made, self.deletes = [], []  # every pod ever made; (pod id, what `on_delete` said)
        self.errors = []
        self.balance, self.billed = 100.0, {}
        self.boot_s = 0.0
        self.faults = []  # [op, how many times, what]; an op's first one applies
        self.answer = {}  # fields to change in every machine's answer, such as one of WRONG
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
                    if len(body) < n:  # its sender was killed in the middle: no server would act on it
                        raise Drop()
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
        """The next `times` calls of `op` go wrong. For one of OPS `what` is "busy", "refused" or "no
        machine", or one of them with a text, (word, text); "drop before" or "drop after" the call is
        done, without an answer; "ignored", for a delete; or an answer in the provider's own words."""
        self.faults.append([op, times, what])

    def take(self, op):
        with self.lock:
            for f in self.faults:
                if f[0] == op and f[1] > 0:
                    f[1] -= 1
                    return f[2]
        return None

    def forget_keys(self):
        """The time for which a repeated create gives the same machine is over."""
        self.keys.clear()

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

    def delete(self, pod_id):
        """As it was asked to."""
        self.deletes.append((pod_id, self.on_delete()))
        self.lose(pod_id)

    def stop(self, pod_id):
        self.pods[pod_id]["state"] = "stopped"
        self.wipe(pod_id)

    def tick(self):
        now = time.time()
        for i, p in list(self.pods.items()):
            if p["state"] == "starting" and now >= p["born"] + self.boot_s:
                p["state"] = "running"
            if p["state"] == "running" and now >= p["born"] + self.boot_s + p["timer_s"]:
                self.lose(i)
            elif p["state"] == "running" and now >= p["stop_at"]:
                self.stop(i)

    def add(self, name, state="running", born=None, timer_s=9e5, stop_at=None, asked=None):
        """A new machine. `asked`: the request for it, for the StandIn's own use. `timer_s` and
        `stop_at` are what the request really brings about."""
        pod_id, port, now = "pod%04d" % (len(self.made) + 1), 20001 + len(self.made), time.time()
        os.makedirs(self.home(pod_id))
        self.pods[pod_id] = {"id": pod_id, "name": name, "state": state, "price": self.price, "made": born or now, "born": now,
                             "timer_s": timer_s, "stop_at": stop_at or now + 9e5, "port": port, "asked": asked}
        self.ports[port] = pod_id
        self.made.append(pod_id)
        return pod_id

    @staticmethod
    def address(p):
        return {"host": "127.0.0.1", "port": p["port"], "username": "root"}

    # Requests.

    def handle(self, method, path, headers, raw):
        u = urllib.parse.urlsplit(path)
        q = dict(urllib.parse.parse_qsl(u.query))
        if u.path == "/_test/pod":  # the ssh and scp stand-ins
            with self.lock:
                self.tick()
                p = self.pods.get(self.ports.get(int(q["port"])))
                fault = self.take(q["op"])
                return 200, {"home": self.home(p["id"]) if p and p["state"] == "running" else None, "fault": fault, "env": self.POD_ENV}, {}
        with self.lock:
            op = self.call(method, u.path)[0]
            self.requests.append((method, path, raw.decode()))
            self.calls.append(op)
            self.tick()
            denied = self.denied(headers)
            if denied:
                return denied
            fault = self.take(op)
            if fault == "drop before":
                raise Drop()
            if fault in ("busy", "refused", "no machine"):
                return self.says(fault)
            if isinstance(fault, tuple):
                return self.says(*fault) if isinstance(fault[0], str) else (fault + ({},))[:3]
            out = self.route(method, u.path, q, headers, raw, fault == "ignored")
            if fault == "drop after":
                raise Drop()
            return out


class Drop(Exception):
    """Close the connection without an answer."""
