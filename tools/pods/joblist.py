"""The job list: one JSON file that says what to run, on what, and for how much at most
(docs/pods.md, "The job list"). Everything that trades money against risk is required: there are
no hidden defaults (a job's `checkpoint`, which can be left out, only adds a safeguard), and an unknown field is an error rather than a silently ignored limit."""

import hashlib
import json
import math
import os
import re

from . import provider

NAME_RE = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?\Z")
FILE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}\Z")
CUDA_RE = re.compile(r"\d+\.\d+\Z")

TIMER_FACTOR = 1.5  # a pod's own timer, as a multiple of its job's `hours`
STOP_AFTER_TIMER_S = 3600  # a pod's stop time, this long after the timer's latest end


class ListError(ValueError):
    """The list can't be used as it is written."""


def _fields(d, what, required, optional=()):
    if not isinstance(d, dict):
        raise ListError("%s must be an object" % what)
    missing = [k for k in required if k not in d]
    unknown = sorted(set(d) - set(required) - set(optional))
    if missing:
        raise ListError("%s: missing %s" % (what, ", ".join(missing)))
    if unknown:
        raise ListError("%s: unknown field %s" % (what, ", ".join(unknown)))


def _number(d, key, what, low=0.0, whole=False, low_ok=False):
    v = d[key]
    kinds = (int,) if whole else (int, float)
    if isinstance(v, bool) or not isinstance(v, kinds) or not math.isfinite(v):
        raise ListError("%s: %s must be a %snumber" % (what, key, "whole " if whole else ""))
    if v < low or (v == low and not low_ok):
        raise ListError("%s: %s must be %s %g" % (what, key, "at least" if low_ok else "over", low))
    return v


def _text(d, key, what):
    v = d[key]
    if not isinstance(v, str) or not v.strip():
        raise ListError("%s: %s must be a non-empty string" % (what, key))
    return v


def _argv(d, key, what):
    v = d[key]
    if not isinstance(v, list) or not v or not all(isinstance(x, str) and "\0" not in x for x in v) or not v[0]:
        raise ListError("%s: %s must be a list of strings, the program first" % (what, key))
    return list(v)


class PodSpec:
    """What every pod of the list must be. `own`: the fields that only its provider knows."""

    def __init__(self, d, prov):
        w = "pod"
        _fields(d, w, ("max_price_per_hour", "min_vcpus", "min_ram_gb", "min_cuda", "disk_gb") + prov.fields)
        self.own = {k: d[k] for k in prov.fields}
        bad = prov.bad_fields(self.own)
        if bad:
            raise ListError("pod: %s" % bad)
        self.max_price = float(_number(d, "max_price_per_hour", w))
        self.min_vcpus = _number(d, "min_vcpus", w, 1, whole=True, low_ok=True)
        self.min_ram_gb = _number(d, "min_ram_gb", w, 1, whole=True, low_ok=True)
        self.disk_gb = _number(d, "disk_gb", w, 1, whole=True, low_ok=True)
        self.min_cuda = _text(d, "min_cuda", w)
        if not CUDA_RE.match(self.min_cuda):
            raise ListError('pod: min_cuda must look like "12.8"')


class Job:
    def __init__(self, d, base):
        name = d.get("name") if isinstance(d, dict) else None
        w = "job %s" % name if isinstance(name, str) else "job"
        _fields(d, w, ("name", "hours", "inputs", "command", "resume_command", "output"), ("checkpoint",))
        self.name = _text(d, "name", w)
        if not NAME_RE.match(self.name):
            raise ListError("%s: the name must match %s" % (w, NAME_RE.pattern))
        self.hours = float(_number(d, "hours", w))
        self.command = _argv(d, "command", w)
        self.resume_command = _argv(d, "resume_command", w)
        self.output = _text(d, "output", w)
        self.checkpoint = _text(d, "checkpoint", w) if "checkpoint" in d else None
        parts = self.output.split("/")
        if "\\" in self.output or ":" in self.output or any(p in ("", ".", "..") for p in parts):
            raise ListError("%s: output must be a plain relative folder such as out or a/b" % w)
        if not isinstance(d["inputs"], dict):
            raise ListError("%s: inputs must be an object of name -> local file" % w)
        self.inputs = {}
        for k, v in sorted(d["inputs"].items()):
            if not FILE_RE.match(k) or k.endswith(".part"):
                raise ListError("%s: input name %r must match %s and not end in .part" % (w, k, FILE_RE.pattern))
            if not isinstance(v, str) or not v:
                raise ListError("%s: input %s must name a local file" % (w, k))
            self.inputs[k] = os.path.normpath(os.path.join(base, v))

    def digest(self):
        """What may not change once the job has had a pod: everything but `hours`."""
        d = [self.command, self.resume_command, self.output, sorted(self.inputs)]
        return hashlib.sha256(json.dumps(d).encode("utf-8")).hexdigest()


