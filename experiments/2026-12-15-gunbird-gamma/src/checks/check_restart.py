"""From 2026-12-12-reward-sign-smoke, on this experiment's main.py.

A full run started again without --resume is refused before anything is deleted. Drives
main.py's own `main` with gthrun's real `entry.Run` on a scratch repository, so the ledger that
would be wiped is a real one."""

import contextlib
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
from unittest import mock

KIND = "assertion"
WHAT = "main() with a run's ledger or state there and no --resume exits naming --resume and leaves every file as it was; with --resume, or in an empty folder, it goes on to entry.Run, which keeps or starts the ledger"

MAIN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py")


class Reached(Exception):
    """main() got past `entry.Run`."""


def _files(d):
    out = {}
    for root, _, names in os.walk(d):
        for n in names:
            with open(os.path.join(root, n), "rb") as f:
                out[os.path.relpath(os.path.join(root, n), d)] = f.read()
    return out


def run(smoke):
    from gthrun import entry

    import demo_set

    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)
        exp = os.path.join(tmp, "experiments", "exp")
        os.makedirs(os.path.join(exp, "src"))
        for f, text in (("plan.md", "---\nclaims: []\n---\n"), ("run.sh", "\n"), ("requirements.txt", "\n"), (os.path.join("src", "main.py"), "\n")):
            with open(os.path.join(exp, f), "w", encoding="utf-8") as h:
                h.write(text)
        with open(os.path.join(tmp, ".gitignore"), "w", encoding="utf-8") as h:
            h.write("runs/\n")
        for c in (["init", "-q"], ["add", "-A"], ["-c", "user.name=check", "-c", "user.email=check@localhost", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "check"]):
            subprocess.run(["git", "-C", tmp] + c, check=True, capture_output=True)

        path = list(sys.path)
        spec = importlib.util.spec_from_file_location("main_under_check", MAIN)
        m = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(m)
        finally:
            sys.path[:] = path
        real = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(MAIN)))), "runs", os.path.basename(os.path.dirname(os.path.dirname(MAIN))))
        assert os.path.normcase(m.RUNS) == os.path.normcase(real), "RUNS is %s, not %s" % (m.RUNS, real)
        runs = m.RUNS = os.path.join(tmp, "runs", "exp")

        class Entry:
            parser = staticmethod(entry.parser)

            @staticmethod
            def Run(main_file, args):
                r = entry.Run(os.path.join(exp, "src", "main.py"), args)
                assert os.path.normcase(os.path.realpath(r.runs)) == os.path.normcase(runs), (r.runs, runs)
                raise Reached

        m.entry = Entry
        asked = []
        ledger = os.path.join(runs, "invocations.jsonl")

        def start(*more):
            argv = sys.argv
            sys.argv = ["main.py", "--device", "cpu", "--ram-cap-gb", "4", "--data-dir", "d", "--rom-dir", "r", "--demos", "s", "--games-dir", "g", "--exploratory", *more]
            try:
                with contextlib.redirect_stderr(io.StringIO()), mock.patch.object(demo_set, "verify", asked.append):
                    m.main()
            except Reached:
                return None
            except SystemExit as e:
                return str(e.code)
            finally:
                sys.argv = argv
            raise AssertionError("main() returned")

        assert start() is None and os.path.exists(ledger), "a first start was refused"
        assert asked == ["s"], "the imitation set wasn't checked before the run"
        before = _files(runs)
        why = start()
        assert why is not None and "--resume" in why, "a second start without --resume went on (%r)" % why
        assert _files(runs) == before, "the refused start changed the run's files"
        assert start("--resume") is None, "a resume was refused"
        after = _files(runs)["invocations.jsonl"]
        assert after.startswith(before["invocations.jsonl"]) and len(after) > len(before["invocations.jsonl"]), "the resume didn't keep the ledger"
        os.remove(ledger)
        os.makedirs(os.path.join(runs, "state"))
        why = start()
        assert why is not None and "--resume" in why and not os.path.exists(ledger), "a start over a run's state went on (%r)" % why
    return "refused over a ledger and over a state folder with every file unchanged; a first start and a resume go on, the resume appending to the ledger"
