"""The test games on TheaterPC, by the committed code (`boss.games`), outside src/: only how many play at once differs, and that they make room for a user.

    games_on_pc.py <arguments.json> <out folder> play | set | trial

- `play`: the plan's sets, as `run.sh --stage games`: ``trained``'s networks, every finished game kept, so a start goes on where the last one stopped.
- `set`: the 100 games of one stored network (``one``: {"run", "mark", "of": its state folder, "game"}), for the comparison with the same games from the Mac (compare_games.py).
- `trial`: first a short start whose watching process is killed: nothing of it may stay. Then `set` with a made-up watcher and the two real buttons in the middle: each must end all that plays, keep what
  is finished, hold, and let it go on.

Videos aren't made here: the Mac makes them from the finished games. The games run on the processor, below normal priority. A pause ends the games that are being played; they are played again from their start.
``state``: this checkout's folder of the training's name, so its pause.cmd and go-on.cmd are the buttons. ``training``: the state folder of the training on this PC, which must be over."""

import json
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(os.path.dirname(HERE))
for p in (os.path.join(EXP, "src"), os.path.join(os.path.dirname(os.path.dirname(EXP)), "lib")):
    sys.path.insert(0, p)
import psutil  # noqa: E402
from boss import alone, control, progress, settings  # noqa: E402
from gthrun import pcuse  # noqa: E402

WORKERS, MEMORY_GB, HOURS, TRIES = 8, 14.0, 5.0, 3
"""A worker for each core of the PC; the most private memory of all of them; the longest that this may take, pauses left out; how often an end that nobody asked for is tried again."""
SILENT_S, LEAVE_S, TRIAL_IDLE_S = 900.0, 15.0, 12.0
"""Without a report of the watcher for so long the games leave, as the training does; the longest that ending them may take."""
WATCHER = "THREE_GAMES_WATCHER"
"""In the environment of the games' process: the process id and the start time of the one that watches."""


def need(ok, what):
    if not ok:
        raise AssertionError(what)


# The process that plays.


def with_watcher():
    """Ends this process and all it started once the one that watches (`WATCHER`) is gone: nobody would pause it then. Its parent says nothing: on Windows that is the venv's launcher, which lives on."""
    pid, created = os.environ[WATCHER].split()
    me = psutil.Process()

    def then():
        while alone.alive(int(pid), float(created)):
            time.sleep(1.0)
        for x in me.children(recursive=True):
            try:
                x.kill()
            except psutil.Error:
                pass
        os._exit(9)

    threading.Thread(target=then, daemon=True).start()


def child(a, out, what):
    """One start of the games. The exit code is the games' own."""
    import types

    from boss import context, games, stage
    from gthrun import results as RES

    with_watcher()

    if os.name == "nt":
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)  # what it starts inherits it
    games.WORKERS, games.MEMORY_GB = a.get("workers", WORKERS), MEMORY_GB
    games.film_all = lambda *_, **__: None
    log = context.logger(os.path.join(out, "log.txt"))
    args = types.SimpleNamespace(device=None, data_dir=a["data_dir"], rom_dir=a["rom_dir"], ram_cap_gb=None, trained=a.get("trained"))
    prov = RES.provenance(os.path.join(EXP))
    need(a.get("dirty_ok") or not prov[1], "uncommitted changes: %s" % prov[3][:5])
    if what == "play":
        return games.main(args, out, prov[2], log)
    one = a["one"]
    ctx = context.Context(games.one_game(stage.context_dict(args, out, "full"), one["game"]))
    folder = os.path.join(one["of"], "runs", one["run"], "snapshots")
    side, of = progress.read_json(os.path.join(folder, one["mark"] + ".json")), types.SimpleNamespace(path=lambda *p: os.path.join(one["of"], *p))
    t0 = time.time()
    try:
        got = games.play(ctx, of, games.MEASURED, one["run"], one["mark"], side, os.path.join(folder, side["file"]), each={games.MEASURED: a.get("each", games.EACH)}, guard=games.look, log=log)
    except games.Stop as e:
        log("stopped: %s" % e)
        return settings.GAMES_EXIT
    log("%d games in %.1f min, %.0f decisions a second" % (len(got), (time.time() - t0) / 60, sum(g["decisions"] for g in got) / (time.time() - t0)))
    return 0


# The process that watches.


