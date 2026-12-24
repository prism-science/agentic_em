#!/usr/bin/env bash
# Setup testing only: run a command with `cs`/`pod` bound to RUN's gateway socket (as the PI user, outside a sandbox).
#   setup_tests/as_run.sh setup_test cs info
H=$(cd "$(dirname "$0")/.." && pwd); RUN=$1; shift
T=$(mktemp -d); ln -s "$H/gateway/bin/emgw-client" "$T/cs"; ln -s "$H/gateway/bin/emgw-client" "$T/pod"
export EMGW_SOCKET=$H/run/gw-$RUN.sock PATH=$T:$PATH
"$@"; rc=$?; rm -rf "$T"; exit $rc
