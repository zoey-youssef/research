"""A limit that trips on a stage that has already ended."""

import sys
import tempfile
import time

import psutil

from scoring import stages

KIND = "behaviour"
WHAT = "a limit stops a stage that runs, and one that has just ended by itself, with its own message and no process left"


def run(smoke):
    for code in ("pass", "import time; time.sleep(600)"):
        ends = code == "pass"
        with tempfile.TemporaryDirectory() as d:
            mine = psutil.Process()
            before = set(mine.children())

            class Limit:
                """Trips once the stage's process has ended but isn't reaped (or at once)."""

                def look(self):
                    (child,) = set(mine.children()) - before
                    t0 = time.time()
                    while ends and child.status() != psutil.STATUS_ZOMBIE:
                        if time.time() - t0 > 60:
                            raise AssertionError("the process didn't end")
                        time.sleep(0.01)
                    raise stages.Stopped("the limit")

            st = stages.Stages(d, Limit(), beat=lambda: None)
            poll, stages.POLL_S = stages.POLL_S, 0.0001
            try:
                st.watched([sys.executable, "-I", "-c", code], "a stage")
                raise AssertionError("not stopped")
            except stages.Stopped as e:
                assert str(e) == "the limit"
            finally:
                stages.POLL_S = poll
            assert set(mine.children()) == before, "a process was left"
    return "both stopped"
