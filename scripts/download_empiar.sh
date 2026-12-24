#!/usr/bin/env bash
# Parallel, resumable HTTPS download of an EMPIAR entry's data/ directory.
#
# Usage: download_empiar.sh <entry-number> <dest-dir> [parallel=32] [passes=3]
#   e.g. download_empiar.sh 10853 /mnt/cryosparc-data/raw/EMPIAR-10853 32
#
# - Skips files whose local size already matches the server's Content-Length.
# - Resumes partial files (curl -C -); restarts stalled transfers.
# - Repeats up to <passes> times until every file matches.
# - Logs to <dest-dir>/.download/: files.txt, ok.log, failed.log, run.log
set -euo pipefail

ENTRY=$1
DEST=$2
P=${3:-32}
PASSES=${4:-3}
BASE="https://ftp.ebi.ac.uk/empiar/world_availability/${ENTRY}/data"
LOGDIR="$DEST/.download"
mkdir -p "$DEST" "$LOGDIR"

log() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOGDIR/run.log"; }

# EBI refuses connections when too many open at once: retry every error with a
# delay, and jitter each worker's start so the parallel streams don't open together.
RETRY=(--retry 10 --retry-delay 20 --retry-all-errors --retry-connrefused)
export RETRY_STR="${RETRY[*]}"

fetch() {
  local f=$1 url="$BASE/$1" out="$DEST/$1" size have i
  local -a RETRY; read -ra RETRY <<< "$RETRY_STR"
  sleep $(( RANDOM % 15 ))
  size=$(curl -fsSI "${RETRY[@]}" "$url" | tr -d '\r' \
         | awk 'tolower($1)=="content-length:" {print $2}' | tail -1) || true
  if [[ -z $size ]]; then echo "$f no-content-length" >> "$LOGDIR/failed.log"; return 0; fi

  have=$(stat -c %s "$out" 2>/dev/null || echo 0)
  if [[ $have == "$size" ]]; then echo "$f" >> "$LOGDIR/ok.log"; return 0; fi
  (( have > size )) && rm -f "$out"

  for i in 1 2 3 4 5; do
    curl -fsS -C - "${RETRY[@]}" --connect-timeout 30 \
         --speed-limit 10000 --speed-time 120 -o "$out" "$url" && break
    sleep 30
  done

  have=$(stat -c %s "$out" 2>/dev/null || echo 0)
  if [[ $have == "$size" ]]; then echo "$f" >> "$LOGDIR/ok.log"
  else echo "$f size-mismatch have=$have want=$size" >> "$LOGDIR/failed.log"; fi
}
export -f fetch
export BASE DEST LOGDIR

curl -fsS --retry 5 "$BASE/" | grep -oE 'href="[^"?/][^"]*"' \
  | sed 's/^href="//; s/"$//' | sort -u > "$LOGDIR/files.txt"
total=$(wc -l < "$LOGDIR/files.txt")
log "EMPIAR-$ENTRY: $total files listed; $P parallel; dest $DEST"

for pass in $(seq 1 "$PASSES"); do
  : > "$LOGDIR/ok.log"; : > "$LOGDIR/failed.log"
  log "pass $pass start"
  xargs -a "$LOGDIR/files.txt" -P "$P" -I{} bash -c 'fetch "$1"' _ {}
  nfail=$(wc -l < "$LOGDIR/failed.log")
  log "pass $pass done: $(wc -l < "$LOGDIR/ok.log")/$total ok, $nfail failed"
  (( nfail == 0 )) && { log "COMPLETE"; exit 0; }
done
log "INCOMPLETE after $PASSES passes; see $LOGDIR/failed.log and re-run to retry"
exit 1
