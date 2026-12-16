#!/usr/bin/env bash
# The checks of lib/gthrun (README.md, "Testing"): CI (.github/workflows/lib-gthrun.yml) runs
# them on every push that touches lib/gthrun, and so can you, from a clean tree:
#
#   lib/gthrun/check.sh            set up (first run: ~10 min, ~1 GB) and run the tests; those
#                                  marked cuda skip
#   lib/gthrun/check.sh --cuda     the same with the cuda tests required (a Linux GPU machine, or
#                                  TheaterPC under its GPU slot, which the caller holds): a
#                                  missing CUDA fails them
#   lib/gthrun/check.sh --setup    set up only
#
# On Windows it runs in Git Bash, with GTHRUN_PYTHON naming a CPython 3.12 python.exe (on
# TheaterPC, the path in D:\research\tools\python312.txt): uv's own Python install leaves a
# junction a non-admin can't use, so the venvs are built with that interpreter. The venv there
# is requirements-windows-cuda.txt's (torch 2.10.0+cu128, about 3 GB).
#
# On Linux (x86_64, glibc 2.28 or newer) it needs curl, git, python3, a C compiler and Rust
# (rustup; the harness pins the toolchain). The venv is requirements-linux-cuda.txt's: the same
# versions, also on a machine without a GPU.
#
# Everything it builds lives in runs/gthrun/ (git-ignored): a pinned uv, the Python 3.12 venv
# from requirements.txt (the CUDA sets on Windows and Linux), the harness at its pinned
# commit and its extension module (release), which `gthrun.shards` reads shards through. The
# tests find lib/ through tests/conftest.py, not PYTHONPATH (README.md, "Use").
set -euo pipefail

HARNESS_COMMIT=b2d8aa31e845b242c2f3493fe62c87abffe65eb0  # as lib/gthbaselines: v5 sprite-mask shards
UV_VERSION=0.13.10
# The same version for Linux, as its wheel: a rented machine's Python may lack venv and pip.
UV_LINUX_WHEEL=https://files.pythonhosted.org/packages/8b/99/fad906311e48fce22e4db71ee4c3df29bdb17b29eb36878f52b8dcd79237/uv-0.13.10-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl
UV_LINUX_SHA256=7cc9c41b43d583e34c781fd3446405b06e9c5fa2db468ce2a534d353db6429e5
HARNESS_URL="${GTH_HARNESS_URL:-https://github.com/zoey-youssef/game-transformer-harness.git}"

HERE="$(cd "$(dirname "$0")" && pwd -P)"
REPO="$(cd "$HERE/../.." && pwd -P)"
RUNS="$REPO/runs/gthrun"
mkdir -p "$RUNS"

MODE=test
case "${1:-}" in
  "") ;;
  --setup) MODE=setup ;;
  --cuda) MODE=cuda ;;
  *) echo "usage: $0 [--setup | --cuda]" >&2; exit 2 ;;
esac

# Platform: macOS arm64 (requirements.txt: the Mac and CI), Windows under Git Bash
# (requirements-windows-cuda.txt: TheaterPC) or Linux x86_64 (requirements-linux-cuda.txt: CI and
# rented GPU machines).
case "$(uname -s)" in
  Darwin)
    WINDOWS=0 LINUX=0 BIN=bin EXE= REQS="$HERE/requirements.txt"
    sha() { shasum "$1"; } ;;
  MINGW* | MSYS*)
    WINDOWS=1 LINUX=0 BIN=Scripts EXE=.exe REQS="$HERE/requirements-windows-cuda.txt"
    : "${GTHRUN_PYTHON:?set GTHRUN_PYTHON to a CPython 3.12 python.exe (see the top of check.sh)}"
    # No newline: Windows Python ends its lines with \r\n, and $(...) strips only the \n.
    if [ "$("$GTHRUN_PYTHON" -c 'import sys; sys.stdout.write("%d.%d" % sys.version_info[:2])')" != 3.12 ]; then
      echo "GTHRUN_PYTHON ($GTHRUN_PYTHON) isn't Python 3.12, which the pins are for" >&2
      exit 2
    fi
    sha() { sha1sum "$1"; } ;;
  Linux)
    if [ "$(uname -m)" != x86_64 ]; then
      echo "the Linux pins are resolved for x86_64 only (README.md, \"Testing\")" >&2
      exit 2
    fi
    WINDOWS=0 LINUX=1 BIN=bin EXE= REQS="$HERE/requirements-linux-cuda.txt"
    sha() { sha1sum "$1"; } ;;
  *)
    echo "the pins are resolved for macOS arm64, Windows x86_64 and Linux x86_64 only (README.md, \"Testing\")" >&2
    exit 2 ;;
esac
if [ "$MODE" = cuda ] && [ "$WINDOWS$LINUX" = 00 ]; then
  echo "--cuda needs a CUDA venv: run it on TheaterPC or on a Linux machine with an NVIDIA GPU" >&2
  exit 2
