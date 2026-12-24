#!/usr/bin/env bash
# Start the lead session and keep restarting it until the hand-in is complete.
#
#   ./run_lead.sh /path/to/run
#
# Deliberately small: no usage-limit handling, no accounting, no per-run
# containers. Read it, then adapt it -- the one thing you should NOT drop is
# CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 (see 04_RUNNING.md).
set -euo pipefail

RUN=${1:?usage: run_lead.sh /path/to/run}
RUN=$(cd "$RUN" && pwd)
MODEL=${MODEL:-claude-opus-5-5}
MAX_CONT=${MAX_CONT:-20}
LOGS="$RUN/.harness"; mkdir -p "$LOGS"

export CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0   # don't reap the lead's background waits
export CLAUDE_CODE_AUTO_COMPACT_WINDOW=${CLAUDE_CODE_AUTO_COMPACT_WINDOW:-200k}

TOOLS=Bash,Edit,Read,Write,NotebookEdit,Agent
COMMON=(--model "$MODEL" --output-format stream-json --verbose
        --dangerously-skip-permissions
        --settings "$RUN/.claude/settings.json"
        --tools "$TOOLS"
        --append-system-prompt "$(cat "$RUN/ORG.md")")

session_id_of() {   # first stream-json event carries it
  head -1 "$1" | python3 -c 'import json,sys
try: print(json.load(sys.stdin).get("session_id",""))
except Exception: print("")'
}

handin_ok() {       # replace with your own check -- this is the minimum
  local d="$RUN/deliverables"
  [ -e "$RUN/DONE" ] || return 1
  [ -f "$d/README.md" ] || { echo "missing deliverables/README.md"; return 1; }
  [ -f "$d/route.md" ] || { echo "missing deliverables/route.md"; return 1; }
  ls "$d"/*.mrc >/dev/null 2>&1 || { echo "no map (.mrc) in deliverables/"; return 1; }
  return 0
}

cd "$RUN"
n=0
log="$LOGS/stream.000.jsonl"
echo "[$(date -Is)] kickoff -> $log"
claude -p "$(cat KICKOFF.txt)" "${COMMON[@]}" > "$log" 2> "$LOGS/stderr.000.log" || true
SID=$(session_id_of "$log")
[ -n "$SID" ] || { echo "no session id in the stream; cannot continue" >&2; exit 1; }
echo "[$(date -Is)] session $SID ended"

while :; do
  if missing=$(handin_ok); then
    echo "[$(date -Is)] hand-in complete after $n continuation(s)"; exit 0
  fi
  n=$((n+1))
  if [ "$n" -gt "$MAX_CONT" ]; then
    echo "[$(date -Is)] giving up after $MAX_CONT continuations; last check said: $missing" >&2; exit 2
  fi
  # Tell it what the checker found, so a continuation is not just "try again".
  prompt="$(cat CONTINUE.txt)"
  [ -n "$missing" ] && prompt="$prompt"$'\n\n'"The hand-in check is still failing: $missing"
  log=$(printf '%s/stream.%03d.jsonl' "$LOGS" "$n")
  echo "[$(date -Is)] continuation $n -> $log"
  claude -p --resume "$SID" "$prompt" "${COMMON[@]}" \
      > "$log" 2> "$(printf '%s/stderr.%03d.log' "$LOGS" "$n")" || true
  echo "[$(date -Is)] session $SID ended (continuation $n)"
done
