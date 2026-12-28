#!/usr/bin/env python3
"""What runs on the Mac while TheaterPC trains (plan.md, "Order, pausing and faults"), from 2026-12-28-second-game: `chain.py <config.json> <command>`. Standard library only, Python 3.9.

- `start` / `stop`: adds or removes the two watches on the Mac's watch job (watch.py), and starts or ends the `caffeinate` that keeps the Mac from sleeping by itself (a closed lid or an
  empty battery still stops it). No other background job, and no open session is needed.
- `tick`: what the first watch runs every 3 minutes. It looks at every link, sends an alarm for each that has gone quiet, and starts what is due as processes of their own:
  `copy` every 10 min, `along` when a snapshot whose games are due is here and not played, or its last start was cut off (a note may be missing), `publish` every hour. The last two only when the config has them. It always exits 1, so its watch never ends.
- `stale`: the second watch. Exits 0, which sends its message, when `tick` itself hasn't come to its end for 20 min.
- `copy`: takes the word to the PC that the plan's mark has stopped the runs (`boss.shared`'s drops), brings the logs and the new snapshots, a snapshot's note last, and builds the page's data if there is a page.
- `along`: runs the config's command, which plays the pair's test games.
- `alone`: builds the page's fixed data of the stored agents, which learned a game from nothing, once, from the config's "alone": {game: {"feeds": [an agent's feed.jsonl], "tests": [their test games' summaries], and, if the power-ups were counted anew since, "corrections": gunhed-color's analysis/powerups.json}}.
- `publish`: starts a short Claude session that publishes the files that are ready and ends. It calls `published <version>` or `failed <why>`, which note the time.

One chain follows one group of agents ("held"), and writes the page's data-<group>.json.

The config, outside the repo: {"pair": "held", "dir": this chain's own folder, "host", "remote": the run's state folder on it, "job": the launcher's job id (a newer training job is found by itself), "leave": [runs that stay stopped: no reminders], "launch": [argv of launch.py's status], "watch": watch.py's path,
"version": the page's when the chain starts, "notify", "along": [argv] or null, "games": the Mac's games folder, "slug": the page's or null, "scale": "full-4" or "full-2", "awake": [argv], only for the test}. An alarm is a watch of its own that is done at once: its text is the message."""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
sys.dont_write_bytecode = True

from boss import control, progress, reading, settings, start  # noqa: E402

MIN = 60.0
COPY_EVERY, PUBLISH_EVERY, TRY_AGAIN = 10 * MIN, 60 * MIN, 30 * MIN
NO_DATA, NO_PAGE, NO_TICK = 45 * MIN, 150 * MIN, 20 * MIN
LATE, MEASURING = 120 * MIN, 100 * MIN
"""A snapshot may be 2 h behind its frame, and its games 2 h behind the time they need."""
REMIND = 12 * 60 * MIN
"""An alarm that lasts is sent again."""
STOOD = 30 * MIN
"""Sooner for a run that has stopped for good, and for a job that ended before every run was at its end: the card stands idle, and nothing brings them back by itself. Also the time before the first one,
since the PC has said it at once."""
WAY_BACK = (
    "The way back, once the cause is gone: delete runs/<run>/halted.json in the state folder on the PC. While the job runs that is enough: the run gets the next free place, which can take hours. "
    "When the job has ended, start it again with --resume. Until the run's next checkpoint, one more death stops it again. If it is meant to stay stopped: put it into \"leave\" in the chain's config, and this ends."
)
DROP_LATE = 45 * MIN
STANDS, FORGOTTEN = 60 * MIN, 24 * 60 * MIN
"""The PC says at once when a fault pauses the runs or stops one; still so after an hour, it is an alarm that lasts. A pause that someone asked for is one after a day."""
USED = "pc-in-use"
"""`gthrun.pcuse.REASON`: check_chain compares them."""
TOLD_MOST = 10
RANDOM_OVER, RANDOM_LOW, RANDOM_GONE, ACTION_MOST, BACK_BY = 2_000_000, 0.92, 0.76, 0.5, 0.05
"""The two limits of the earlier runs, 1.2 and 1.0, brought to 9 choices from 18: pure chance is 2.20 here and was 2.89 there. Randomness, as means over so many frames: the entropy of move and shot under the second is an early word; under the third, or one action in more than half of the decisions, it counts as the
plan's "collapse of randomness". An alarm that is on is over only once the value is back by so much: near a limit it would come and go with every copy."""
LEAST_GB = 4.5
SESSION, SESSION_MOST = "gunhed-auto-fire-page-%s", 15 * MIN
SHARED = ("status.json", "alarms.jsonl", "pauses.jsonl", "course.json", "course.jsonl", "probe.npy")
TRAINS = r"\d{8}T\d{6}Z-gunhed-auto-fire-%s-train-"
"""The launcher's ids of a pair's training jobs (`re.match`)."""
GOING = ("queued", "running", "incoming")
"""The launcher's words for a job that hasn't ended."""
OF_RUN = ("feed.jsonl", "resumes.jsonl", "deaths.jsonl", "halted.json")
TASK = "research-exp-gunhed-auto-fire"


