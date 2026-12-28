#!/usr/bin/env bash
# The experiment in plan.md, scaffolded by `kb.py new experiment` (docs/experiments.md, "Starting
# an experiment"). Every mode runs the checks in src/checks/ first.
#   run.sh                 the full run; writes results.json and results.md next to plan.md.
#   run.sh --smoke         the checks alone: all else needs the ROM and recordings that aren't in the repo.
#   run.sh --resume        continues an interrupted run.
#   run.sh --exploratory   a full run on a dirty tree.
#   run.sh --games DIR    plays nothing: asks the questions of the games already in DIR (needs --where too).
# The full run needs --where <file.json>, the folders of the ROM, the emulator, the agents and their stored games.
# Environment (optional):
#   GTHRL_PYTHON  a Python with lib/gthrl's environment (below); default: built in this checkout.
# Works under macOS bash 3.2 and Git Bash on Windows.

set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd -P)"
EXP_ID="$(basename "$HERE")"
REPO="$(cd "$HERE/../.." && pwd -P)"
RUNS="$REPO/runs/$EXP_ID"
mkdir -p "$RUNS/logs"

native() { if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"; else printf '%s' "$1"; fi; }
venv_python() { if [ -x "$1/Scripts/python.exe" ]; then echo "$1/Scripts/python.exe"; else echo "$1/bin/python"; fi; }

MODE=full
for a in "$@"; do
  case "$a" in
    --smoke) MODE=smoke ;;
  esac
done

# 1. The Python. The experiment runs on lib/gthrl's own environment: the harness at its pinned commit, built with its venv by
#    lib/gthrl/check.sh --setup under runs/gthrl/. GTHRL_PYTHON: that environment's Python in another checkout, used as it is.
if [ -n "${GTHRL_PYTHON:-}" ]; then
  PY="$GTHRL_PYTHON"
else
  bash "$REPO/lib/gthrl/check.sh" --setup
  PY="$(venv_python "$REPO/runs/gthrl/.venv")"
fi

# 2. Run. -I keeps the cwd, user site and PYTHON* variables out (the bootstrap in src/main.py puts
#    src/ and lib/ on sys.path); -B writes no bytecode into src/; -X utf8 makes text IO UTF-8 on
#    Windows too; -u keeps the log current.
"$PY" -I -B -u -X utf8 "$(native "$HERE/src/main.py")" "$@" 2>&1 | tee "$RUNS/logs/$(date +%Y%m%dT%H%M%S)-$MODE.log"
exit "${PIPESTATUS[0]}"
