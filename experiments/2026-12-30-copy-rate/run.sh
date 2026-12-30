#!/usr/bin/env bash
# The experiment in plan.md, scaffolded by `kb.py new experiment` (docs/experiments.md, "Starting
# an experiment"). Every mode runs the checks in src/checks/ first.
#   run.sh                 the full run; writes results.json and results.md next to plan.md.
#   run.sh --smoke         the whole run, small, on the CPU; writes only under runs/<id>/smoke/
#                          (exploratory: verdicts recorded as inconclusive).
#   run.sh --resume        continues an interrupted run (with --smoke, an interrupted smoke).
#   run.sh --exploratory   a full run on a dirty tree; every verdict recorded as inconclusive.
# Other arguments go to src/main.py. The full run needs, none of it in the repo:
#   --device mps --teachers GAME=STATE... --data-dir D --rom-dir R     and the teachers' stored games in runs/<id>/games/<game>/ (or --games F).
#   The same command goes on after a stop, a crash or a restart of the Mac. News: runs/<id>/full/news/; log.txt and status.txt beside it.
#   --stage speed          60 updates of each kind of step, for the time and the memory.
#   --rehearse             the whole plan on the real games with a few updates, some minutes; results only under runs/<id>/.
#   --stage more --networks B --starts 1 2 3     further starts after the run's end (plan.md, "Outcomes").
# While it runs, from any terminal:
#   run.sh --pause         it saves itself and leaves the graphics card and the memory, within seconds; run.sh --go goes on.
#                          Going on draws the pictures since the last 500 updates again: up to some minutes without a new line.
#                          What has nothing to save begins again: prepare (a minute) and the memory check (half an hour).
#   run.sh --stop          it saves itself and ends.
#   run.sh --status        how far it is.
# Environment (optional):
#   PYTHON_BASE   the Python the venv is built from (python -m venv); default: Python
#                 $PYTHON_VERSION through uv, the version lib/gthrun's pins are for.
#   UV            the uv to use; default: uv on PATH, else uv $UV_VERSION installed under
#                 runs/<id>/.boot. Needed only to build the venv without PYTHON_BASE, or to
#                 install a non-empty requirements.txt.
#   GTH_HARNESS_URL  where check.sh fetches the harness from (default: GitHub); a local checkout works.
# Works under macOS bash 3.2 and Git Bash on Windows.

set -euo pipefail

UV_VERSION=0.13.10
PYTHON_VERSION=3.12
HERE="$(cd "$(dirname "$0")" && pwd -P)"
EXP_ID="$(basename "$HERE")"
REPO="$(cd "$HERE/../.." && pwd -P)"
RUNS="$REPO/runs/$EXP_ID"
mkdir -p "$RUNS/logs"

# 0. A word to a run that is going (src/copying/chain.py reads the file HALT).
case "${1:-}" in
  --pause) echo pause > "$RUNS/HALT"; echo "it will pause after this update"; exit 0 ;;
  --stop) echo stop > "$RUNS/HALT"; echo "it will stop after this update"; exit 0 ;;
  --go) rm -f "$RUNS/HALT"; echo "it goes on"; exit 0 ;;
  --status) cat "$RUNS/full/status.txt"; exit 0 ;;
esac

native() { if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"; else printf '%s' "$1"; fi; }
venv_python() { if [ -x "$1/Scripts/python.exe" ]; then echo "$1/Scripts/python.exe"; else echo "$1/bin/python"; fi; }
# Whether requirements.txt has a line that isn't blank or a comment.
has_reqs() { grep -Eqv '^[[:space:]]*(#.*)?$' "$1"; }

MODE=full
for a in "$@"; do
  case "$a" in
    --smoke) MODE=smoke ;;
  esac
done

# The full run downloads nothing (plan.md, "Budget"): a package missing from uv's cache stops it.
if [ "$MODE" = full ]; then export UV_OFFLINE=1; fi

