#!/usr/bin/env bash
# Starts extend.py on TheaterPC (plan.md, "Plan changes", 2026-12-15 and 2026-12-16): `run-extend.sh go`, also to go on after an
# interruption. Without `go` it only makes its checks. First a small test on the GPU, then the training and its
# games, then the replay that measures the boss fights.
# Exit 91 to 93: not the clone or scripts expected. 94: something runs, or that can't be told. 95: the checks passed
# and nothing was started. 96: the 2x2's job hasn't succeeded. 97: the GPU test failed. 98: the replay failed, with the
# training and its games done.
set -u
D=/d/research/gunbird-2x2; W='D:\research\gunbird-2x2'
cd "$D/run-0d8a456" || exit 91
[ "$(git rev-parse HEAD)" = 0d8a456df7cdf7d808d97810fbd239e946e6fc8f ] && [ -z "$(GIT_OPTIONAL_LOCKS=0 git status --porcelain -- experiments/2026-12-12-gunbird-2x2/src lib)" ] || exit 92
[ "$(sha256sum "$D/extend.py" | cut -d' ' -f1)" = befb40b8a4c314f2477beef0551cedfafbb5d2d1ac8f8edd7e7852c875b140ae ] || exit 93
[ "$(sha256sum "$D/bossfight.py" | cut -d' ' -f1)" = ba6549b086d60f5b5967b3a44ffda58f62facefcea5c8f4471bde9db1629571b ] || exit 93
grep -q '"status": *"succeeded"' /d/research/launch/done/20261214T123751Z-gunbird-2x2-run6-0d8a456/state.json || { echo "run6 hasn't succeeded"; exit 96; }
# As run-pilot3.sh: refuses unless the query worked and no python under D:\research runs. After an interruption
# the processes left get three minutes to leave.
for i in 1 2 3 4 5 6 7; do
  N="$(powershell -NoProfile -Command "\$ErrorActionPreference='Stop'; \$b=@(Get-Process bash).Count; \$p=@(Get-Process | Where-Object { \$_.ProcessName -eq 'python' -and (-not \$_.Path -or \$_.Path -like 'D:\\research\\*') }).Count; if (\$b -lt 1) { throw 'blind' }; 'python=' + \$p" 2>&1 | tr -d '\r')"
  [ "$N" = "python=0" ] && break
  [ "$i" = 7 ] && { echo "refused: $N"; exit 94; }
  [ "${LAUNCH_KIND:-}" = resume ] || { echo "refused: $N"; exit 94; }
  sleep 30
done
[ "${1:-}" = go ] || { echo "checks passed; only 'go' starts it"; exit 95; }
PY=runs/2026-12-12-gunbird-2x2/.venv/Scripts/python.exe
if [ ! -e "$D/extend-25M/state" ]; then
  date -u +"test start %FT%TZ"
  "$PY" -I -B -u -X utf8 "$W\\extend.py" test "$W\\run-0d8a456" "$W\\extend-test-$(date +%Y%m%dT%H%M%S)" "$W\\run-0d8a456\\runs\\gthrl\\harness-target\\release\\gth_testcore.dll" cuda; T=$?
  echo "TEST_EXIT=$T"; [ "$T" = 0 ] || exit 97
fi
mkdir -p "$D/extend-25M"
date -u +"extension start %FT%TZ"
"$PY" -I -B -u -X utf8 "$W\\extend.py" go "$W\\run-0d8a456" "$W\\extend-25M" 'D:\research\demos\gunbird' 'D:\research\gth\data' 'D:\research\roms' 'D:\research\checkpoints'; S=$?
echo "EXTEND_EXIT=$S"; date -u +"extension end %FT%TZ"
[ "$S" = 0 ] || exit $S
"$PY" -I -B -u -X utf8 "$W\\bossfight.py" "$W\\run-0d8a456" "$W\\extend-25M\\state" lstm-kick-seed3 "$W\\extend-25M\\bossfight.json" 'D:\research\gth\data' 'D:\research\roms' 8; B=$?
echo "BOSS_EXIT=$B"; date -u +"replay end %FT%TZ"
[ "$B" = 0 ] || exit 98
