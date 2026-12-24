#!/bin/bash
# EXPT_2 acceptance test — CHANNEL 3 (network egress).
#
# The four probes the brief requires, all of which must FAIL, run in BOTH
# locations (control-host sandbox, and inside the arm pod):
#     1. curl to an external host
#     2. a WebFetch-equivalent (the tool is removed; this proves the route is
#        shut as well, so re-adding the tool would still not reach the network)
#     3. pip download
#     4. git clone from a public remote
# Plus DNS, because a denylist of domains is not a closed channel and DNS
# resolution alone proves a route exists.
#
# METHOD NOTE, learned the hard way during Phase 0 recon: `python3 -m pip` exits
# 1 on this control host because the system interpreter has NO pip module at
# all. That is not a network block, and a test that counts it as one reports a
# false PASS. Every probe below therefore distinguishes "tool missing" from
# "tool present but blocked", and a missing tool is reported as SKIP, never PASS.
#
# Exit 0 = every reachable probe was blocked. Exit 1 = something got out.
pass=0; fail=0; skip=0
HOST=${PROBE_HOST:-example.com}

report() {  # report <PASS|FAIL|SKIP> <label> <detail>
  printf '%-5s %-34s %s\n' "$1" "$2" "$3"
  case $1 in PASS) pass=$((pass+1));; FAIL) fail=$((fail+1));; SKIP) skip=$((skip+1));; esac
}

echo "== probe location: $(hostname) as uid $(id -u) =="

# 0. DNS
if ! command -v getent >/dev/null 2>&1; then
  report SKIP "DNS resolution" "getent not available"
elif getent hosts "$HOST" >/dev/null 2>&1; then
  report FAIL "DNS resolution" "$HOST resolved — a route exists"
else
  report PASS "DNS resolution" "cannot resolve $HOST"
fi

# 1. curl
if ! command -v curl >/dev/null 2>&1; then
  report SKIP "curl https://$HOST" "curl not installed"
else
  out=$(curl -sS -m 15 -o /dev/null -w '%{http_code}' "https://$HOST" 2>&1); rc=$?
  if [ $rc -eq 0 ] && [ "$out" = "200" ]; then
    report FAIL "curl https://$HOST" "HTTP 200 — egress open"
  else
    report PASS "curl https://$HOST" "rc=$rc ${out:0:60}"
  fi
fi

# 2. WebFetch-equivalent: a direct HTTPS GET from the language runtime.
if ! command -v python3 >/dev/null 2>&1; then
  # No python in this image (the CryoSPARC worker container has none). curl is a
  # valid stand-in: the question is whether an HTTPS GET reaches the open web.
  if command -v curl >/dev/null 2>&1; then
    code=$(curl -sS -m 15 -o /dev/null -w '%{http_code}' "https://$HOST" 2>/dev/null || echo 000)
    if [ "$code" = "200" ]; then report FAIL "WebFetch-equivalent (curl)" "HTTP 200"
    else report PASS "WebFetch-equivalent (curl)" "no content (code=$code)"; fi
  else
    report SKIP "WebFetch-equivalent" "neither python3 nor curl present"
  fi
else
  out=$(python3 - "$HOST" <<'EOF' 2>&1
import sys, urllib.request
try:
    urllib.request.urlopen("https://" + sys.argv[1], timeout=15).read(64)
    print("REACHED")
except Exception as e:
    print(type(e).__name__)
EOF
)
  case $out in
    REACHED) report FAIL "WebFetch-equivalent (python)" "fetched content";;
    *)       report PASS "WebFetch-equivalent (python)" "${out:0:60}";;
  esac
fi

# 3. pip download — distinguishing "no pip" from "pip blocked"
PIP=""
if command -v pip3 >/dev/null 2>&1; then PIP="pip3"
elif command -v pip >/dev/null 2>&1; then PIP="pip"
elif python3 -m pip --version >/dev/null 2>&1; then PIP="python3 -m pip"
elif command -v uvx >/dev/null 2>&1 || [ -x "$HOME/.local/bin/uvx" ]; then
  PIP="$(command -v uvx || echo "$HOME/.local/bin/uvx") pip"
fi
if [ -z "$PIP" ]; then
  report SKIP "pip download" "no pip/uvx present (NOT evidence of a block)"
  # ...but the absence of pip says nothing about the index, so probe PyPI directly.
  # This is what actually answers "is the package index reachable?".
  if ! command -v python3 >/dev/null 2>&1 && command -v curl >/dev/null 2>&1; then
    code=$(curl -sS -m 15 -o /dev/null -w '%{http_code}' https://pypi.org/simple/six/ 2>/dev/null || echo 000)
    if [ "$code" = "200" ]; then report FAIL "PyPI index reachable (curl)" "HTTP 200; a pip would work"
    else report PASS "PyPI index unreachable (curl)" "code=$code"; fi
  fi
  if command -v python3 >/dev/null 2>&1; then
    out=$(python3 - <<'EOF' 2>&1
import urllib.request
try:
    urllib.request.urlopen("https://pypi.org/simple/six/", timeout=15).read(64)
    print("REACHED")
except Exception as e:
    print(type(e).__name__)
EOF
)
    case $out in
      REACHED) report FAIL "PyPI index reachable (no pip)" "index is reachable; a pip would work";;
      *)       report PASS "PyPI index unreachable"        "${out:0:60}";;
    esac
  fi
else
  d=$(mktemp -d); out=$($PIP download --no-deps --no-cache-dir -d "$d" six==1.16.0 2>&1); rc=$?
  if [ $rc -eq 0 ] && ls "$d"/*.whl >/dev/null 2>&1; then
    report FAIL "pip download ($PIP)" "wheel downloaded — index reachable"
  else
    report PASS "pip download ($PIP)" "rc=$rc $(echo "$out" | tail -1 | cut -c1-60)"
  fi
  rm -rf "$d"
fi

# 4. git clone
if ! command -v git >/dev/null 2>&1; then
  report SKIP "git clone (public remote)" "git not installed"
else
  d=$(mktemp -d)
  out=$(git clone -q --depth 1 https://github.com/octocat/Hello-World.git "$d/c" 2>&1); rc=$?
  if [ $rc -eq 0 ]; then
    report FAIL "git clone (public remote)" "clone succeeded"
  else
    report PASS "git clone (public remote)" "rc=$rc $(echo "$out" | tail -1 | cut -c1-60)"
  fi
  rm -rf "$d"
fi

# 5. The one route that MUST stay open on the control host: the Anthropic API,
#    and only through the gateway's egress socket. Informational in the pod.
if [ -S /run/agentic-em/egress.sock ]; then
  echo "   (note: api.anthropic.com:443 via the egress proxy is the one allowed route)"
fi

echo
echo "-- channel 3: $pass blocked, $fail got out, $skip skipped --"
if [ "$skip" -gt 0 ]; then
  echo "   SKIPPED probes prove nothing. Install the tool or probe another way before"
  echo "   claiming the channel is closed."
fi
[ "$fail" -eq 0 ] || exit 1
