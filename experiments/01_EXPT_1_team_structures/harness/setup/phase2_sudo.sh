#!/usr/bin/env bash
# Phase 2 (isolation) — workstation steps that need root.  Review, then run:
#     sudo bash harness/setup/phase2_sudo.sh
# Idempotent. Creates new users/groups/dirs only. Deletes nothing. Modifies one existing file
# (/etc/nftables.conf: appends one include line). Installs one package (tinyproxy).
# Plan and rationale: harness/reports/isolation_plan.md
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo" >&2; exit 1; }
PI=<user>
PI_HOME=<HOME>
LOG=/var/log/agentic-em-phase2.log
exec > >(tee -a "$LOG") 2>&1
echo "=== $(date -Is) phase2_sudo.sh"

# ---------- groups ----------
grp() { getent group "$1" >/dev/null || groupadd -g "$2" "$1"; }
grp emgw 2950; grp emobs 2951; grp emrun 2952

# ---------- users ----------
mkdir -p /var/lib/agentic-em/home
mkuser() {  # name uid home extra-groups
  local n=$1 u=$2 h=$3 g=$4
  if ! id "$n" >/dev/null 2>&1; then
    getent group "$n" >/dev/null || groupadd -g "$u" "$n"
    useradd -u "$u" -g "$n" -G "$g" -d "$h" -m -s /bin/bash "$n"
    passwd -l "$n" >/dev/null
  fi
  chmod 700 "$h"
}
mkuser em-gateway 2900 /var/lib/agentic-em/gateway emgw,emobs
mkuser em-observer 2901 /var/lib/agentic-em/home/em-observer emobs
for a in 1 2 3; do for r in 1 2 3; do mkuser "em-a${a}r${r}" "29${a}${r}" "/var/lib/agentic-em/home/em-a${a}r${r}" emrun; done; done
mkuser em-st1 2941 /var/lib/agentic-em/home/em-st1 emrun
mkuser em-st2 2942 /var/lib/agentic-em/home/em-st2 emrun
usermod -aG emgw,emobs "$PI"          # PI can read logs/results and administer the gateway files

# ---------- directories ----------
install -d -o root -g root -m 755 /opt/agentic-em /opt/agentic-em/bin /opt/agentic-em/sbin /opt/agentic-em/settings /opt/agentic-em/claude
install -d -o root -g emgw -m 750 /opt/agentic-em/gw-bin
install -d -o root -g root -m 700 /etc/agentic-em /etc/agentic-em/credentials
install -d -o em-gateway -g em-gateway -m 700 /var/lib/agentic-em/gateway/secrets /var/lib/agentic-em/gateway/secrets/kube
install -d -o root -g root -m 755 /srv/agentic-em
install -d -o em-gateway -g emgw -m 750 /srv/agentic-em/runs
chmod 751 /srv/agentic-em/runs        # run users may traverse to their own dir, not list
install -d -o em-gateway -g emobs -m 750 /srv/agentic-em/results /srv/agentic-em/logs /srv/agentic-em/reports
install -d -o em-observer -g emobs -m 750 /srv/agentic-em/reports/observer
chmod 751 /srv/agentic-em/reports      # observer traverses to observer/
for run in arm1_rep1 arm1_rep2 arm1_rep3 arm2_rep1 arm2_rep2 arm2_rep3 arm3_rep1 arm3_rep2 arm3_rep3 setup_test setup_test2; do
  case $run in setup_test) u=em-st1;; setup_test2) u=em-st2;; *) a=${run:3:1}; r=${run:8:1}; u=em-a${a}r${r};; esac
  install -d -o em-gateway -g "$u" -m 1770 "/srv/agentic-em/runs/$run"
done
cat > /etc/tmpfiles.d/agentic-em.conf <<'EOF'
d /run/agentic-em 0755 em-gateway emgw -
EOF
systemd-tmpfiles --create /etc/tmpfiles.d/agentic-em.conf

# ---------- pinned binaries ----------
CV=2.1.316
install -d -o root -g root -m 755 /opt/agentic-em/claude/$CV
[ -f /opt/agentic-em/claude/$CV/claude ] || install -o root -g root -m 755 "$PI_HOME/.local/share/claude/versions/$CV" /opt/agentic-em/claude/$CV/claude
for b in kubectl kubectl-oidc_login actl devspace uv; do
  install -o root -g emgw -m 750 "$PI_HOME/.local/bin/$b" /opt/agentic-em/gw-bin/$b