fi
# Paths handed to Python and cargo through the environment: C:/... on Windows, which MSYS
# doesn't rewrite in variables the way it does in arguments.
native() { if [ "$WINDOWS" = 1 ]; then cygpath -m "$1"; else printf '%s\n' "$1"; fi; }

# 1. uv, pinned, bootstrapped with the system Python (Windows: GTHRUN_PYTHON), or on Linux
#    unpacked from its wheel.
UV="$RUNS/.boot/$BIN/uv$EXE"
if [ ! -x "$UV" ] || [ "$("$UV" --version | cut -d' ' -f2)" != "$UV_VERSION" ]; then
  if [ "$LINUX" = 1 ]; then
    rm -rf "$RUNS/.boot"
    mkdir -p "$RUNS/.boot/bin"
    curl -fsSL --retry 5 -o "$RUNS/.boot/uv.zip" "$UV_LINUX_WHEEL"
    echo "$UV_LINUX_SHA256  $RUNS/.boot/uv.zip" | sha256sum --check --quiet
    python3 -m zipfile -e "$RUNS/.boot/uv.zip" "$RUNS/.boot/wheel"
    install -m 755 "$RUNS/.boot/wheel/uv-$UV_VERSION.data/scripts/uv" "$UV"
    rm -r "$RUNS/.boot/uv.zip" "$RUNS/.boot/wheel"
  else
    if [ "$WINDOWS" = 1 ]; then "$GTHRUN_PYTHON" -m venv --clear "$RUNS/.boot"
    else /usr/bin/python3 -m venv --clear "$RUNS/.boot"; fi
    "$RUNS/.boot/$BIN/python$EXE" -m pip install --quiet --disable-pip-version-check "uv==$UV_VERSION"
  fi
fi

# 2. The venv, rebuilt when its requirements file changes.
VENV="$RUNS/.venv"
PY="$VENV/$BIN/python$EXE"
STAMP="$VENV/.reqs-$(sha "$REQS" | cut -c1-12)"
if [ ! -x "$PY" ] || [ ! -f "$STAMP" ]; then
  if [ "$WINDOWS" = 1 ]; then
    "$GTHRUN_PYTHON" -m venv --clear --without-pip "$VENV"
    "$UV" pip sync --quiet --require-hashes --torch-backend cu128 --python "$PY" "$REQS"
  elif [ "$LINUX" = 1 ]; then
    "$UV" venv --quiet --clear --python 3.12 "$VENV"
    "$UV" pip sync --quiet --require-hashes --torch-backend cu128 --python "$PY" "$REQS"
  else
    "$UV" venv --quiet --clear --python 3.12 "$VENV"
    "$UV" pip sync --quiet --require-hashes --python "$PY" "$REQS"
  fi
  touch "$STAMP"
fi

# 3. The harness at its pinned commit: a shallow fetch of that commit only, never edited.
H="$RUNS/harness"
if [ ! -d "$H/.git" ]; then
  git init --quiet "$H"
  git -C "$H" remote add origin "$HARNESS_URL"
fi
git -C "$H" remote set-url origin "$HARNESS_URL"
if [ "$(git -C "$H" rev-parse -q --verify HEAD 2>/dev/null || true)" != "$HARNESS_COMMIT" ]; then
  git -C "$H" fetch --quiet --depth 1 origin "$HARNESS_COMMIT"
  git -C "$H" checkout --quiet --force "$HARNESS_COMMIT"
fi
test "$(git -C "$H" rev-parse HEAD)" = "$HARNESS_COMMIT"
test -z "$(git -C "$H" status --porcelain)"

# 4. Its extension module into the venv (editable), in a target dir of its own.
CARGO_TARGET_DIR="$(native "$RUNS/harness-target")"
export CARGO_TARGET_DIR
BUILT="$VENV/.harness-$HARNESS_COMMIT"
if [ ! -f "$BUILT" ]; then
  (cd "$H" && VIRTUAL_ENV="$(native "$VENV")" PATH="$VENV/$BIN:$RUNS/.boot/$BIN:$PATH" \
    "$VENV/$BIN/maturin$EXE" develop --quiet --release --uv)
  touch "$BUILT"
fi
"$PY" -c "import gtharness.shards"

[ "$MODE" = setup ] && exit 0

# 5. The tests. tests/conftest.py puts lib/ on sys.path, as an experiment's bootstrap does;
#    PYTHONPATH is cleared so nothing else is found through it. With --cuda the cuda tests
#    fail rather than skip when CUDA isn't there.
unset PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1
if [ "$MODE" = cuda ]; then export GTHRUN_REQUIRE_CUDA=1; else unset GTHRUN_REQUIRE_CUDA; fi
"$PY" -m pytest -q -p no:cacheprovider "$HERE/tests"
