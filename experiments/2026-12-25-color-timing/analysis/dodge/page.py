"""page.py -> OUT/page: dodge.json from OUT/measured.json for the page of 2026-12-26-power-habit, and preview.html, that page with the block in it (page/README.md). Standard library only.
``page`` in DODGE_PLACES: the folder of that page, which is only read."""

import json
import os
import re
import shutil

from places import HERE, OUT, P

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
    page, (html, js) = read(P["page"] + "/index.html"), (read(HERE + "/page/block." + k) for k in ("html", "js"))
    for old, new in (
        ('<section id="toldbox">', html + '<section id="toldbox">'),
        ('fetch("data.json"', js + 'fetch("data.json"'),
        (".then(show)", '.then(d=>{show(d);return fetch("dodge.json",{cache:"no-store"}).then(r=>r.ok?r.json():Promise.reject()).then(D=>dodging(d,D))})'),
    ):
        if page.count(old) != 1:
            raise SystemExit("the page has changed: %d times %s" % (page.count(old), old))
        page = page.replace(old, new)
    with open(out + "/preview.html", "w", encoding="utf-8") as f:
        f.write(page)
    shutil.copy(P["page"] + "/data.json", out)
    print({k: sorted(v) for k, v in agents.items()}, os.path.getsize(out + "/dodge.json") // 1000, "kB")


if __name__ == "__main__":
    main()