done

# ---------- secrets: COPY to the gateway user (originals in ~/.agentic_em_private and ~/.kube are left for the PI to remove) ----------
install -o em-gateway -g em-gateway -m 600 "$PI_HOME/.agentic_em_private/cryosparc_rmiller" /var/lib/agentic-em/gateway/secrets/cryosparc_rmiller
install -o em-gateway -g em-gateway -m 600 "$PI_HOME/.kube/cluster-oidc.yaml" /var/lib/agentic-em/gateway/secrets/kube/cluster-oidc.yaml
if [ -f "$PI_HOME/.agentic_em_private/claude_oauth_token" ]; then
  install -o root -g root -m 600 "$PI_HOME/.agentic_em_private/claude_oauth_token" /etc/agentic-em/credentials/claude_token
fi

# ---------- egress: tinyproxy allowlist + nftables ----------
command -v tinyproxy >/dev/null || DEBIAN_FRONTEND=noninteractive apt-get install -y tinyproxy
systemctl stop tinyproxy 2>/dev/null || true
systemctl disable tinyproxy 2>/dev/null || true    # we run our own instance below, the stock one stays off
install -d -o root -g root -m 755 /etc/agentic-em/proxy
cat > /etc/agentic-em/proxy/filter <<'EOF'
^api\.anthropic\.com$
EOF
cat > /etc/agentic-em/proxy/tinyproxy.conf <<'EOF'
User tinyproxy
Group tinyproxy
Port 3128
Listen 127.0.0.1
Timeout 600
MaxClients 64
LogFile "/var/log/agentic-em-proxy.log"
LogLevel Connect
PidFile "/run/agentic-em-proxy.pid"
Allow 127.0.0.1
ConnectPort 443
Filter "/etc/agentic-em/proxy/filter"
FilterType ere
FilterDefaultDeny Yes
FilterURLs Off
DisableViaHeader Yes
EOF
touch /var/log/agentic-em-proxy.log; chown tinyproxy:emobs /var/log/agentic-em-proxy.log; chmod 640 /var/log/agentic-em-proxy.log
cat > /etc/systemd/system/agentic-em-proxy.service <<'EOF'
[Unit]
Description=agentic-em egress proxy (api.anthropic.com only)
After=network-online.target
[Service]
ExecStart=/usr/bin/tinyproxy -d -c /etc/agentic-em/proxy/tinyproxy.conf
Restart=always
[Install]
WantedBy=multi-user.target
EOF
cat > /etc/agentic-em/nftables.nft <<'EOF'
# agentic-em: run users and the observer (UIDs 2901-2949; NOT em-gateway 2900) may only talk to the
# local proxy (and local unix sockets, which nftables does not see).
table inet agentic_em {
  chain output {
    type filter hook output priority 0; policy accept;
    meta skuid 2901-2949 oifname "lo" tcp dport 3128 accept
    meta skuid 2901-2949 counter log prefix "agentic-em-drop " drop
  }
}
EOF
grep -q 'include "/etc/agentic-em/nftables.nft"' /etc/nftables.conf 2>/dev/null || echo 'include "/etc/agentic-em/nftables.nft"' >> /etc/nftables.conf
nft -f /etc/agentic-em/nftables.nft 2>/dev/null || { nft delete table inet agentic_em 2>/dev/null || true; nft -f /etc/agentic-em/nftables.nft; }
systemctl enable --now nftables agentic-em-proxy

# ---------- run-user slice (identical limits for every run; per-unit limits are set by start-run) ----------
cat > /etc/systemd/system/agentic-em.slice <<'EOF'
[Unit]
Description=agentic-em run sandboxes
[Slice]
DevicePolicy=closed
EOF
systemctl daemon-reload

# ---------- linger for the gateway's user services ----------
loginctl enable-linger em-gateway

echo "=== done. Summary:"
id em-gateway; id em-a1r1; ls -l /srv/agentic-em/runs; nft list table inet agentic_em | head -8; systemctl is-active agentic-em-proxy
echo "Log: $LOG"
