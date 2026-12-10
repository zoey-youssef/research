#!/usr/bin/env bash
# The checks of lib/gthrl (README.md, "Testing"). CI runs the plain form on every change to
# lib/gthrl or lib/gthrun (.github/workflows/lib-gthrl.yml); the GPU smokes stay local:
#
#   lib/gthrl/check.sh            set up (first run: ~10 min, ~1 GB) and run the CPU tests
#   lib/gthrl/check.sh --mps      also the Pong smoke on MPS (the Mac's GPU slot, held by the
#                                 caller; needs GTHRL_DATA_DIR and GTH_ROM_DIR, below)
#   lib/gthrl/check.sh --cuda     also the Pong smoke on CUDA (Windows, TheaterPC's GPU slot)
#   lib/gthrl/check.sh --setup    set up only
#
# The venv is lib/gthrun's (its requirements.txt, or requirements-windows-cuda.txt on Windows),
# since gthrl imports gthrun and must run on the same pins; on Windows GTHRUN_PYTHON names a
# CPython 3.12 python.exe (lib/gthrun/check.sh says why).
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

HARNESS_COMMIT=67031fe28f7c6b32db44d508e6f9b9b1707502f3  # main: ProcessVecEnv (vecenv), RetroEnv credits, Gunbird [reward], cached reset state
UV_VERSION=0.13.10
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

# Platform: macOS arm64 (gthrun's requirements.txt: the Mac and CI) or Windows under Git Bash
# (gthrun's requirements-windows-cuda.txt: TheaterPC).
case "$(uname -s)" in
  Darwin)
    WINDOWS=0 BIN=bin EXE= REQS="$REPO/lib/gthrun/requirements.txt"
    sha() { shasum "$1"; } ;;
  MINGW* | MSYS*)
    WINDOWS=1 BIN=Scripts EXE=.exe REQS="$REPO/lib/gthrun/requirements-windows-cuda.txt"
    : "${GTHRUN_PYTHON:?set GTHRUN_PYTHON to a CPython 3.12 python.exe (lib/gthrun/check.sh)}"
    if [ "$("$GTHRUN_PYTHON" -c 'import sys; sys.stdout.write("%d.%d" % sys.version_info[:2])')" != 3.12 ]; then
      echo "GTHRUN_PYTHON ($GTHRUN_PYTHON) isn't Python 3.12, which the pins are for" >&2
      exit 2
    fi
    sha() { sha1sum "$1"; } ;;
  *)
    echo "the pins are resolved for macOS arm64 and Windows x86_64 only (README.md, \"Testing\")" >&2
    exit 2 ;;
esac
if [ "$MODE" = cuda ] && [ "$WINDOWS" = 0 ]; then
  echo "--cuda needs the Windows CUDA venv: run it on TheaterPC" >&2
  exit 2
fi
if [ "$MODE" = mps ] && [ "$WINDOWS" = 1 ]; then
  echo "--mps needs macOS (Apple's GPU)" >&2
  exit 2
fi
native() { if [ "$WINDOWS" = 1 ]; then cygpath -m "$1"; else printf '%s\n' "$1"; fi; }

# 1. uv, pinned, bootstrapped with the system Python (Windows: GTHRUN_PYTHON).
UV="$RUNS/.boot/$BIN/uv$EXE"
if [ ! -x "$UV" ] || [ "$("$UV" --version | cut -d' ' -f2)" != "$UV_VERSION" ]; then
  if [ "$WINDOWS" = 1 ]; then "$GTHRUN_PYTHON" -m venv --clear "$RUNS/.boot"
  else /usr/bin/python3 -m venv --clear "$RUNS/.boot"; fi
  "$RUNS/.boot/$BIN/python$EXE" -m pip install --quiet --disable-pip-version-check "uv==$UV_VERSION"
fi

# 2. The venv, rebuilt when its requirements file changes.
VENV="$RUNS/.venv"
PY="$VENV/$BIN/python$EXE"
STAMP="$VENV/.reqs-$(sha "$REQS" | cut -c1-12)"
if [ ! -x "$PY" ] || [ ! -f "$STAMP" ]; then
  if [ "$WINDOWS" = 1 ]; then
    "$GTHRUN_PYTHON" -m venv --clear --without-pip "$VENV"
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
  # about 6.5 GB at start (README.md, "Memory").
  if [ "$WINDOWS" = 1 ]; then SMOKE_CAP_GB=10; else SMOKE_CAP_GB=4; fi
  "$PY" -I "$HERE/train_atari.py" --game atari-pong --out "$(native "$RUNS")/pong-smoke-$MODE-$(date +%Y%m%dT%H%M%S)" \
    --data-dir "$(native "$GTHRL_DATA_DIR")" --rom-dir "$(native "$GTH_ROM_DIR")" \
    --device "$MODE" --encoder nature --recurrent none --num-envs 8 --spin-wait 0.002 \
    --total-steps 4096 --seed 1 --ram-cap-gb "$SMOKE_CAP_GB" --checkpoint-every 2
fi
