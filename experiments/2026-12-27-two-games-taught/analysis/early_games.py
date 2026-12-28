"""Test games of the taught pair's networks from 5M frames of each game (10M of both), which the plan doesn't have: asked for after its marks were read. The plan's own code at 361d9e96, unchanged, with another mark.
    <venv python> -I -B -u early_games.py <copied state> <out folder> <data dir> <rom dir>"""

import dataclasses
import os
import sys

E = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path[:0] = [os.path.join(E, "src"), os.path.join(E, "..", "..", "lib")]
if __name__ == "__main__":
    import main as M  # its bootstrap, for the same settings of the process
    from gthrun import results as RES
    from boss import context, games, settings
    prov = RES.provenance(E)
    if prov[1]:
        sys.exit("uncommitted changes: %s" % prov[3][:5])
    settings.SCALES["full-4"] = dataclasses.replace(settings.SCALES["full-4"], check=10**12, early=(10 * settings.M,), tests=(10 * settings.M,))
    trained, out, data, roms = sys.argv[1:5]
    sys.argv = ["main.py", "--stage", "games", "--every", "4", "--trained", trained, "--data-dir", data, "--rom-dir", roms]
    got = {}
    real = games.main
    games.main = lambda args, state, inputs, log: got.update(args=args, inputs=inputs) or 0  # main.py's own reading of its arguments
    try:
        M.main()
    except SystemExit as e:
        assert not e.code, e.code
    os.makedirs(out, exist_ok=True)
    sys.exit(real(got["args"], out, got["inputs"], context.logger(os.path.join(out, "log.txt"))))
