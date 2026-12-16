#!/usr/bin/env python3
"""The pod's side of tools/pods (docs/pods.md, "On the pod"). One file, Python 3.8+, standard
library only: `run` copies it to the pod and calls it over ssh, one short command at a time. Each
command prints one line of JSON and can be repeated safely, because the caller may be killed
between asking and hearing the answer.

Layout, under the folder this file is in: in/ (the job's inputs), work/ (the job's working
directory, its output folder inside), logs/ (stdout-<n>.log and stderr-<n>.log per attempt),
run/attempt-<n>/ (pid, heartbeat, exit code) and copies/ (what is being copied back)."""

import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tarfile
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
STALE_S = float(os.environ.get("PODS_STALE_S", "60"))  # the tests shorten it
BEAT_S = STALE_S / 12
SECRET_WORDS = ("API_KEY", "PASSWORD", "SECRET", "TOKEN")
CHUNK = 1 << 20


def p(*parts):
    return os.path.join(ROOT, *parts)


def job():
    with open(p("job.json"), encoding="utf-8") as f:
        return json.load(f)


def output_dir(j):
    return p("work", *j["output"].split("/"))


def write_json(path, data):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f)
        f.flush()
        os.fsync(f.fileno())
    for i in range(50):  # Windows (the tests) refuses while a reader has the file open
        try:
            os.replace(path + ".tmp", path)
            return
        except PermissionError:
            if i == 49:
                raise
            time.sleep(0.05)


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, PermissionError):
        return None


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


# --- the machine --------------------------------------------------------------------------------


def _first(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.readline().strip()
    except OSError:
        return None


def probe():
    """What this machine is, for the record: a container may report the whole host's CPUs and
    memory, so its own limits (cgroup v2, else v1) are read too."""
    cpu = None
    try:
        with open("/proc/cpuinfo", encoding="utf-8", errors="replace") as f:
            cpu = next((line.split(":", 1)[1].strip() for line in f if line.startswith("model name")), None)
    except OSError:
        pass
    try:
        gpu = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60).stdout.decode("utf-8", "replace").strip()
    except (OSError, subprocess.SubprocessError):
        gpu = None
    shm = shutil.disk_usage("/dev/shm").total if os.path.isdir("/dev/shm") else None
    return {"cpu": cpu, "cpus_seen": os.cpu_count(), "cgroup_cpu_max": _first("/sys/fs/cgroup/cpu.max") or _first("/sys/fs/cgroup/cpu/cpu.cfs_quota_us"),
            "cgroup_memory_max": _first("/sys/fs/cgroup/memory.max") or _first("/sys/fs/cgroup/memory/memory.limit_in_bytes"), "shm_bytes": shm,
            "disk_free_bytes": shutil.disk_usage(ROOT).free, "gpu": gpu, "python": sys.version.split()[0],
            "agent": sha256(os.path.abspath(__file__))}


# --- files in -----------------------------------------------------------------------------------


def have():
    """The inputs already here, with their hashes."""
    d = p("in")
    return {"inputs": {n: sha256(os.path.join(d, n)) for n in sorted(os.listdir(d)) if not n.endswith(".part")}}


def accept(rel, want):
    """`<rel>.part` arrived: give it its name if its hash is right."""
    path = p(*rel.split("/"))
    got = sha256(path + ".part")
    if got != want:
        os.remove(path + ".part")
        raise SystemExit("%s arrived with another hash" % rel)
    os.replace(path + ".part", path)
    return {"ok": True}


