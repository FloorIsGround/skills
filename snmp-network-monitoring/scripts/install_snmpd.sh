#!/usr/bin/env bash
# Install + configure snmpd for an SNMP monitoring testbed (part of
# snmp-network-monitoring skill). Datacenter posture: real snmpd, 64-bit
# counters, LAN-reachable agent. Idempotent — safe to re-run.
# Run with:  sudo bash install_snmpd.sh
# Optional:   SNMP_COMMUNITY=whatever sudo bash install_snmpd.sh
# NOTE: the v2c community below is a TEST credential for lab hosts only.
#       Production posture per the skill is SNMPv3 authPriv.
set -euo pipefail

COMMUNITY="${SNMP_COMMUNITY:-hermes-test}"
SNMPD_CONF=/etc/snmp/snmpd.conf

echo "==> Installing snmpd + snmp tools"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y snmpd snmp

echo "==> Writing ${SNMPD_CONF} (datacenter test posture)"
if [ ! -f "${SNMPD_CONF}.distro" ]; then
  cp "${SNMPD_CONF}" "${SNMPD_CONF}.distro"
  echo "    distro default backed up to ${SNMPD_CONF}.distro"
fi

cat > "${SNMPD_CONF}" <<EOF
# snmp monitoring testbed config
# Listen on all interfaces (test host). Datacenter deployments would bind
# to a management IP:  agentAddress udp:<mgmt-ip>:161
agentAddress udp:161

# v2c read-only community for the collector (TEST ONLY - see header note)
rocommunity ${COMMUNITY}

sysLocation  Testbed
sysContact   admin@example.invalid
EOF

# Client-side config: prefer loading IF-MIB (64-bit ifHC* counters) in
# snmp tools. This is NOT an snmpd directive — snmpd serves all compiled-in
# MIBs (incl. 64-bit counters) by default. Putting it in snmpd.conf only
# produces a "Warning: Unknown ... mibs" line.
cat > /etc/snmp/snmp.conf <<EOF
# snmp monitoring testbed client config
mibs +IF-MIB
EOF

echo "==> Enabling + restarting snmpd"
systemctl enable snmpd >/dev/null 2>&1
systemctl restart snmpd

echo "==> Verifying"
systemctl --no-pager --lines=5 status snmpd || true
if ss -uln | grep -q ':161 '; then
  echo "UDP/161 LISTENING"
else
  echo "!! no UDP/161 listener"
fi
snmpwalk -v2c -c "${COMMUNITY}" -On localhost 1.3.6.1.2.1.1.1.0 && echo "VERIFY_OK"
echo "==> DONE. Collector should query: snmp://<this-host>:161  community=${COMMUNITY}"
echo "    (Verify the NETWORK path from the collector host with: python3 verify_snmp.py <this-host> ${COMMUNITY})"
