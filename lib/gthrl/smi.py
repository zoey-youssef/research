"""What nvidia-smi says of a card. Torch-free: `gthrl.speed.profile_run` runs without it."""

from __future__ import annotations

import subprocess


def ask(card, *fields):
    """``fields`` (``nvidia-smi --help-query-gpu``) of ``card``, an index or a UUID, as strings without units. Raises OSError
    or subprocess.SubprocessError when there is no answer."""
    out = subprocess.run(["nvidia-smi", "-i", str(card), "--query-gpu=" + ",".join(fields), "--format=csv,noheader,nounits"], capture_output=True, text=True, check=True, timeout=20).stdout
    # Only a card's name could hold a comma, so ask for it first.
    return [x.strip() for x in out.splitlines()[0].rsplit(",", len(fields) - 1)]
