import os
import sys

import pytest

TESTS = os.path.dirname(os.path.abspath(__file__))
# lib/ (for gthrl and gthrun) and tests/ (for rl_support.py, which ProcessVecEnv's spawned
# processes import by name and find through this sys.path).
sys.path[:0] = [TESTS, os.path.dirname(os.path.dirname(TESTS))]
if not os.environ.get("CUBLAS_WORKSPACE_CONFIG"):
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"


def devices():
    """Every device this machine has: the device-dependent tests run on each (MPS on a Mac with
    Metal, CUDA on the PC); CPU everywhere."""
    from gthrl.device import available

    return available()


@pytest.fixture(params=devices())
def device(request):
    return request.param


@pytest.fixture
def testcore():
    path = os.environ.get("GTHRL_TESTCORE")
    if not path:
        pytest.fail("GTHRL_TESTCORE isn't set: run the tests through check.sh, which builds the test core")
    return path
