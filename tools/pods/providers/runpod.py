"""Everything that is Runpod's own, behind the interface in provider.py: what a pod is asked for
with and checked against, and the calls of its REST API v2 that this tool needs, with their real
field names (https://api.runpod.io/v2/openapi.json, read 2026-12-15).

The key is read from a file and leaves this module in one place only, the Authorization header.
It is never in an exception, a repr or a log, and redirects are refused because urllib would carry
the header along to wherever they point."""

import json
import os
import stat
import time
import urllib.error
import urllib.parse
import urllib.request

from ..provider import GONE, RUNNING, STARTING, STOPPED, Account, KeyFileError, Machine, NoAnswer, Provider, Refused
from ..times import parse_time, rfc3339

BASE = "https://api.runpod.io"
TIMEOUT_S = 60
RETRIES = 4
MAX_BODY = 64 * 1024 * 1024
DISK_USD_PER_GB_HOUR = 0.10 / 720  # container disk, docs.runpod.io/pods/pricing, 2026-12-15
STATES = {"RUNNING": RUNNING, "EXITED": STOPPED, "ERROR": STOPPED, "TERMINATED": GONE}


def start_command(timer_s):
    """The container's main process: the image's own start script in the background (it starts
    sshd), then a timer. When the timer ends the container exits, and with `restarts` as below
    Runpod deletes the pod, whether or not anyone is left to ask for it. `env -u` keeps Runpod's
    own key out of everything the container starts. The `exit 0` keeps bash as the main process,
    where it also collects the processes that others leave behind."""
    script = "/start.sh & sleep %d; exit 0" % int(timer_s)
    return {"entrypoint": ["/usr/bin/env", "-u", "RUNPOD_API_KEY", "/bin/bash", "-c"], "cmd": [script]}


def same_stop(d, stop_at):
    """Whether the pod stops when we asked for it. Two requests rarely agree on it to the minute,
    so with the name it also tells our pod from another run's."""
    t = parse_time(d.get("stopAt"))
    return t is not None and abs(t - stop_at) < 60


class Runpod(Provider):
    name, title = "runpod", "Runpod"
    guarantees = {
        "ends": "the container's main process is a timer, and `restarts` deletes the pod when it exits; `stopAt` stops a pod that is "
                "still there, and a stopped pod without a volume costs nothing",
        "once": "Idempotency-Key, whose limit of 24 hours is `repeat_s`",
        "money": "`cost`, GET /v2/billing/pods and GET /v2/billing/balance",
        "deleted": "GET /v2/pods and /v2/pods/{id}",
        "private": "`cloud` is SECURE, in the request and in what comes back",
    }
    fields = ("gpu", "image")
    repeat_s = 24 * 3600
    stop_slack_s = 300  # a stop takes up to about 90 s, and billing runs every 5 minutes

    def bad_fields(self, own):
        return next(("%s must be a non-empty string" % k for k in self.fields if not isinstance(own[k], str) or not own[k].strip()), None)

    def rate(self, price, disk_gb):
        return price + disk_gb * DISK_USD_PER_GB_HOUR

    def request(self, spec, name, public_key, timer_s, stop_at):
        body = {
            "name": name,
            "cloud": "SECURE",  # the user's decision (2026-12-15): never community machines
            "image": spec.own["image"],
            "gpu": {"id": spec.own["gpu"], "count": 1, "minCudaVersion": spec.min_cuda, "minRamPerGpu": spec.min_ram_gb,
                    "minVcpuCountPerGpu": spec.min_vcpus},
            "disk": spec.disk_gb,
            "ports": ["22/tcp"],
            "env": {"PUBLIC_KEY": public_key},
            "stopAt": rfc3339(stop_at),
            "restarts": {"policy": "NEVER", "terminateOnExit": True},
        }
        body.update(start_command(timer_s))
        return body

    def ours(self, machine, opened, stop_at):
        """Runpod clears `stopAt` when a pod stops, so for a dead one the time it was made has to do."""
        if machine.state in (STOPPED, GONE) and not machine.raw.get("stopAt"):
            return machine.made is not None and opened - 300 < machine.made < stop_at
        return same_stop(machine.raw, stop_at)

    def wrong(self, spec, machine, opened, stop_at, now):
        """Not compared: the CUDA version, the disk and the image."""
        d = machine.raw
        gpu, restarts, mounts = d.get("gpu") or {}, d.get("restarts") or {}, d.get("mounts") or {}
        cost = d.get("cost")
        if d.get("cloud") != "SECURE":
            return "it is not on the Secure Cloud (%r)" % d.get("cloud")
        if any(mounts.values()):
            return "it has a volume"
        if gpu.get("id") != spec.own["gpu"]:
            return "its GPU is %r" % gpu.get("id")
        if (gpu.get("vcpuCount") or 0) < spec.min_vcpus or (gpu.get("memory") or 0) < spec.min_ram_gb:
            return "it has %s vCPUs and %s GB of RAM" % (gpu.get("vcpuCount"), gpu.get("memory"))
        if not isinstance(cost, (int, float)) or cost <= 0 or cost > spec.max_price + 1e-6:
            return "it costs $%s an hour, over the list's $%.2f" % (cost, spec.max_price)
        if restarts.get("policy") != "NEVER" or restarts.get("terminateOnExit") is not True:
            return "it wouldn't be deleted when its timer ends"
        if not same_stop(d, stop_at):
            return "it stops at %s, not at %s" % (d.get("stopAt"), rfc3339(stop_at))
        if d.get("createdAt") and machine.made is None:
            return "the time it was made can't be read (%r)" % d["createdAt"]
        if machine.made is not None and not opened - 300 < machine.made < now + 300:
            return "this computer's clock is wrong, and with it the stop time: Runpod made the pod at %s" % d["createdAt"]
        return None

    def connect(self, key_file):
        return Api(read_key(key_file))


