#!/usr/bin/env bash
# The checks of lib/gthrl (README.md, "Testing"). CI runs the plain form on every change to
# lib/gthrl or lib/gthrun (.github/workflows/lib-gthrl.yml); the GPU smokes stay local:
#
#   lib/gthrl/check.sh            set up (first run: ~10 min, ~1 GB) and run the CPU tests
#   lib/gthrl/check.sh --mps      also the Pong smoke on MPS (the Mac's GPU slot, held by the
#                                 caller; needs GTHRL_DATA_DIR and GTH_ROM_DIR, below)
#   lib/gthrl/check.sh --cuda     also the Pong smoke on CUDA (a Linux GPU machine, or TheaterPC
#                                 under its GPU slot)
#   lib/gthrl/check.sh --setup    set up only
#
# The venv is lib/gthrun's (its requirements.txt, or the CUDA sets on Windows and Linux), since
# gthrl imports gthrun and must run on the same pins; on Windows GTHRUN_PYTHON names a CPython
# 3.12 python.exe. lib/gthrun/check.sh says why, and what Linux needs.
#
# Everything it builds lives in runs/gthrl/ (git-ignored): a pinned uv, the venv, the harness at
# HARNESS_COMMIT with its extension module (release) and its test core, which the tests train on.
# GTHRL_HARNESS_DIR=<a harness checkout> builds that checkout instead, as it stands, for working
# against harness branches not yet on main; the committed pin is always a main commit.
#
# The Pong smoke needs the harness's data directory (GTHRL_DATA_DIR: cores/ale_libretro.<ext>)
# and a ROM directory holding pong.bin (GTH_ROM_DIR: ale-py 0.12.1's ale_py/roms, from a venv;
# the harness's docs/roms.md, "Atari ROMs").
set -euo pipefail

HARNESS_COMMIT=993122e25bfa6c8a2817238352a67f538c3afd50  # main: Gunhed's stage position, sections, weapon and ships in memory (FBNeo ec95617, with its hashes)
UV_VERSION=0.13.10
# The same version for Linux, as its wheel: a rented machine's Python may lack venv and pip.
UV_LINUX_WHEEL=https://files.pythonhosted.org/packages/8b/99/fad906311e48fce22e4db71ee4c3df29bdb17b29eb36878f52b8dcd79237/uv-0.13.10-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl
UV_LINUX_SHA256=7cc9c41b43d583e34c781fd3446405b06e9c5fa2db468ce2a534d353db6429e5
HARNESS_URL="${GTH_HARNESS_URL:-https://github.com/zoey-youssef/game-transformer-harness.git}"

HERE="$(cd "$(dirname "$0")" && pwd -P)"
REPO="$(cd "$HERE/../.." && pwd -P)"
RUNS="$REPO/runs/gthrl"
mkdir -p "$RUNS"

MODE=test
case "${1:-}" in
  "") ;;
  --setup) MODE=setup ;;
  --mps) MODE=mps ;;
  --cuda) MODE=cuda ;;
  *) echo "usage: $0 [--setup | --mps | --cuda]" >&2; exit 2 ;;
esac

# Platform: macOS arm64 (gthrun's requirements.txt: the Mac and CI), Windows under Git Bash
# (gthrun's requirements-windows-cuda.txt: TheaterPC) or Linux x86_64 (gthrun's
# requirements-linux-cuda.txt: CI and rented GPU machines).
case "$(uname -s)" in
  Darwin)
    WINDOWS=0 LINUX=0 BIN=bin EXE= REQS="$REPO/lib/gthrun/requirements.txt"
    sha() { shasum "$1"; } ;;
  MINGW* | MSYS*)
    WINDOWS=1 LINUX=0 BIN=Scripts EXE=.exe REQS="$REPO/lib/gthrun/requirements-windows-cuda.txt"
    : "${GTHRUN_PYTHON:?set GTHRUN_PYTHON to a CPython 3.12 python.exe (lib/gthrun/check.sh)}"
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
    WINDOWS=0 LINUX=1 BIN=bin EXE= REQS="$REPO/lib/gthrun/requirements-linux-cuda.txt"
    sha() { sha1sum "$1"; } ;;
  *)
    echo "the pins are resolved for macOS arm64, Windows x86_64 and Linux x86_64 only (README.md, \"Testing\")" >&2
    exit 2 ;;
