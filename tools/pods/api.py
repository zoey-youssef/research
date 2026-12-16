"""Runpod's REST API v2 (https://api.runpod.io/v2/openapi.json, read 2026-12-15): only the calls
this tool needs, with their real field names.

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

BASE = "https://api.runpod.io"
TIMEOUT_S = 60
RETRIES = 4
MAX_BODY = 64 * 1024 * 1024


class ApiError(Exception):
    """Runpod answered, and the answer is no. `status` is the HTTP status."""

    def __init__(self, status, detail):
        super().__init__("HTTP %d: %s" % (status, detail))
        self.status = status
        self.detail = detail


class ApiUnreachable(Exception):
    """No usable answer (no network, a timeout, 429, 5xx, a broken body). For a create or a delete
    this says nothing about whether it happened."""


class KeyFileError(Exception):
    pass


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


class Api:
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
        """`text` without the key, for everything that is printed or saved. Nothing should need
        it; it is here for the message that would otherwise be the exception."""
        return text.replace(self._key, "[key]")

    def _once(self, method, path, body=None, headers=None):
        """(parsed body or None, None), or raises. ApiUnreachable carries `.wait`."""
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
            if isinstance(e, ApiUnreachable):
                raise
            raise self._unreachable(type(e).__name__) from None

    @staticmethod
    def _unreachable(why, wait=None):
        e = ApiUnreachable(why)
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
            except ApiUnreachable as e:
                if i == RETRIES - 1:
                    raise
                self._sleep(e.wait if e.wait is not None else self._retry_s * 2 ** i)

    # Each reads fields out of the answer here, so an answer of another shape is ApiUnreachable
    # (unknown, try again) and never a KeyError halfway through a decision.

    def create_pod(self, body, key):
        """One attempt, never repeated here: the caller saves that it is about to ask, and asks
        again with the same `key` and body if the answer is lost (Runpod's Idempotency-Key: the
        same pod comes back, for 24 hours)."""
        return self._pod(self._once("POST", "/v2/pods", body, {"Idempotency-Key": key}))

    def get_pod(self, pod_id):
        return self._pod(self._call("GET", "/v2/pods/" + urllib.parse.quote(pod_id, safe="")))

    def delete_pod(self, pod_id):
        self._call("DELETE", "/v2/pods/" + urllib.parse.quote(pod_id, safe=""))

    def list_pods(self):
        """Every pod on the account, cluster members included."""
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
        return d

    def balance(self):
        """Dollars left on the account."""
        d = self._call("GET", "/v2/billing/balance")
        try:
            return float(d["balanceAmount"])
        except (KeyError, TypeError, ValueError):
            raise self._unreachable("the balance has another shape than the spec's")

    def pod_billing(self, start):
        """{pod id: dollars billed since `start` (RFC 3339)}."""
        q = urllib.parse.urlencode({"startTime": start, "bucketSize": "hour"})
        d = self._call("GET", "/v2/billing/pods?" + q)
        out = {}
        try:
            for r in d["records"]:
                out[r["podId"]] = out.get(r["podId"], 0.0) + float(r["totalAmount"])
        except (KeyError, TypeError, ValueError):
            raise self._unreachable("the billing record has another shape than the spec's")
        return out
