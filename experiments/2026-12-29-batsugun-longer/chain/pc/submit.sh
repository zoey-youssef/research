#!/bin/bash
# On the Mac: submit.sh prepare | made-up | measure | trial <the speed test's folder, measure-...> | train | resume   [dry, as the last word: prints what would go to the PC]
# prepare: the job's script, the bundle, a checkout for the chain and its config, for this branch's head. Nothing goes to the PC.
# The others queue one job of batsugun-longer on TheaterPC, only when the Supervisor says so; made-up copies the branch there first.
# train and resume ask the launcher (not when dry) for the minutes that every earlier job of this experiment took, in any folder. Start the chain once it trains, and try both pause buttons by hand.
# trial: copies the speed test's logs from the PC and sends the alarm in them; `train` needs one of the last 12 hours, and puts its job into the chain's config.
set -eu
W=$(cd "$(dirname "$0")/../../../.." && pwd -P); ID=2026-12-29-batsugun-longer; T=$HOME/code/.supervisor/tmp/batsugun-longer; O=$T/pc; C=$T/checkout; CONF=$T/chain/config.json
PY=/Applications/Xcode.app/Contents/Developer/usr/bin/python3; CHAIN=$C/experiments/$ID/chain/longer_chain.py; B='C:\Program Files\Git\bin\bash.exe'; DIR='D:\research\boss-survival'
M=${1:-}; DRY=; for a in "$@"; do [ "$a" != dry ] || DRY=1; done
S=$(git -C "$W" rev-parse --short=8 HEAD); F=bl-$S.sh
[ -z "$(git -C "$W" status --porcelain)" ] || { echo "uncommitted changes"; exit 1; }
run() { if [ -n "$DRY" ]; then printf '%q ' "$@"; echo; else "$@"; fi; }
if [ "$M" = prepare ]; then
  mkdir -p "$O" "$T/chain"
  sed "s/@SHA@/$S/g" "$W/experiments/$ID/chain/pc/job.sh.in" > "$O/$F"; bash -n "$O/$F"
  git -C "$W" bundle create -q "$O/bl-$S.bundle" exp-batsugun-longer; git -C "$W" bundle verify -q "$O/bl-$S.bundle"
  [ -e "$C" ] || git clone -q --shared --branch exp-batsugun-longer "$W" "$C"
  git -C "$C" fetch -q origin; git -C "$C" checkout -q --detach "$S"
  "$PY" - "$CONF" "$S" "$T" "$ID" <<'P'
import json, os, sys
path, sha, t, name = sys.argv[1:]
json.dump({"dir": t + "/chain", "host": "theaterpc", "remote": "D:/research/boss-survival/bl-%s/runs/%s/state-batsugun" % (sha, name), "job": None, "launch": [sys.executable, t + "/checkout/tools/pc/launch.py", "status", "--json"],
           "watch": os.path.expanduser("~/.claude/skills/orchestrate/watch.py"), "notify": "main", "games": "%s/checkout/runs/%s/games-batsugun" % (t, name), "scale": "full-4"}, open(path, "w"), indent=1)
P
  echo "prepared $S"; exit 0
fi
[ -e "$O/$F" ] && [ -e "$O/bl-$S.bundle" ] && grep -q "bl-$S/" "$CONF" && [ "$(git -C "$C" rev-parse --short=8 HEAD)" = "$S" ] || { echo "nothing prepared for $S: submit.sh prepare"; exit 1; }
queue() { run "$PY" "$C/tools/pc/launch.py" submit --name "batsugun-longer-$1-$S" --cwd "$DIR" "${@:2}"; }
case "$M" in
  made-up) run scp -q "$O/$F" "$O/bl-$S.bundle" theaterpc:D:/research/boss-survival/; queue made-up -- "$B" "$F" made-up ;;
  measure) queue measure -- "$B" "$F" measure ;;
  trial) case "${2:-}" in measure-*) ;; *) echo "trial needs the speed test's folder"; exit 1 ;; esac; run "$PY" "$CHAIN" "$CONF" trial "D:/research/boss-survival/bl-$S/runs/$ID/$2/state" ;;
  train|resume)
    "$PY" -c 'import json, sys, time; sys.exit(time.time() - json.load(open(sys.argv[1]))["t"] > 12 * 3600)' "$T/chain/trial.json" 2>/dev/null || [ -n "$DRY" ] || { echo "no alarm was tried in the last 12 hours: submit.sh trial <folder>"; exit 1; }
    AGAIN=(); [ "$M" = train ] || AGAIN=(--resume)
    MIN=MINUTES; [ -n "$DRY" ] || MIN=$("$PY" "$CHAIN" "$CONF" spent "$S"); echo "the other jobs of this experiment took $MIN minutes on the PC: they count in its 5 hours"
    OUT=$(queue train --resume-cmd "$B" "$F" train "$MIN" --resume --end-resume --max-resumes 20 -- "$B" "$F" train "$MIN" ${AGAIN[@]+"${AGAIN[@]}"}); echo "$OUT"
    [ -n "$DRY" ] || "$PY" -c 'import json, sys; c = json.load(open(sys.argv[1])); c["job"] = sys.argv[2]; json.dump(c, open(sys.argv[1], "w"), indent=1)' "$CONF" "$(echo "$OUT" | tail -1)" ;;
  *) sed -n 2,5p "$0"; exit 1 ;;
esac
