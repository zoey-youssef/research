"""What `run` remembers between processes: one JSON file, replaced in one step and flushed to the
disk, so that a `run` killed at any point finds either the old state or the new one. Every action
that costs money or destroys something is written here before it is done."""

import contextlib
import copy
import json
import os
import threading
import time

VERSION = 2


class StateError(RuntimeError):
    pass


class Locked(StateError):
    """Another `run` of this list is going."""


def fsync_dir(path):
    """Makes a rename in `path` durable. Windows has no such call, and NTFS journals renames."""
    if os.name == "nt":
        return
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def replace(src, dest):
    """os.replace, retried on Windows while a reader (`status`, a virus scanner) holds the file."""
    for i in range(50):
        try:
            os.replace(src, dest)
            break
        except PermissionError:
            if os.name != "nt" or i == 49:
                raise
            time.sleep(0.1)
    fsync_dir(os.path.dirname(os.path.abspath(dest)))


def write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=1, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    replace(tmp, path)


def read(path):
    """The state on disk, or None when there is none yet."""
    for i in range(50):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            break
        except FileNotFoundError:
            return None
        except PermissionError:  # Windows, in the middle of a replace
            if os.name != "nt" or i == 49:
                raise
            time.sleep(0.1)
        except ValueError as e:
            raise StateError("%s is damaged (%s): check the account for pods before touching it" % (path, e))
    if data.get("version") != VERSION:
        raise StateError("%s is from another version of the tool" % path)
    return data


def check_provider(data, path, provider):
    """Another provider's pods can't be looked after through this one's account."""
    if data["provider"] != provider:
        raise StateError("%s is about pods at the provider %r, and the list says %r" % (path, data["provider"], provider))


class Store:
    """The state, shared by the job threads. Change it only inside `with store.change() as s:`,
    which holds the lock and saves at the end, or drops the change if the block raises."""

    def __init__(self, path, list_name, provider):
        self.path = path
        self.lock = threading.RLock()
        self.existed = True
        self.data = read(path)
        if self.data is None:
            self.existed = False
            self.data = {"version": VERSION, "list": list_name, "provider": provider, "ssh_key": None, "jobs": {}, "pods": []}
        elif self.data["list"] != list_name:
            raise StateError("%s belongs to the list %r, not %r" % (path, self.data["list"], list_name))
        check_provider(self.data, path, provider)

    @contextlib.contextmanager
    def change(self):
        with self.lock:
            work = copy.deepcopy(self.data)
            yield work
            write_json(self.path, work)
            self.data = work

    def view(self):
        """A private copy of the state, to read."""
        with self.lock:
            return copy.deepcopy(self.data)


def job_state(state, name):
    return state["jobs"].setdefault(name, {
        "status": "queued", "why": None, "digest": None, "inputs": None, "attempts": 0, "resumes": 0,
        "copy": None, "newer": None, "exit_code": None, "waiting_since": None, "unpacked": False, "again": False})


def pod_state(state, name):
    return next((p for p in state["pods"] if p["name"] == name), None)


def may_live(pod):
    """Whether the pod may exist: it was asked for, and isn't confirmed gone."""
    return pod["phase"] != "gone" and (pod["id"] is not None or pod["sent"] > 0)


def job_pods(state, job_name):
    return [p for p in state["pods"] if p["job"] == job_name]


def live_pod(state, job_name):
    """The job's pod that isn't confirmed gone. There is never more than one."""
    live = [p for p in job_pods(state, job_name) if p["phase"] != "gone"]
    if len(live) > 1:
        raise StateError("job %s has %d live pods in the state" % (job_name, len(live)))
    return live[0] if live else None


class RunLock:
    """Only one `run` per list at a time: two would each rent a pod for the same job. The lock is
    the operating system's, so it goes when the process does, however it ends."""

    def __init__(self, path):
        self.f = open(path, "a+b")
        try:
            if os.name == "nt":
                import msvcrt

                self.f.seek(0)
                msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            self.f.close()
            if isinstance(e, (BlockingIOError, PermissionError)):  # Linux and macOS, Windows
                raise Locked("another `run` of this list is going, and looks after its pods (it holds %s)" % path)
            raise StateError("%s can't be locked: %s" % (path, e))

    def close(self):
        self.f.close()
