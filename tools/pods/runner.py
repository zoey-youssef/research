"""`run`: one thread per job, each walking its job's pod through the phases below. Every phase can
be entered again after a kill at any point, because what a step is about to do is in the state file
before it does it.

    creating   asked Runpod for the pod, answer not yet saved
    starting   the pod exists; waiting for ssh
    setup      copying the inputs (and the last copy of the output) in, then starting the job
    running    polling the job, copying its output back every `copy_minutes`
    final      the job is over; nothing leaves this phase but a verified copy of files that had
               stopped changing (a strict one), or Runpod saying that the pod is dead
    deleting   deleting the pod until Runpod no longer lists it
    gone       confirmed

Any step may fail for good, so each has a rule for that (docs/pods.md, "When something keeps
failing"). In short: a pod on which nothing has run is deleted, one that may hold results is kept
until its own timer ends it, and `run` stays as long as there is anything it can still do.
"""

import hashlib
import os
import tarfile
import threading
import time
import traceback
import uuid

from . import copies, joblist, money
from . import state as S
from .api import ApiError, ApiUnreachable
from .remote import AGENT, HOME, AgentError, CopyFailed, NotHere, Unreachable
from .strays import parse_time

REPLACE_EXIT = 75  # EX_TEMPFAIL: the job says this machine won't do
FINAL = ("succeeded", "failed")
DEAD = ("EXITED", "ERROR", "TERMINATED")

EXIT_OK, EXIT_FAILED, EXIT_USAGE, EXIT_UNFINISHED, EXIT_PODS_LEFT = 0, 1, 2, 3, 4

# What can go wrong with a copy while the pod itself is fine. None of it may cost the pod.
COPY_TROUBLE = (copies.BadCopy, CopyFailed, AgentError, Unreachable, OSError)

OVER, STUCK = "over", "stuck"  # what a step may return: see Runner.work
STRICT_TRIES = 3  # strict copies that fail before an ordinary one is taken as well
MANY = 10  # failures in a row, a minute apart, after which a step is taken to fail for good


class Timing:
    """How often things are looked at. The tests shorten these."""

    poll_s = 60.0
    start_poll_s = 15.0
    retry_s = 60.0
    gpu_retry_s = 300.0
    money_s = 300.0
    delete_report_s = 600.0
    give_up_s = 3600.0


def start_command(timer_s):
    """The container's main process: the image's own start script in the background (it starts
    sshd), then a timer. When the timer ends the container exits, and with `restarts` as below
    Runpod deletes the pod, whether or not anyone is left to ask for it. `env -u` keeps Runpod's
    own key out of everything the container starts. The `exit 0` keeps bash as the main process,
    where it also collects the processes that others leave behind."""
    script = "/start.sh & sleep %d; exit 0" % int(timer_s)
    return {"entrypoint": ["/usr/bin/env", "-u", "RUNPOD_API_KEY", "/bin/bash", "-c"], "cmd": [script]}


def create_body(lst, job, name, public_key, stop_at):
    body = {
        "name": name,
        "cloud": "SECURE",  # the user's decision (2026-12-15): never community machines
        "image": lst.pod.image,
        "gpu": {"id": lst.pod.gpu, "count": 1, "minCudaVersion": lst.pod.min_cuda, "minRamPerGpu": lst.pod.min_ram_gb,
                "minVcpuCountPerGpu": lst.pod.min_vcpus},
        "disk": lst.pod.disk_gb,
        "ports": ["22/tcp"],
        "env": {"PUBLIC_KEY": public_key},
        "stopAt": money.rfc3339(stop_at),
        "restarts": {"policy": "NEVER", "terminateOnExit": True},
    }
    body.update(start_command(lst.timer_s(job)))
    return body


def same_stop(pod, d):
    """Whether `d` stops when we asked for it. Two requests rarely agree on it to the minute, so
    with the name it also tells our pod from another run's."""
    t = parse_time(d.get("stopAt"))
    return t is not None and abs(t - pod["stop_at"]) < 60


def ours(pod, d):
    """Whether `d`, a listed pod with the name of ours, is what our create made. Runpod clears
    `stopAt` when a pod stops, so for a dead one the time it was made has to do."""
    if d["status"] in DEAD and not d.get("stopAt"):
        born = parse_time(d.get("createdAt"))
        return born is not None and pod["opened"] - 300 < born < pod["stop_at"]
    return same_stop(pod, d)


def outcome(code, stop):
    """What a job that is over comes to: (its status, why, whether its pod counts as lost, why)."""
    stop = stop or {"status": "failed", "why": "its exit code is lost"}
    if code == 0:
        return "succeeded", None, False, None
    if code == REPLACE_EXIT:
        return "queued", None, True, "the job asked for another machine (exit %d)" % REPLACE_EXIT
    if code is not None:
        return "failed", "exit code %d" % code, False, None
    if stop.get("lost"):
        return "queued", None, True, stop["why"]
    return stop["status"], stop["why"], False, None