esac
if [ "$MODE" = cuda ] && [ "$WINDOWS$LINUX" = 00 ]; then
  echo "--cuda needs a CUDA venv: run it on TheaterPC or on a Linux machine with an NVIDIA GPU" >&2
  exit 2
fi
if [ "$MODE" = mps ] && [ "$WINDOWS$LINUX" != 00 ]; then
  echo "--mps needs macOS (Apple's GPU)" >&2
  exit 2
fi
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

# 3. The harness: the pinned commit (a shallow fetch of it, never edited), or GTHRL_HARNESS_DIR
#    as it stands. The build stamp names the commit, plus a hash of the diff for a dirty
#    local checkout, so a change there rebuilds.
if [ -n "${GTHRL_HARNESS_DIR:-}" ]; then
  H="$(cd "$GTHRL_HARNESS_DIR" && pwd -P)"
  BUILD_ID="local-$(git -C "$H" rev-parse HEAD)-$( (git -C "$H" diff HEAD; git -C "$H" status --porcelain) | sha /dev/stdin | cut -c1-12)"
  echo "check.sh: building the harness from $H ($BUILD_ID), not the pinned $HARNESS_COMMIT" >&2
else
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
  BUILD_ID="$HARNESS_COMMIT"
fi

# 4. Its extension module into the venv (editable, so gtharness finds the checkout's games/)
#    and its test core, in a target dir of their own.
CARGO_TARGET_DIR="$(native "$RUNS/harness-target")"
export CARGO_TARGET_DIR
BUILT="$VENV/.harness-$BUILD_ID"
if [ ! -f "$BUILT" ]; then
  rm -f "$VENV"/.harness-*
  (cd "$H" && VIRTUAL_ENV="$(native "$VENV")" PATH="$VENV/$BIN:$RUNS/.boot/$BIN:$PATH" \
    "$VENV/$BIN/maturin$EXE" develop --quiet --release --uv)
  touch "$BUILT"
fi
TESTCORE="$(cd "$H" && PATH="$VENV/$BIN:$PATH" cargo build --quiet --release --locked \
  -p gth-testcore --message-format=json \
  | "$PY" -c 'import json, sys
for line in sys.stdin:
    m = json.loads(line) if line.startswith("{") else {}
    for f in m.get("filenames", []) if m.get("reason") == "compiler-artifact" else []:
        name = f.replace("\\", "/").rsplit("/", 1)[-1]
        if name.removeprefix("lib").startswith("gth_testcore.") and name.endswith((".so", ".dylib", ".dll")):
            print(f.replace("\\", "/"))')"
test -f "$TESTCORE"
"$PY" -c "import gtharness.vecenv"

[ "$MODE" = setup ] && exit 0

# 5. The CPU tests. tests/conftest.py puts lib/ on sys.path, as an experiment's bootstrap does;
#    PYTHONPATH is cleared so nothing else is found through it.
unset PYTHONPATH
export PYTHONDONTWRITEBYTECODE=1 GTHRL_TESTCORE="$TESTCORE"
"$PY" -m pytest -q -p no:cacheprovider "$HERE/tests"

# 6. The GPU smoke: a few thousand steps of Pong under CleanRL's protocol through the harness,
#    under a hard memory cap, writing its summary (steps per second, peak memory) to runs/gthrl/.
if [ "$MODE" = mps ] || [ "$MODE" = cuda ]; then
  : "${GTHRL_DATA_DIR:?set GTHRL_DATA_DIR to the harness data directory (its cores/)}"
  : "${GTH_ROM_DIR:?set GTH_ROM_DIR to a directory holding pong.bin (ale-py 0.12.1)}"
  # The guard counts private memory: commit charge on Windows, where CUDA torch alone commits
  # about 6.5 GB at start (README.md, "Memory"). On Linux it hasn't been measured yet, so the
  # looser cap goes there too.
  if [ "$WINDOWS$LINUX" != 00 ]; then SMOKE_CAP_GB=10; else SMOKE_CAP_GB=4; fi
  "$PY" -I "$HERE/train_atari.py" --game atari-pong --out "$(native "$RUNS")/pong-smoke-$MODE-$(date +%Y%m%dT%H%M%S)" \
    --data-dir "$(native "$GTHRL_DATA_DIR")" --rom-dir "$(native "$GTH_ROM_DIR")" \
    --device "$MODE" --encoder nature --recurrent none --num-envs 8 --spin-wait 0.002 \
    --total-steps 4096 --seed 1 --ram-cap-gb "$SMOKE_CAP_GB" --checkpoint-every 2
fi
