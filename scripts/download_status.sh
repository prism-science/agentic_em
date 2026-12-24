#!/usr/bin/env bash
# Progress of a download_empiar.sh run.
# Usage: download_status.sh <dest-dir>
DEST=${1:?usage: download_status.sh <dest-dir>}
L="$DEST/.download"
total=$(wc -l < "$L/files.txt")
ok=$(wc -l < "$L/ok.log")
echo "files verified this pass: $ok / $total"
echo "failed this pass:         $(wc -l < "$L/failed.log")"
echo "on disk:                  $(du -sh "$DEST" | cut -f1)"
echo "tmux:                     $(tmux ls 2>/dev/null | grep -o '^empiar[^:]*' || echo 'not running')"
echo "--- run.log"; tail -n 5 "$L/run.log"