def end(p):
    """Ends the games' process and all it started, also what is being started at this moment: it looks again until nothing is left."""
    until, seen = time.time() + LEAVE_S, []
    try:
        seen.append(psutil.Process(p.pid))
    except psutil.Error:
        pass
    while True:
        for x in list(seen):
            try:
                seen += [y for y in x.children(recursive=True) if y not in seen]
            except psutil.Error:
                pass
        for x in reversed(seen):
            try:
                x.kill()
            except psutil.Error:
                pass
        p.poll()
        _, left = psutil.wait_procs(seen, timeout=0.3)
        if not left:
            return
        need(time.time() < until, "these stayed after the games were ended: %s" % left)


def watch(state, start, *, path, idle_s, log, every_s=2.0, silent_s=SILENT_S, hours=HOURS, look=lambda running: None):
    """Keeps the games going until they are done, and off the PC while a pause is on. ``start``: begins their process. ``look``: the trial's eye. Returns their exit code."""
    watcher = pcuse.Watch(path, log=log, alarm=lambda t: log("ALARM: " + t), idle_s=idle_s, every_s=every_s)
    p, worked, last, failed, was = None, 0.0, time.monotonic(), 0, None
    try:
        while True:
            now = time.monotonic()
            worked, last = worked + (now - last if p else 0), now
            pause = control.paused(state)
            said = watcher.look(bool(pause) and pause["why"] in control.OWN)
            if said and said[0] == pcuse.PAUSE:
                control.pause(state, control.IN_USE, said[1])
            elif said and pause:
                control.go_on(state, only=pause["why"])
            elif time.time() - watcher.heard > silent_s:
                control.pause(state, control.BLIND, "the PC's watcher gives no report")
            pause = control.paused(state)
            if pause and p:
                end(p)
                p = None
            if bool(pause) != was:
                was = bool(pause)
                log("paused (%s): nothing of ours plays" % pause["why"] if pause else "the games go on" if worked else "the games begin")
                control.card_free(state, was)
            if not pause and p is None:
                p = start()
            if p and p.poll() is not None:
                code, p = p.returncode, None
                if code in (0, settings.GAMES_EXIT):
                    return code
                failed += 1
                log("ALARM: the games ended with exit code %s, %d of %d" % (code, failed, TRIES))
                if failed == TRIES:
                    return 1
            if worked > hours * 3600:
                log("ALARM: the time for the games is up")
                return settings.TIME_EXIT
            look(p)
            time.sleep(0.25)
    finally:
        if p:
            end(p)


def trial(state, out, folder, start, buttons, log):
    """`watch` with a made-up watcher and both buttons. ``folder``: where the finished games come. What it asks for is seen from outside: processes and files."""
    from boss import pausing

    path = os.path.join(out, "made-up-watcher.txt")
    w, seen = pausing.Watcher(path, "idle"), {"left_after_s": [], "back_after_s": []}
    done = lambda: {f: os.stat(os.path.join(folder, f)).st_mtime_ns for f in os.listdir(folder) if f.endswith(".json")} if os.path.isdir(folder) else {}  # noqa: E731
    step = {"at": 0, "t": 0.0, "had": {}}
    press = lambda b: subprocess.Popen(buttons[b], stdin=subprocess.DEVNULL)  # noqa: E731

    def on(n):
        step.update(at=n, t=time.time())

    def look(p):
        n, since, have = step["at"], time.time() - step["t"], done()
        need(n in (0, 3, 6) or since < 90, "the trial's step %d takes too long" % n)
        if n in (0, 3) and len(have) >= len(step["had"]) + 5:  # both ways to pause, each in the middle of games
            if n == 0:
                w.says = "busy"
            else:
                step["button"] = press("pause")
            on(n + 1)
        elif n in (1, 4) and p is None:
            seen["left_after_s"].append(round(since, 1))
            step["had"] = have
            on(n + 1)
        elif n in (2, 5):
            need(p is None or n == 2 and w.says == "idle", "games are played during the pause")
            need(p is not None or have == step["had"], "a game came during the pause")
            if n == 2 and w.says == "busy" and since > 8:
                w.says = "idle"
                step["idle"] = time.time()
            if n == 5 and since > TRIAL_IDLE_S + 8 and "again" not in step:  # idle for long enough, and the button's pause holds
                need(step["button"].wait(30) == 0, "the pause button says %s" % step["button"].returncode)
                step["again"], step["idle"] = press("go-on"), time.time()
                on(5.5)
            elif n == 2 and p is not None:
                need(time.time() - step["idle"] >= TRIAL_IDLE_S - 2, "back before the PC was idle for long enough")
                seen["back_after_s"].append(round(time.time() - step["idle"], 1))
                on(3)
        elif n == 5.5 and p is not None:
            need(step["again"].wait(30) == 0, "the go-on button")
            seen["back_after_s"].append(round(time.time() - step["idle"], 1))
            on(6)
        if step["had"]:
            need(all(have.get(k) == v for k, v in step["had"].items()), "a finished game was played again")

    try:
        code = watch(state, start, path=path, idle_s=TRIAL_IDLE_S, every_s=0.5, log=log, look=look)
    finally:
        w.stop()
    need(code == 0 and step["at"] == 6, "the trial ended at step %s with exit code %s" % (step["at"], code))
    said = [(r["what"], r["why"]) for r in progress.read_jsonl(os.path.join(state, control.LOG))][-4:]
    need(said == [("pause", control.IN_USE), ("go on", control.IN_USE), ("pause", control.USER), ("go on", control.USER)], "the record of the pauses: %s" % said)
    return seen