class JobList:
    def __init__(self, d, path):
        w = "the list"
        _fields(d, w, ("name", "provider", "cap_usd", "max_pods", "replacements", "max_resumes", "copy_minutes",
                       "start_minutes", "unreachable_minutes", "gpu_wait_minutes", "pod", "jobs"))
        self.path = os.path.abspath(path)
        self.name = _text(d, "name", w)
        if not NAME_RE.match(self.name):
            raise ListError("the list's name must match %s" % NAME_RE.pattern)
        try:
            self.provider = provider.find(d["provider"])
        except provider.ProviderError as e:
            raise ListError("%s: %s" % (w, e))
        self.cap_usd = float(_number(d, "cap_usd", w))
        self.max_pods = _number(d, "max_pods", w, 1, whole=True, low_ok=True)
        self.replacements = _number(d, "replacements", w, 0, whole=True, low_ok=True)
        self.max_resumes = _number(d, "max_resumes", w, 0, whole=True, low_ok=True)
        self.copy_s = 60.0 * _number(d, "copy_minutes", w)
        self.start_s = 60.0 * _number(d, "start_minutes", w)
        self.unreachable_s = 60.0 * _number(d, "unreachable_minutes", w)
        self.gpu_wait_s = 60.0 * _number(d, "gpu_wait_minutes", w, low_ok=True)
        self.pod = PodSpec(d["pod"], self.provider)
        if not isinstance(d["jobs"], list) or not d["jobs"]:
            raise ListError("the list has no jobs")
        self.jobs = [Job(j, os.path.dirname(self.path)) for j in d["jobs"]]
        names = [j.name for j in self.jobs]
        if len(set(names)) != len(names):
            raise ListError("two jobs share a name")

    @property
    def dir(self):
        """Where the state, the log and the results live: the list's path without `.json`."""
        return os.path.splitext(self.path)[0]

    def job(self, name):
        return next((j for j in self.jobs if j.name == name), None)

    def pod_name(self, job, n):
        return "%s-%s-%d" % (self.name, job.name, n)

    def job_of_pod(self, pod_name):
        """The job whose pods are named like `pod_name`, or None: it isn't one of this list's."""
        head, _, n = pod_name.rpartition("-")
        if not (n.isascii() and n.isdigit()):
            return None
        return next((j for j in self.jobs if head == "%s-%s" % (self.name, j.name)), None)

    def timer_s(self, job):
        """How long the pod's own timer runs, from its container's start."""
        return job.hours * 3600.0 * TIMER_FACTOR

    def lifetime_s(self, job):
        """From asking for a pod to its stop time. What the cap must be able to pay for."""
        return self.start_s + self.timer_s(job) + STOP_AFTER_TIMER_S

    def last_moment(self, pod):
        """After this the provider has stopped the pod (its record in the state), whatever happened here."""
        return pod["stop_at"] + self.provider.stop_slack_s

    def rate(self, price):
        """Dollars per hour for a pod at `price`, its disk included."""
        return self.provider.rate(price, self.pod.disk_gb)


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except OSError as e:
        raise ListError("can't read the list: %s" % e)
    except ValueError as e:
        raise ListError("%s is not JSON: %s" % (path, e))
    if os.path.splitext(path)[1].lower() != ".json":
        raise ListError("the list's file name must end in .json")
    return JobList(d, path)
