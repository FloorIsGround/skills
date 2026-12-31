# Third-party service state: NoMachine and Casper

## NoMachine: inspect both control planes

NoMachine has an application-level service manager in addition to systemd. Check all of these before deciding a unit is stale:

```bash
systemctl status nxserver.service --no-pager -l
systemctl show nxserver.service -p ActiveState -p SubState -p Result -p NRestarts -p Restart
sudo /etc/NX/nxserver --startmode
sudo /etc/NX/nxserver --status
ps -ef | grep -E '[N]X|[n]xserver|[n]xnode|[n]xd'
ss -lntup '( sport = :4000 )'
```

Interpretation:

- `--startmode` reports boot policy (`manual` or `automatic`), not current daemon health.
- `--status` reports the current internal state of `nxserver`, `nxnode`, `nxd`, and related services.
- `systemctl enabled` only means systemd will attempt to start its unit; it does not prove NoMachine's own daemons are enabled or listening.
- If the operator uses NoMachine, do not recommend disabling `nxserver.service` merely because it is failed. First restore the application state with the vendor command, then verify the process and port.

The vendor startup command is a side effect and should be run only after confirming the user wants recovery:

```bash
sudo /etc/NX/nxserver --startup
sudo /etc/NX/nxserver --status
```

Only after a successful recovery should historical systemd failure state be cleared:

```bash
sudo systemctl reset-failed nxserver.service
```

Be cautious with systemd unit edits. A wrapper using `--daemon` with `Type=simple` and `Restart=always` can create a restart loop, but unit replacement is a later step after the vendor-managed service state and actual listener behavior are understood.

## Casper live-media units on installed systems

`casper-md5check.service` verifies a live ISO using `/cdrom/md5sum.txt`. On an installed VM, absence of `/cdrom/md5sum.txt` makes its failure expected and unrelated to normal booting. It is generally safe to disable only that checksum unit:

```bash
sudo systemctl disable --now casper-md5check.service
```

`casper.service` is different: it is a live-environment shutdown helper. It may remain enabled but inactive on an installed system and should generally be left alone. Do not disable the whole `casper` family solely because the checksum unit failed.
