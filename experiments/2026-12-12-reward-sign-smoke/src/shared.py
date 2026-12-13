"""The code imported from 2026-12-12-first-loop-continue (plan.md, "Code"): the folder, and the
check that it is the recorded one. That experiment is frozen; the tree id below is its
results.json's `inputs.src`, and stands in this experiment's `src/`, so this experiment's
fingerprint covers the imported code too. Standard library only."""

from __future__ import annotations

import os
import subprocess

EXPERIMENT = "2026-12-12-first-loop-continue"
TREE = "3f4fd489e4abf78c5879e6643ddc10360efe06b5"
GAMES_CSV_SHA256 = "fd78ce47eb35ac61d203e0db73db4cb0b8960c0255d453cba75b4cda301cce7a"
"""The continuation's per-game table, which holds random play's 100 games."""

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
SRC = os.path.join(REPO, "experiments", EXPERIMENT, "src")
GAMES_CSV = os.path.join(REPO, "experiments", EXPERIMENT, "games.csv")


def _git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout.strip()


def verify(src=SRC, tree=TREE):
    """Raises SystemExit unless the folder ``src``, as it is on disk, has the git tree ``tree``."""
    repo = _git(src, "rev-parse", "--show-toplevel")
    rel = _git(src, "rev-parse", "--show-prefix").rstrip("/")
    got = _git(repo, "rev-parse", "HEAD:" + rel)
    changed = "; ".join(f for f in _git(repo, "status", "--porcelain", "--ignored", "--", rel).splitlines() if not f.endswith("__pycache__/"))
    if got != tree or changed:
        raise SystemExit("%s isn't the recorded code (tree %s, expected %s; changes on disk: %s)" % (rel, got, tree, changed or "none"))