def wrong_pod(lst, pod, d, now):
    """Why the pod Runpod made isn't the one we asked for, or None. Checked before any of our
    files go there."""
    gpu, restarts, mounts = d.get("gpu") or {}, d.get("restarts") or {}, d.get("mounts") or {}
    cost = d.get("cost")
    if d.get("cloud") != "SECURE":
        return "it is not on the Secure Cloud (%r)" % d.get("cloud")
    if any(mounts.values()):
        return "it has a volume"
    if gpu.get("id") != lst.pod.gpu:
        return "its GPU is %r" % gpu.get("id")
    if (gpu.get("vcpuCount") or 0) < lst.pod.min_vcpus or (gpu.get("memory") or 0) < lst.pod.min_ram_gb:
        return "it has %s vCPUs and %s GB of RAM" % (gpu.get("vcpuCount"), gpu.get("memory"))
    if not isinstance(cost, (int, float)) or cost <= 0 or cost > lst.pod.max_price + 1e-6:
        return "it costs $%s an hour, over the list's $%.2f" % (cost, lst.pod.max_price)
    if restarts.get("policy") != "NEVER" or restarts.get("terminateOnExit") is not True:
        return "it wouldn't be deleted when its timer ends"
    if not same_stop(pod, d):
        return "it stops at %s, not at %s" % (d.get("stopAt"), money.rfc3339(pod["stop_at"]))
    born = parse_time(d.get("createdAt"))
    if born is not None and not pod["opened"] - 300 < born < now + 300:
        return "this computer's clock is wrong, and with it the stop time: Runpod made the pod at %s" % d["createdAt"]
    return None


