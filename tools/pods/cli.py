"""Runs a list of jobs on rented GPU machines, and makes sure none is forgotten (docs/pods.md)."""

import argparse
import contextlib
import datetime
import json
import os
import shutil
import sys
import threading
import time
import traceback

from . import copies, joblist, money, runner, strays
from . import state as S
from .provider import KeyFileError, NoAnswer, Refused
from .remote import Remote
from .times import rfc3339


class Log:
    """Prints each line with its UTC time and appends it to `path`. `redact` sees every line. It
    never raises: a full disk or a closed terminal must not end the thread that looks after a pod."""

    def __init__(self, redact, path=None, out=None):
        self.redact, self.path, self.out = redact, path, out
        self.lock = threading.Lock()

    def __call__(self, text):
        line = "%s %s" % (datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), self.redact(text))
        with self.lock:
            with contextlib.suppress(OSError, ValueError):  # ValueError: closed, or a character it can't show
                print(line, file=self.out or sys.stdout, flush=True)
            if self.path:
                with contextlib.suppress(OSError, ValueError), open(self.path, "a", encoding="utf-8") as f:
                    f.write(line + "\n")


class Deps:
    """What talks to the world. The tests put their stand-ins here; there is no option or
    environment variable for it, since one could send the key elsewhere."""

    timing = None

    def account(self, provider, key_file):
        return provider.connect(key_file)

    def remote(self, key_file, state_dir):
        return Remote(key_file, state_dir)

    def store(self, path, lst):
        return S.Store(path, lst.name, lst.provider.name)


def read_public_key(ssh_key):
    """The public half, `<ssh_key>.pub`, without its comment, which often holds a user and a
    machine name. The private half is only ever named to ssh."""
    path = ssh_key + ".pub"
    if not os.path.isfile(ssh_key):
        raise joblist.ListError("no ssh key at %s" % ssh_key)
    try:
        with open(path, encoding="utf-8") as f:
            parts = f.read().split()
    except (OSError, UnicodeDecodeError):
        raise joblist.ListError("can't read %s" % path)
    if len(parts) < 2 or not parts[0].startswith(("ssh-", "ecdsa-", "sk-")):
        raise joblist.ListError("%s isn't an ssh public key" % path)
    return "%s %s" % (parts[0], parts[1])


def state_path(lst):
    return os.path.join(lst.dir, "state.json")


def pods_left(list_path):
    """Whether an earlier `run` of this list left pods, also when the list itself can't be read."""
    try:
        state = S.read(os.path.join(os.path.splitext(os.path.abspath(list_path))[0], "state.json"))
    except (OSError, S.StateError):
        return True  # it can't be ruled out
    return bool(state) and any(S.may_live(p) for p in state["pods"])


def cmd_run(a, deps):
    lst = joblist.load(a.list)
    public = read_public_key(a.ssh_key)
    account = deps.account(lst.provider, a.api_key_file)
    remote = deps.remote(a.ssh_key, lst.dir)
    for program in (remote.ssh[0], remote.scp[0]):
        if not shutil.which(program):
            raise joblist.ListError("%s isn't installed here" % program)
    os.makedirs(lst.dir, exist_ok=True)
    lock = S.RunLock(os.path.join(lst.dir, "lock"))
    try:
        store = deps.store(state_path(lst), lst)
        log = Log(account.redact, os.path.join(lst.dir, "run.log"))
        r = runner.Runner(lst, store, account, remote, public, log, timing=deps.timing,
                          stopping="stopped with --stop" if a.stop else None)
        log("run %s: %d jobs, at most %d pods at once, cap $%.2f" % (lst.name, len(lst.jobs), lst.max_pods, lst.cap_usd))
        try:
            return r.run()
        except KeyboardInterrupt:
            log("interrupted. PODS KEEP RUNNING: run this again to go on, or with --stop to wind them down")
            return runner.EXIT_PODS_LEFT
    finally:
        lock.close()


def problem(lst, p, now):
    """What is wrong with a pod, in plain words, or None. Such a pod goes on costing money."""
    hours = lambda t: "%.1f hours" % ((now - t) / 3600)  # noqa: E731
    out = []
    if p["phase"] == "final":
        out.append("ITS JOB IS OVER, and " + (p["why"] or "its results are still to be copied"))
    if p["unreachable"] and p["phase"] in ("setup", "running", "final"):
        out.append("UNREACHABLE since %s, for %s (%s)" % (rfc3339(p["unreachable"]["since"]), hours(p["unreachable"]["since"]), p["unreachable"]["error"]))
    if p["phase"] == "deleting" and p["delete_problem"]:
        out.append("NOT DELETED, though asked since %s, for %s (%s)" % (rfc3339(p["delete_since"]), hours(p["delete_since"]), p["delete_problem"]))
    if not out:
        return None
    return "%s. STILL BILLING at $%.2f an hour, until %s at the latest" % (". ".join(out), lst.rate(p["price"]), rfc3339(lst.last_moment(p)))


