"""Copies the training runs' logs from the Windows training machine to this one.

Reads there and writes nothing: `dir` lists, one PowerShell process hashes, `sftp` copies.
Every file is checked against the hash taken on the other machine before it takes its place
here. Run it again at any time: it fetches what is new or changed and never deletes. A copy
that the new file does not continue is kept beside it.

    fetch.py --host <ssh host> --root 'D:\\research' --out ~/research-data/runs

Exit codes: 0 all there, 1 an error, 3 a run is still being written (nothing fetched).
Standard library only.
"""
import argparse
import functools
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import namedtuple
from datetime import datetime, timedelta

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from traindata import layout  # noqa: E402

File = namedtuple("File", "size mtime")
GB = 1024 ** 3
HASHES_AT_ONCE, FILES_AT_ONCE = 2000, 500
say = functools.partial(print, flush=True)


class FetchError(Exception):
    pass


def parse_listing(text, root):
    """(the machine's clock, {parts below ``root``: File}) from `echo NOW <date> <time>` and
    `dir /s /a-d /-c /t:w`. A line that looks like a file but can't be read is an error."""
    now, folder, files = None, None, {}
    prefix = root.rstrip("\\") + "\\"
    for line in text.splitlines():
        line = line.rstrip()
        m = re.match(r"NOW \w+ (\d\d/\d\d/\d{4}) +(\d+:\d\d)", line)
        if m:
            now = datetime.strptime(" ".join(m.groups()), "%m/%d/%Y %H:%M")
        elif line.startswith(" Directory of "):
            path = line[len(" Directory of "):]
            folder = tuple(path[len(prefix):].split("\\")) if path.lower().startswith(prefix.lower()) else ()
        elif line[:1].isdigit():
            m = re.match(r"(\d\d/\d\d/\d{4}  \d\d:\d\d [AP]M) +(\d+) (.+)$", line)
            if not m or folder is None:
                raise FetchError("can't read this line of the listing: %r" % line)
            when = datetime.strptime(m.group(1), "%m/%d/%Y  %I:%M %p")
            files[folder + (m.group(3),)] = File(int(m.group(2)), when.isoformat())
    if now is None:
        raise FetchError("the listing doesn't start with the machine's clock")
    return now, files


