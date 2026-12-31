#!/bin/bash
# On the Mac: submit.sh prepare <color-timing's state folder on the PC> <power-habit's> | checks | smoke | made-up | card | measure | trial <the speed test's folder, measure-...> | train | on <end>   [dry, as the last word: prints what would go to the PC]
# prepare: the job's script, the bundle, a checkout for the chain and its config, for this branch's head. Nothing goes to the PC.
# The others queue one job of family-psikyo on TheaterPC, only when the Supervisor says so; checks, card and smoke copy the branch there first, and the job that runs first makes the checkout.
# checks is card, made-up, measure and smoke in one job, ending at the first that fails. on 10000000 <approval id> goes on after the job stopped itself at 5M: the entry of the approvals ledger is checked first and used up once the job is queued. train (to 10M) and on <end> (20000000 or later) each wait for Zoey's yes, which the Supervisor passes on.
# prepare's two folders are the stored Gunbird runs' state folders as the PC's bash names them (/d/research/...): they are only read there, and no machine's path is kept in the repo.
# trial: copies the speed test's logs from the PC and sends the alarm in them; `train` needs one of the last 12 hours, and puts its job into the chain's config. Start the chain once it trains.
set -eu
W=$(cd "$(dirname "$0")/../../../.." && pwd -P); ID=2026-12-31-family-psikyo; T=$HOME/code/.supervisor/tmp/family-psikyo; O=$T/pc; C=$T/checkout; CONF=$T/chain/config.json
PY=/Applications/Xcode.app/Contents/Developer/usr/bin/python3; CHAIN=$C/experiments/$ID/chain/family_chain.py; B='C:\Program Files\Git\bin\bash.exe'; DIR='D:\research\boss-survival'
M=${1:-}; DRY=; for a in "$@"; do [ "$a" != dry ] || DRY=1; done
S=$(git -C "$W" rev-parse --short=8 HEAD); F=fp-$S.sh
[ -z "$(git -C "$W" status --porcelain)" ] || { echo "uncommitted changes"; exit 1; }
run() { if [ -n "$DRY" ]; then printf '%q ' "$@"; echo; else "$@"; fi; }
if [ "$M" = prepare ]; then
  mkdir -p "$O" "$T/chain"
  case "${2:-}${3:-}" in /d/*/d/*) ;; *) echo "prepare needs the two state folders on the PC, as /d/..."; exit 1 ;; esac
  sed -e "s/@SHA@/$S/g" -e "s|@COLOR_TIMING@|$2|" -e "s|@POWER_HABIT@|$3|" "$W/experiments/$ID/chain/pc/job.sh.in" > "$O/$F"; bash -n "$O/$F"
  git -C "$W" bundle create -q "$O/fp-$S.bundle" exp-family-psikyo; git -C "$W" bundle verify -q "$O/fp-$S.bundle"
  [ -e "$C" ] || git clone -q --shared --branch exp-family-psikyo "$W" "$C"
  git -C "$C" fetch -q origin; git -C "$C" checkout -q --detach "$S"
  "$PY" - "$CONF" "$S" "$T" "$ID" <<'P'
import json, os, sys
path, sha, t, name = sys.argv[1:]
json.dump({"dir": t + "/chain", "host": "theaterpc", "runs": "D:/research/boss-survival/fp-%s/runs/%s" % (sha, name), "job": None, "launch": [sys.executable, t + "/checkout/tools/pc/launch.py", "status", "--json"],
           "watch": os.path.expanduser("~/.claude/skills/orchestrate/watch.py"), "notify": "main", "games": "%s/checkout/runs/%s/games" % (t, name)}, open(path, "w"), indent=1)
P
  echo "prepared $S"; exit 0
fi
[ -e "$O/$F" ] && [ -e "$O/fp-$S.bundle" ] && grep -q "fp-$S/" "$CONF" && [ "$(git -C "$C" rev-parse --short=8 HEAD)" = "$S" ] || { echo "nothing prepared for $S: submit.sh prepare"; exit 1; }
queue() { run "$PY" "$C/tools/pc/launch.py" submit --name "family-psikyo-$1-$S" --cwd "$DIR" "${@:2}"; }
case "$M" in
  checks|smoke|card) run scp -q "$O/$F" "$O/fp-$S.bundle" theaterpc:D:/research/boss-survival/; queue "$M" -- "$B" "$F" "$M" ;;
  made-up) queue made-up -- "$B" "$F" made-up ;;
  measure) queue measure -- "$B" "$F" measure ;;
  trial) case "${2:-}" in measure-*) ;; *) echo "trial needs the speed test's folder"; exit 1 ;; esac; run "$PY" "$CHAIN" "$CONF" trial "D:/research/boss-survival/fp-$S/runs/$ID/$2/state" ;;
  train|on)
    END=; if [ "$M" = on ]; then END=${2:-}; case "$END" in *[!0-9]*|""|0*) echo "on needs the end in frames, written plainly, such as 20000000"; exit 1 ;; esac; fi
    "$PY" -c 'import json, sys, time; sys.exit(time.time() - json.load(open(sys.argv[1]))["t"] > 12 * 3600)' "$T/chain/trial.json" 2>/dev/null || [ -n "$DRY" ] || { echo "no alarm was tried in the last 12 hours: submit.sh trial <folder>"; exit 1; }
    # on to 10M is on after a stop at 5M: Zoey's word alone, by an entry of the approvals ledger that names this step. It is checked first, with its text shown, and used up last, once the chain can
    # go on and the PC has taken the job. Read what `check` prints before the job trains: exit 0 says only that the message is real.
    AP=("$PY" "$HOME/.claude/skills/orchestrate/approval.py"); ID_=; FOR=(--for research-exp-family-psikyo --repo "$W" --sha "$(git -C "$W" rev-parse HEAD)")
    if [ "$M" = on ] && [ "$END" -le 10000000 ]; then
      [ "$END" -eq 10000000 ] || { echo "on goes to 10000000 after a stop at 5M, or to a later end"; exit 1; }
      ID_=${3:-}; case "$ID_" in ""|dry) echo "on 10000000 needs the approval's id: submit.sh on 10000000 <id>"; exit 1 ;; esac
      run "${AP[@]}" check "$ID_" "${FOR[@]}"
    fi
    [ "$M" = train ] || run "$PY" "$CHAIN" "$CONF" can-go "$END"   # refused unless every pair is at the frame before, or after a stop that nothing gets over; nothing is written yet
    OUT=$(queue "$M" --resume-cmd "$B" "$F" "$M" $END --resume --end-resume --max-resumes 40 -- "$B" "$F" "$M" $END); echo "$OUT"
    [ "$M" = train ] || run "$PY" "$CHAIN" "$CONF" go "$END"       # the Mac's chain follows to the same end
    [ -z "$ID_" ] || run "${AP[@]}" use "$ID_" "${FOR[@]}"
    [ -n "$DRY" ] || "$PY" -c 'import json, sys; c = json.load(open(sys.argv[1])); c["job"] = sys.argv[2]; json.dump(c, open(sys.argv[1], "w"), indent=1)' "$CONF" "$(echo "$OUT" | tail -1)" ;;
  *) sed -n 2,6p "$0"; exit 1 ;;
esac
