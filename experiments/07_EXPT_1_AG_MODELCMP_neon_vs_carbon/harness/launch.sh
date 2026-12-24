#!/bin/bash
# Start the EXPT_1_AG_MODELCMP gateway and launcher as systemd *user* services (linger is on), then return.
# Unit files live in harness/local/systemd/ (agentic-em-mc-gateway, agentic-em-mc-launcher) and are linked
# into ~/.config/systemd/user so both survive logouts/reboots and resume from results/state.json.
#
#   harness/launch.sh                                  # REAL screen: arm2 x (neon-xhigh, carbon-high) = 2 pods (4 H200s) in parallel
#   harness/launch.sh --arms arm3                      # optional: add arm3 x both models = 2 pods (4 H200s)
#   harness/launch.sh --arms arm3,arm2 [--sequential]  # optional: both arms (4 pods parallel, or 2 pods with --sequential)
#   harness/launch.sh --arms arm3,arm2 [--models nx,ch] [--reps N] [--sequential]
#   harness/launch.sh --gateway-only                   # start gateway only (for local selftest / smoke tests)
#   harness/launch.sh --test [--kickoff FILE] test_nx=arm3 [test_ch=arm3]
#   harness/launch.sh --restart                        # restart gateway + launcher (resumes from state.json)
#   harness/launch.sh --stop                           # stop + disarm launcher (run units keep running), stop gateway
#   harness/launch.sh --install                        # (re)link + enable systemd unit files
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd)
EXPT_ROOT=$(cd "$H/.." && pwd)
SOCKDIR=$EXPT_ROOT/r
U=(systemctl --user)

install_units() {
  mkdir -p "$H/logs" "$H/results" "$SOCKDIR"
  for u in agentic-em-mc-gateway agentic-em-mc-launcher; do
    "${U[@]}" stop "$u" 2>/dev/null || true
    "${U[@]}" reset-failed "$u" 2>/dev/null || true
    "${U[@]}" link "$H/local/systemd/$u.service" >/dev/null
  done
  "${U[@]}" daemon-reload
  "${U[@]}" enable agentic-em-mc-gateway agentic-em-mc-launcher >/dev/null 2>&1
}

[ -L "$HOME/.config/systemd/user/agentic-em-mc-gateway.service" ] || install_units

start_gateway() {
  mkdir -p "$H/logs" "$H/results" "$SOCKDIR"
  "${U[@]}" start agentic-em-mc-gateway
  for _ in $(seq 1 30); do [ -S "$SOCKDIR/g-test_nx.sock" ] && break; sleep 1; done
  [ -S "$SOCKDIR/g-test_nx.sock" ] || { echo "ERROR: gateway socket $SOCKDIR/g-test_nx.sock not ready" >&2; exit 1; }
  echo "gateway: $("${U[@]}" is-active agentic-em-mc-gateway)"
}

start_launcher() {   # $@ = launcher args
  mkdir -p "$H/results"
  printf '%s\n' "$*" > "$H/results/launcher.args"
  touch "$H/results/launch.armed"
  "${U[@]}" restart agentic-em-mc-launcher
  echo "launcher: $("${U[@]}" is-active agentic-em-mc-launcher) (args: ${*:-default arm2 x nx,ch})"
}

case "${1-}" in
  --install) install_units; echo installed; exit 0 ;;
  --gateway-only) start_gateway; exit 0 ;;
  --stop)
    rm -f "$H/results/launch.armed"
    "${U[@]}" stop agentic-em-mc-launcher agentic-em-mc-gateway || true
    echo "stopped (launcher disarmed)"
    exit 0 ;;
  --restart)
    start_gateway
    [ -e "$H/results/launch.armed" ] && "${U[@]}" restart agentic-em-mc-launcher
    echo "restarted"
    exit 0 ;;
  --test)
    shift; runs=(); arms=(); : > "$H/results/launcher.env"
    if [ "${1-}" = --kickoff ]; then echo "EMGW_TEST_KICKOFF=$(readlink -f "$2")" >> "$H/results/launcher.env"; shift 2; fi
    if [ "${1-}" = --continue ]; then echo "EMGW_TEST_CONTINUE=$(readlink -f "$2")" >> "$H/results/launcher.env"; shift 2; fi
    for x in "$@"; do runs+=("${x%%=*}"); arms+=(--test-arm "$x"); done
    start_gateway
    start_launcher --runs "${runs[@]}" "${arms[@]}"
    echo "Check with: $H/status.sh"
    exit 0 ;;
esac

# Real experiment launch options
L_ARGS=()
ARMS_DESC="arm2"
MODELS_DESC="nx,ch (gemini-4-neon-xhigh vs gemini-4-carbon-high)"
REPS_DESC="1"
MODE_DESC="parallel (2 pods = 4 H200s: cryosparc-worker-mcnx2-0 + cryosparc-worker-mcch2-0)"

while [ $# -gt 0 ]; do
  case "$1" in
    --arms)
      [[ ${2-} =~ ^arm[123](,arm[123])*$ ]] || { echo "bad --arms ${2-}" >&2; exit 2; }
      ARMS_DESC="$2"; L_ARGS+=(--arms "$2"); shift 2 ;;
    --models)
      [[ ${2-} =~ ^(nx|ch)(,(nx|ch))*$ ]] || { echo "bad --models ${2-}" >&2; exit 2; }
      MODELS_DESC="$2"; L_ARGS+=(--models "$2"); shift 2 ;;
    --reps)
      [[ ${2-} =~ ^[1-9]$ ]] || { echo "bad --reps ${2-}" >&2; exit 2; }
      REPS_DESC="$2"; L_ARGS+=(--reps "$2"); shift 2 ;;
    --sequential)
      MODE_DESC="sequential per model (2 concurrent pods / 4 H200s)"
      L_ARGS+=(--sequential); shift ;;
    *)
      echo "usage: $0 [--arms arm3[,arm2] --models nx,ch --reps N --sequential | --gateway-only | --test ... | --restart | --stop | --install]" >&2
      exit 2 ;;
  esac
done

: > "$H/results/launcher.env"
echo "Plan: arms=$ARMS_DESC | models=$MODELS_DESC | reps=$REPS_DESC | mode=$MODE_DESC"
read -r -p "Launch REAL EXPT_1_AG_MODELCMP runs on PRISM? Type LAUNCH: " a
[ "$a" = LAUNCH ] || exit 1
start_gateway
start_launcher "${L_ARGS[@]}"
echo "Check with: $H/status.sh"
