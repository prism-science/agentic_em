#!/bin/bash
# EXPT_2 launcher. Unit names are agentic-em-expt2-* so they cannot disturb
# EXPT_1's services, whose reps 2-3 have not run yet.
# Start the gateway and the launcher as systemd *user* services (your user; linger is on), then return.
# The unit files live in harness/local/systemd/ and are only *linked* into ~/.config/systemd/user, so both
# come back after a reboot; the launcher then resumes from results/state.json. Safe to close VS Code.
#   harness/launch.sh                                   # the REAL experiment (asks for confirmation)
#   harness/launch.sh --test [--kickoff FILE] setup_test=arm3 [setup_test2=arm2]   (FILE: test KICKOFF, setup_test* only)
#   harness/launch.sh --gateway-only                    # just the gateway (tests, observer)
#   harness/launch.sh --restart                         # restart both services (launcher resumes from state.json)
#   (--test [--kickoff FILE|DIR] [--continue FILE|DIR] RUN=armN ...: DIR holds <run>_KICKOFF.txt / <run>_CONTINUE.txt)
#   harness/launch.sh --reps N                          # REAL experiment, only replicates 1..N of each arm (later: --reps 3 adds the rest)
#   harness/launch.sh --stop                            # stop + disarm the launcher (run units keep running), stop gateway
#   harness/launch.sh --install                         # (re)link + enable the unit files
set -euo pipefail
H=$(cd "$(dirname "$0")" && pwd)          # .../EXPT_2/harness
E=$(cd "$H/.." && pwd)                     # .../EXPT_2  (results/ and logs/ live here)
U=(systemctl --user)
install_units() {
  mkdir -p "$E/logs" "$E/results"
  for u in agentic-em-expt2-gateway agentic-em-expt2-launcher; do
    "${U[@]}" stop "$u" 2>/dev/null || true; "${U[@]}" reset-failed "$u" 2>/dev/null || true
    "${U[@]}" link "$H/local/systemd/$u.service" >/dev/null
  done
  "${U[@]}" daemon-reload
  "${U[@]}" enable agentic-em-expt2-gateway agentic-em-expt2-launcher >/dev/null 2>&1
}
[ -L "$HOME/.config/systemd/user/agentic-em-expt2-gateway.service" ] || install_units
start_gateway() {
  "${U[@]}" start agentic-em-expt2-gateway
  for i in $(seq 1 30); do [ -S "$H/run/gw-setup_test.sock" ] && break; sleep 1; done
  echo "gateway: $("${U[@]}" is-active agentic-em-expt2-gateway)"
}
start_launcher() {   # $@ = launcher args
  mkdir -p "$E/results"; printf '%s\n' "$*" > "$E/results/launcher.args"; touch "$E/results/launch.armed"
  "${U[@]}" restart agentic-em-expt2-launcher
  echo "launcher: $("${U[@]}" is-active agentic-em-expt2-launcher) (args: ${*:-REAL experiment})"
}
case "${1-}" in
  --install) install_units; echo installed;;
  --gateway-only) start_gateway;;
  --stop) rm -f "$E/results/launch.armed"; "${U[@]}" stop agentic-em-expt2-launcher agentic-em-expt2-gateway || true; echo "stopped (launcher disarmed)";;
  --restart) start_gateway; [ -e "$E/results/launch.armed" ] && "${U[@]}" restart agentic-em-expt2-launcher; echo "restarted";;
  --test) shift; runs=(); arms=(); : > "$E/results/launcher.env"
          if [ "${1-}" = --kickoff ]; then echo "EMGW_TEST_KICKOFF=$(readlink -f "$2")" >> "$E/results/launcher.env"; shift 2; fi
          if [ "${1-}" = --continue ]; then echo "EMGW_TEST_CONTINUE=$(readlink -f "$2")" >> "$E/results/launcher.env"; shift 2; fi
          for x in "$@"; do runs+=("${x%%=*}"); arms+=(--test-arm "$x"); done
          start_gateway; start_launcher --runs "${runs[@]}" "${arms[@]}";;
  "") : > "$E/results/launcher.env"; read -r -p "Launch the REAL experiment (all arms, all replicates)? Type LAUNCH: " a; [ "$a" = LAUNCH ] || exit 1
      start_gateway; start_launcher;;
  --reps) [[ ${2-} =~ ^[1-9]$ ]] || { echo "usage: $0 --reps N" >&2; exit 2; }
      : > "$E/results/launcher.env"; read -r -p "Launch the REAL experiment (all arms, replicates 1..$2)? Type LAUNCH: " a; [ "$a" = LAUNCH ] || exit 1
      start_gateway; start_launcher --reps "$2";;
  *) echo "usage: $0 [--test RUN=armN ...|--gateway-only|--restart|--stop|--install]" >&2; exit 2;;
esac
echo "Check with: $H/status.sh"
