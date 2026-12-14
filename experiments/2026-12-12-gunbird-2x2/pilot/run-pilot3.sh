#!/usr/bin/env bash
# Starts pilot3.py on TheaterPC (plan.md, "Plan changes"): `run-pilot3.sh go`. Without `go` it only
# makes its checks. Never resumed by the launcher.
# Exit 91 to 93: not the clone or script expected. 94: a run is live, or that can't be told.
# 95: the checks passed and nothing was started. 96: PILOT3_LOOK, which is for testing, is set.
set -u
R=/d/research/gunbird-2x2/run-a5081b9
cd "$R" || exit 91
[ "$(git rev-parse HEAD)" = a5081b9ba0865d3a909ddc36af229a5fe77a52e1 ] && [ -z "$(git status --porcelain)" ] || exit 92
[ "$(sha256sum /d/research/gunbird-2x2/pilot3.py | cut -d' ' -f1)" = 64fe88102946b2705af9fda2b72bb83d8d819519cee64bd42accada1c07ea0c5 ] || exit 93
# Refuses unless the query worked (it must find this very shell) and no python under D:\research runs. Fails closed.
N="$(powershell -NoProfile -Command "\$ErrorActionPreference='Stop'; \$b=@(Get-Process bash).Count; \$p=@(Get-Process | Where-Object { \$_.ProcessName -eq 'python' -and (-not \$_.Path -or \$_.Path -like '${PILOT3_LOOK:-D:\\research}\\*') }).Count; if (\$b -lt 1) { throw 'blind' }; 'python=' + \$p" 2>&1 | tr -d '\r')"
[ "$N" = "python=0" ] || { echo "refused: $N"; exit 94; }
[ "${1:-}" = go ] || { echo "checks passed; only 'go' starts the pilot"; exit 95; }
[ -z "${PILOT3_LOOK:-}" ] || exit 96
export UV_OFFLINE=1
date -u +"pilot start %FT%TZ"
"runs/2026-12-12-gunbird-2x2/.venv/Scripts/python.exe" -I -B -u -X utf8 'D:\research\gunbird-2x2\pilot3.py' 'D:\research\gunbird-2x2\run-a5081b9' 'D:\research\gunbird-2x2\pilot3' 'D:\research\demos\gunbird' 'D:\research\gth\data' 'D:\research\roms'; P=$?
echo "PILOT_EXIT=$P"; date -u +"pilot end %FT%TZ"; exit $P