class ApiError(Refused):
    """`status` is the HTTP status. 400 to a create is also "no such machine is free". 409 is an
    Idempotency-Key whose pod has been deleted since, or the account's limit on GPUs, and then
    nothing was made; the trial must show how to tell them apart (docs/pods.md, point 4)."""

    def __init__(self, status, detail):
        super().__init__("HTTP %d: %s" % (status, detail))
        self.status = status
        self.later, self.used = status in (400, 409), status == 409
        self.detail = detail


def read_key(path):
    """The API key in `path`. Errors name the file, never what is in it."""
    try:
        with open(path, encoding="ascii") as f:
            key = f.read().strip()
        mode = os.stat(path).st_mode
    except (OSError, UnicodeDecodeError) as e:
        raise KeyFileError("can't read the API key file %s (%s)" % (path, type(e).__name__))
    if not key or any(c.isspace() or not c.isprintable() for c in key):
        raise KeyFileError("%s must hold the API key on one line and nothing else" % path)
    if os.name != "nt" and mode & (stat.S_IRWXG | stat.S_IRWXO):
        raise KeyFileError("%s can be read by other users: chmod 600 it" % path)
    return key


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None  # urllib then raises HTTPError with the 3xx


class Api(Account):
    def __init__(self, key, base=BASE, sleep=time.sleep, retry_s=2.0):
        u = urllib.parse.urlsplit(base)
        if u.scheme != "https" and u.hostname != "127.0.0.1":
            raise ValueError("the API key is only sent over https")
        self._key = key
        self.base = base
        self._sleep = sleep
        self._retry_s = retry_s
        self._open = urllib.request.build_opener(_NoRedirect).open

    def redact(self, text):
        """Nothing should need it; it is here for the message that would otherwise be the exception."""
        return text.replace(self._key, "[key]")

    def _once(self, method, path, body=None, headers=None):
        """The parsed body or None, or raises. NoAnswer carries `.wait`."""
        data = None if body is None else json.dumps(body, sort_keys=True).encode("utf-8")
        req = urllib.request.Request(self.base + path, data=data, method=method)
        req.add_unredirected_header("Authorization", "Bearer " + self._key)
        req.add_header("Accept", "application/json")
        req.add_header("User-Agent", "research-pods/1")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        for k, v in (headers or {}).items():
            req.add_header(k, v)
        try:
            with self._open(req, timeout=TIMEOUT_S) as r:
                raw = r.read(MAX_BODY + 1)
                if len(raw) > MAX_BODY:
                    raise self._unreachable("the answer is too large")
                return json.loads(raw.decode("utf-8")) if raw else None
        except urllib.error.HTTPError as e:
            status = e.code
            detail = self._detail(e)
            wait = e.headers.get("Retry-After") if e.headers else None
            if status == 429 or status >= 500:
                raise self._unreachable("HTTP %d: %s" % (status, detail), wait)
            raise ApiError(status, detail) from None
        except (OSError, ValueError, urllib.error.URLError) as e:
            reason = getattr(e, "reason", None)
            raise self._unreachable("%s: %s" % (type(e).__name__, self.redact(str(reason or e))[:200])) from None
        except Exception as e:  # http.client's protocol errors
            if isinstance(e, NoAnswer):
                raise
            raise self._unreachable(type(e).__name__) from None

    @staticmethod
    def _unreachable(why, wait=None):
        e = NoAnswer(why)
        try:
            e.wait = min(60.0, max(0.0, float(wait)))
        except (TypeError, ValueError):
            e.wait = None
        return e

    def _detail(self, e):
        try:
            d = json.loads(e.read(65536).decode("utf-8"))
            text = "%s %s" % (d.get("detail") or d.get("title") or "", "; ".join(map(str, d.get("errors") or [])))
        except Exception:
            text = "no detail"
        return self.redact(text.strip())[:500]

    def _call(self, method, path):
        """A read or a delete: both are safe to repeat."""
        for i in range(RETRIES):
            try:
                return self._once(method, path)
            except NoAnswer as e:
                if i == RETRIES - 1:
                    raise
                self._sleep(e.wait if e.wait is not None else self._retry_s * 2 ** i)

    # Each reads fields out of the answer here, so an answer of another shape is NoAnswer
    # (unknown, try again) and never a KeyError halfway through a decision.

    def create(self, request, key):
        return self._pod(self._once("POST", "/v2/pods", request, {"Idempotency-Key": key}))

    def get(self, machine_id):
        try:
            return self._pod(self._call("GET", "/v2/pods/" + urllib.parse.quote(machine_id, safe="")))
        except ApiError as e:
            if e.status != 404:
                raise
        return None

    def delete(self, machine_id):
        self._call("DELETE", "/v2/pods/" + urllib.parse.quote(machine_id, safe=""))

    def list(self):
        """Cluster members included."""
        out, cursor = [], None
        for _ in range(1000):
            q = {"includeClusterPods": "true", "limit": "1000"}
            if cursor:
                q["cursor"] = cursor
            d = self._call("GET", "/v2/pods?" + urllib.parse.urlencode(q))
            try:
                out.extend(self._pod(p) for p in d["pods"])
                more, cursor = d["pagination"]["hasNextPage"], d["pagination"]["nextCursor"]
            except (KeyError, TypeError):
                raise self._unreachable("the pod list has another shape than the spec's")
            if not more:
                return out
            if not cursor:
                break
        raise self._unreachable("the pod list never ends")

    def _pod(self, d):
        if not isinstance(d, dict) or not isinstance(d.get("id"), str) or not d["id"] or not isinstance(d.get("status"), str):
            raise self._unreachable("a pod has another shape than the spec's")
        cost, ssh, where = d.get("cost"), d.get("ssh"), ("host", "port", "username")
        direct = ssh.get("direct") if isinstance(ssh, dict) else None
        return Machine(
            id=d["id"], name=d.get("name") or "", state=STATES.get(d["status"], STARTING), said=d["status"],
            price=cost if isinstance(cost, (int, float)) else None, made=parse_time(d.get("createdAt")),
            ssh={k: direct[k] for k in where} if isinstance(direct, dict) and all(direct.get(k) for k in where) else None, raw=d)

    def balance(self):
        d = self._call("GET", "/v2/billing/balance")
        try:
            return float(d["balanceAmount"])
        except (KeyError, TypeError, ValueError):
            raise self._unreachable("the balance has another shape than the spec's")

    def billed(self, since):
        q = urllib.parse.urlencode({"startTime": rfc3339(since), "bucketSize": "hour"})
        d = self._call("GET", "/v2/billing/pods?" + q)
        out = {}
        try:
            for r in d["records"]:
                out[r["podId"]] = out.get(r["podId"], 0.0) + float(r["totalAmount"])
        except (KeyError, TypeError, ValueError):
            raise self._unreachable("the billing record has another shape than the spec's")
        return out


PROVIDER = Runpod()
