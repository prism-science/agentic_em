#!/bin/bash
# Manage EXPT_MON_VAL systemd user services (completely isolated from all prior experiments).
#   harness/launch.sh --services-only    # start gateway + monitor/validator (safe for tests)
#   harness/launch.sh --reps 1           # launch e2xv_rep1 (requires LAUNCH)
#   harness/launch.sh --reps 3           # launch e2xv_rep1..3 (requires LAUNCH)
#   harness/launch.sh --test test_e2xv   # run acceptance test pod
#   harness/launch.sh --restart          # restart gateway, monitor/validator, and armed launcher
#   harness/launch.sh --stop             # disarm + stop services (running runs keep going)
#   harness/launch.sh --install          # (re)link + enable unit files
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$H/.." && pwd)
U=(systemctl --user)
UNITS=(agentic-em-monv-gateway agentic-em-monv-monitor agentic-em-monv-launcher)

install_units() {
  mkdir -p "$H/logs" "$H/results" "$ROOT/r"
  for u in "${UNITS[@]}"; do
    "${U[@]}" stop "$u" 2>/dev/null || true
    "${U[@]}" reset-failed "$u" 2>/dev/null || true
    "${U[@]}" link "$H/local/systemd/$u.service" >/dev/null
  done
  "${U[@]}" daemon-reload
  "${U[@]}" enable "${UNITS[@]}" >/dev/null 2>&1
}

[ -L "$HOME/.config/systemd/user/agentic-em-monv-gateway.service" ] || install_units

start_services() {
  "${U[@]}" start agentic-em-monv-gateway
  for _ in $(seq 1 30); do [ -S "$ROOT/r/g-test_e2xv.sock" ] && [ -S "$ROOT/r/v-test_e2xv.sock" ] && break; sleep 1; done
  "${U[@]}" start agentic-em-monv-monitor
  for _ in $(seq 1 30); do [ -S "$ROOT/r/m-test_e2xv.sock" ] && break; sleep 1; done
  echo "gateway: $("${U[@]}" is-active agentic-em-monv-gateway)"
  echo "monitor+validator: $("${U[@]}" is-active agentic-em-monv-monitor)"
}

start_launcher() {
  mkdir -p "$H/results"
  printf '%s\n' "$*" > "$H/results/launcher.args"
  touch "$H/results/launch.armed"
  "${U[@]}" restart agentic-em-monv-launcher
  echo "launcher: $("${U[@]}" is-active agentic-em-monv-launcher) (args: ${*:-REAL experiment})"
}

case "${1-}" in
  --install) install_units; echo installed;;
  --services-only|--gateway-only) start_services;;
  --stop) rm -f "$H/results/launch.armed"; "${U[@]}" stop agentic-em-monv-launcher agentic-em-monv-monitor agentic-em-monv-gateway || true; echo "stopped (launcher disarmed)";;
  --restart)
    "${U[@]}" restart agentic-em-monv-gateway
    for _ in $(seq 1 30); do [ -S "$ROOT/r/g-test_e2xv.sock" ] && [ -S "$ROOT/r/v-test_e2xv.sock" ] && break; sleep 1; done
    "${U[@]}" restart agentic-em-monv-monitor
    for _ in $(seq 1 30); do [ -S "$ROOT/r/m-test_e2xv.sock" ] && break; sleep 1; done
    [ -e "$H/results/launch.armed" ] && "${U[@]}" restart agentic-em-monv-launcher
    echo "restarted";;
  --test)
    shift; runs=(); : > "$H/results/launcher.env"
    if [ "${1-}" = --kickoff ]; then echo "EMGW_TEST_KICKOFF=$(readlink -f "$2")" >> "$H/results/launcher.env"; shift 2; fi
    if [ "${1-}" = --continue ]; then echo "EMGW_TEST_CONTINUE=$(readlink -f "$2")" >> "$H/results/launcher.env"; shift 2; fi
    for x in "$@"; do runs+=("$x"); done
    start_services; start_launcher --runs "${runs[@]}";;
  "")
    : > "$H/results/launcher.env"
    read -r -p "Launch EXPT_MON_VAL (all reps)? Type LAUNCH: " a
    [ "$a" = LAUNCH ] || exit 1
    start_services; start_launcher;;
  --reps)
    [[ ${2-} =~ ^[1-9]$ ]] || { echo "usage: $0 --reps N" >&2; exit 2; }
    : > "$H/results/launcher.env"
    read -r -p "Launch EXPT_MON_VAL (e2xv_rep1..$2)? Type LAUNCH: " a
    [ "$a" = LAUNCH ] || exit 1
    start_services; start_launcher --reps "$2";;
  *)
    echo "usage: $0 [--reps N|--test test_e2xv|--services-only|--restart|--stop|--install]" >&2; exit 2;;
esac
echo "Check with: $H/status.sh"