def restore(want):
    """Puts the last copy's output and logs back, before the first attempt on this pod."""
    mark = p("copies", "restored-" + want)
    if os.path.exists(mark):
        return {"ok": True}
    tar = p("copies", "restore.tar")
    if sha256(tar) != want:
        raise SystemExit("the copy to restore has another hash")
    tops = {"output": output_dir(job()), "logs": p("logs")}
    with tarfile.open(tar, encoding="utf-8") as t:
        for m in t:
            parts = m.name.split("/")
            if parts[0] not in tops or any(x in ("", ".", "..") for x in parts) or not (m.isreg() or m.isdir()):
                raise SystemExit("the copy to restore holds %r" % m.name)
            dest = os.path.join(tops[parts[0]], *parts[1:])
            os.makedirs(dest if m.isdir() else os.path.dirname(dest), exist_ok=True)
            if m.isreg():
                with open(dest, "wb") as f:
                    shutil.copyfileobj(t.extractfile(m), f, CHUNK)
                os.chmod(dest, m.mode & 0o777)
                os.utime(dest, (m.mtime, m.mtime))
    open(mark, "w").close()
    os.remove(tar)
    return {"ok": True}


# --- the job ------------------------------------------------------------------------------------


def start(n, kind):
    """Starts attempt n, detached from this ssh session. An attempt's folder is made once, so a
    repeated start never runs the job twice."""
    d = p("run", "attempt-%d" % n)
    os.makedirs(p("run"), exist_ok=True)
    os.makedirs(p("logs"), exist_ok=True)
    try:
        os.mkdir(d)
    except FileExistsError:
        return {"started": False}
    beat(d)
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "wrap", str(n), kind], cwd=ROOT, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return {"started": True}


def beat(d):
    with open(os.path.join(d, "alive"), "w") as f:
        f.write(str(time.time()))


def wrap(n, kind):
    """Runs the job, leaves a heartbeat while it goes and its exit code when it ends, so both
    survive a lost connection."""
    j = job()
    d = p("run", "attempt-%d" % n)
    write_json(os.path.join(d, "pid.json"), {"pid": os.getpid(), "started": started(os.getpid())})
    out = output_dir(j)
    os.makedirs(out, exist_ok=True)
    # A provider may put a key of its own in every pod. The job gets no variable that looks like one.
    env = {k: v for k, v in os.environ.items() if not any(w in k.upper() for w in SECRET_WORDS)}
    env.update(PODS_IN=p("in"), PODS_OUT=out, PODS_ATTEMPT=str(n), PODS_KIND=kind)
    with open(p("logs", "stdout-%d.log" % n), "ab") as so, open(p("logs", "stderr-%d.log" % n), "ab") as se:
        try:
            child = subprocess.Popen(j["resume_command" if kind == "resume" else "command"], cwd=p("work"), env=env,
                                     stdin=subprocess.DEVNULL, stdout=so, stderr=se)
        except OSError as e:
            se.write(("the command didn't start: %s\n" % e).encode("utf-8"))
            code = 127
        else:
            if os.name == "nt":
                write_json(os.path.join(d, "child.json"), {"pid": child.pid, "started": started(child.pid)})
            while True:
                try:
                    code = child.wait(timeout=BEAT_S)
                    break
                except subprocess.TimeoutExpired:
                    beat(d)
    write_json(os.path.join(d, "exit.json"), {"code": 128 - code if code < 0 else code})


def started(pid):
    """When the process with this pid started, to tell it from a later one that got the same pid.
    None if there is no such process, or if this system doesn't say (macOS: the tests only)."""
    if os.name == "nt":
        return windows_process(pid).started
    try:
        return int(linux_stat(pid)[19])
    except (OSError, IndexError, ValueError):
        return None


def linux_stat(pid):
    """The fields of /proc/<pid>/stat from the third on, the state: the second may hold spaces."""
    with open("/proc/%d/stat" % pid, encoding="utf-8", errors="replace") as f:
        return f.read().rsplit(")", 1)[1].split()


def reused(rec):
    """Whether the pid in `rec`, a pid.json, belongs to another process by now."""
    now = started(rec["pid"])
    return now is not None and now != rec["started"]


