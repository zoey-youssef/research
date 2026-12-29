"""`--stage pause`: whether the runs leave the card while Zoey uses the PC, and come back. The scheduler, the trainers and the card are the real ones; the game is the made-up one of `boss.toy`, so nothing of
the experiment is touched. It comes before every other step on the PC.

``made-up``: a made-up watcher's file goes through everything that can happen, with short times. ``live``: the PC's own watcher and the real times: somebody fills the screen and leaves it again."""

from __future__ import annotations

import os
import threading
import time

from gthrun import pcuse

from . import alone, control, progress, scheduler, settings, stage

IDLE_S = 12.0
"""The made-up watcher's five minutes."""
UNHEARD_S = (20.0, 26.0)
"""Its silences until somebody is told, and until the runs leave."""
LONG_S = 240.0
"""A start or a leaving that takes longer has failed."""
LIVE_S = 12 * 3600.0
"""How long the live check waits for somebody to fill the screen, and to be done with it: a whole match and what comes before and after."""
LEFT_S = 60.0
"""The runs must be off the card within this."""
BACK_S = 45.0
"""After the idle time the runs must go on within this: the watcher's round is 15 s, and a look comes every 5."""
SLOW_S = "0.05"
"""How long each step of the live check's game waits, so that it is light on the PC."""
OUT = "pause-%s.json"


def need(ok, what):
    if not ok:
        raise AssertionError(what)


