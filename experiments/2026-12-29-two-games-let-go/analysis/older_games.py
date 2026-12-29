"""Writes src/boss/older_games.json: random games of Gunbird and Gunhed as the code and the harness played them that trained the agents this experiment goes on from. `boss.look` plays them again on today's harness and compares
(plan.md, "Checks"). Only hashes, counts and lengths: no picture and nothing of the games themselves.

    older_games.py <a Python whose harness is the older one: the venv of 2026-12-28-two-games-pull-stays in a checkout at 6108aacd> <the harness's data folder> <the ROMs>"""

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "src")
sys.path[:0] = [SRC, os.path.join(SRC, "..", "..", "..", "lib")]
sys.dont_write_bytecode = True


def main(python, data, roms):
    from boss import look, settings

    where = subprocess.run([python, "-I", "-c", "import gtharness, os; print(os.path.dirname(os.path.abspath(gtharness.__file__)))"], capture_output=True, text=True, check=True).stdout.strip()
    git = lambda *a: subprocess.run(["git", "-C", where, *a], capture_output=True, text=True, check=True).stdout.strip()  # noqa: E731
    assert not git("status", "--porcelain"), "the older harness has changes"
    out = {"harness": git("rev-parse", "HEAD"), "code": os.path.basename(os.path.dirname(look.STAYS)), **look.OLDER_SPEC, "games": {}}
    for game in settings.GAMES:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "out.json")
            spec = {"game": game, "data_dir": os.path.abspath(data), "rom_dir": os.path.abspath(roms), "seeds": list(range(look.OLDER_SPEC["seeds"])), "most": look.OLDER_SPEC["most"]}
            subprocess.run([python, "-I", "-B", "-X", "utf8", os.path.join(SRC, "beside.py"), look.STAYS, json.dumps(spec), path], check=True)
            with open(path, encoding="utf-8") as f:
                out["games"][game] = look.short(json.load(f))
    with open(look.OLDER, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