# 1. uv, only when something needs it.
REQS="$HERE/requirements.txt"
uv=
if [ -z "${PYTHON_BASE:-}" ] || has_reqs "$REQS"; then
  if [ -n "${UV:-}" ]; then
    uv="$UV"
  elif command -v uv >/dev/null 2>&1; then
    uv="$(command -v uv)"
  else
    if [ ! -x "$(venv_python "$RUNS/.boot")" ]; then python3 -m venv "$RUNS/.boot"; fi
    if [ -x "$RUNS/.boot/Scripts/uv.exe" ]; then uv="$RUNS/.boot/Scripts/uv.exe"; else uv="$RUNS/.boot/bin/uv"; fi
    if [ ! -x "$uv" ]; then "$(venv_python "$RUNS/.boot")" -m pip install "uv==$UV_VERSION"; fi
  fi
  "$uv" --version
  # gthrun.results.pip_freeze records env.packages through the uv on PATH.
  PATH="$(dirname "$uv"):$PATH"
  export PATH
fi

# 2. The venv, rebuilt when requirements.txt or the way it is built changes. CUDA 12.8 torch
#    wheels where an NVIDIA driver is present. No --quiet, so the log shows what was downloaded.
VENV="$RUNS/.venv"
BUILD="${PYTHON_BASE:-uv-python-$PYTHON_VERSION}"
STAMP="$VENV/.stamp-$(printf '%s\n%s\n' "$(git hash-object "$REQS")" "$BUILD" | git hash-object --stdin | cut -c1-12)"
if [ ! -x "$(venv_python "$VENV")" ] || [ ! -f "$STAMP" ]; then
  rm -rf "$VENV"
  if [ -n "${PYTHON_BASE:-}" ]; then
    "$PYTHON_BASE" -m venv --without-pip "$(native "$VENV")"
  else
    "$uv" venv --python "$PYTHON_VERSION" "$(native "$VENV")"
  fi
  if has_reqs "$REQS"; then
    if command -v nvidia-smi >/dev/null 2>&1; then TORCH_BACKEND=(--torch-backend cu128); else TORCH_BACKEND=(); fi
    "$uv" pip install --python "$(native "$(venv_python "$VENV")")" ${TORCH_BACKEND[@]+"${TORCH_BACKEND[@]}"} -r "$(native "$REQS")"
  fi
  touch "$STAMP"
fi
PY="$(venv_python "$VENV")"

# 2b. Every stage trains or plays through lib/gthrl: its check.sh builds the harness at its pinned commit under
#     runs/gthrl/, and a .pth puts it on this venv's path.
SITE="$("$PY" -I -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')"
rm -f "$SITE/game-token-harness.pth"
bash "$REPO/lib/gthrl/check.sh" --setup
native "${GTHRL_HARNESS_DIR:-$REPO/runs/gthrl/harness}/python" > "$SITE/game-token-harness.pth"

# One BLAS thread in every process: OpenBLAS sizes its buffers by the core count, and the memory
# guard counts them for every environment (2026-12-15-gunbird-gamma's run.sh).
OPENBLAS_NUM_THREADS=1
export OPENBLAS_NUM_THREADS

# Hypothesis keeps its example database under runs/, not in the tree (which would make it dirty).
HYPOTHESIS_STORAGE_DIRECTORY="$(native "$RUNS/.hypothesis")"
export HYPOTHESIS_STORAGE_DIRECTORY

# 3. Run. -I keeps the cwd, user site and PYTHON* variables out (the bootstrap in src/main.py puts
#    src/ and lib/ on sys.path); -B writes no bytecode into src/; -X utf8 makes text IO UTF-8 on
#    Windows too; -u keeps the log current.
"$PY" -I -B -u -X utf8 "$(native "$HERE/src/main.py")" "$@" 2>&1 | tee "$RUNS/logs/$(date +%Y%m%dT%H%M%S)-$MODE.log"
exit "${PIPESTATUS[0]}"
