#!/usr/bin/env bash
# The checks of lib/traindata (docs/training-data.md): CI (.github/workflows/lib-traindata.yml)
# runs them on every push that touches lib/traindata, and so can you.
#
#   lib/traindata/check.sh            set up (first run: under a minute, ~200 MB) and run the tests
#   lib/traindata/check.sh --setup    set up only
#
# Everything it builds lives in runs/traindata/ (git-ignored): a pinned uv and the Python 3.12
# venv from requirements.txt. macOS and Linux.
set -euo pipefail

UV_VERSION=0.13.10
HERE="$(cd "$(dirname "$0")" && pwd -P)"
RUNS="$(cd "$HERE/../.." && pwd -P)/runs/traindata"
mkdir -p "$RUNS"

case "${1:-}" in
  "" | --setup) ;;
  *) echo "usage: $0 [--setup]" >&2; exit 2 ;;
esac

UV="$RUNS/.boot/bin/uv"
if [ ! -x "$UV" ] || [ "$("$UV" --version | cut -d' ' -f2)" != "$UV_VERSION" ]; then
  python3 -m venv --clear "$RUNS/.boot"
  "$RUNS/.boot/bin/python" -m pip install --quiet --disable-pip-version-check "uv==$UV_VERSION"
fi

VENV="$RUNS/.venv"
PY="$VENV/bin/python"
STAMP="$VENV/.reqs-$(python3 -c 'import hashlib, sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest()[:12])' "$HERE/requirements.txt")"
if [ ! -x "$PY" ] || [ ! -f "$STAMP" ]; then
  "$UV" venv --quiet --clear --python 3.12 "$VENV"
  "$UV" pip sync --quiet --require-hashes --python "$PY" "$HERE/requirements.txt"
  touch "$STAMP"
fi
[ "${1:-}" = --setup ] && exit 0

unset PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1
"$PY" -m pytest -q -p no:cacheprovider "$HERE/tests"