def process_alive(rec):
    if os.name == "nt":
        return False  # the tests only: there the heartbeat decides alone
    if reused(rec):
        return False
    try:
        os.kill(rec["pid"], 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:  # a zombie is dead, whoever forgot to collect it
        return linux_stat(rec["pid"])[0] != "Z"
    except (OSError, IndexError):
        return True


def poll(n):
    d = p("run", "attempt-%d" % n)
    if not os.path.isdir(d):
        return {"state": "none"}
    age = time.time() - os.path.getmtime(os.path.join(d, "alive")) if os.path.exists(os.path.join(d, "alive")) else STALE_S + 1
    pid = read_json(os.path.join(d, "pid.json"))
    dead = age > STALE_S and not (pid and process_alive(pid))
    ended = read_json(os.path.join(d, "exit.json"))  # after `dead`: it may end in between
    if ended:
        return {"state": "exited", "code": ended["code"]}
    return {"state": "gone" if dead else "running"}


def stop(n):
    """Ends attempt n and everything it left running in its session. The attempt may be long over,
    and its pid another process's. While anything of its session is left, Linux gives that pid to
    no other."""
    d = p("run", "attempt-%d" % n)
    pid = read_json(os.path.join(d, "pid.json"))
    if pid and os.name == "nt":
        windows_end(d)
    elif pid and not reused(pid):
        for sig, wait in ((signal.SIGTERM, 10.0), (signal.SIGKILL, 10.0)):
            end = time.time() + wait
            try:
                os.killpg(pid["pid"], sig)
                while time.time() < end:
                    os.killpg(pid["pid"], 0)
                    time.sleep(0.1)
            except (ProcessLookupError, PermissionError):  # macOS: EPERM for a group of zombies
                break
    return {"ok": True}


# --- Windows: the tests only, as a pod is Linux ---------------------------------------------------


class windows_process:
    """A process held by a handle: as long as it is held, its pid goes to no other. `started` is
    None if there is no such process."""

    def __init__(self, pid):
        import ctypes
        from ctypes import wintypes as w

        self.k = k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype, k.OpenProcess.argtypes = w.HANDLE, [w.DWORD, w.BOOL, w.DWORD]
        k.GetProcessTimes.argtypes = [w.HANDLE] + [ctypes.POINTER(w.FILETIME)] * 4
        k.TerminateProcess.argtypes, k.CloseHandle.argtypes = [w.HANDLE, w.UINT], [w.HANDLE]
        self.started = None
        self.h = k.OpenProcess(0x1001, False, pid)  # to ask about it, and to end it
        t = [w.FILETIME() for _ in range(4)]
        if self.h and k.GetProcessTimes(self.h, *[ctypes.byref(x) for x in t]):
            self.started = (t[0].dwHighDateTime << 32) + t[0].dwLowDateTime

    def end(self):
        self.k.TerminateProcess(self.h, 1)

    def __del__(self):
        if self.h:
            self.k.CloseHandle(self.h)


def windows_end(d):
    """Ends the attempt in folder `d`: the wrapper first, so that it leaves no exit code. Not with
    taskkill, which goes by pid alone, also for the children."""
    for name in ("pid.json", "child.json"):
        rec = read_json(os.path.join(d, name))
        if rec:
            h = windows_process(rec["pid"])
            if h.started is not None and h.started == rec["started"]:
                h.end()


# --- files out ----------------------------------------------------------------------------------


def tree(top):
    """(files, folders, others) below `top`, as sorted relative paths with forward slashes."""
    files, dirs, others = [], [], []
    for at, ds, fs in os.walk(top, onerror=_raise):
        for name in ds + fs:
            full = os.path.join(at, name)
            rel = os.path.relpath(full, top).replace(os.sep, "/")
            if os.path.islink(full) and not os.path.isfile(full):
                others.append(rel)  # a link to a folder, or to nothing; one to a file is copied as that file
            elif name in ds:
                dirs.append(rel)
            elif os.path.isfile(full) or not os.path.exists(full):
                files.append(rel)
            else:
                others.append(rel)
    return sorted(files), sorted(dirs), sorted(others)


def _raise(e):
    if not isinstance(e, FileNotFoundError):
        raise e


def copy_hashed(src, dest):
    h = hashlib.sha256()
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    size = 0
    with open(src, "rb") as f, open(dest, "wb") as g:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
            g.write(b)
            size += len(b)
    shutil.copystat(src, dest)
    return [size, h.hexdigest()]


def snapshot(k, final):
    """Packs the output folder and the logs into copies/copy-<k>.tar, with the SHA-256 of every
    file as it was read here. While the job runs, a file that vanishes halfway (a checkpoint being
    renamed) restarts the pass, and after the last one what is new since is added. With `final`
    nothing may change, and the files are read twice."""
    tops = {"output": output_dir(job()), "logs": p("logs")}
    for t in tops.values():
        os.makedirs(t, exist_ok=True)
    os.makedirs(p("copies"), exist_ok=True)
    for name in os.listdir(p("copies")):
        if name.startswith(("copy-", "snap")):
            path = p("copies", name)
            shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
    snap = p("copies", "snap")

    def take(top, rel):
        try:
            files[top + "/" + rel] = copy_hashed(os.path.join(tops[top], *rel.split("/")), os.path.join(snap, top, *rel.split("/")))
        except FileNotFoundError:
            vanished.append(top + "/" + rel)

    for attempt in range(5):
        shutil.rmtree(snap, ignore_errors=True)
        os.makedirs(snap)  # there may be no file to copy at all
        files, dirs, others, vanished = {}, [], [], []
        for top, src in tops.items():
            fs, ds, os_ = tree(src)
            dirs += [top] + [top + "/" + x for x in ds]
            others += [top + "/" + x for x in os_]
            for rel in fs:
                take(top, rel)
        if not vanished:
            break
        time.sleep(0.2)
    if vanished and final:
        raise SystemExit("files vanish while they are copied: %s" % ", ".join(vanished[:5]))
    for attempt in range(5 if vanished else 0):
        # A job that writes checkpoint 8 and deletes 7 may have done both since the listing, and then
        # neither is here yet. These passes are quick: the big files are done.
        new = [(top, rel) for top, src in tops.items() for rel in tree(src)[0] if top + "/" + rel not in files]
        if not new:
            break
        for top, rel in new:
            take(top, rel)
    vanished = sorted(set(vanished) - set(files))
    tar = p("copies", "copy-%d.tar" % k)
    with tarfile.open(tar, "w", format=tarfile.PAX_FORMAT, encoding="utf-8") as t:
        for d in dirs:
            m = tarfile.TarInfo(d)
            m.type, m.mode = tarfile.DIRTYPE, 0o755
            t.addfile(m)
        for rel in sorted(files):
            path = os.path.join(snap, *rel.split("/"))
            st = os.stat(path)
            m = tarfile.TarInfo(rel)
            m.size, m.mode, m.mtime = st.st_size, st.st_mode & 0o777, int(st.st_mtime)
            with open(path, "rb") as f:
                t.addfile(m, f)
    shutil.rmtree(snap)
    if final:
        again = {}
        for top, src in tops.items():
            for rel in tree(src)[0]:
                path = os.path.join(src, *rel.split("/"))
                again[top + "/" + rel] = [os.path.getsize(path), sha256(path)]
        if again != files:
            changed = sorted(n for n in set(again) | set(files) if again.get(n) != files.get(n))
            raise SystemExit("the output changed while it was copied, after the job ended: %s" % ", ".join(changed[:5]))
    manifest = p("copies", "copy-%d.json" % k)
    write_json(manifest, {"files": files, "others": others})
    return {"sha256": sha256(tar), "bytes": os.path.getsize(tar), "manifest_sha256": sha256(manifest),
            "files": len(files), "others": others[:20], "vanished": vanished[:20]}


def main(argv):
    for d in ("in", "work", "copies"):
        os.makedirs(p(d), exist_ok=True)
    cmd, args = argv[0], argv[1:]
    if cmd == "wrap":
        return wrap(int(args[0]), args[1])
    out = {"probe": probe, "have": have, "accept": accept, "restore": restore,
           "start": lambda n, kind: start(int(n), kind), "poll": lambda n: poll(int(n)), "stop": lambda n: stop(int(n)),
           "snapshot": lambda k, how: snapshot(int(k), how == "final")}[cmd](*args)
    print(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1:])
