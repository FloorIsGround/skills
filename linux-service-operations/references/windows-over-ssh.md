# Running Windows Commands over SSH (from Linux)

Patterns proven while operating a headless Windows 11 host (`192.0.2.15`, SSH alias `<windows-host>`, user `<user>`) from a Linux workstation. The Windows side runs an OpenSSH server (`ssh <windows-host> 'cmd /c ...'`).

## The core problem: quoting mangling

Inline PowerShell through SSH gets mangled: `$` variables are eaten by the remote shell (`$ff` becomes `ff`, `$_.Name` becomes `.Name`), and nested quotes break. **Do not run complex PowerShell one-liners through SSH.**

## The reliable probe pattern

Write a `.bat` that redirects ALL output to a file, launch it asynchronously, then read the file:

```bash
scp -q probe.bat <windows-host>:C:/Users/<user>/probe.bat
ssh <windows-host> 'cmd /c "C:\Users\<user>\probe.bat" >NUL 2>&1 & ping -n 20 127.0.0.1 >NUL & echo STARTED'
ssh <windows-host> 'cmd /c "type C:\Users\<user>\probe_out.txt"'
```

The `ping -n N 127.0.0.1` gives the remote batch time to run before you read the output. `sleep` does not exist on Windows cmd; `timeout` has broken syntax in some SSH contexts.

Probe .bat skeleton:
```bat
@echo off
echo == section == > C:/Users/<user>/probe_out.txt
dir "C:\Program Files\Target" >> C:/Users/<user>/probe_out.txt 2>&1
tasklist | findstr /I "Target" >> C:/Users/<user>/probe_out.txt 2>&1
echo DONE >> C:/Users/<user>/probe_out.txt
```

## PowerShell `$` mangling

For strictly read-only remote reports, `ssh host 'powershell.exe -NoLogo -NoProfile -NonInteractive -Command -'` with the PowerShell source supplied through subprocess `input=` avoids command-shell `$` mangling and does not require uploading a remote file. Keep complete statements/blocks on their own input lines, capture stdout/stderr separately, and parse an explicit final JSON object/array. A native PowerShell statement error can still leave SSH exit 0 and empty final JSON; require expected records and inspect stderr before accepting coverage. UTF-16LE `-EncodedCommand` works for short payloads, but base64 expansion can exceed Windows cmd.exe's command-line limit; use stdin rather than retrying a longer encoded string.

For Windows trust reports, distinguish curl/Schannel revocation errors from its numeric Unix/OpenSSL-style exit code: `CRYPT_E_REVOKED` can accompany curl exit35, not60. Record the exact verifier reason and ordinary HTTPS controls; do not classify every exit35 as a certificate rejection or disable revocation to obtain a pass. Native Windows protection does not cover certifi/OpenSSL or a separate JDK cacerts store.

Probe a running Python's reported executable path for on-disk existence before using it for a fresh test. A Hermes managed interpreter generation can be missing while old processes remain running; the venv's uv trampoline can then fail with entity-not-found. This is an unresolved restart/recovery risk, not a successful certifi test. Do not restart the existing service during a read-only report merely to demonstrate the failure.

- `$ff` in a .ps1 becomes `ff` when run through SSH (the `$` is consumed).
- `Get-Process | Where-Object { $_.Name -match 'x' }` becomes `{ .Name -match }` and fails with `'.Name' is not recognized`.
- Workarounds: use `Get-Process -Name 'x'` (no `$`), or put the logic in a .bat with hardcoded paths, or `scp` the .ps1 and run it via `powershell -File` (still risky — the `$` mangling happens at SSH command parsing, so `-File` with a clean script works best).

## `cmd /c` and .bat invocation quirks

- **`ssh host 'cmd /c "C:\path\file.bat" args'` fails** with `'C:\path\file.bat" args' is not recognized` — the escaped quotes get mangled. **Run the .bat path directly as the remote command**: `ssh host 'C:\path\file.bat args'` works.
- Do not assume `start /min`, `cmd /c start`, or PowerShell `Start-Process -WindowStyle Hidden` survives Windows SSH disconnect. `Start-Process` was observed to lose a WSL keeper when the SSH job ended, causing the distro and containers to idle-shutdown.
- For a manually launched, non-boot-persistent process, use `Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='<absolute executable and arguments>'}` when appropriate. Require `ReturnValue=0`, record `ProcessId`, disconnect SSH, and verify the exact process and application start identity in a later session. The Minecraft WSL keeper uses `C:\Windows\System32\wsl.exe -d Minecraft-Ubuntu -u root --exec /usr/bin/sleep infinity` this way.
- Scheduled tasks are another durable mechanism, but boot/logon triggers require separate authorization. A successful process-create receipt is not persistence proof.

