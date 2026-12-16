"""Bringing a job's output back, and knowing that it is back.

A copy is one tar file. It counts only once every file in it has been read here and has the
SHA-256 that the pod computed, nothing is missing or extra, and the file is flushed to the disk.
Until a newer copy counts, the older one stays."""

import contextlib
import fnmatch
import hashlib
import json
import os
import shutil
import tarfile

from . import state as S

CHUNK = 1 << 20


class BadCopy(Exception):
    """What arrived isn't what the pod has."""


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def flush(path):
    with open(path, "r+b") as f:
        os.fsync(f.fileno())


def verify(tar, manifest):
    """Raises BadCopy unless the tar holds exactly the manifest's files with their hashes."""
    left = dict(manifest["files"])
    try:
        with tarfile.open(tar, encoding="utf-8") as t:
            for m in t:
                if m.isdir():
                    continue
                want = left.pop(m.name, None)
                if want is None or not m.isreg():
                    raise BadCopy("unexpected %r in the copy" % m.name)
                h = hashlib.sha256()
                f = t.extractfile(m)
                for b in iter(lambda: f.read(CHUNK), b""):
                    h.update(b)
                if [m.size, h.hexdigest()] != list(want):
                    raise BadCopy("%s has another hash than on the pod" % m.name)
    except (tarfile.TarError, EOFError, OSError) as e:
        raise BadCopy("the copy can't be read: %s" % type(e).__name__) from None
    if left:
        raise BadCopy("%d files are missing from the copy, %s first" % (len(left), sorted(left)[0]))


def kind(c):
    """What the copy `c` (its record) is worth, in words."""
    if c["final"]:
        return "a strict copy: nothing changed while it was made, after the job's end"
    if c["after"]:
        return ("an ORDINARY COPY, made after the job's end while files still changed: each file is as it was at some moment, "
                "not all at the same one")
    return "a copy made while the job ran"


def checkpoints(manifest, pattern):
    """How many files of the output match the job's `checkpoint` pattern, or None without one."""
    if pattern is None:
        return None
    return sum(n.startswith("output/") and fnmatch.fnmatchcase(n[len("output/"):], pattern) for n in manifest["files"])


def never_matched(pattern, c):
    """Says that a job's `checkpoint` pattern has matched nothing up to its last copy `c`, so that a
    mistyped one doesn't look like protection. None if it has, or without a pattern or a copy."""
    if pattern is None or c is None or c["matched"]:
        return None
    return "no file matches the checkpoint pattern %s yet, so it protects nothing" % pattern


def fetch(remote, pod, job_dir, k, final, pattern=None):
    """Makes copy k on the pod and brings it here. Returns its record for the state."""
    made = remote.agent(pod, "snapshot", k, "final" if final else "running", timeout=1800)
    os.makedirs(job_dir, exist_ok=True)
    tar, man = (os.path.join(job_dir, "incoming" + e) for e in (".tar", ".json"))
    for rel, local, size, want in (("copy-%d.json" % k, man, 0, made["manifest_sha256"]), ("copy-%d.tar" % k, tar, made["bytes"], made["sha256"])):
        remote.get(pod, "copies/" + rel, local, size)
        if not os.path.exists(local) or sha256(local) != want:
            raise BadCopy("%s arrived with another hash than on the pod" % rel)
    with open(man, encoding="utf-8") as f:
        manifest = json.load(f)
    verify(tar, manifest)
    flush(tar)
    flush(man)
    name = "copy-%d" % k
    S.replace(man, os.path.join(job_dir, name + ".json"))
    S.replace(tar, os.path.join(job_dir, name + ".tar"))
    return {"n": k, "sha256": made["sha256"], "files": made["files"], "bytes": made["bytes"], "final": bool(final),
            "others": made["others"], "vanished": made["vanished"], "checkpoints": checkpoints(manifest, pattern)}


def drop_others(job_dir, keep):
    """Deletes every copy but those numbered in `keep`, which the state already names as good."""
    for name in os.listdir(job_dir):
        if name.startswith(("copy-", "incoming")) and os.path.splitext(name)[0] not in ["copy-%d" % k for k in keep]:
            os.remove(os.path.join(job_dir, name))


def safe_parts(name):
    """The parts of a member's name, or BadCopy for one this machine couldn't store as it is."""
    parts = name.split("/")
    for x in parts:
        if x in ("", ".", "..") or "\\" in x or "\0" in x or (os.name == "nt" and (set(x) & set('<>:"|?*') or x[-1] in ". ")):
            raise BadCopy("%r can't be a file name here" % name)
    if parts[0] not in ("output", "logs"):
        raise BadCopy("unexpected %r in the copy" % name)
    return parts


def unpack(job_dir, k):
    """The final copy as plain files: <job_dir>/output and <job_dir>/logs, each file hashed once
    more from the disk. The tar goes only after that."""
    if not os.path.exists(os.path.join(job_dir, "copy-%d.json" % k)) and os.path.exists(os.path.join(job_dir, "manifest.json")):
        with contextlib.suppress(FileNotFoundError):  # killed between the last steps below
            os.remove(os.path.join(job_dir, "copy-%d.tar" % k))
        return
    with open(os.path.join(job_dir, "copy-%d.json" % k), encoding="utf-8") as f:
        manifest = json.load(f)
    tmp = os.path.join(job_dir, "unpacking")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    seen = {}
    with tarfile.open(os.path.join(job_dir, "copy-%d.tar" % k), encoding="utf-8") as t:
        for m in t:
            parts = safe_parts(m.name)
            dest = os.path.join(tmp, *parts)
            if seen.setdefault(m.name.casefold(), m.name) != m.name:
                raise BadCopy("%r and %r differ only in case" % (seen[m.name.casefold()], m.name))
            if m.isdir():
                os.makedirs(dest, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "wb") as f:
                shutil.copyfileobj(t.extractfile(m), f, CHUNK)
            os.utime(dest, (m.mtime, m.mtime))
            if sha256(dest) != manifest["files"][m.name][1]:
                raise BadCopy("%s has another hash once unpacked" % m.name)
            flush(dest)
    for top in ("output", "logs"):
        dest = os.path.join(job_dir, top)
        if os.path.isdir(os.path.join(tmp, top)):
            if os.path.isdir(dest):
                shutil.rmtree(dest)
            S.replace(os.path.join(tmp, top), dest)
    os.rmdir(tmp)
    # The manifest stays as the record of what the pod had.
    S.replace(os.path.join(job_dir, "copy-%d.json" % k), os.path.join(job_dir, "manifest.json"))
    os.remove(os.path.join(job_dir, "copy-%d.tar" % k))