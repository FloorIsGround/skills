# WSL2 bring-up recipe for the SNMP-AGG collector + dashboard

How the user tests the snmp-traffic-monitor (SNMP-AGG) repo against REAL datacenter
SNMP gear from a work desktop via WSL2. Verified flow as of 2026-08-07; the exact
Go/Node versions below are the ones the repo required at that time.

## Prereqs and gotchas

- **Go must be installed from go.dev, not apt** — go.mod requires `go 1.26`
  (Ubuntu/Debian apt ships 1.2x). Use the tarball to `/usr/local/go` and add
  `export PATH=$PATH:/usr/local/go/bin:$HOME/go/bin` to `~/.bashrc`.
- **Node >= 18** — use NodeSource 20.x (or nvm). Repo pins Vite ^5, which needs
  Node 18+. Newer Vite needs Node 20.19+/22.12+.
- **`snmp` package installs snmpget/snmpwalk** for pre-flight verification.
- **`.local/devices.json` is gitignored and NOT in the clone** — user must create
  it (and `mkdir -p .local`). This trips up every fresh clone; the collector's
  default `--config` path is `.local/devices.json`.
- **SNMPv3 is NOT implemented in the collector** (as of P3). Only v2c works.

## Steps

```bash
# 1. Toolchain
cd /tmp && curl -LO https://go.dev/dl/go1.26.4.linux-amd64.tar.gz
sudo rm -rf /usr/local/go && sudo tar -C /usr/local -xzf go1.26.4.linux-amd64.tar.gz
echo 'export PATH=$PATH:/usr/local/go/bin:$HOME/go/bin' >> ~/.bashrc
source ~/.bashrc && go version
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash - && sudo apt install -y nodejs
sudo apt update && sudo apt install -y snmp

# 2. Clone + build
git clone git@github.com:FloorIsGround/SNMP-AGG.git ~/snmp-agg
cd ~/snmp-agg && go build ./...

# 3. Device config — .local/devices.json
#    ALWAYS set "port": 161 explicitly (omitting it parses as 0 → poll fails).
#    "if_index" comes from: snmpwalk -v2c -c COMM HOST .1.3.6.1.2.1.31.1.1.1.1  (ifName.<idx>)

# 4. Pre-flight the device BEFORE starting the collector
snmpget -v2c -c COMM HOST .1.3.6.1.2.1.1.3.0          # sysUpTime → alive?
snmpget -v2c -c COMM HOST .1.3.6.1.2.1.31.1.1.1.6.1    # ifHCInOctets.1 → 64-bit counter served
snmpwalk -v2c -c COMM HOST .1.3.6.1.2.1.31.1.1.1.1     # ifName list → find indexes

# 5. Run collector (terminal 1) + dashboard (terminal 2)
cd ~/snmp-agg && go run ./cmd/collector --config .local/devices.json --listen 127.0.0.1:8080
cd ~/snmp-agg/web && npm install && npm run dev      # Vite on :5173, proxies /api/v1 → :8080

# 6. Open http://localhost:5173 in the WINDOWS browser (WSL2 auto-forwards localhost)
curl http://127.0.0.1:8080/api/v1/series              # smoke check
curl http://127.0.0.1:8080/api/v1/collector/health
```

Offline fallback: `go run ./cmd/synthetic-agent --port 1161` → deterministic fake
device (100 Mbps steady) on UDP/1161; point devices.json at 127.0.0.1:1161.

## WSL2 networking facts that matter

- **localhost forwarding is one-way**: Windows browser → WSL service works (auto
  `localhostForwarding`). WSL → LAN is NAT; unicast UDP (SNMP GET) reaches LAN
  hosts fine. Broadcast/multicast discovery does NOT work under NAT — irrelevant
  here because the collector takes explicit host config.
- **WSL2 NAT IP changes across restarts** (`wsl hostname -I`). If the work network
  ACLs SNMP by source IP, expect timeouts after WSL restarts; polling from a
  Windows-host service or a fixed-IP VM is the durable answer.
- **Port collisions**: another local service may already bind `127.0.0.1:8080` —
  run the collector on an alternate port (e.g. `--listen 127.0.0.1:8081` +
  `VITE_COLLECTOR_HTTP`). Always `ss -tlnp` before assuming a port is yours.