## Enumerating Windows audio/video devices from Linux

`ffmpeg -hide_banner -list_devices true -f dshow -i dummy` lists DirectShow devices (video + audio mics).
- WinGet-installed ffmpeg is a **symlink** (`WinGet\Links\ffmpeg.exe`) that can fail over SSH with `The system cannot execute the specified program`. Use the real path under `WinGet\Packages\...\bin\ffmpeg.exe`.
- Run it via a .bat redirecting stderr to a file (the list goes to stderr), then read the file.

## Windows firewall rules (netsh)

```bash
ssh <windows-host> 'cmd /c "netsh advfirewall firewall add rule name="Svc 4415 TCP" protocol=tcp dir=in action=allow localport=4415"'
```

## Separate SSH sessions from reachability

- On the Linux caller, use `ss -Hntop state all '( dst TARGET_IP and dport = :22 )'` to classify outbound sockets. `ESTAB` confirms a TCP connection, not an authenticated shell; `SYN-SENT` is a connection attempt still awaiting a TCP reply. An `ssh` process alone can be a retry, tunnel, or connection to another host. Inspect only relevant process ancestry and endpoint metadata, not arguments or unrelated research contents.
- One authenticated SSH connection does not normally block a separate TCP handshake. `MaxSessions` limits channels within a connection; `MaxStartups` limits unauthenticated connections. For repeated SYN-only timeouts from two LAN sources, use the Windows console to check `Get-Service sshd`, the TCP port 22 listener, and the effective firewall/network profile before blaming credentials or session limits. Preserve live jobs; do not stop SSH clients or restart `sshd` just to test the theory.
- If `sshd` listens but the enabled OpenSSH allow rule is Private-only and Ethernet is Public, do not switch the whole adapter profile or widen the stock rule. Have the owner create a separate named inbound TCP 22 allow on `Public`, scoped to the exact Ethernet alias and verified management source IP (for example, `OpenSSH-From-Workstation` scoped to `<workstation-ip>` only). Verify real key-authenticated SSH and `Get-NetFirewallRule -PolicyStore ActiveStore`, including the address/interface/port filters. `New-NetFirewallRule` can initially show `NotApplicable` from `PersistentStore`; live readback plus a functional connection is authoritative. Other sources failing SSH after this narrow fix is expected unless separately allowed.

## Diagnose a Windows network category flip

- Read the effective per-interface category, then correlate `Microsoft-Windows-NetworkProfile/Operational` event 10002 with Windows Firewall Operational event 2010 by timestamp and adapter GUID. The firewall event gives actual old/new profiles; match the physical Ethernet GUID rather than assigning VPN/WSL profile events to it. Registry `NetworkList\Profiles` is the current saved category, not the complete transition history. Correlate NCSI event 4042 on the same adapter and preserve its rendered reason: a successful Internet probe is not a disconnect or proof that NCSI caused the category change.
- Check update, NIC, DHCP, and logon events in a narrow UTC window; filter registry and process auditing to the exact profile change. An absent audit record does not identify the initiating app or person. For a connection-volume hypothesis, check OpenSSH Operational/Admin retention and count accepted, failed-auth, and throttling events in the run-up. Compare the last success with the profile flip, and do not treat accepted polling sessions as simultaneous unauthenticated requests or a firewall-dropped SYN as an SSH log event. Separate VPN daemon uptime, authenticated backend state and ordinary connected LAN routes; recheck the profile and real endpoint after an independently authorized reauthentication without inferring historical VPN health from current status. Do not restart VPN/services or change firewall/profile settings during diagnosis.

- To test a firewall wipe, compare the exact named rules in `PersistentStore` and `ActiveStore` against a dated known-good receipt (profile, enabled/action/direction, protocol, addresses/ports, and WSL creator ID). Key comparisons by rule provider plus name: Hyper-V can surface a host-policy mirror with the same name and creator `Any` in addition to the WSL-specific rule. In Firewall Operational, enumerate event IDs in the actual retention window and filter for the affected rules: modern builds also log additions/deletions as 2097/2052. Separate AppX package-specific rule churn from changes to the rules in question. Correlate with AppX deployment receipts before attributing a nearby service installation or rule event to an application or agent action.
- Treat same-millisecond Host Network Service and Hyper-V switch notifications as potentially downstream. Compare their exact order and payload with a known profile reversal; identical notifications just after both transitions are not evidence of a NIC disconnect or the original initiator. Check Security audit policy and log retention, PowerShell coverage, and WMI Trace state before interpreting absence. WMI provider-start event 5857 is not a process performing a write: check the relevant CIM class's `provider` qualifier (for `MSFT_NetConnectionProfile`, `NlmCim`); `nettcpip` startup alone cannot identify a profile change caller.