def cmd_status(a, deps):
    lst = joblist.load(a.list)
    state = S.read(state_path(lst))
    if state:
        S.check_provider(state, state_path(lst), lst.provider.name)
    state = state or {"jobs": {}, "pods": []}
    now, note, billed = time.time(), None, {}
    if a.api_key_file:
        try:
            billed = money.read_billing(deps.account(lst.provider, a.api_key_file), state)
        except (Refused, NoAnswer) as e:
            note = "the billing record can't be read: %s" % e
    else:
        note = "no --api-key-file, so the billing record is the one `run` last read"
    for p in state["pods"]:
        p["billed"] = max(p["billed"], billed.get(p["id"], 0.0))
    used, promised = money.totals(lst, state, now)
    jobs = []
    for job in lst.jobs:
        js, pod = S.job_state(state, job.name), S.live_pod(state, job.name)
        c = js["newer"] or js["copy"]
        jobs.append({"name": job.name, "status": js["status"], "why": js["why"], "exit_code": js["exit_code"], "attempts": js["attempts"],
                     "pods": len(S.job_pods(state, job.name)), "unpacked": js["unpacked"], "phase": pod["phase"] if pod else None,
                     "last_copy_minutes": round((now - c["at"]) / 60, 1) if c else None, "last_copy": copies.kind(c) if c else None,
                     "last_checkpoint_minutes": round((now - js["copy"]["at"]) / 60, 1) if c and js["copy"]["checkpoints"] else None,
                     "checkpoint_warning": copies.never_matched(job.checkpoint, c)})
    pods = [{"name": p["name"], "id": p["id"], "phase": p["phase"], "problem": problem(lst, p, now), "why": p["why"], "price_per_hour": p["price"],
             "hours": round(((p["ended"] or now) - p["opened"]) / 3600, 2), "billed_usd": round(p["billed"], 4),
             "counted_usd": round(money.spent(lst, p, now), 4), "machine": p["machine"], "delete_problem": p["delete_problem"]}
            for p in state["pods"]]
    d = {"list": lst.name, "cap_usd": lst.cap_usd, "spent_usd": round(used, 4), "committed_usd": round(promised, 4),
         "billed_usd": round(sum(p["billed"] for p in state["pods"]), 4), "problems": ["%s: %s" % (p["name"], p["problem"]) for p in pods if p["problem"]],
         "jobs": jobs, "pods": pods, "note": note}
    print(json.dumps(d, indent=1))
    return 0


def cmd_strays(a, deps):
    """Exit 0: none. 1: some. 2: it couldn't look, which is not the same as none."""
    lst = joblist.load(a.list)
    pods = deps.account(lst.provider, a.api_key_file).list()
    found = strays.find(lst, pods, time.time())
    if a.json:
        print(json.dumps([{"id": p.id, "name": p.name, "status": p.said, "price_per_hour": p.price, "why": w}
                          for p, w in found], indent=1))
    else:
        for p, w in found:
            print("STRAY POD %s (%s, %s, $%s an hour): %s" % (p.name, p.id, p.said, p.price, w))
        if not found:
            print("no strays: %d pods on the account, all expected" % len(pods))
    return 1 if found else 0


def main(argv=None, deps=None):
    ap = argparse.ArgumentParser(prog="python3 tools/pods", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="start the jobs' pods, copy the results back, delete the pods; carries on where it was")
    run.add_argument("--api-key-file", required=True, help="a file holding a key that may read and write pods and read billing")
    run.add_argument("--ssh-key", required=True, help="the private key made for this; its .pub goes to the pods")
    run.add_argument("--stop", action="store_true", help="start nothing: stop the running jobs, copy back, delete the pods")
    st = sub.add_parser("status", help="jobs, pods and money, as JSON")
    st.add_argument("--api-key-file", help="to read the billing record now")
    sy = sub.add_parser("strays", help="pods on the account that the list doesn't expect; exit 1 if any")
    sy.add_argument("--api-key-file", required=True, help="a read-only key is enough")
    sy.add_argument("--json", action="store_true")
    for p in (run, st, sy):
        p.add_argument("list", help="the job list, a .json file")
    a = ap.parse_args(argv)
    try:
        return {"run": cmd_run, "status": cmd_status, "strays": cmd_strays}[a.cmd](a, deps or Deps())
    except (joblist.ListError, KeyFileError, S.StateError, Refused, NoAnswer) as e:
        print("pods: %s" % e, file=sys.stderr)
        if isinstance(e, S.Locked):  # its pods have their keeper
            return runner.EXIT_USAGE
        code = runner.EXIT_USAGE
    except Exception:
        traceback.print_exc()
        code = runner.EXIT_UNFINISHED if a.cmd == "run" else runner.EXIT_USAGE
    if a.cmd == "run" and pods_left(a.list):
        print("pods: PODS MAY STILL BE BILLING, and nothing looks after them now: see `status`", file=sys.stderr)
        return runner.EXIT_PODS_LEFT
    return code
