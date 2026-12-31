# Distinguish VM networking faults from host-wide interruptions

An unreachable VM that appears powered on is not enough to diagnose a NIC failure. Establish its current Proxmox owner and compare guest, host and independent peer evidence before choosing a cause.

## Read-only sequence

1. Verify guest identity with hostname, addresses, boot history, NIC driver and counters. Virtio normally reports unknown speed. Zero virtio errors/drops weaken a guest-driver fault hypothesis but do not exclude a guest hang, upstream packet loss or an outage before counters reset.
2. On the owning host collect physical NIC model/driver/firmware, link speed, carrier up/down counts, `ip -s link`, `ethtool -S`, EEE and offload state. Correlate link transitions with boot initialization; the initial down/up is not an operational link flap. Read existing mitigation configuration and effective state without resetting the adapter or running disruptive ethtool self-tests.
3. Inspect retained kernel NIC messages across boots, not just `journalctl -k`'s current boot. Use `_TRANSPORT=kernel` and explicit date windows. Search for hardware-unit hangs, watchdog timeouts, adapter resets and link loss. State log retention and counter scope.
4. Compare `journalctl --list-boots` with the previous boot's final journal entries on both host and guest. Near-simultaneous abrupt endings without an orderly shutdown support a host-wide interruption rather than an isolated guest Ethernet fault. They do NOT distinguish loss of power, hard reset, firmware protection or a complete kernel lockup.
5. Correlate Corosync peer `link: host: N ... is down` events with that node's reboot and service lifecycle. A package-maintenance restart can explicitly log `Node N was shut down by sysadmin` and `Corosync Cluster Engine exiting normally`. Do not count those as unexplained Ethernet failures. Use independent peers and report clustered outage episodes rather than every repeated protocol message.
6. Read pstore/crash facilities and kernel panic, MCE/EDAC, thermal, storage and GPU errors. An empty pstore or a journal gap is absence of a persisted record, not proof that a machine was powered off or that no crash happened. Report privilege gaps.
7. Read SMART attributes without initiating a self-test; preserve sleeping disks with `smartctl -n standby,0`. Separate media and CRC errors from lifetime unsafe-shutdown counts and NVMe invalid-command log entries. Passing SMART does not clear PSU, motherboard or network hardware.
8. Use a short low-rate connectivity check as a current-health sample, never as proof that a historical intermittent problem is fixed. Keep resets, reboots, driver/firmware changes and recurring monitoring behind separate authorization.

## Topology lead to recheck

For a guest VM (for example `198.51.100.2` on a hypervisor node `192.0.2.50`) with a VLAN-tagged virtio NIC and an Intel/e1000e physical host uplink, resolve placement live using `/cluster/resources` and the guest agent. A simultaneous host-and-guest abrupt journal interruption should not be overstated as proven power loss; the defensible conclusion from journals alone is an abrupt host-wide stop with the specific electrical/reset/lockup mechanism unproven.

## Watchdog boundaries

A guest heartbeat cannot recover a powered-off or completely hung hypervisor. Host network-path monitoring and hardware watchdogs address different failure modes, and a software watchdog cannot establish the underlying cause. Do not install or enable monitoring during a read-only audit. Any approved automatic reset/reboot policy needs consecutive-failure gates, persisted rate limiting, bounded retries, and explicit alert delivery; never introduce a silent reboot loop.