def orphaned(a, out):
    """A start of its own whose watching process, and only that, is killed while games are played: how long until nothing of it is left. Its folder and its pause are its own."""
    args = os.path.join(out, "arguments.json")
    os.makedirs(out)
    progress.write_json(args, {**a, "state": os.path.join(out, "state")})
    p, until, all_ = subprocess.Popen([sys.executable, "-B", "-u", "-X", "utf8", os.path.abspath(__file__), args, out, "set"]), time.time() + 90, []

    def works(x):
        """Whether it is a worker of the games' pool."""
        try:
            return "spawn_main" in " ".join(x.cmdline())
        except psutil.Error:  # it has just ended
            return False

    try:
        while not any(map(works, all_)):
            need(time.time() < until and p.poll() is None, "no games were played in the start whose watcher is to die")
            time.sleep(0.5)
            all_ = psutil.Process(p.pid).children(recursive=True)
        time.sleep(3)
        all_ = [psutil.Process(p.pid), *psutil.Process(p.pid).children(recursive=True)]
        watcher = progress.read_json(os.path.join(out, "watcher.json"))
        need(alone.alive(watcher["pid"], watcher["created"]) and len(all_) >= 4, "what plays isn't as expected: %s" % all_)
        t = time.time()
        psutil.Process(watcher["pid"]).kill()
        p.wait(LEAVE_S)
        _, left = psutil.wait_procs(all_, timeout=LEAVE_S)
        need(not left, "these played on after their watcher's death: %s" % left)
        return {"processes": len(all_), "gone_after_s": round(time.time() - t, 1)}
    finally:
        for x in all_:
            try:
                x.kill()
            except psutil.Error:
                pass


def main(arguments, out, what):
    from boss import context

    a, out = progress.read_json(arguments), os.path.abspath(out)
    if what.startswith("child-"):
        return child(a, out, what[6:])
    os.makedirs(out, exist_ok=True)
    state, log = a["state"], context.logger(os.path.join(out, "watch.txt"))
    os.makedirs(state, exist_ok=True)
    stage = progress.read_json(os.path.join(a["training"], "status.json")).get("stage") or "" if a["training"] else "done"
    need(stage.startswith(("done", "stopped")), "the training isn't over (%s)" % stage)
    need(not control.paused(state), "a pause is on")
    me = {"pid": os.getpid(), "created": psutil.Process().create_time()}
    progress.write_json(os.path.join(out, "watcher.json"), me)
    around = {**os.environ, WATCHER: "%d %r" % (me["pid"], me["created"])}
    start = lambda: subprocess.Popen([sys.executable, "-B", "-u", "-X", "utf8", os.path.abspath(__file__), arguments, out, "child-" + ("set" if what == "trial" else what)], env=around)  # noqa: E731
    if what == "trial":
        folder = os.path.join(out, "games", "%s-%s" % (a["one"]["run"], a["one"]["mark"]))
        need(not os.path.exists(folder), "the trial needs a folder without games")
        buttons = a.get("buttons") or {b: ["cmd.exe", "/d", "/c", os.path.join(HERE, b + ".cmd"), "without-a-key"] for b in ("pause", "go-on")}
        died = orphaned(a, os.path.join(out, "watcher-dies"))
        seen = {**trial(state, out, folder, start, buttons, log), "watcher_died": died}
        progress.write_json(os.path.join(out, "trial.json"), {"t": time.time(), **seen})
        print("both ways to pause work on these games, and they end when their watcher dies: %s" % json.dumps(seen), flush=True)
        return 0
    need(what in ("play", "set"), "play, set or trial, not %s" % what)
    need(what != "play" or os.path.exists(a["tried"]), "the pause hasn't been tried on these games")
    return watch(state, start, path=pcuse.STATUS if os.name == "nt" else None, idle_s=pcuse.IDLE_S, log=log)


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