class Watcher:
    """Writes the watcher's file every half second, as the real one does: beside it, then over it. ``says``: "busy", "idle", or None for nothing new."""

    def __init__(self, path, says):
        self.path, self.says, self.over = path, says, threading.Event()
        self.lock = threading.Lock()  # the test writes too: both use one file beside it
        self.write(says)
        self.thread = threading.Thread(target=self.go, daemon=True)
        self.thread.start()

    def write(self, says, age=0):
        with self.lock:
            self._write(says, age)

    def _write(self, says, age=0):
        text = "state=%s\nreason=%s\nupdated=made up\nepoch=%d\ninterval=1\n" % (says, "fullscreen: made-up" if says == "busy" else "none", time.time() - age)
        with open(self.path + ".new", "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        for _ in range(20):
            try:
                return os.replace(self.path + ".new", self.path)
            except PermissionError:  # Windows, while the scheduler reads it
                time.sleep(0.05)

    def go(self):
        while not self.over.wait(0.5):
            with self.lock:  # what it says may have changed while this waited
                if self.says:
                    self._write(self.says)

    def stop(self):
        self.over.set()
        self.thread.join()


BAD = ("old", "missing", "broken")


def spoil(w, bad):
    """Leaves a watcher's file as it must not be. The watcher itself is silent (``w.says`` is None)."""
    with w.lock:
        if bad == "old":
            w._write("busy", age=3600)
        elif bad == "missing":
            os.remove(w.path)
        else:
            with open(w.path, "w", encoding="utf-8") as f:
                f.write("state=busy\n")


class Seen:
    """What can be seen of the runs from outside: their files and processes."""

    def __init__(self, state, names):
        self.state, self.names = state, names

    def rows(self, name, file):
        path = os.path.join(self.state, "runs", name, file)
        return progress.read_jsonl(path) if os.path.exists(path) else []

    def alive(self):
        """The runs with a living trainer."""
        out = []
        for n in self.names:
            path = os.path.join(self.state, "runs", n, "trainer.json")
            t = progress.read_json(path) if os.path.exists(path) else None
            out += [n] if t and alone.alive(t["pid"], t["created"]) else []
        return out

    def why(self):
        return (control.paused(self.state) or {}).get("why")

    def off(self):
        """Paused with nothing on the card."""
        return self.why() is not None and control.is_free(self.state) and not self.alive()

    def pauses(self):
        path = os.path.join(self.state, control.LOG)
        return progress.read_jsonl(path) if os.path.exists(path) else []

    def until(self, what, ok, limit=LONG_S):
        """Waits for ``ok``: how long it took."""
        t0 = time.time()
        while not ok():
            need(time.time() - t0 < limit, "it took over %.0f s: %s" % (limit, what))
            time.sleep(0.05)
        return time.time() - t0

    def trains(self, limit=LONG_S):
        """Waits until every run has done two more iterations."""
        had = {n: len(self.rows(n, "curve.jsonl")) for n in self.names}
        return self.until("both runs train", lambda: all(len(self.rows(n, "curve.jsonl")) >= had[n] + 2 for n in self.names), limit)

    def holds(self, what, ok, seconds):
        end = time.time() + seconds
        while time.time() < end:
            need(ok(), what)
            time.sleep(0.05)


def made_up(seen, w, gpu):
    """Everything in turn; the watcher says busy when the scheduler starts. Returns what was measured."""
    found = {}
    seen.until("a start while the PC is used waits", lambda: seen.why() == pcuse.REASON and control.is_free(seen.state))
    seen.holds("a start while the PC is used went to the card", lambda: seen.off() and not any(seen.rows(n, "curve.jsonl") for n in seen.names), 3)
    w.says = "idle"
    seen.trains()
    found["card_gb_training"] = gpu()
    w.says = "busy"
    found["left_after_s"] = [seen.until("the runs leave the card", seen.off, LEFT_S)]
    found["card_gb_paused"] = gpu()
    need(seen.why() == pcuse.REASON, seen.why())
    # A short gap: the idle time counts anew after it.
    w.says = "idle"
    seen.holds("they went on in a short gap", seen.off, 0.4 * IDLE_S)
    w.says = "busy"
    seen.holds("they went on while the PC is used", seen.off, 3)
    w.says, since = "idle", time.time()
    seen.holds("the gap before counted", seen.off, 0.8 * IDLE_S)
    seen.until("they go on", lambda: seen.why() is None)
    found["on_after_s"] = [time.time() - since]
    need(IDLE_S - 2 <= found["on_after_s"][0] <= IDLE_S + 5, "they went on after %s s of idle, not %s" % (found["on_after_s"], IDLE_S))
    seen.trains()
    # A pause by hand while the PC is used stays, however long it is idle.
    w.says = "busy"
    found["left_after_s"].append(seen.until("the runs leave the card", seen.off))
    need(control.pause(seen.state) and seen.why() == control.USER, "a pause by hand didn't take over")
    w.says = "idle"
    seen.holds("the watcher ended a pause by hand", lambda: seen.why() == control.USER and seen.off(), 2 * IDLE_S)
    control.go_on(seen.state)
    seen.trains()
    # Old, missing and broken reports: no pause.
    n = len(seen.pauses())
    w.says = None
    for bad in BAD:
        spoil(w, bad)
        seen.holds("%s report paused the runs" % bad, lambda: seen.why() is None and len(seen.alive()) == len(seen.names), 6)  # past the watch's own 4 s
        w.says = "idle"  # a good report between them, so that a slow machine doesn't make one long silence of them
        seen.holds("a good report paused the runs", lambda: seen.why() is None, 2)
        w.says = None
    w.says = "idle"
    seen.trains()
    need(len(seen.pauses()) == n, "a bad report made a pause")
    # The watcher dies while the PC is used: the runs stay off, and somebody is told.
    w.says = "busy"
    seen.until("the runs leave the card", seen.off)
    w.says = None
    w.write("idle", age=3600)
    seen.holds("an old report ended the pause", seen.off, 1.5 * IDLE_S)
    path = os.path.join(seen.state, "alarms.jsonl")
    words = lambda: [r["text"] for r in (progress.read_jsonl(path) if os.path.exists(path) else []) if r["kind"] == "watcher"]  # noqa: E731
    told = words()
    need(len(told) == 1 and "somebody must look" in told[0], "messages about the watcher: %s" % told)
    w.says = "idle"
    seen.until("they go on", lambda: seen.why() is None)
    # Used again while they are still starting.
    seen.until("they start", lambda: len(seen.alive()) == len(seen.names))
    w.says = "busy"
    found["left_while_starting_s"] = seen.until("the runs leave the card while they start", seen.off, scheduler.LEAVE_S + LEFT_S)
    w.says = "idle"
    seen.trains()
    # No report for long: somebody is told while the runs train, then they leave, and they go on by themselves once it is back.
    found["left_unwatched_s"] = []
    for bad in BAD:
        had = len(words())
        w.says, since = None, time.time()
        spoil(w, bad)
        seen.until("%s: somebody is told" % bad, lambda had=had: len(words()) > had)
        need(seen.why() is None and len(seen.alive()) == len(seen.names), "%s: the runs left before their time" % bad)
        seen.until("%s: the runs leave the card" % bad, seen.off, UNHEARD_S[1] + LEFT_S)
        found["left_unwatched_s"].append(time.time() - since)
        need(seen.why() == control.BLIND and found["left_unwatched_s"][-1] >= UNHEARD_S[1] - 1, "%s: paused as %s after %.0f s" % (bad, seen.why(), found["left_unwatched_s"][-1]))
        seen.holds("%s: they went on without a report" % bad, seen.off, 1.2 * IDLE_S)
        need(len(words()) == had + 2 and "After" in words()[had] and "the runs are paused" in words()[-1], "%s: messages: %s" % (bad, words()[had:]))
        w.says, since = "idle", time.time()
        seen.holds("%s: they went on at the first report" % bad, seen.off, 0.8 * IDLE_S)
        seen.until("they go on", lambda: seen.why() is None)
        seen.trains()
    with open(os.path.join(seen.state, "log.txt"), encoding="utf-8") as f:
        need(f.read().count("Nothing changes for it") == 1 + 2 * len(BAD), "the bad reports weren't logged once each time")
    return found


def live(seen, gpu, say, path, idle_s):
    """Ends after the first pause for the PC's use that ended by itself."""
    say("the runs start on the card; if the PC is in use they wait")
    seen.until("both runs train", lambda: all(seen.rows(n, "curve.jsonl") for n in seen.names), LIVE_S)
    seen.trains(LIVE_S)
    found = {"card_gb_training": gpu()}
    say("both train: from now on, whoever fills the screen on the PC makes them leave")
    seen.until("a pause for the PC's use", lambda: seen.why() == pcuse.REASON, LIVE_S)
    say("the watcher said: %s" % control.paused(seen.state)["text"])
    found["left_after_s"] = [seen.until("the runs leave the card", seen.off, LEFT_S)]
    found["card_gb_paused"] = gpu()
    say("nothing of ours is on the card, %.0f s after the pause began; they go on after %.0f s without use" % (found["left_after_s"][0], idle_s))
    used = [time.time()]

    def back():
        """Whether they went on. However long the PC is used: only the time after it counts."""
        if pcuse.report(path)[0] != pcuse.IDLE:
            used[0] = time.time()
        need(time.time() - used[0] < idle_s + BACK_S, "idle for %.0f s, and they haven't gone on" % (idle_s + BACK_S))
        return seen.why() is None

    ends = lambda: [r for r in seen.pauses() if r["what"] == "go on"]  # noqa: E731
    had = len(ends())
    seen.until("they go on", back, LIVE_S)
    found["on_after_s"] = [time.time() - used[0]]
    seen.until("the record says that they go on", lambda: len(ends()) > had)  # its line is written after the pause's file is gone
    end = ends()[-1]
    need(end["why"] == pcuse.REASON and end["paused_s"] >= idle_s - 5, "they went on by another way, or too soon: %s" % end)
    found["paused_s"] = [end["paused_s"]]
    seen.trains(LIVE_S)  # the PC may be in use again by now
    say("both train again")
    return found


def run(d, watcher, beat, say=print, path=pcuse.STATUS, idle_s=pcuse.IDLE_S):
    """``d``: `context.Context`'s dict, with an unused state folder. ``path``, ``idle_s``: of the live check; the smoke has its own. Returns what was found; raises AssertionError."""
    names, box, real = settings.SCALES["smoke-pause"].names, {}, watcher == "live"
    os.makedirs(os.path.join(d["state"], "drops"))
    seen, w = Seen(d["state"], names), None if real else Watcher(os.path.join(d["state"], "watcher.txt"), "busy")
    pc = {"path": path, "idle_s": idle_s} if real else {"path": w.path, "idle_s": IDLE_S, "every_s": 0.2, "quiet_s": 4.0, "lost_s": 0.8 * IDLE_S, "unheard": UNHEARD_S}
    gpu = scheduler.gpu_used_gb if d["device"] == "cuda" else lambda: None

    def go():
        try:
            box["found"] = live(seen, gpu, say, path, idle_s) if real else made_up(seen, w, gpu)
        except BaseException as e:  # noqa: BLE001: raised again below
            box["error"] = e
        finally:  # the runs have no end: they are stopped as the Mac's word stops a pair
            progress.write_json(os.path.join(d["state"], "drops", "four.json"), {"arm": "four", "stop": True, "mark": "end", "why": "the check of the pause is over"})
            if w:
                w.says = "idle"
            control.go_on(d["state"])

    os.environ["BOSS_TOY_SLOW_S"] = SLOW_S if real else "0"
    t = threading.Thread(target=go, daemon=True)
    t.start()
    try:
        s, outcome, _, why, _ = stage.schedule({**d, "scale": "smoke-pause", "pc": pc}, beat, free_fn=lambda _: 500.0)
        t.join(LONG_S)
    finally:
        os.environ.pop("BOSS_TOY_SLOW_S")
        if w:
            w.stop()
    if "error" in box:
        raise box["error"]
    need(outcome == scheduler.DONE and "found" in box, "it ended %s (%s)" % (outcome, why))
    for n in names:
        its, back = [r["iteration"] for r in seen.rows(n, "curve.jsonl")], seen.rows(n, "resumes.jsonl")
        need(its == list(range(1, len(its) + 1)), "%s: a gap or a repeat: %s" % (n, its))
        need(back and all(r["exact"] and r["lost"] == 0 for r in back) and not seen.rows(n, "deaths.jsonl") and not s.halted(n), "%s: how it went on: %s" % (n, back))
        box["found"].setdefault("restarts", {})[n] = len(back)
    return {"passed": True, "watcher": watcher, "device": d["device"], **box["found"]}
