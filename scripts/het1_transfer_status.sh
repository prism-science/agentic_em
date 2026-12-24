#!/usr/bin/env bash
# Check status of the Hfx. volcanii <source-host> -> PRISM transfer.
LOGDIR="<AGENTIC_EM_ROOT>/EXPT_HET1/.transfer"
echo "systemd unit: $(systemctl --user is-active het1-transfer 2>/dev/null || echo 'inactive')"
if [[ -f "$LOGDIR/status.json" ]]; then
  echo "--- status.json ---"
  cat "$LOGDIR/status.json"
  echo ""
fi
echo "--- tail run.log ---"
tail -n 12 "$LOGDIR/run.log" 2>/dev/null || echo "(no run.log yet)"
