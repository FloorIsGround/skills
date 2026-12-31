# Duplicate system vs user units and dependency wiring

## The trap: one service, two unit files

A service can have a unit at BOTH the system level and the user level:

- `/etc/systemd/system/<name>.service` (system manager, `systemctl` / `sudo systemctl`)
- `~/.config/systemd/user/<name>.service` (user manager, `systemctl --user`)

They share a unit name but are completely independent. Only ONE can own a given
port at a time, and the one that is actually running may be the one you did NOT
expect. `systemctl is-enabled` and `systemctl is-active` (without `--user`) only
see the system copy; the user copy needs `systemctl --user`.

### Diagnosis recipe

1. Enumerate ALL copies before touching anything:

   ```bash
   find /etc/systemd/system /usr/lib/systemd /home/<user>/.config/systemd -iname '*<name>*'
   systemctl list-unit-files | grep -i <name>          # system level
   systemctl --user list-unit-files | grep -i <name>  # user level
   ```

2. Diff the two unit files to see which has real dependency wiring:

   ```bash
   diff /etc/systemd/system/<name>.service ~/.config/systemd/user/<name>.service
   ```

3. Check which manager is running and whether the user manager boots at login
   (`loginctl show-user <user> -p Linger`, expect `Linger=yes` for boot-start).
4. Confirm which copy currently owns the port: `ss -tlnp | grep <port>`.

## The dependency wiring that ties a service to another

To make service B start only after A, and restart/stop whenever A does, put BOTH
lines in B's `[Unit]`:

```ini
[Unit]
After=<parent>.service     # B will not start until A is started
PartOf=<parent>.service    # B stops/restarts whenever A stops/restarts
```

`PartOf` alone does not order startup; `After` alone does not propagate
restart/stop. Use both when you want "follows the parent" semantics.

### Verify the dependency actually works

Restart the parent and confirm the child follows (new PID, port back up):

```bash
systemctl --user restart <parent>.service
sleep 4
systemctl --user is-active <parent>.service <child>.service
ss -tlnp | grep <port>
```

A new child PID + the port re-listening after a parent restart proves `PartOf`
is live. Do not trust the unit file alone; prove the behavior.

## Worked example: Hermes gateway + dashboard

- `hermes-gateway.service` (user) is the parent - messaging/cron gateway.
- `hermes-dashboard-remote.service` (user) has `After=hermes-gateway.service`
  and `PartOf=hermes-gateway.service`, so it follows the gateway.
- A stale SYSTEM-level `hermes-dashboard-remote.service` (no dependency,
  `Restart=always`) was the copy actually running. Because a system unit cannot
  depend on a user unit, it kept restarting on its own while the gateway was
  being updated, "lagging behind" every update.

Fix: consolidate on the user-level units (both enabled, `Linger=yes`), disable
the system-level duplicate. Verify with a gateway restart as above. The
dashboard's canonical restart is `systemctl --user restart
hermes-dashboard-remote.service`.

## Pitfalls

- A system unit cannot `After=`/`PartOf=` a user unit - that dependency is
  impossible, so a system-level duplicate is inherently orphaned from a
  user-managed parent.
- `systemctl --user` and plain `systemctl` manage different copies of the same
  unit name; always qualify which manager you mean.
- Disabling the duplicate (system level) needs sudo; the user-level enable/start
  does not. If sudo is unavailable, report the exact command for the user.