## Remote process/service checks

- Process presence: `ssh host 'tasklist | findstr /I Name'` (use `tasklist`, not `ps`).
- Service: `ssh host 'sc query svcname'` — returns `FAILED 1060` (service does not exist) vs `RUNNING`/`STOPPED`.
- Listening ports: `ssh host 'netstat -an | findstr /R /C:":4415"'` — note `netstat -tlnp` is Linux-only; Windows uses `netstat -an` with `findstr`.
- Path check: `ssh host 'dir "C:\Program Files\X"'` — returns `File Not Found` when missing.
- Batch file existence: `where appname` or `dir /s /b "C:\...\*pattern*"`.

## Secret-bearing launcher and config edits

1. Back up the file before editing it.
2. Upload a bounded Python or PowerShell script that replaces only named settings while preserving every unknown line. Never print the full launcher or config to verify the edit; it may contain API keys or tokens.
3. For Windows batch files, read with `utf-8-sig`, normalize with `splitlines()`, then write encoded bytes with explicit CRLF: `path.write_bytes(("\r\n".join(lines) + "\r\n").encode("utf-8"))`. Do not pass a prebuilt CRLF string to `Path.write_text()` on Windows, because newline translation can turn each terminator into `\r\r\n` and contaminate environment values.
4. Verify with a script that emits booleans, setting names, or known non-secret values only. Avoid multi-token `findstr` expressions on secret-bearing files: `findstr /B "set NAME"` treats the words as separate search terms and can print every `set` line, including credentials. If an exact non-secret line must be checked, use `/C:"literal prefix"`.

## Persistent services via Scheduled Tasks (no NSSM needed)

For a LAN API that must survive logoff and reboot, a Scheduled Task running a wrapper `.bat`/`.cmd` as SYSTEM is the simplest durable option:

- Wrapper sets all env (caches, API keys, app flags), `cd /d` to the project, then execs the venv binary directly and appends stdout/stderr to a log file on a fast drive.
- `schtasks /Create /TN <Name> /TR <wrapper> /SC ONSTART /DELAY 0001:00 /RU SYSTEM /RL HIGHEST /F`, then add restart-on-failure: `Set-ScheduledTask -TaskName <Name> -Settings (New-ScheduledTaskSettingsSet -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -StartWhenAvailable)`.
- Scope the firewall to the LAN subnet: `netsh advfirewall firewall add rule name=<Name> dir=in action=allow protocol=TCP localport=<port> remoteip=<lan-subnet>/24`.
- Day-to-day: `schtasks /Run`, `schtasks /End`, `schtasks /Query /TN <Name> /FO LIST`.

## Restart discipline: kill, settle, then start

- A restarted instance that binds a port still held by a dying orphan exits instantly and the task falls back to `Ready` with nothing listening — a silent death with no log lines. Never chain kill and start in one SSH call.
- Sequence: `/End` the task, kill strays (`taskkill /F /IM <exe>` or by PID), verify with `netstat` + `tasklist` in a later call, and only then `/Run`.
- One quoted remote command per SSH call whenever quotes are involved. Chaining a quoted PowerShell edit with `& type` (or similar) in a single call mangles the quoting; run the mutation, verify in the next call.

## Pitfalls recap

- Use .bat files with hardcoded paths for anything beyond trivial commands; inline quoting through SSH breaks.
- Always redirect output to a file and read it back; SSH truncates or mangles stdout for long-running commands.
- `ping -n N 127.0.0.1` is the Windows sleep.
- `findstr /I` case-insensitive grep; `findstr /R /C:":port"` regex port match.
- PowerShell `$` variables do not survive SSH; avoid `Where-Object { $_.Name -match }`.
- Detached background processes need actual post-disconnect verification; `Start-Process` can still die with the SSH job. Use the verified WMI process-create pattern or an appropriately authorized scheduled task.
- Scheduled-task restarts race dying port holders: always End, confirm the port is free, then Run — otherwise the new instance dies silently and the task sits `Ready` with nothing listening.
- `taskkill /F /IM python.exe` kills every Python on the box, including unrelated agents/services; prefer PID kills from `tasklist`.
- Writing files with `>>`/`2>&1` redirections through layered SSH+cmd quoting mangles them; use a single `powershell Add-Content <path> '<line>'` call per line, or base64-decode via the local Python.
