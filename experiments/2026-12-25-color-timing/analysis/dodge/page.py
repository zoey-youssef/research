"""page.py: OUT/page/dodge.json from OUT/measured.json, for the page of 2026-12-26-power-habit (page/README.md). Standard library only."""

import json
import os
import re

from places import OUT

FEW = 10


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def main():
    found, agents = json.loads(read(OUT + "/measured.json")), {}
    for name, s in found.items():
        if m := re.fullmatch(r"((?:four|two|levels\d|points\d|free\d)-seed\d)-(\d+M)", name):
            if s["games"] != 100:
                raise SystemExit("%s has %d games, not 100" % (name, s["games"]))
            agents.setdefault(m[1], {})[m[2]] = s
    out = OUT + "/page"
    os.makedirs(out, exist_ok=True)
    with open(out + "/dodge.json", "w") as f:
        json.dump({"few_games": FEW, "random": found["random"], "zoey": found["human"], "agents": agents}, f, separators=(",", ":"))
    print({k: sorted(v) for k, v in agents.items()}, os.path.getsize(out + "/dodge.json") // 1000, "kB")


if __name__ == "__main__":
    main()
