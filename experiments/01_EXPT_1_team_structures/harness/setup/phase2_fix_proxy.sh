#!/usr/bin/env bash
# Fix for phase2_sudo.sh: tinyproxy re-reads its config after dropping to user `tinyproxy`, and
# /etc/agentic-em is 700 (credentials). Give the proxy its own world-readable config dir.
# Run: sudo bash harness/setup/phase2_fix_proxy.sh      (creates files only; deletes nothing)
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo" >&2; exit 1; }
install -d -o root -g root -m 755 /etc/agentic-em-proxy
install -o root -g root -m 644 /etc/agentic-em/proxy/filter /etc/agentic-em-proxy/filter
sed 's#/etc/agentic-em/proxy/filter#/etc/agentic-em-proxy/filter#' /etc/agentic-em/proxy/tinyproxy.conf > /etc/agentic-em-proxy/tinyproxy.conf
chmod 644 /etc/agentic-em-proxy/tinyproxy.conf
sed -i 's#-c /etc/agentic-em/proxy/tinyproxy.conf#-c /etc/agentic-em-proxy/tinyproxy.conf#' /etc/systemd/system/agentic-em-proxy.service
systemctl daemon-reload
systemctl reset-failed agentic-em-proxy || true
systemctl restart agentic-em-proxy
sleep 1
systemctl is-active agentic-em-proxy && ss -ltn | grep 127.0.0.1:3128