def read(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, ValueError):
        return default


def rows(path):
    out = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except ValueError:  # the last line, copied while it was written
                    break
    return out


def write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, separators=(",", ":"))
    os.replace(tmp, path)


def tail(path, size=20000):
    """The last lines of a log that may not be there."""
    try:
        with open(path, "rb") as f:
            f.seek(max(0, os.path.getsize(path) - size))
            return f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return []


class Chain:
    def __init__(self, path):
        self.config, self.c = os.path.abspath(path), read(path)
        if self.c is None:
            raise SystemExit("no config at %s" % path)
        self.scale = settings.SCALES[self.c["scale"]]
        self.runs, self.pair = self.scale.names, self.c["pair"]
        self.game, self.session, self.task = start.PAIRS[self.pair].learns, SESSION % self.pair, "%s-%s" % (TASK, self.pair)
        self.now, self.page = time.time, "data-%s.json" % self.pair

    def at(self, *p):
        return os.path.join(self.c["dir"], *p)

    def log(self, text):
        os.makedirs(self.at(), exist_ok=True)
        with open(self.at("chain.log"), "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), text))

    # Processes of their own: the watch job gives a watch 60 s and waits for its output.

    def spawn(self, name):
        self.begun(name, os.getpid())  # until the job says so itself: if it never does, it counts as failed
        with open(self.at(name + ".log"), "ab") as out:
            p = subprocess.Popen([sys.executable, os.path.abspath(__file__), self.config, "run", name], stdin=subprocess.DEVNULL, stdout=out, stderr=out, start_new_session=True, cwd=self.c["dir"])
        self.log("%s started (process %d)" % (name, p.pid))

    def begun(self, name, pid):
        """A job that goes on after a failure still carries its last end's code, so its alarm isn't over yet."""
        was, rec = read(self.at("jobs", name + ".json"), {}), {"pid": pid, "born": born(pid), "started": self.now(), "ended": None}
        write(self.at("jobs", name + ".json"), {**rec, "code": was.get("code")})
        return rec

    def run(self, name):
        """What `spawn` starts: the job, and how it ended."""
        rec, code = self.begun(name, os.getpid()), 1
        try:
            code = {"copy": self.copy, "along": self.along, "publish": self.publish}[name]() or 0
        except Exception as e:  # noqa: BLE001  noted, and seen by the alarms
            self.log("%s failed: %s: %s" % (name, type(e).__name__, str(e)[:300]))
            raise
        finally:
            write(self.at("jobs", name + ".json"), {**rec, "ended": self.now(), "code": code})
        return code

    def job(self, name):
        """{"started", "ended", "code", "alive", "failed": whether its last end was one, or it was cut off} of the job's last start, or None."""
        got = read(self.at("jobs", name + ".json"))
        if got:
            got["alive"] = got["ended"] is None and got["born"] is not None and born(got["pid"]) == got["born"]
            got["failed"] = got["code"] not in (0, None) or got["ended"] is None and not got["alive"]
        return got

    # Copying.

    def fetch(self, names, into="trained"):
        """Copies files of the run's state folder to ``into``: the names that came. A file that isn't there yet is no error; no answer is."""
        for n in names:
            if n.startswith("/") or ".." in n or not all(ch.isalnum() or ch in "-_./" for ch in n):
                raise ValueError("an odd name: %r" % n)
        p = subprocess.run([*self.c.get("ssh", ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20"]), self.c["host"], "tar", "-C", self.c["remote"], "-cf", "-", *names], capture_output=True, timeout=600)
        came = []
        try:
            with tarfile.open(fileobj=io.BytesIO(p.stdout)) as t:
                for m in t:
                    if m.isfile() and m.name in names:
                        path = self.at(into, *m.name.split("/"))
                        os.makedirs(os.path.dirname(path), exist_ok=True)
                        with open(path + ".part", "wb") as f:
                            shutil.copyfileobj(t.extractfile(m), f)
                        os.replace(path + ".part", path)
                        came.append(m.name)
        except tarfile.ReadError:
            if not came:
                raise RuntimeError("no answer from %s (exit %s): %s" % (self.c["host"], p.returncode, p.stderr.decode("utf-8", "replace").strip()[-200:])) from None
        return came

    def same(self, name):
        """Whether a copied file is the PC's, by its SHA-256 there. No answer counts as no."""
        p = subprocess.run([*self.c.get("ssh", ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20"]), self.c["host"], "certutil", "-hashfile", self.c["remote"] + "/" + name, "SHA256"], capture_output=True, text=True, timeout=120)
        there = next((x for x in (line.replace(" ", "").strip().lower() for line in p.stdout.splitlines()) if re.fullmatch("[0-9a-f]{64}", x)), None)
        with open(self.at("trained", *name.split("/")), "rb") as f:
            here = hashlib.sha256(f.read()).hexdigest()
        if there != here:
            self.log("%s isn't taken: its SHA-256 is %s here and %s on the PC" % (name, here[:12], there and there[:12]))
        return there == here

    def drops(self):
        """{arm: the file's bytes} of the arms that the test games' reading has stopped."""
        folder, out = os.path.join(self.c["games"], self.game, "drops"), {}
        for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            if f.endswith(".json") and f[:-5] in {a for a, _ in self.scale.runs}:
                with open(os.path.join(folder, f), "rb") as g:
                    out[f[:-5]] = g.read()
        return out

    def known(self, arm):
        """Whether the PC has the word: what came back from there is what is here."""
        path = self.at("trained", "drops", arm + ".json")
        if not os.path.exists(path):
            return False
        with open(path, "rb") as f:
            return f.read() == self.drops()[arm]

    def tell_pc(self):
        """Puts each stopped arm's file into the run's state folder on the PC, where the scheduler looks for it, and brings it back to see that it is there. It adds these files and nothing else."""
        news = {arm: data for arm, data in self.drops().items() if not self.known(arm)}
        if not news:
            return
        out = io.BytesIO()
        with tarfile.open(fileobj=out, mode="w") as t:
            for arm, data in news.items():
                m = tarfile.TarInfo("drops/%s.json" % arm)
                m.size, m.mtime = len(data), int(self.now())
                t.addfile(m, io.BytesIO(data))
        p = subprocess.run([*self.c.get("ssh", ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20"]), self.c["host"], "tar", "-C", self.c["remote"], "-xf", "-"], input=out.getvalue(), capture_output=True, timeout=120)
        self.fetch(["drops/%s.json" % arm for arm in news])
        for arm in news:
            self.log("the PC %s that %s is stopped" % ("knows" if self.known(arm) else "doesn't know (exit %s)" % p.returncode, arm))

    def copy(self):
        try:
            self.tell_pc()
        except (OSError, RuntimeError, subprocess.SubprocessError) as e:  # tried again at the next copy; the alarm says when it lasts
            self.log("the word for the PC didn't get there: %s: %s" % (type(e).__name__, str(e)[:200]))
        self.fetch(["status.json"], "first")  # looked at before anything is taken: both games' files fit each other
        first = read(self.at("first", "status.json"), {})
        write(self.at("swapped.json"), {"found": first.get("pair")} if first and first.get("pair") != self.pair else None)
        if read(self.at("swapped.json")):
            raise RuntimeError("the folder on the PC is of pair %s, not %s: nothing is copied" % (first.get("pair"), self.pair))
        came = self.fetch([*SHARED, *("runs/%s/%s" % (r, f) for r in self.runs for f in OF_RUN)])
        if "status.json" not in came:
            raise RuntimeError("no status.json came")
        got = 0
        for r in self.runs:
            want = ["runs/%s/snapshots/%s.json" % (r, m) for m in self.passed(r) if self.sidecar(r, m) is None]
            if not want:
                continue
            try:
                there = self.fetch(want, "notes")  # not beside the snapshots: a note there says that its snapshot is whole
            except RuntimeError:  # none of them is there yet: the alarm for late snapshots watches that
                there = []
            for name in there:
                note = self.at("notes", *name.split("/"))
                pt = "runs/%s/snapshots/%s" % (r, read(note)["file"])
                if self.fetch([pt]) == [pt] and self.same(pt):
                    os.replace(note, self.at("trained", *name.split("/")))
                    got += 1
        try:
            jobs = json.loads(subprocess.run(self.c["launch"], capture_output=True, text=True, timeout=100, check=True).stdout)
            jobs = jobs if isinstance(jobs, list) else jobs["jobs"]
            mine = max([self.c["job"] or "", *(j["id"] for j in jobs if re.match(TRAINS % self.pair, j["id"]))])  # ids begin with the time: the newest, so a restart with --resume is followed
            job = next((j["status"] for j in jobs if j["id"] == mine), "not listed")
            if job not in GOING:
                self.fetch(["status.json"])  # again: the one above may be from before the job's end
            write(self.at("job.json"), {"t": self.now(), "id": mine, "status": job})
        except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as e:
            self.log("the launcher didn't answer: %s" % type(e).__name__)
        write(self.at("copied.json"), {"t": self.now(), "snapshots": got})
        if self.c.get("slug"):
            try:
                self.data()
                write(self.at("page-fails.json"), None)
            except Exception as e:  # noqa: BLE001  the copy counts, and `wrong` says it
                self.log("the page's data: %s: %s" % (type(e).__name__, str(e)[:300]))
                write(self.at("page-fails.json"), {"since": (read(self.at("page-fails.json")) or {"since": self.now()})["since"], "what": type(e).__name__})

    def status(self):
        return read(self.at("trained", "status.json"), {})

    def passed(self, run):
        """The names of the marks that the run has passed, as the last copied status says."""
        return [settings.mark_name(m) for m in self.scale.marks(0, self.frames(run))]

    def frames(self, run):
        return next((r["frames"] for r in self.status().get("runs", []) if r["run"] == run), None) or 0

    def tested(self, run):
        """Those of them whose test games are due."""
        return self.scale.tested(run, self.frames(run))

    def sidecar(self, run, mark):
        side = read(self.at("trained", "runs", run, "snapshots", mark + ".json"))
        return side if side and os.path.exists(self.at("trained", "runs", run, "snapshots", side["file"])) else None

    # Measuring.

    def here(self):
        """{"<run>-<mark>": when its snapshot came} of the snapshots here whose games are due."""
        note = lambda r, m: self.at("trained", "runs", r, "snapshots", m + ".json")  # noqa: E731
        return {"%s-%s" % (r, m): os.path.getmtime(note(r, m)) for r in self.runs for m in self.tested(r) if self.sidecar(r, m)}

    def measured(self):
        """The snapshots whose test games are there."""
        folder = os.path.join(self.c["games"], self.game, "measured")
        return {f[:-5] for f in os.listdir(folder) if f.endswith(".json")} if os.path.isdir(folder) else set()

    def along(self):
        return subprocess.run(self.c["along"], stdin=subprocess.DEVNULL).returncode

    # The page's data.

    def data(self):
        """``page/data-<pair>.json``: all that the page reads of this pair. No machine's names, folders or messages in it, and no video: those are for Zoey's chat only."""
        from page_data import build

        os.makedirs(self.at("page"), exist_ok=True)
        write(self.at("page", self.page), build(self))

    def alone(self):
        """``page/alone.json``: the same numbers of the stored agents of both games. They don't change: it is published once, with the page itself."""
        from page_data import alone

        os.makedirs(self.at("page"), exist_ok=True)
        write(self.at("page", "alone.json"), alone(self.c["alone"]))

    def publishes(self):
        """[(when, True or False, the version or what went wrong)] of the short sessions' notes."""
        return [(r["t"], r["ok"], r["what"]) for r in rows(self.at("published.jsonl"))]

    def note(self, ok, what):
        with open(self.at("published.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"t": self.now(), "ok": ok, "what": what[:300]}) + "\n")

    def published(self, version):
        """The session's own word, checked only for its form and for being new: the live page can be read by a Claude session alone (plan.md, "The page")."""
        last = [w for _, ok, w in self.publishes() if ok][-1:] or [self.c["version"]]
        form = re.fullmatch(r"\d+-[0-9a-f]+", version) is not None
        good = form and version != last[0]
        self.note(good, version if good else "the session gave no new version: " + version)
        # An unchanged page keeps its version. That is no fault of the session's, but not noted as an update either: whether the page stands still is for the alarm to say.
        print("Noted. You are done: end now." if good else "Noted: the page still has the version it had, so nothing changed. You are done: end now." if form else "This is no version: %r. Run the command once more with the version alone, such as %s." % (version, last[0]))
        return 0 if form else 1

    def sessions(self):
        out = subprocess.run([self.c.get("claude", "claude"), "agents", "--json"], capture_output=True, text=True, timeout=60, check=True).stdout
        return [s for s in json.loads(out or "[]") if s.get("name") == self.session]

    def publish(self):
        """Never two at once: a session that still works and is young is left alone; one that ended, or hangs, is removed. They are this chain's own, by name."""
        claude = self.c.get("claude", "claude")
        for s in self.sessions():
            if s.get("status") == "busy" and self.now() - s.get("startedAt", 0) / 1000 < SESSION_MOST:
                self.log("the last publishing still works")
                return 0
            for verb in ("stop", "rm"):
                subprocess.run([claude, verb, s["id"]], capture_output=True, timeout=60)
        good = [w for _, ok, w in self.publishes() if ok]
        version, files = good[-1] if good else self.c["version"], [self.page]
        me = "python3 %s %s" % (os.path.abspath(__file__), self.config)
        text = (
            "Publish files that are already built, and nothing else. Read no numbers from them and change no file. "
            "1. Load the tool with ToolSearch: select:mcp__claude-artifacts__publish_files,mcp__claude-artifacts__get_artifact. "
            "2. Call publish_files with slug %s, base_version %s, mode patch, and these files: %s. Don't send index.html, a title or an icon. "
            "3. If it worked, run: %s published <the new version>. "
            "4. On a conflict, take the live version from get_artifact and try once more. If it still fails, run: %s failed '<the error in one line, without quotes>'. Then end. Ask nothing and message nobody, also when a command fails: nobody reads it."
            % (self.c["slug"], version, json.dumps([{"as": f, "path": self.at("page", f)} for f in files]), me, me))
        p = subprocess.run([claude, "--agent", "helper", "--model", "haiku", "--permission-mode", "auto", "-n", self.session, "--bg", text], capture_output=True, text=True, timeout=120, cwd=self.c["dir"])
        if p.returncode:
            self.note(False, "the session didn't start: " + (p.stderr or p.stdout).strip()[-200:])
        return p.returncode

    # Alarms.

    def wrong(self):
        """{key: text} of what is wrong now."""
        now, out, status = self.now(), {}, self.status()
        began, copied = read(self.at("started.json"), {"t": now})["t"], read(self.at("copied.json"))
        over, paused = status.get("stage") == "done", status.get("paused")
        ago = lambda t: "%.0f min" % ((now - t) / MIN) if now - t < 180 * MIN else "%.1f h" % ((now - t) / 60 / MIN)  # noqa: E731
        since = max([began] + [p["t"] for p in rows(self.at("trained", "pauses.jsonl"))[-1:]])
        # Only two train at a time. One that has just got its turn is given time from when it was first seen with it; when none trains, all count together.
        turn = lambda r: self.first_seen("turn-%s-%d" % (r["run"], (r["frames"] or 0) // self.scale.check))  # noqa: E731
        quiet = {r["run"]: max(r["t"] or 0, since, turn(r)) for r in status.get("runs", []) if r["running"]} or {"any run": max([since] + [r["t"] or 0 for r in status.get("runs", [])])}
        quiet = {r: t for r, t in quiet.items() if now - t > NO_DATA}
        if not over and not paused and quiet:
            answer = "the PC last answered %s ago" % ago(copied["t"]) if copied else "nothing was ever copied"
            out["no-data"] = "No new training data of %s for %s; %s; the job there is %s." % (" and ".join(sorted(quiet)), ago(min(quiet.values())), answer, (read(self.at("job.json")) or {}).get("status", "unknown"))
        elif not over and now - (copied["t"] if copied else began) > NO_DATA:
            out["no-copy"] = "The Mac hasn't been able to copy from the PC for %s%s." % (ago(copied["t"] if copied else began), ", while the runs are paused" if paused else "")
        if not over and paused:
            stood, asked, used = now - paused["t"], paused["why"] == "user", paused["why"] == USED
            if paused["why"] == control.BLIND:
                if stood > STANDS:
                    out["paused"] = "The runs have been paused for %s: %s. They go on by themselves once it reports again." % (ago(paused["t"]), paused["text"])
            elif stood > (FORGOTTEN if asked or used else STANDS):
                out["paused"] = "The runs have been paused for %s%s." % (ago(paused["t"]), ", as someone asked" if asked else ", as the PC is in use (%s). They go on by themselves after it" % paused["text"] if used else " by a fault (%s): %s. They don't go on by themselves" % (paused["why"], paused["text"]))
        for r in status.get("runs", []) if not over else []:
            if r["running"]:
                feed = rows(self.at("trained", "runs", r["run"], "feed.jsonl"))
                out.update(self.randomness(r["run"], self.game, feed))
                if self.game == "gunhed":
                    out.update(self.hiding(r["run"], feed))
        # The scheduler's "done", exit 0, also counts the runs that it has given up.
        job, short = read(self.at("job.json")), [r for r in status.get("runs", []) if not r["done"] and not (r["halted"] and r["run"] in self.c.get("leave", []))]
        halted = [r for r in short if r["halted"]]  # one that was then told to stop where it is, is at its end
        if (over or job and job["status"] not in GOING) and (short or not status.get("runs")):
            state = lambda r: "%s at %.1fM frames%s" % (r["run"], (r["frames"] or 0) / 1e6, " (stopped: %s)" % r["halted"]["text"] if r["halted"] else "")  # noqa: E731
            out["job"] = "The job on the PC has ended (%s), and the training isn't over: %s. It won't start again by itself.%s" % (job["status"] if job else "unknown", "; ".join(map(state, short)) or "no run has begun", " " + WAY_BACK if halted else " Start it again with --resume.")
        else:
            for r in halted:
                if now - r["halted"]["t"] > STOOD:
                    out["halted-" + r["run"]] = "%s has stood still for %s: %s. It doesn't go on by itself. %s" % (r["run"], ago(r["halted"]["t"]), r["halted"]["text"], WAY_BACK)
        good = [t for t, ok, _ in self.publishes() if ok]
        if self.c.get("slug") and now - max(good + [began]) > NO_PAGE:
            tries = self.publishes()
            out["no-page"] = "The page hasn't been updated for %s. The last try: %s." % (ago(max(good + [began])), tries[-1][2] if tries and not tries[-1][1] else "no note from its session")
        here, done = self.here(), self.measured()
        for run in self.runs:
            for mark in self.passed(run):
                if self.sidecar(run, mark) is None:
                    behind = self.first_seen("expected-%s-%s" % (run, mark))
                    if now - behind > LATE:
                        out["snapshot-%s-%s" % (run, mark)] = "The snapshot of %s at %s frames should have been here %s ago." % (run, mark, ago(behind))
        allowed = LATE
        for t, n in sorted((t, n) for n, t in here.items() if n not in done) if self.c.get("along") else []:  # they are played one after another
            allowed += MEASURING
            if now - t > allowed:
                out["games-" + n] = "The test games of %s aren't finished, %s after its snapshot came." % (n, ago(t))
        for arm in self.drops():
            if not self.known(arm):
                since = self.first_seen("drop-" + arm)
                if now - since > DROP_LATE:
                    out["drop-" + arm] = "%s is stopped by the plan's mark, and the PC hasn't been told for %s: it trains on. See chain.log in the chain's folder." % (arm, ago(since))
        a = self.job("along")
        if a and a["failed"]:
            why = [x for x in tail(self.at("along.log")) if "waits:" in x or "stopped" in x or "no test games" in x][-1:]
            out["along"] = "The test games on the Mac stopped (exit code %s); it is tried again every half hour.%s Its log: along.log in the chain's folder." % (a["code"], "".join(" It says: %s." % x.strip()[:400] for x in why))
        fails = read(self.at("page-fails.json"))
        if self.c.get("slug") and fails:
            out["page-data"] = "Building the page's numbers has failed for %s (%s): it stands still. Copying, test games and the other alarms go on. See chain.log in the chain's folder." % (ago(fails["since"]), fails["what"])
        swapped = read(self.at("swapped.json"))
        if swapped:
            out["swapped"] = "The folder on the PC that this chain copies is of pair %s, not %s: nothing is copied. Set the right folder in the chain's config (setjob.py)." % (swapped["found"], self.pair)
        free = self.free()
        if free < LEAST_GB:
            out["mac-disk"] = "The Mac has only %.1f GB free: nothing new is copied or played." % free
        return out

    def hiding(self, run, feed):
        """{key: text} when a run spends too much of its play of Gunhed, whose rows ``feed`` is, at a mini-boss. Only a message: nothing stops for it."""
        key, share = "hides-" + run, reading.share_at_mini(feed)
        if share is None or share <= reading.SHARE - (BACK_BY if key in read(self.at("raised.json"), {}) else 0):
            return {}
        return {key: "%s may be hiding: over its last 2M frames of Gunhed it spent %.0f%% of its play at a mini-boss (limit: a third). The run goes on; the plan leaves it to Zoey what to do." % (run, 100 * share)}

    def randomness(self, run, game, feed):
        """{key: text} when a run's policy settles too early in a game, whose rows ``feed`` is. Only a message: nothing stops for it."""
        last = [r for r in feed if r["frames"] > feed[-1]["frames"] - RANDOM_OVER]
        if not last or feed[-1]["frames"] < RANDOM_OVER:
            return {}
        mean = lambda k: sum(r[k] * r["of"] for r in last) / sum(r["of"] for r in last)  # noqa: E731
        entropy, bomb, action, on = mean("entropy_move_shot"), mean("entropy_bomb"), mean("commonest_action"), read(self.at("raised.json"), {})
        low, gone = "random-low-%s-%s" % (run, game), "random-gone-%s-%s" % (run, game)
        run = "%s in %s" % (run, game.capitalize())
        under = lambda key, limit: entropy < limit + (BACK_BY if key in on else 0)  # noqa: E731
        values = "Over its last 2M frames, up to %.1fM, the entropy of the move was %.2f (2.20 is pure chance), bomb or not %.2f, and the commonest action took %.0f%% of the decisions." % (feed[-1]["frames"] / 1e6, entropy, bomb, 100 * action)
        if under(gone, RANDOM_GONE) or action > ACTION_MOST - (BACK_BY if gone in on else 0):
            return {gone: "The randomness of %s has collapsed (limits: %.2f, or one action over %.0f%%). %s The run goes on; the plan leaves it to Zoey what to do." % (run, RANDOM_GONE, 100 * ACTION_MOST, values)}
        if under(low, RANDOM_LOW):
            return {low: "Early word: the randomness of %s is low (under %.2f; it counts as collapsed under %.2f). %s" % (run, RANDOM_LOW, RANDOM_GONE, values)}
        return {}

    def free(self):
        return shutil.disk_usage(self.c["dir"]).free / 1e9

    def first_seen(self, key):
        seen = read(self.at("seen.json"), {})
        if key not in seen:
            seen[key] = self.now()
            write(self.at("seen.json"), seen)
        return seen[key]

    def alarms(self):
        """Sends what is newly wrong, or wrong for another `REMIND` (`STOOD` for a run or a job that has stopped), and every alarm that the PC has written since the last look."""
        raised, wrong = read(self.at("raised.json"), {}), self.wrong()
        for key, text in wrong.items():
            if self.now() - raised.get(key, 0) > (STOOD if key == "job" or key.startswith("halted-") else REMIND) and self.send(key, text):
                raised[key] = self.now()
        for key in [k for k in raised if k not in wrong]:
            self.log("over: %s" % key)
            del raised[key]
        write(self.at("raised.json"), raised)
        theirs, told = rows(self.at("trained", "alarms.jsonl")), read(self.at("told.json"), 0)
        new = theirs[told:]
        more = ["%d earlier ones are left out here: trained/alarms.jsonl in the chain's folder has them all" % (len(new) - TOLD_MOST)] if len(new) > TOLD_MOST else []
        if new and self.send("pc", "\n".join(more + ["%s: %s" % (time.strftime("%H:%M", time.localtime(a["t"])), a["text"]) for a in new[-TOLD_MOST:]])):
            write(self.at("told.json"), len(theirs))

        for game in (self.game,):
            played, said = rows(os.path.join(self.c["games"], game, "told.jsonl")), read(self.at("said.json"), {})
            if played[said.get(game, 0):] and self.send("games-" + game, "\n".join(a["text"] for a in played[said.get(game, 0):])):
                write(self.at("said.json"), {**said, game: len(played)})

    def send(self, key, text):
        """An alarm as a watch that is done at the next pass. False when it couldn't be added: the next tick tries again."""
        name = "%s-alarm-%s-%d" % (self.task, key.lower(), self.now())
        path = self.at("alarms", name + ".txt")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        p = subprocess.run([*self.watcher(), "add", name, "--notify", self.c.get("notify", "main"), "--note", "An alarm of the automatic-fire training (%s). Its text is the result." % self.task, "cmd", "cat '%s'" % path], capture_output=True, text=True, timeout=30)
        self.log("alarm %s: %s%s" % (key, text.replace("\n", " | "), "" if p.returncode == 0 else " (NOT SENT: %s)" % (p.stderr or p.stdout).strip()[-200:]))
        return p.returncode == 0

    # What the watches run.

    def due(self, name, every, retry=None):
        """Whether a job should start: none is alive, and its last start is so long ago; after a failure ``retry`` counts instead."""
        j = self.job(name)
        return j is None or not j["alive"] and self.now() - j["started"] >= (retry if retry is not None and j["failed"] else every)

    def awake(self):
        """Keeps the Mac from sleeping by itself, by a process of the chain's own; one that is gone, as after a restart, is started again."""
        if self.keeper() is None:
            p = subprocess.Popen(self.c.get("awake", ["caffeinate", "-i"]), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            write(self.at("awake.json"), {"pid": p.pid, "born": born(p.pid)})
            self.log("keeping the Mac awake (process %d)" % p.pid)

    def keeper(self):
        was = read(self.at("awake.json"))
        return was["pid"] if was and was["born"] is not None and born(was["pid"]) == was["born"] else None

    def tick(self):
        self.awake()
        self.alarms()
        if self.free() >= LEAST_GB:
            if self.due("copy", COPY_EVERY):
                self.spawn("copy")
            if self.c.get("along") and (set(self.here()) - self.measured() or (self.job("along") or {}).get("failed")) and self.due("along", 0, TRY_AGAIN):
                self.spawn("along")
        if self.c.get("slug") and os.path.exists(self.at("page", self.page)) and not read(self.at("page-fails.json")) and self.due("publish", PUBLISH_EVERY):
            self.spawn("publish")
        write(self.at("tick.json"), {"t": self.now()})
        return 1

    def stale(self):
        t = max(read(self.at(f), {"t": 0})["t"] for f in ("tick.json", "started.json"))
        if self.now() - t <= NO_TICK:
            return 1
        print("The automatic-fire training's chain on the Mac hasn't come to its end for %.0f min: nothing is copied, played or watched. See chain.log in its folder, then add the watch again (chain.py start)." % ((self.now() - t) / MIN))
        return 0

    def watcher(self):
        return [sys.executable, self.c["watch"], *(["-f", self.c["watch_file"]] if "watch_file" in self.c else [])]

    def watches(self):
        me = "%s '%s' '%s'" % (sys.executable, os.path.abspath(__file__), self.config)
        return {self.task + "-chain": me + " tick 2>>'%s'; exit 1" % self.at("tick.log"), self.task + "-chain-stale": me + " stale"}

    def start(self):
        for name in ("published.jsonl",):
            open(self.at(name), "a").close()
        write(self.at("started.json"), {"t": self.now()})
        self.awake()
        for name, command in self.watches().items():
            subprocess.run([*self.watcher(), "remove", name], capture_output=True)
            subprocess.run([*self.watcher(), "add", name, "--notify", self.c.get("notify", "main"), "--note", "The automatic-fire training's chain on the Mac (%s)" % self.task, "cmd", command], check=True)
        return 0

    def stop(self):
        for name in self.watches():
            subprocess.run([*self.watcher(), "remove", name], check=True)
        pid = self.keeper()
        if pid is not None:
            os.kill(pid, signal.SIGTERM)
        return 0


def born(pid):
    """When a process began, as `ps` says: a pid that is used again has another."""
    return subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True).stdout.strip() or None


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    chain, what, rest = Chain(argv[0]), argv[1], argv[2:]
    if what == "run":
        return chain.run(rest[0])
    if what in ("published", "failed"):
        if not rest:
            raise SystemExit("%s needs the %s" % (what, "version" if what == "published" else "error"))
        if what == "published":
            return chain.published(" ".join(rest))
        chain.note(False, " ".join(rest))
        print("Noted. You are done: end now.")
        return 0
    if what not in ("start", "stop", "tick", "stale", "copy", "along", "publish", "data", "alone"):
        raise SystemExit("not a command: %s" % what)
    return getattr(chain, what)() or 0


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    sys.exit(main(sys.argv[1:]))
