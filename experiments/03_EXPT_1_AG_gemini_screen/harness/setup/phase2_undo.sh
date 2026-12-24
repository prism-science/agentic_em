#!/usr/bin/env bash
# Undo phase2_sudo.sh + phase2_fix_proxy.sh (the local isolation moves into agentic_EM/; no system changes).
# Review, then from EXPT_1/:   sudo bash harness/setup/phase2_undo.sh
# Removes ONLY what those two scripts created (listed below). Touches nothing of yours: ~/.kube, ~/.claude,
# ~/.agentic_em_private and the repo are left as they are.
set -uo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo" >&2; exit 1; }
echo "=== $(date -Is) phase2_undo.sh"
USERS="em-gateway em-observer em-a1r1 em-a1r2 em-a1r3 em-a2r1 em-a2r2 em-a2r3 em-a3r1 em-a3r2 em-a3r3 em-st1 em-st2"

# 0. em-gateway's idle systemd user session exists only because phase 2 enabled linger: end it first,
#    then refuse if any of these users still has processes (nothing else should be running)
loginctl disable-linger em-gateway 2>/dev/null
systemctl stop user@2900.service 2>/dev/null
sleep 2
for u in $USERS; do
  if id "$u" >/dev/null 2>&1 && pgrep -u "$u" >/dev/null; then echo "ABORT: $u has running processes"; exit 1; fi
done

# 1. services, slice, tmpfiles
systemctl disable --now agentic-em-proxy 2>/dev/null
rm -fv /etc/systemd/system/agentic-em-proxy.service /etc/systemd/system/agentic-em.slice /etc/tmpfiles.d/agentic-em.conf
rm -rfv /run/agentic-em
systemctl daemon-reload

# 2. nftables: drop our table, remove our one include line, and disable nftables.service (phase 2 enabled it)
nft delete table inet agentic_em 2>/dev/null && echo "nft table inet agentic_em deleted"
if grep -q '^include "/etc/agentic-em/nftables.nft"$' /etc/nftables.conf; then
  sed -i '\#^include "/etc/agentic-em/nftables.nft"$#d' /etc/nftables.conf && echo "include line removed from /etc/nftables.conf"
fi
systemctl disable nftables 2>/dev/null && echo "nftables.service disabled (was enabled by phase 2)"

# 3. tinyproxy (installed by phase 2; it was not on the system before)
DEBIAN_FRONTEND=noninteractive apt-get remove -y --purge tinyproxy tinyproxy-bin

# 4. linger for em-gateway
loginctl disable-linger em-gateway 2>/dev/null

# 5. users (with their homes under /var/lib/agentic-em) and groups
for u in $USERS; do id "$u" >/dev/null 2>&1 && userdel -r "$u" 2>/dev/null; id "$u" >/dev/null 2>&1 && echo "WARN: $u still exists" || echo "user $u removed"; done
for g in emgw emobs emrun $USERS; do getent group "$g" >/dev/null && groupdel "$g" && echo "group $g removed"; done

# 6. directories and files created by phase 2
rm -rfv --one-file-system /opt/agentic-em /srv/agentic-em /etc/agentic-em /etc/agentic-em-proxy /var/lib/agentic-em | tail -3
rm -fv /var/log/agentic-em-proxy.log

echo "=== done. Remaining traces (should be none):"
ls -d /opt/agentic-em /srv/agentic-em /etc/agentic-em* /var/lib/agentic-em 2>/dev/null
getent passwd | grep -E '^em-' ; getent group | grep -E '^(em|emgw|emobs|emrun)'
grep -n agentic /etc/nftables.conf
echo "(log of the original install kept at /var/log/agentic-em-phase2.log)"
