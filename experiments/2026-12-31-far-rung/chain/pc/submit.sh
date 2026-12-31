#!/bin/bash
# On the Mac: submit.sh prepare | smoke | made-up | card | measure <pair> | control | trial <the speed test's folder, measure-...> | train | resume   [dry, as the last word: prints what would go to the PC]
# prepare: the job's script, the bundle, a checkout for the chain and its config, for this branch's head. Nothing goes to the PC.
# The others queue one job of far-rung on TheaterPC, only when the Supervisor says so; smoke copies the branch there first. train and resume wait for Zoey's yes, which the Supervisor passes on.
# trial: copies the speed test's logs from the PC and sends the alarm in them; `train` needs one of the last 12 hours, and puts its job into the chain's config. Start the chain once it trains.
set -eu
W=$(cd "$(dirname "$0")/../../../.." && pwd -P); ID=2026-12-31-far-rung; T=$HOME/code/.supervisor/tmp/far-rung; O=$T/pc; C=$T/checkout; CONF=$T/chain/config.json
PY=/Applications/Xcode.app/Contents/Developer/usr/bin/python3; CHAIN=$C/experiments/$ID/chain/far_chain.py; B='C:\Program Files\Git\bin\bash.exe'; DIR='D:\research\boss-survival'
M=${1:-}; DRY=; for a in "$@"; do [ "$a" != dry ] || DRY=1; done
S=$(git -C "$W" rev-parse --short=8 HEAD); F=fr-$S.sh
[ -z "$(git -C "$W" status --porcelain)" ] || { echo "uncommitted changes"; exit 1; }
run() { if [ -n "$DRY" ]; then printf '%q ' "$@"; echo; else "$@"; fi; }
if [ "$M" = prepare ]; then
  mkdir -p "$O" "$T/chain"
  sed "s/@SHA@/$S/g" "$W/experiments/$ID/chain/pc/job.sh.in" > "$O/$F"; bash -n "$O/$F"
  git -C "$W" bundle create -q "$O/fr-$S.bundle" exp-far-rung; git -C "$W" bundle verify -q "$O/fr-$S.bundle"
  [ -e "$C" ] || git clone -q --shared --branch exp-far-rung "$W" "$C"
  git -C "$C" fetch -q origin; git -C "$C" checkout -q --detach "$S"
  "$PY" - "$CONF" "$S" "$T" "$ID" <<'P'
import json, os, sys
path, sha, t, name = sys.argv[1:]
json.dump({"dir": t + "/chain", "host": "theaterpc", "runs": "D:/research/boss-survival/fr-%s/runs/%s" % (sha, name), "job": None, "launch": [sys.executable, t + "/checkout/tools/pc/launch.py", "status", "--json"],
           "watch": os.path.expanduser("~/.claude/skills/orchestrate/watch.py"), "notify": "main", "games": "%s/checkout/runs/%s/games" % (t, name)}, open(path, "w"), indent=1)
P
  echo "prepared $S"; exit 0
fi
[ -e "$O/$F" ] && [ -e "$O/fr-$S.bundle" ] && grep -q "fr-$S/" "$CONF" && [ "$(git -C "$C" rev-parse --short=8 HEAD)" = "$S" ] || { echo "nothing prepared for $S: submit.sh prepare"; exit 1; }
queue() { run "$PY" "$C/tools/pc/launch.py" submit --name "far-rung-$1-$S" --cwd "$DIR" "${@:2}"; }
case "$M" in
  smoke) run scp -q "$O/$F" "$O/fr-$S.bundle" theaterpc:D:/research/boss-survival/; queue smoke -- "$B" "$F" smoke ;;
  made-up) queue made-up -- "$B" "$F" made-up ;;
  card) queue card -- "$B" "$F" card ;;
  measure) case "${2:-}" in taught|fresh) ;; *) echo "measure needs the pair: taught or fresh"; exit 1 ;; esac; queue "measure-$2" -- "$B" "$F" measure "$2" ;;
  control) queue control --resume-cmd "$B" "$F" control --end-resume --max-resumes 5 -- "$B" "$F" control ;;
  trial) case "${2:-}" in measure-*) ;; *) echo "trial needs the speed test's folder"; exit 1 ;; esac; run "$PY" "$CHAIN" "$CONF" trial "D:/research/boss-survival/fr-$S/runs/$ID/$2/state" ;;
  train|resume)
    "$PY" -c 'import json, sys, time; sys.exit(time.time() - json.load(open(sys.argv[1]))["t"] > 12 * 3600)' "$T/chain/trial.json" 2>/dev/null || [ -n "$DRY" ] || { echo "no alarm was tried in the last 12 hours: submit.sh trial <folder>"; exit 1; }
    OUT=$(queue train --resume-cmd "$B" "$F" train --resume --end-resume --max-resumes 20 -- "$B" "$F" train); echo "$OUT"
    [ -n "$DRY" ] || "$PY" -c 'import json, sys; c = json.load(open(sys.argv[1])); c["job"] = sys.argv[2]; json.dump(c, open(sys.argv[1], "w"), indent=1)' "$CONF" "$(echo "$OUT" | tail -1)" ;;
  *) sed -n 2,5p "$0"; exit 1 ;;
esac
