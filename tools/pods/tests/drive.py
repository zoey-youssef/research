"""`run` in a process of its own that kills itself at a named step: just before or just after a
request to Runpod, an ssh or scp command, a write of the state file or any other rename. With no
name it runs to the end. Either way it appends the names of the steps it took to a file.

Steps are named by what they do, with a count for repeats ("after DELETE /v2/pods/pod0001 #1"),
because their order changes from run to run: the billing record is read beside the job."""

import os
import re
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from pods import cli, remote, state  # noqa: E402
from pods.providers import runpod  # noqa: E402
from pods.tests.support import FakeDeps  # noqa: E402

KILLED = 99


def request_name(self, method, path, *a, **k):
    return "%s %s" % (method, path.split("?")[0])


def ssh_name(cmd, *a, **k):
    if "ssh" in cmd[:4]:
        return "ssh " + cmd[-1]
    remote_end = next(x for x in cmd[-2:] if "@" in x)
    return "scp %s %s" % ("get" if remote_end == cmd[-2] else "put", remote_end.split(":", 1)[1])


def save_name(path, data):
    if "pods" not in data:
        return "save " + os.path.basename(path)
    js = data["jobs"].get("one", {})
    copy = js.get("copy") or {}
    return "save job=%s attempts=%s copy=%s unpacked=%s pods=%s" % (
        js.get("status"), js.get("attempts"), copy.get("final"), js.get("unpacked"), [(p["phase"], p["sent"], p["attempt"]) for p in data["pods"]])


def rename_name(src, dest):
    return "rename " + os.path.basename(dest)


def main():
    url, kill_at, steps = sys.argv[1:4]
    seen, lock = {}, threading.Lock()

    def step(name):
        with lock:
            seen[name] = seen.get(name, 0) + 1
            name = "%s #%d" % (name, seen[name])
            with open(steps, "a", encoding="utf-8") as f:
                f.write(name + "\n")
            if name == kill_at:
                os._exit(KILLED)

    def around(f, name):
        def g(*a, **k):
            n = re.sub(r"\s+", " ", name(*a, **k))
            step("before " + n)
            r = f(*a, **k)
            step("after " + n)
            return r
        return g

    runpod.Api._once = around(runpod.Api._once, request_name)
    remote.Remote._call = staticmethod(around(remote.Remote._call, ssh_name))
    state.write_json = around(state.write_json, save_name)
    state.replace = around(state.replace, rename_name)
    sys.exit(cli.main(sys.argv[4:], FakeDeps(url)))


if __name__ == "__main__":
    main()
