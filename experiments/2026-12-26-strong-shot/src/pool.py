"""Plays every game of plan.md, at most three processes at a time and one while Zoey plays or in the hours named: pool.py <where.json> <out folder> [<HH:MM-HH:MM> ...]. Goes on where it stopped."""

import os
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
AGENTS, MOST, SHARES = ("four-seed1", "four-seed2"), 3, 6
SETS = [("80M", "boss", "all", 40, 3), ("80M", "start", "all", 60, 2), ("20M", "boss", "weak;strong", 24, 2), ("40M", "boss", "weak;strong", 24, 2), ("20M", "start", "weak;strong", 40, 1), ("40M", "start", "weak;strong", 40, 1)]

FEWER = {("four-seed1", "80M", "boss"): 37}
"""At 80M the stored games say how many of the 100 seeds reach the moment."""


def jobs():
    return [(a, mark, place, arms, str(games), str(draws), str(k), str(SHARES)) for mark, place, arms, games, draws in SETS for k in range(SHARES) for a in AGENTS]


def allowed(quiet):
    now = time.strftime("%H:%M")
    plays = "gth-play" in subprocess.run(["ps", "-axo", "comm"], capture_output=True, text=True).stdout
    return 1 if plays or any(a <= now < b for a, b in (q.split("-") for q in quiet)) else MOST


def main(python, where, out, quiet):
    os.makedirs(out, exist_ok=True)
    todo, on, bad = jobs(), [], []
    with open(os.path.join(out, "log.txt"), "a") as log:
        while todo or on:
            for p, j in list(on):
                if p.poll() is not None:
                    on.remove((p, j))
                    print(time.strftime("%H:%M:%S"), "ended", p.returncode, " ".join(j[:4]), j[6], flush=True)
                    if p.returncode:
                        bad.append(j)
            n = allowed(quiet)
            while todo and len(on) < n:
                j = todo.pop(0)
                on.append((subprocess.Popen([python, "-B", "-X", "utf8", os.path.join(HERE, "play.py"), where, out, *j], stdout=log, stderr=log), j))
            for i, (p, _) in enumerate(on):
                p.send_signal(signal.SIGCONT if i < n else signal.SIGSTOP)
            time.sleep(5)
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(sys.executable, os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3:]) else 0)