class Runner:
    def __init__(self, lst, store, api, remote, public_key, log, timing=None, clock=time.time, stopping=None):
        self.lst, self.store, self.api, self.remote = lst, store, api, remote
        self.public_key, self.log, self.t, self.now = public_key, log, timing or Timing(), clock
        self.stopping = stopping  # why everything is to be wound down, or None
        self.halt = None  # why no more pods are started, or None
        self.clocks = {}  # (what, job) -> [seconds that counted, when last looked at]
        self.answered = {}  # job -> when its pod last answered over ssh
        self.made = {}  # pod name -> id, as soon as Runpod says it, saved or not
        self.hashed = {}
        self.trouble_count = {}
        self.strict_failures = {}  # pod name -> strict copies that failed
        self.copied_at = {}
        self.busy, self.stuck = set(), set()  # jobs whose thread is going; those that can only wait
        self._wait = threading.Event()  # never set: an interruptible sleep

    # --- helpers --------------------------------------------------------------------------------

    def sleep(self, s):
        self._wait.wait(s)

    def job_dir(self, job):
        return os.path.join(self.lst.dir, "jobs", job.name)

    def say(self, job, text):
        self.log("%s: %s" % (job.name, text))

    def update_pod(self, pod, **kw):
        with self.store.change() as s:
            S.pod_state(s, pod["name"]).update(kw)

    def update_job(self, job, **kw):
        with self.store.change() as s:
            S.job_state(s, job.name).update(kw)

    def clock_on(self, what, job, counts=True):
        """Adds the time since the last call to a clock, and returns its seconds. A long gap counts
        little: this computer may have slept in between."""
        c = self.clocks.setdefault((what, job.name), [0.0, self.now()])
        if counts:
            c[0] += min(self.now() - c[1], 5 * self.t.poll_s)
        c[1] = self.now()
        return c[0]

    def clock_off(self, what, job):
        self.clocks.pop((what, job.name), None)

    # --- the whole run --------------------------------------------------------------------------

    def run(self):
        """Runs the list to its end. Returns the process's exit code."""
        for i in range(MANY):
            try:
                self.adopt_list()
                break
            except OSError as e:
                if i == MANY - 1:
                    raise
                self.log("the state can't be saved (%s); trying again" % e)
                self.sleep(self.t.retry_s)
        threads = []
        self.busy = {job.name for job in self.lst.jobs}
        for job in self.lst.jobs:
            t = threading.Thread(target=self.work, args=(job,), name=job.name, daemon=True)
            t.start()
            threads.append(t)
        next_money = 0.0
        while any(t.is_alive() for t in threads):
            if self.now() >= next_money:
                try:
                    self.watch_money()
                except Exception:  # the job threads end with this one, so nothing may end it
                    self.log("FAULT in the tool:\n%s" % traceback.format_exc())
                next_money = self.now() + self.t.money_s
            for t in threads:
                t.join(self.t.poll_s / 10.0 / len(threads))
        return self.finish()

    def adopt_list(self):
        """Squares the list with the state, and the state with the account, before anything."""
        listed = self.list_pods()
        key = hashlib.sha256(self.public_key.encode("utf-8")).hexdigest()
        with self.store.change() as s:
            live = [p["name"] for p in s["pods"] if S.may_live(p)]
            if live and s["ssh_key"] != key:
                raise S.StateError("another ssh key than the one that %s was made with: give that one" % live[0])
            s["ssh_key"] = key
            for name, js in s["jobs"].items():
                if self.lst.job(name) is None and S.live_pod(s, name):
                    raise S.StateError("job %s has a pod but is no longer in the list: put it back" % name)
            for job in self.lst.jobs:
                js = S.job_state(s, job.name)
                if S.job_pods(s, job.name) and js["digest"] != job.digest():
                    raise S.StateError("job %s has changed since it had its first pod: give the new one another name" % job.name)
                js["digest"] = job.digest()
                js["waiting_since"] = None
                if js["status"] not in FINAL and not S.live_pod(s, job.name):
                    js["status"], js["why"] = "queued", None
            # By id: another folder or computer with a list of this name makes pods of these names.
            known = {p["id"]: p for p in s["pods"] if p["id"]}
            for d in listed:
                p = S.pod_state(s, d["name"])
                asked = p is not None and p["phase"] == "creating" and p["sent"] and ours(p, d)
                if self.lst.job_of_pod(d["name"]) and d["id"] not in known and not asked:
                    raise S.StateError("the pod %s (%s) is on the account, but the state in %s doesn't know it. It may be another "
                                       "folder's or computer's run of this list. Bring its state file back, or delete the pod by "
                                       "hand if nothing on it is needed" % (d["name"], d["id"], self.lst.dir))
        for d in listed:
            if d["id"] in known and known[d["id"]]["phase"] == "gone":
                self.log("%s is back on the account although it was gone; deleting it again" % d["name"])
                try:
                    self.api.delete_pod(d["id"])
                except (ApiError, ApiUnreachable) as e:
                    self.log("that failed: %s" % e)  # `finish` looks at the account again

    def list_pods(self):
        """The account's pods. Without an answer it goes on asking while a pod of ours may live."""
        end = max([self.now() + self.patience()] + [self.last_moment(p) for p in self.store.view()["pods"] if p["phase"] != "gone"])
        while True:
            try:
                return [p for p in self.api.list_pods() if p["status"] != "TERMINATED"]
            except ApiUnreachable as e:
                if self.now() > end:
                    raise
                self.log("Runpod can't be reached (%s); trying again" % e)
                self.sleep(self.t.retry_s)

    def patience(self):
        """How long Runpod may be out of reach before a job without a pod stops waiting for it."""
        return max(self.lst.gpu_wait_s, self.t.give_up_s)

    @staticmethod
    def last_moment(pod):
        """After this Runpod has stopped the pod, whatever happened here."""
        return pod["stop_at"] + joblist.STOP_SLACK_S

    def read_billing(self):
        """Refreshes what was billed. Without an answer our own estimate stands."""
        try:
            billed = money.read_billing(self.api, self.store.view())
            with self.store.change() as s:
                for p in s["pods"]:
                    p["billed"] = max(p["billed"], billed.get(p["id"], 0.0))
        except (ApiError, ApiUnreachable, OSError) as e:
            self.log("the billing record can't be read or saved (%s); counting our own estimate" % e)

    def watch_money(self):
        """Winds everything down once the cap is spent."""
        self.read_billing()
        used, _ = money.totals(self.lst, self.store.view(), self.now())
        if used >= self.lst.cap_usd and not self.stopping and any(p["phase"] != "gone" for p in self.store.view()["pods"]):
            self.stopping = "the cap of $%.2f is spent" % self.lst.cap_usd
            self.log("CAP: $%.2f is spent of $%.2f. Copying everything back and deleting the pods" % (used, self.lst.cap_usd))

    def finish(self):
        s = self.store.view()
        used, _ = money.totals(self.lst, s, self.now())
        left = {p["id"] or p["name"]: p["name"] for p in s["pods"] if S.may_live(p)}
        for i in range(MANY):
            try:
                left.update({p["id"]: "%s (%s)" % (p["name"], p["id"]) for p in self.api.list_pods()
                             if self.lst.job_of_pod(p["name"]) and p["status"] != "TERMINATED"})
                break
            except (ApiError, ApiUnreachable) as e:
                self.log("the account can't be checked for pods at the end (%s)" % e)
                if i == MANY - 1 or isinstance(e, ApiError):
                    left["?"] = "unknown"
                    break
                self.sleep(self.t.retry_s)
        for job in self.lst.jobs:
            js = s["jobs"][job.name]
            kind = "; its results are %s" % copies.kind(js["copy"]) if js["status"] in FINAL and js["copy"] else ""
            self.say(job, js["status"] + (" (%s)" % js["why"] if js["why"] else "") + kind)
        self.log("about $%.2f spent of $%.2f" % (used, self.lst.cap_usd))
        if left:
            self.log("PODS MAY STILL BE BILLING: %s. Run this again, or delete them in Runpod's console" % ", ".join(left.values()))
            return EXIT_PODS_LEFT
        states = [s["jobs"][j.name] for j in self.lst.jobs]
        if all(j["status"] == "succeeded" and j["unpacked"] for j in states):
            return EXIT_OK
        return EXIT_UNFINISHED if any(j["status"] not in FINAL for j in states) else EXIT_FAILED

    # --- one job --------------------------------------------------------------------------------

    def work(self, job):
        """Steps until the job is over. A step that returns STUCK, or fails for good, has nothing
        left to do but to try again. It does so for as long as any other job is getting on, since
        `run` is here anyway, and the thread ends once every job that is left is stuck."""
        failures = 0
        try:
            while True:
                s = self.store.view()
                try:
                    r = self.step(job, s)
                    failures = 0
                    self.clock_off("no pod, no Runpod", job)
                except (ApiUnreachable, ApiError) as e:
                    self.say(job, "Runpod: %s" % e)
                    pod = S.live_pod(s, job.name)
                    if pod:
                        r = STUCK if self.now() > self.last_moment(pod) else None
                    else:
                        r = STUCK if self.clock_on("no pod, no Runpod", job) > self.patience() else None
                    self.sleep(self.t.retry_s)
                except Exception as e:
                    # Nothing that goes wrong here may leave a pod without its keeper.
                    failures += 1
                    self.say(job, "this computer: %s" % e if isinstance(e, OSError) else "FAULT in the tool:\n%s" % traceback.format_exc())
                    r = self.fails_here(job, s) if failures >= MANY else None
                    self.sleep(self.t.retry_s)
                if r == OVER:
                    return
                (self.stuck.add if r == STUCK else self.stuck.discard)(job.name)
                if r == STUCK and self.busy <= self.stuck:
                    self.say(job, "giving up: nothing more can be done from here")
                    return
        finally:
            self.busy.discard(job.name)

    def step(self, job, s):
        js, pod = S.job_state(s, job.name), S.live_pod(s, job.name)
        if pod is not None:
            return getattr(self, "do_" + pod["phase"])(job, pod, js)
        if js["status"] in FINAL:
            self.unpack(job, js)
            return OVER
        return self.open_pod(job, js)

    def fails_here(self, job, s):
        """The job's steps fail for good, and not because of Runpod: the state can't be saved, or
        a fault of ours. A pod on which nothing has run is deleted, saved or not. Another is kept:
        its job goes on, and the disk may get room again before its timer ends."""
        pod = S.live_pod(s, job.name)
        if pod is None:
            return STUCK
        pod_id = pod["id"] or self.made.get(pod["name"])
        try:
            if pod_id is None:
                return STUCK if not pod["sent"] or self.now() > self.last_moment(pod) else None
            if not pod["started"]:
                self.say(job, "deleting %s (%s): nothing has run on it" % (pod["name"], pod_id))
                self.api.delete_pod(pod_id)
            d = self.look(pod_id)
            return STUCK if d is None or d["status"] in DEAD else None
        except (ApiError, ApiUnreachable) as e:
            self.say(job, "Runpod: %s" % e)
            return STUCK if self.now() > self.last_moment(pod) else None

    # Getting a pod.

    def open_pod(self, job, js):
        """Decides whether the job gets a pod now and, if so, saves the intent. OVER: it gets none
        in this run."""
        if self.stopping or self.halt:
            self.update_job(job, why="not started: %s" % (self.stopping or self.halt))
            return OVER
        pods = S.job_pods(self.store.view(), job.name)
        lost = sum(p["lost"] for p in pods)
        if lost > self.lst.replacements:
            self.update_job(job, status="interrupted", why="out of replacements: %d pods were lost%s" % (
                lost, ", the last copy is kept in jobs/%s" % job.name if js["copy"] else ""))
            return OVER
        if js["waiting_since"] and self.now() - js["waiting_since"] > self.lst.gpu_wait_s:
            self.update_job(job, why="no machine: %s" % js["why"])
            return OVER
        bad = self.check_inputs(job)
        if bad:
            self.update_job(job, status="interrupted", why=bad)
            return OVER
        try:
            balance = self.api.balance()
        except ApiError as e:
            self.halt = "the account's credit can't be read: %s" % e
            return None
        self.read_billing()
        with self.store.change() as s:
            live = [p for p in s["pods"] if p["phase"] != "gone"]
            ahead = next((j for j in self.lst.jobs if S.job_state(s, j.name)["status"] == "queued" and not S.live_pod(s, j.name)
                          and not S.job_state(s, j.name)["why"]), job)
            no = None
            if len(live) < self.lst.max_pods and (ahead.name == job.name or js["why"]):
                no = money.refusal(self.lst, s, job, self.now(), balance)
                if no is None:
                    now, name = self.now(), self.lst.pod_name(job, len(pods) + 1)
                    stop_at = now + self.lst.lifetime_s(job)
                    s["pods"].append({
                        "name": name, "job": job.name, "id": None, "phase": "creating", "key": uuid.uuid4().hex, "sent": 0,
                        "body": create_body(self.lst, job, name, self.public_key, stop_at),
                        "opened": now, "timer_end": now + self.lst.timer_s(job), "stop_at": stop_at, "ended": None,
                        "price": self.lst.pod.max_price, "billed": 0.0, "why": None, "ssh": None, "machine": None,
                        "attempt": None, "kind": None, "exit_code": None, "stop": None, "delete_problem": None, "delete_since": None, "lost": False,
                        "started": False, "up": None, "ran": None, "unreachable": None})
                    return None
        if no and not live:
            self.say(job, "not started: " + no)
            self.update_job(job, why="not started: " + no)
            return OVER
        self.sleep(self.t.poll_s)  # for a place, or for money that a finished pod didn't need
        return STUCK if live and all(p["job"] in self.stuck for p in live) else None

    def check_inputs(self, job):
        """Hashes the inputs on first use; a replacement pod must get the same files."""
        try:
            now = {}
            for name, path in job.inputs.items():
                st = os.stat(path)
                key = (path, st.st_size, st.st_mtime_ns)
                if key not in self.hashed:
                    self.hashed[key] = copies.sha256(path)
                now[name] = self.hashed[key]
        except OSError as e:
            self.update_job(job, why="an input can't be read: %s" % e)
            raise
        with self.store.change() as s:
            js = S.job_state(s, job.name)
            if js["inputs"] is None or not S.job_pods(s, job.name):
                js["inputs"] = now
            elif js["inputs"] != now:
                return "its inputs changed since its first pod"
        return None

    def do_creating(self, job, pod, js):
        if pod["sent"] == 0 and (self.stopping or self.now() - pod["opened"] > min(600.0, self.lst.start_s)):
            with self.store.change() as s:  # never asked for, and no longer wanted as it is
                s["pods"] = [p for p in s["pods"] if p["name"] != pod["name"]]
            return
        with self.store.change() as s:
            S.pod_state(s, pod["name"])["sent"] += 1
        first = pod["sent"] == 0
        if first:
            self.say(job, "asking for %s" % pod["name"])
        try:
            d = self.api.create_pod(pod["body"], pod["key"])  # without an answer: again, with the same key
        except ApiError as e:
            d = None
            if not first:  # an earlier request, whose answer was lost, may have made it
                d = next((p for p in self.api.list_pods() if p["name"] == pod["name"] and p["status"] != "TERMINATED" and ours(pod, p)), None)
            if d is None:
                self.not_created(job, pod, e, first)
                return
        self.made[pod["name"]] = d["id"]
        cost = d.get("cost")
        price = max(cost, 0.0) if isinstance(cost, (int, float)) and cost else pod["price"]
        if self.now() - pod["opened"] > self.lst.start_s:
            # Its timer and stop time count from the first request, so the job would be cut short.
            self.say(job, "pod %s is %s, but came too late; asking for another" % (pod["name"], d["id"]))
            self.update_pod(pod, id=d["id"], phase="deleting", body=None, price=price, why="made too late",
                            opened=max(pod["opened"], parse_time(d.get("createdAt")) or 0.0))
            return
        self.update_pod(pod, id=d["id"], phase="starting", body=None, price=price)
        self.update_job(job, status="running", why=None, waiting_since=None)
        self.say(job, "pod %s is %s at $%s an hour" % (pod["name"], d["id"], cost))

    def not_created(self, job, pod, e, first):
        if e.status == 409 and not first:
            # Runpod: the key was used and its pod has been deleted since. It counts as a pod. A 409
            # can also be the account's limit on GPUs, and then nothing was made; the trial must show
            # how to tell them apart (docs/pods.md, point 4).
            self.say(job, "%s was made and is already gone" % pod["name"])
            self.update_pod(pod, phase="gone", ended=self.now(), why="gone before we heard of it", body=None, lost=True)
            return
        with self.store.change() as s:
            s["pods"] = [p for p in s["pods"] if p["name"] != pod["name"]]
            js = S.job_state(s, job.name)
            js["why"] = "%s" % e
            if e.status in (400, 409):  # no such machine free; the account's limit on GPUs
                js["waiting_since"] = js["waiting_since"] or self.now()
        self.say(job, "no pod: %s" % e)
        if e.status in (400, 409):
            self.sleep(self.t.gpu_retry_s if self.lst.gpu_wait_s else 0)
        else:
            self.halt = "Runpod refused: %s" % e

    def do_starting(self, job, pod, js):
        """Nothing is on the pod yet, so whatever fails for `start_minutes` costs the pod."""
        if self.stopping:
            return self.give_back(job, pod, self.stopping)
        try:
            d = self.look(pod["id"])
            if d is None or d["status"] in DEAD:
                return self.lose(job, pod, "it ended while starting (%s)" % (d["status"] if d else "gone"))
            bad = wrong_pod(self.lst, pod, d, self.now())
            if bad:
                return self.lose(job, pod, "not what was asked for: " + bad)
            direct = (d.get("ssh") or {}).get("direct")
            problem = "Runpod says %s%s" % (d["status"], "" if direct else ", without an address for ssh")
            if d["status"] == "RUNNING" and direct:
                pod["ssh"] = {k: direct[k] for k in ("host", "port", "username")}
                self.remote.command(pod, "mkdir -p %s/in %s/copies" % (HOME, HOME))
                self.answered[job.name] = self.now()
                self.remote.put(pod, AGENT, "agent.py")
                machine = self.remote.agent(pod, "probe")
                if machine.pop("agent") != copies.sha256(AGENT):
                    raise CopyFailed("agent.py arrived with another hash")
                self.update_pod(pod, phase="setup", ssh=pod["ssh"], machine=machine, up=self.now())
                self.say(job, "up: %s, %s CPUs seen (limit %s), GPU %s" % (
                    machine["cpu"], machine["cpus_seen"], machine["cgroup_cpu_max"], machine["gpu"]))
                return
        except (Unreachable, CopyFailed, AgentError, ApiError, ApiUnreachable, OSError) as e:
            problem = e
            self.say(job, "not ready yet (%s)" % e)
        if self.now() - pod["opened"] > self.lst.start_s:
            return self.lose(job, pod, "it didn't come up in %.0f minutes (%s)" % (self.lst.start_s / 60, problem))
        self.sleep(self.t.start_poll_s)

    # Running the job on it.

    def do_setup(self, job, pod, js):
        if self.due_to_stop(job, pod):
            return
        with self.reaching(job, pod) as ok:
            if pod["attempt"] is None:
                with self.store.change() as s:
                    j, q = S.job_state(s, job.name), S.pod_state(s, pod["name"])
                    j["attempts"] += 1
                    q["attempt"], q["kind"] = j["attempts"], "resume" if j["copy"] else "start"
                    pod = dict(q)
            n = pod["attempt"]
            if self.remote.agent(pod, "poll", n)["state"] == "none":
                self.send_inputs(job, pod, js)
                self.update_pod(pod, started=True)  # from here on it may hold results
                self.remote.agent(pod, "start", n, pod["kind"])
                self.say(job, "attempt %d started (%s)" % (n, pod["kind"]))
            self.copied_at[job.name] = self.now()
            self.update_pod(pod, phase="running", ran=n)
            ok()

    def send_inputs(self, job, pod, js):
        d = self.job_dir(job)
        os.makedirs(d, exist_ok=True)
        spec = os.path.join(d, "job.json")
        S.write_json(spec, {"command": job.command, "resume_command": job.resume_command, "output": job.output})
        self.remote.put(pod, spec, "job.json.part")
        self.remote.agent(pod, "accept", "job.json", copies.sha256(spec))
        there = self.remote.agent(pod, "have", timeout=1800)["inputs"]
        for name, want in sorted(js["inputs"].items()):
            if there.get(name) != want:
                self.remote.put(pod, job.inputs[name], "in/%s.part" % name)
                self.remote.agent(pod, "accept", "in/" + name, want, timeout=1800)
        if pod["kind"] == "resume" and not pod["started"]:
            c = js["copy"]
            self.remote.put(pod, os.path.join(d, "copy-%d.tar" % c["n"]), "copies/restore.tar")
            self.remote.agent(pod, "restore", c["sha256"], timeout=1800)

    def due_to_stop(self, job, pod):
        """Ends the job on purpose: the whole list is stopping, or the job is over its time and
        the pod's own timer is near. The output is copied back like any other."""
        margin = min(1800.0, 0.1 * (pod["timer_end"] - pod["opened"]))
        if self.stopping:
            stop = {"why": self.stopping, "status": "interrupted"}
        elif self.now() <= pod["timer_end"] - margin:
            return False
        elif self.now() - pod["up"] < 3600 * job.hours:
            stop = {"why": "its pod's timer is about to end, before the job had its %g hours" % job.hours, "status": "queued", "lost": True}
        else:
            stop = {"why": "over its time: %g hours were planned, and its pod's timer is about to end" % job.hours, "status": "failed"}
        if not pod["started"]:  # a copy would only replace the last good one with nothing
            self.give_back(job, pod, stop["why"]) if self.stopping else self.lose(job, pod, stop["why"])
            return True
        self.say(job, "stopping it: %s" % stop["why"])
        self.update_pod(pod, phase="final", stop=stop)
        return True

    def do_running(self, job, pod, js):
        if self.due_to_stop(job, pod):
            return
        with self.reaching(job, pod) as ok:
            st = self.remote.agent(pod, "poll", pod["attempt"])
            ok()
            if st["state"] == "none":  # it was there, so the pod's files are gone
                self.lose(job, pod, "its job's folder is gone from the pod")
                return
            if st["state"] == "exited":
                self.say(job, "attempt %d ended with exit code %d" % (pod["attempt"], st["code"]))
                self.update_pod(pod, phase="final", exit_code=st["code"])
                return
            if st["state"] == "gone":
                self.resume_in_place(job, pod, js)
                return
            if self.now() - self.copied_at.setdefault(job.name, 0.0) >= self.lst.copy_s:
                try:
                    self.copy(job, pod, js, final=False)
                    self.copied_at[job.name] = self.now()
                except COPY_TROUBLE as e:
                    self.say(job, "COPY FAILED: %s. The last good one is %s" % (e, self.copy_age(js)))
                    self.copied_at[job.name] = self.now() - 0.8 * self.lst.copy_s  # again soon
            self.sleep(self.t.poll_s)

    def resume_in_place(self, job, pod, js):
        if js["resumes"] >= self.lst.max_resumes:
            self.update_pod(pod, phase="final", stop={"why": "the job died %d times without an exit code" % (js["resumes"] + 1), "status": "failed"})
            return
        self.remote.agent(pod, "stop", pod["attempt"])  # what the dead attempt left running
        with self.store.change() as s:
            j, q = S.job_state(s, job.name), S.pod_state(s, pod["name"])
            j["resumes"] += 1
            j["attempts"] += 1
            q.update(attempt=j["attempts"], kind="resume", phase="setup")
        self.say(job, "the job died without an exit code; resuming it on the same pod")

    def copy_age(self, js):
        c = js["newer"] or js["copy"]
        return "%.0f minutes old" % ((self.now() - c["at"]) / 60) if c else "none yet"

    def copy(self, job, pod, js, final, after=False, ends=False):
        """Brings a copy back. `final`: a strict one. `after`: made after the job's end. `ends`: the
        job won't run again. `copy` in the job's state is the one to resume from; `newer` is a later
        one without a checkpoint, kept beside it until a copy has one again."""
        old = js["copy"]
        k = max([c["n"] for c in (old, js["newer"]) if c] + [0]) + 1
        rec = copies.fetch(self.remote, pod, self.job_dir(job), k, final, job.checkpoint)
        rec.update(at=self.now(), pod=pod["name"], attempt=pod["attempt"], after=after,
                   matched=bool(rec["checkpoints"] or (old and old["matched"])))  # ever, in this or an older copy
        beside = bool(old and old["checkpoints"] and rec["checkpoints"] == 0 and not ends)
        self.update_job(job, **({"newer": rec} if beside else {"copy": rec, "newer": None}))
        try:
            copies.drop_others(self.job_dir(job), {k, old["n"]} if beside else {k})
        except OSError as e:
            self.say(job, "an old copy can't be deleted: %s" % e)  # no reason to doubt the new one
        self.say(job, "copied back %d files, %.1f MB, every hash right" % (rec["files"], rec["bytes"] / 1e6))
        if beside:
            self.say(job, "NO CHECKPOINT (%s) in copy %d: copy %d, which has one, is kept to resume from" % (job.checkpoint, k, old["n"]))
        if copies.never_matched(job.checkpoint, rec):
            self.say(job, copies.never_matched(job.checkpoint, rec))
        if rec["vanished"]:
            self.say(job, "NOT copied, having vanished meanwhile: %s" % ", ".join(rec["vanished"]))
        if rec["others"]:
            self.say(job, "NOT copied, being neither files nor links to files: %s" % ", ".join(rec["others"]))

    @staticmethod
    def after_end(js, pod):
        """The ordinary copy made after the job's end on this pod, or None."""
        c = js["newer"] or js["copy"]
        return c if c and c["after"] and not c["final"] and (c["pod"], c["attempt"]) == (pod["name"], pod["attempt"]) else None

    def do_final(self, job, pod, js):
        """The only way to `deleting` for a pod whose job is over, unless Runpod says the pod is
        dead: a strict copy. It is tried until the pod's own timer ends it. Something the job left
        running may go on writing and make every strict copy fail, so after a few an ordinary copy is
        taken too: then the pod's end costs nothing that could be had."""
        with self.reaching(job, pod) as ok:
            trouble = None
            try:
                self.remote.agent(pod, "stop", pod["attempt"])
            except AgentError as e:
                trouble = e
            st = self.remote.agent(pod, "poll", pod["attempt"])
            if trouble and st["state"] == "running":
                raise trouble
            if st["state"] == "none" and pod["ran"] == pod["attempt"]:
                raise AgentError("its job's folder is gone from the pod, so a copy would only replace the last one with less")
            code = st.get("code", pod["exit_code"])  # it may have ended by itself before we came to stop it
            ok()
            ends = outcome(code, pod["stop"])[0] in FINAL
            try:
                self.copy(job, pod, js, final=True, after=True, ends=ends)
            except COPY_TROUBLE as e:
                n = self.strict_failures[pod["name"]] = self.strict_failures.get(pod["name"], 0) + 1
                have = self.after_end(js, pod)
                if n >= STRICT_TRIES and (have is None or self.now() - have["at"] >= self.lst.copy_s):
                    try:
                        self.update_pod(pod, exit_code=code)
                        self.copy(job, pod, js, final=False, after=True, ends=ends)
                        have = self.after_end(S.job_state(self.store.view(), job.name), pod)
                    except COPY_TROUBLE as e2:
                        self.say(job, "an ordinary copy failed too: %s" % e2)
                if have:
                    why = "no strict copy yet, only an ordinary one: %s" % e
                    self.say(job, "its results are here as an ORDINARY COPY. The pod stays for a strict one, which failed: %s" % e)
                else:
                    why = "final copy failed: %s" % e
                    self.say(job, "THE RESULTS ARE NOT SAFE YET, so the pod stays: %s" % e)
                self.update_pod(pod, why=why)
                if self.now() > self.last_moment(pod):
                    return self.lose(job, pod, "neither its timer nor its stop time ended it, and its results can't be copied strictly")
                self.sleep(self.t.retry_s)
                return
            self.conclude(job, pod, code)

    def conclude(self, job, pod, code):
        """The job is over and its results are here."""
        status, why, lost, pod_why = outcome(code, pod["stop"])
        with self.store.change() as s:
            S.job_state(s, job.name).update(dict({"status": status, "why": why}, **({"exit_code": code} if status in FINAL else {})))
            S.pod_state(s, pod["name"]).update(phase="deleting", exit_code=code, why=pod_why, lost=lost)

    # Losing the pod, and ssh trouble.

    def reaching(self, job, pod):
        return _Reaching(self, job, pod)

    def not_reached(self, job, pod, e):
        """ssh failed. If Runpod says that the pod is gone or dead, it is lost. One that Runpod
        says runs is lost after `unreachable_minutes`, unless its job is over: then it is kept
        for its results. Time doesn't count when the trouble may be on our side: Runpod can't be
        reached, ssh can't work here, or no other pod answers either."""
        self.note_answer(job, pod, str(e))
        try:
            d = self.look(pod["id"])
        except ApiUnreachable:
            self.clock_off("no answer", job)
            raise
        if d is None or d["status"] in DEAD:
            return self.lose(job, pod, "Runpod says it is %s" % (d["status"] if d else "gone"))
        ours = isinstance(e, NotHere)
        others = any(self.now() - t < 5 * self.t.poll_s for name, t in self.answered.items() if name != job.name)
        started = S.pod_state(self.store.view(), pod["name"])["started"]
        out = self.clock_on("no answer", job, not ours and (others or not started))
        self.say(job, "its pod doesn't answer (%s), for %.0f minutes that count" % (e, out / 60))
        if (out > self.lst.unreachable_s and pod["phase"] != "final") or self.now() > self.last_moment(pod):
            return self.lose(job, pod, "no answer for %.0f minutes that count" % (out / 60))
        direct = (d.get("ssh") or {}).get("direct")
        if direct and pod["ssh"] and (direct["host"], direct["port"]) != (pod["ssh"]["host"], pod["ssh"]["port"]):
            self.update_pod(pod, ssh={k: direct[k] for k in ("host", "port", "username")})
        self.sleep(self.t.poll_s)

    def note_answer(self, job, pod, error):
        """Keeps in the state, for `status`, since when the pod doesn't answer and why, or with None
        that it does. A restarted `run` finds it there. Only a note: failing to save it stops nothing."""
        was = pod["unreachable"]
        if (was and was["error"]) == error:
            return
        try:
            self.update_pod(pod, unreachable=error and {"since": was["since"] if was else self.now(), "error": error})
        except OSError as e:
            self.say(job, "the state can't be saved: %s" % e)

    def look(self, pod_id):
        """The pod as Runpod sees it, or None once neither a direct look nor the list has it."""
        try:
            return self.api.get_pod(pod_id)
        except ApiError as e:
            if e.status != 404:
                raise
        return next((p for p in self.api.list_pods() if p["id"] == pod_id), None)

    def lose(self, job, pod, why):
        """Gives the pod up. Its job goes on, on another one, from the last copy, unless it was over
        and its results are here."""
        s = self.store.view()
        js, now = S.job_state(s, job.name), S.pod_state(s, pod["name"])
        if now["phase"] == "final" and self.after_end(js, pod):
            self.say(job, "%s is over (%s) before a strict copy worked. The results are the ordinary copy, %s" % (pod["name"], why, self.copy_age(js)))
            self.clock_off("no answer", job)
            return self.conclude(job, pod, now["exit_code"])
        self.say(job, "POD LOST: %s (%s). The last copy is %s" % (pod["name"], why, self.copy_age(js)))
        self.clock_off("no answer", job)
        with self.store.change() as s:
            S.pod_state(s, pod["name"]).update(phase="deleting", why=why, lost=True)
            S.job_state(s, job.name).update(status="queued", why=None)

    def give_back(self, job, pod, why):
        """Nothing has run on this pod yet, so there is nothing to copy."""
        with self.store.change() as s:
            S.pod_state(s, pod["name"]).update(phase="deleting", why=why)
            S.job_state(s, job.name).update(status="interrupted", why=why)

    def do_deleting(self, job, pod, js):
        """Repeated until Runpod no longer has the pod. Only refusals count towards giving up: an
        hour without internet says nothing about the next try."""
        trouble = None
        try:
            self.api.delete_pod(pod["id"])
        except (ApiError, ApiUnreachable) as e:
            trouble = e
        try:
            # 204 is a promise. The pod is gone when Runpod no longer has it, whoever ended it.
            d = self.look(pod["id"])
            if d is None or d["status"] == "TERMINATED":
                self.update_pod(pod, phase="gone", ended=self.now(), delete_problem=None)
                self.clock_off("delete", job)
                self.remote.forget(pod)
                self.say(job, "%s is deleted, and gone from the account" % pod["name"])
                return None
            problem = trouble or "Runpod still lists it as %s" % d["status"]
        except (ApiError, ApiUnreachable) as e:
            problem = trouble = e
        problem = str(problem)
        waited = self.clock_on("delete", job, not isinstance(trouble, ApiUnreachable))
        if pod["delete_problem"] != problem:
            self.say(job, "%s isn't gone yet: %s" % (pod["name"], problem))
            self.update_pod(pod, delete_problem=problem, delete_since=pod["delete_since"] or self.now())
        since = self.now() - (pod["delete_since"] or self.now())
        if since >= self.t.delete_report_s:
            self.say(job, "POD NOT DELETED: %s (%s), after %.0f minutes: %s" % (pod["name"], pod["id"], since / 60, problem))
        stuck = waited >= self.t.give_up_s or self.now() > self.last_moment(pod)
        self.sleep(self.t.gpu_retry_s if stuck else self.t.start_poll_s if since < self.t.delete_report_s else self.t.retry_s)
        return STUCK if stuck else None

    def unpack(self, job, js):
        if js["unpacked"] or not js["copy"]:
            return
        for i in range(3):
            try:
                copies.unpack(self.job_dir(job), js["copy"]["n"])
                self.update_job(job, unpacked=True)
                return
            except (copies.BadCopy, OSError, EOFError, ValueError, KeyError, tarfile.TarError) as e:
                why = e
                self.sleep(self.t.start_poll_s)
        self.say(job, "its results are here but can't be unpacked: %s. They are in copy-%d.tar" % (why, js["copy"]["n"]))
        self.update_job(job, why="not unpacked: %s" % why)


