#!/usr/bin/env bash
# gunbird-2x2 goes on at 0d8a456 (lstm-kick with its longer phase 1) in a copy of run-a5081b9's run folder; always with --resume.
# `go-run-0d8a456.sh --resume` continues it.
set -u
R=/d/research/gunbird-2x2/run-0d8a456
cd "$R" || exit 91
[ "$(git rev-parse HEAD)" = 0d8a456df7cdf7d808d97810fbd239e946e6fc8f ] && [ -z "$(git status --porcelain)" ] || exit 92
grep -q '"status": *"succeeded"' /d/research/launch/done/20261214T050840Z-gunbird-2x2-smoke-0d8a456/state.json || { echo "the CUDA smoke didn't pass"; exit 97; }
PY0="$(cat /d/research/tools/python312.txt)"
export PYTHON_BASE="$PY0" GTHRUN_PYTHON="$PY0" UV=/d/research/first-loop/run-c648ac1/runs/gthrl/.boot/Scripts/uv.exe UV_OFFLINE=1
[ -x "$UV" ] || exit 96
# Only ever a resume of the run folder with the four seed-1 runs done: otherwise nothing starts.
[ "${1:-}" = --resume ] && [ -s runs/2026-12-12-gunbird-2x2/invocations.jsonl ] && [ -f /d/research/gunbird-2x2/move-0d8a456.json ] || exit 98
for r in stack lstm stack-kick lstm-kick; do [ -s "runs/2026-12-12-gunbird-2x2/state/runs/$r-seed1/done.json" ] || exit 98; done
date -u +"run start %FT%TZ $*"
bash experiments/2026-12-12-gunbird-2x2/run.sh --device cuda --data-dir 'D:\research\gth\data' --rom-dir 'D:\research\roms' --demos 'D:\research\demos\gunbird' --checkpoints-dir 'D:\research\checkpoints' --ram-cap-gb 26 --exploratory --lstm-norm yes "$@"; S=$?
echo "RUN_EXIT=$S"; date -u +"run end %FT%TZ"
exit $S
