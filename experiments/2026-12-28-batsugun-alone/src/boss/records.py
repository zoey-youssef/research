"""What the run's records may say of a person: who and when, never their words. The repo is public. From 2026-12-27-two-games' analysis/collect.py. Standard library only."""

from __future__ import annotations


def private(x, at=""):
    """The places in ``x`` that hold somebody's own words, which a record of who did something may have."""
    if isinstance(x, dict):
        return [p for k, v in x.items() for p in ([at + "/" + k] if "by" in x and k in ("words", "seen") else private(v, at + "/" + k))]
    return [p for k, v in enumerate(x) for p in private(v, "%s/%d" % (at, k))] if isinstance(x, list) else []


def who_and_when(live):
    """The pause test that was put off, without the message that did it."""
    return {"passed": live["passed"], "put_off": {k: live["put_off"][k] for k in ("by", "when")}}