class _Reaching:
    """`with runner.reaching(job, pod) as ok:` calls `not_reached` when ssh fails in the block;
    `ok()` inside it says the pod answered, which ends an outage."""

    def __init__(self, runner, job, pod):
        self.r, self.job, self.pod = runner, job, pod

    def __enter__(self):
        return self.ok

    def ok(self):
        self.answered()
        self.r.trouble_count.pop(self.job.name, None)

    def answered(self):
        self.r.answered[self.job.name] = self.r.now()
        self.r.clock_off("no answer", self.job)
        self.r.note_answer(self.job, self.pod, None)

    def __exit__(self, kind, e, tb):
        if kind is not None and issubclass(kind, Unreachable):
            self.r.not_reached(self.job, self.pod, e)
            return True
        if kind is not None and issubclass(kind, (AgentError, CopyFailed, OSError)):
            if issubclass(kind, AgentError):  # it did answer
                self.answered()
            n = self.r.trouble_count[self.job.name] = self.r.trouble_count.get(self.job.name, 0) + 1
            self.r.say(self.job, "a step on the pod failed (%d in a row): %s" % (n, e))
            if n >= MANY and self.pod["phase"] == "setup":
                why = "the job can't be started on it: %s" % e
                if S.pod_state(self.r.store.view(), self.pod["name"])["started"]:
                    self.r.update_pod(self.pod, phase="final", stop={"why": why, "status": "queued", "lost": True})
                else:
                    self.r.lose(self.job, self.pod, why)
                self.r.trouble_count.pop(self.job.name, None)
            elif self.pod["phase"] == "final" and self.r.now() > self.r.last_moment(self.pod):
                self.r.lose(self.job, self.pod, "neither its timer nor its stop time ended it, and its job can't be stopped: %s" % e)
            else:
                self.r.sleep(self.r.t.retry_s)
            return True
        return False