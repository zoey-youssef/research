"""For whoever waits for a run: `python3 news.py <the run's folder> <name>` ends with 0 and prints it as soon as there is something to say: the news ``name`` ("memory", "start-1", "outcome", ...); for the name "end", that the run
is over, or that nothing has moved for `SILENT_MIN` minutes. Otherwise it ends with 1. It works with the system's Python 3.9."""

import json
import os
import sys
import time

SILENT_MIN = 20


def news(folder, name, now=None):
    at = lambda *p: os.path.join(folder, *p)  # noqa: E731
    if os.path.exists(at("news", name + ".txt")):
        with open(at("news", name + ".txt"), encoding="utf-8") as f:
            return f.read().strip()
    if name != "end":
        return None
    if os.path.exists(at("over.json")):
        with open(at("over.json"), encoding="utf-8") as f:
            return "The run is over: %s" % json.load(f)["why"]
    if os.path.exists(at("beat")):
        silent = ((time.time() if now is None else now) - os.stat(at("beat")).st_mtime) / 60
        if silent > SILENT_MIN:
            return "ALARM: the run has been silent for %.0f minutes. After a restart of the Mac the same command goes on." % silent
    return None


if __name__ == "__main__":
    found = news(*sys.argv[1:3])
    print(found or "nothing yet")
    sys.exit(0 if found else 1)