class Windows:
    """The training machine, over ssh."""

    def __init__(self, host, root):
        self.host, self.root = host, root.rstrip("\\")
        if not re.match(r"^[A-Za-z]:(\\[\w.-]+)+$", self.root):
            raise FetchError("--root must be a plain Windows path like D:\\research, not %r" % root)

    def path(self, parts):
        return "\\".join((self.root,) + tuple(parts))

    def _ssh(self, command, stdin=None, tries=3):
        # Programs sometimes fail to start there (0xC0000142), so a failure is tried again.
        for n in range(tries):
            p = subprocess.run(["ssh", "-o", "ConnectTimeout=20", self.host, command], input=stdin or b"", stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if p.returncode == 0:
                return p.stdout
            time.sleep(2 * n)
        raise FetchError("%r failed on %s (%d): %s" % (command[:60], self.host, p.returncode, p.stderr.decode("utf-8", "replace")[-500:]))

    def listing(self):
        out = self._ssh("echo NOW %%DATE%% %%TIME%%& dir /s /a-d /-c /t:w %s\\*.jsonl %s\\*.json" % (self.root, self.root))
        return parse_listing(out.decode("utf-8", "replace"), self.root)

    def jobs_running(self):
        """The launcher's running jobs (docs/pc-launcher.md)."""
        out = self._ssh("if exist {0} (dir /b {0} 2>nul & ver >nul)".format(self.path(("launch", "running"))))
        return out.decode("utf-8", "replace").split()

    def hashes(self, files):
        command = 'powershell -NoProfile -Command "$input | ForEach-Object { (Get-FileHash -Algorithm SHA256 -LiteralPath $_ -ErrorAction Stop).Hash + \' \' + $_ }"'
        by_path, out = {self.path(f): f for f in files}, {}
        text = self._ssh(command, "".join(p + "\r\n" for p in by_path).encode("utf-8"))
        for line in text.decode("utf-8", "replace").splitlines():
            digest, _, path = line.strip().partition(" ")
            if path in by_path:
                out[by_path[path]] = digest.lower()
        if len(out) != len(by_path):
            raise FetchError("%d of %d files were hashed on %s" % (len(out), len(by_path), self.host))
        return out

    def get(self, pairs):
        def quoted(path):
            return '"%s"' % re.sub(r'([\\"*?\[\]])', r"\\\1", path)
        batch = "".join("get %s %s\n" % (quoted("/" + self.path(f).replace("\\", "/")), quoted(to)) for f, to in pairs)
        p = subprocess.run(["sftp", "-q", "-b", "-", self.host], input=batch.encode("utf-8"), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        if p.returncode:
            raise FetchError("sftp failed: %s" % p.stderr.decode("utf-8", "replace")[-500:])


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_manifest(out):
    try:
        with open(os.path.join(out, "manifest.json"), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"files": {}, "runs": {}}


def write_whole(path, text):
    with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(path + ".tmp", path)


def write_manifest(out, manifest):
    write_whole(os.path.join(out, "manifest.json"), json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    # The hashes taken on the training machine: `shasum -a 256 -c SHA256SUMS` checks the copy.
    write_whole(os.path.join(out, "SHA256SUMS"), "".join("%s  %s\n" % (digest, p) for p, digest in sorted(all_hashes(manifest).items())))


def all_hashes(manifest):
    return {**{p: f["sha256"] for p, f in manifest["files"].items()}, **manifest.get("kept", {})}


def continues(path, longer):
    """Whether the file ``longer`` starts with all of ``path``."""
    with open(path, "rb") as a, open(longer, "rb") as b:
        while True:
            block = a.read(1 << 20)
            if not block:
                return True
            if b.read(len(block)) != block:
                return False


def keep_old(out, manifest, chunk, day, log):
    """Moves aside each copy that its new file doesn't continue: a run that resumed from an
    older checkpoint rewrites the rows after it, and the old ones exist nowhere else.
    ``chunk``: [(local, the arrived file)]."""
    kept = []
    for local, part in chunk:
        path = os.path.join(out, local)
        if os.path.exists(path) and not continues(path, part):
            digest = sha256(path)
            old = "%s.old-%s-%s" % (local, day, digest[:8])
            os.replace(path, os.path.join(out, old))
            manifest.setdefault("kept", {})[old] = digest
            kept.append(old)
            log("rewritten there, the old copy is kept: " + old)
    if kept:
        write_manifest(out, manifest)


def being_written(now, files, listed, idle_min):
    late = now - timedelta(minutes=idle_min)
    return sorted({"/".join(f[:-1]) for f in files if datetime.fromisoformat(listed[f].mtime) >= late})


def drop_copies(plan, digest, manifest, out):
    """Leaves out the runs on a shelf (`layout.SHELVES`) whose every file is also in another
    run, there or copied earlier, and returns {that run: [their sources]}. A file above them is
    left out only when its content is elsewhere in the copy."""
    contents = {}
    for source, local in plan["files"].items():
        run = next((r for r in ("/".join(local.split("/")[:2]),) if r in plan["runs"]), None)
        if run:
            contents.setdefault(run, {})[local[len(run) + 1:]] = digest[source]
    kept = {r: c for r, c in contents.items() if plan["runs"][r]["source"].split("/")[0] not in layout.SHELVES}
    shelved = sorted(set(contents) - set(kept))
    # What was copied earlier counts too: it may have been cleaned up there since.
    earlier = {r: {} for r, m in manifest["runs"].items() if m["source"].split("/")[0] not in layout.SHELVES}
    copied = {p: f["sha256"] for p, f in manifest["files"].items() if os.path.exists(os.path.join(out, p))}
    for local, sha in copied.items():
        run = "/".join(local.split("/")[:2])
        if run in earlier:
            earlier[run][local[len(run) + 1:]] = sha
    kept = {r: {**earlier.get(r, {}), **kept.get(r, {})} for r in {**earlier, **kept}}
    also_at = {}
    for run in shelved:
        mine = contents[run]
        twin = next((r for r in sorted(kept) if mine.items() <= kept[r].items()), None)
        if twin:
            also_at.setdefault(twin, []).append(plan["runs"].pop(run)["source"])
            plan["files"] = {s: p for s, p in plan["files"].items() if not p.startswith(run + "/")}
    # Files above dropped runs only.
    used = {p for r in plan["runs"].values() for p in r["shared"]}
    spare = {s: p for s, p in plan["files"].items() if p.split("/")[1] == "_shared" and p not in used}
    there = {digest[s] for s in plan["files"] if s not in spare} | {sha for p, sha in copied.items() if p not in spare.values()}
    for source in sorted(spare):
        if digest[source] in there:
            del plan["files"][source]
        there.add(digest[source])
    return also_at


def fetch(remote, out, idle_min, free_gb, dry_run=False, log=say, free=lambda p: shutil.disk_usage(p).free):
    """Returns 0, or 3 when a run is still being written."""
    jobs = remote.jobs_running()
    if jobs:
        log("a launcher job is running, nothing fetched: %s" % ", ".join(jobs))
        return 3
    now, listed = remote.listing()
    plan = layout.plan(listed)
    if not plan["runs"]:
        raise FetchError("no training run found")
    writing = being_written(now, plan["files"], listed, idle_min)
    if writing:
        log("written to in the last %d minutes, nothing fetched:" % idle_min)
        for w in writing:
            log("  " + w)
        return 3

    manifest = read_manifest(out)
    # The hashes known from earlier: of the files copied, and of the copies left out.
    known = {f["source"]: f for f in list(manifest["files"].values()) + manifest.get("left_out", [])}

    def unchanged(source):
        k = known.get("/".join(source))
        return k is not None and (k["size"], k["mtime"]) == tuple(listed[source])
    digest = {s: known["/".join(s)]["sha256"] for s in plan["files"] if unchanged(s)}
    fresh = sorted(set(plan["files"]) - set(digest))
    log("%d runs, %d files, %.1f MB; %d files new or changed" % (len(plan["runs"]), len(plan["files"]), sum(listed[s].size for s in plan["files"]) / 1e6, len(fresh)))
    for i in range(0, len(fresh), HASHES_AT_ONCE):
        digest.update(remote.hashes(fresh[i:i + HASHES_AT_ONCE]))
        log("hashed there: %d of %d" % (min(i + HASHES_AT_ONCE, len(fresh)), len(fresh)))

    everything = dict(plan["files"])
    found = len(plan["runs"])
    also_at = drop_copies(plan, digest, manifest, out)
    log("left out, since all their files are elsewhere too: %d runs, %d files" % (found - len(plan["runs"]), len(everything) - len(plan["files"])))

    def record(source):
        return {"source": "/".join(source), "size": listed[source].size, "mtime": listed[source].mtime, "sha256": digest[source]}
    want = []
    for source, local in sorted(plan["files"].items(), key=lambda x: x[1]):
        have, path = manifest["files"].get(local), os.path.join(out, local)
        if have is None or have["sha256"] != digest[source] or not os.path.exists(path) or os.path.getsize(path) != listed[source].size:
            want.append(source)
    size = sum(listed[s].size for s in want)
    log("to copy: %d files, %.1f MB" % (len(want), size / 1e6))
    if dry_run:
        return 0
    os.makedirs(out, exist_ok=True)
    if free(out) - size < free_gb * GB:
        raise FetchError("the copy would leave less than %g GB free" % free_gb)

    partial = os.path.join(out, ".partial")
    for i in range(0, len(want), FILES_AT_ONCE):
        chunk = want[i:i + FILES_AT_ONCE]
        if free(out) - sum(listed[s].size for s in chunk) < free_gb * GB:
            raise FetchError("less than %g GB would be left free: stopped after %d files" % (free_gb, i))
        shutil.rmtree(partial, ignore_errors=True)
        os.makedirs(partial)
        pairs = [(s, os.path.join(partial, str(n))) for n, s in enumerate(chunk)]
        remote.get(pairs)
        for source, part in pairs:
            if sha256(part) != digest[source]:
                raise FetchError("%s arrived with another hash than it had there: is it being written?" % "/".join(source))
        keep_old(out, manifest, [(plan["files"][s], part) for s, part in pairs], now.strftime("%Y%m%d"), log)
        for source, part in pairs:
            local = plan["files"][source]
            path = os.path.join(out, local)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            os.replace(part, path)
            manifest["files"][local] = record(source)
        write_manifest(out, manifest)
        log("copied: %d of %d" % (i + len(chunk), len(want)))
    shutil.rmtree(partial, ignore_errors=True)
    for source, local in plan["files"].items():
        manifest["files"][local] = record(source)  # the times may have changed alone
    manifest["runs"].update(plan["runs"])
    for run, sources in also_at.items():
        manifest["runs"][run]["also_at"] = sources
    manifest["left_out"] = [record(s) for s in sorted(set(everything) - set(plan["files"]))]
    write_manifest(out, manifest)
    return 0


def verify(out, log=say):
    """Checks every copied file against the hash taken on the training machine."""
    files, bad = all_hashes(read_manifest(out)), []
    for local, digest in sorted(files.items()):
        path = os.path.join(out, local)
        if not os.path.exists(path) or sha256(path) != digest:
            bad.append(local)
    log("%d files checked, %d wrong or missing" % (len(files), len(bad)))
    for b in bad:
        log("  " + b)
    if bad:
        log("a fetch trusts the copies it made: move the wrong ones away, then fetch again")
    return 1 if bad or not files else 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--host", help="ssh host of the training machine")
    p.add_argument("--root", help="the folder there that holds the experiments")
    p.add_argument("--out", required=True, help="the copy's folder, outside any repository")
    p.add_argument("--idle-min", type=int, default=15, help="a run written to within this many minutes is still going (default 15)")
    p.add_argument("--free-gb", type=float, default=6, help="never leave less than this free (default 6)")
    p.add_argument("--dry-run", action="store_true", help="list and hash only")
    p.add_argument("--verify", action="store_true", help="only check the copy against its hashes; needs no --host")
    a = p.parse_args(argv)
    out = os.path.abspath(os.path.expanduser(a.out))
    try:
        if a.verify:
            return verify(out)
        if not a.host or not a.root:
            p.error("--host and --root are needed")
        return fetch(Windows(a.host, a.root), out, a.idle_min, a.free_gb, a.dry_run)
    except (FetchError, layout.LayoutError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
