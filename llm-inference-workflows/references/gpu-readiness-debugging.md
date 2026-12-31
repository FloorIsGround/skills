# GPU Readiness Debugging — Proxmox VM / Secure Boot

## Problem Statement

`nvidia-smi` fails with:

```
NVIDIA-SMI has failed because it couldn't communicate with the NVIDIA driver.
```

Meanwhile PCI device is visible (`lspci | grep -i nvidia` shows the GPU), driver package is installed (nvidia-driver-535), DKMS reports the module compiled, but `lsmod | grep nvidia` shows **nothing loaded**.

## Diagnostic Tree

### Level 1 — Quick Checks (run all in parallel)

```
1. lspci | grep -i nvidia
   → Should show the GPU. If not: check Proxmox PCI passthrough config.
2. lsmod | grep nvidia
   → Empty = module not loaded. Continue.
3. nvidia-smi
   → Error + no /dev/nvidia0 = driver not communicating.
4. ls -la /dev/nvidia*
   → /dev/nvidiactl exists but /dev/nvidia0 missing = module loaded but no device initialized.
   → Neither exists = module definitely not loaded.
5. cat /sys/kernel/security/lockdown
   → "none [integrity] confidentiality" = kernel lockdown mode active.
6. cat /proc/version  # Check kernel version
7. mokutil --sb-state  # Check Secure Boot status
```

### Level 2 — Identify the Block

**If lockdown shows `[integrity]` or `[confidentiality]`:**

```
dmesg | grep -i lockdown
→ "Kernel is locked down from EFI Secure Boot mode"
```

This means unsigned kernel modules are rejected. The `modprobe nvidia` call yields:

```
modprobe: ERROR: could not insert 'nvidia': Key was rejected by service
```

**"Key was rejected by service"** is the lockdown rejection, NOT a missing module binary. The module exists; the kernel won't load it because it's not signed by an enrolled MOK key.

### Level 3 — Module Signing Investigation

```
# Check who signed the module
modinfo -F signer /lib/modules/$(uname -r)/updates/dkms/nvidia.ko.zst
modinfo -F sig_key /lib/modules/$(uname -r)/updates/dkms/nvidia.ko.zst

# Check the MOK.der on disk
openssl x509 -in /var/lib/shim-signed/mok/MOK.der -inform DER -noout -fingerprint -sha256

# Compare fingerprints
```

**Common mismatch scenario:** The NVIDIA module was signed with `localhost.localdomain Secure Boot Module Signature key` (DKMS-generated), but the MOK.der on disk has a *different* fingerprint. This happens when:
- The key was regenerated after initial signing (driver reinstall)
- The MOK key was never enrolled after it was created
- Multiple keys exist and the wrong one was used

### Level 4 — Check MOK Enrolled Keys

```
mokutil --list-enrolled | grep -i "nvidia\|localhost"
mokutil --list-new 2>/dev/null  # Pending enrollments (waiting for reboot)
```

If empty: the signing key is not enrolled. The MOK database only has the Canonical CA (or whatever shipped with the distro).

## Resolution Options

| Option | Steps | Reboots | Secure Boot Preserved |
|--------|-------|---------|----------------------|
| **🥇 Resign + enroll existing MOK key** | (1) Resign module with the MOK.der on disk, (2) `mokutil --import /var/lib/shim-signed/mok/MOK.der`, (3) reboot, (4) enroll from UEFI MOK Manager prompt | 1 | ✅ Yes |
| **🥇 Fresh key + sign + enroll** | (1) Generate new MOK key, (2) sign the nvidia module, (3) enroll, (4) reboot | 1 | ✅ Yes |
| **🥈 Disable Secure Boot** | From Proxmox VM UEFI/OVMF menu at boot time | 1 | ❌ No |

### Fresh Key Method (Recommended if MOK.der is stale)

```bash
# 1. Generate new MOK key (if needed)
openssl req -new -x509 -newkey rsa:2048 -keyout MOK.priv -outform DER -out MOK.der -days 36500 -subj "/CN=localhost.localdomain Secure Boot Module Signature key/"
# (MOK.priv and MOK.der are typically in /var/lib/shim-signed/mok/)

# 2. Sign the NVIDIA modules
for mod in nvidia nvidia-uvm nvidia-drm nvidia-modeset; do
  sudo /usr/src/kernel-headers-$(uname -r)/scripts/sign-file sha512 /var/lib/shim-signed/mok/MOK.priv /var/lib/shim-signed/mok/MOK.der /lib/modules/$(uname -r)/updates/dkms/${mod}.ko.zst
done

# 3. Update initramfs
sudo update-initramfs -u

# 4. Enroll the key
sudo mokutil --import /var/lib/shim-signed/mok/MOK.der

# 5. Reboot — at the blue MOK Manager screen, select "Enroll MOK" → "Yes" → "Reboot"
```

### Resign with Existing Key

Same signing command as above but using the existing `/var/lib/shim-signed/mok/MOK.priv` and `MOK.der`. The key on disk might just never have been enrolled. After signing + enrolling + reboot, the module loads.

### Disable Secure Boot

On Proxmox VM boot, hammer F2/ESC/DEL to enter OVMF (UEFI) settings → Secure Boot → Disable → F10 Save & Exit.

## Post-Fix Verification

```bash
lsmod | grep nvidia           # Should show nvidia, nvidia_uvm, nvidia_drm, nvidia_modeset
nvidia-smi                    # Should show GPU info, driver version, temperature
ls -la /dev/nvidia*           # Should show /dev/nvidia0, /dev/nvidiactl, /dev/nvidia-uvm
```

## Proxmox-Specific Context

- **VM type:** Standard OVMF (UEFI) VM
- **GPU passthrough:** The PCI device (`01:00.0`) must be passed through at Proxmox host level
  - Check: `cat /etc/pve/qemu-server/<VMID>.conf` for `hostpci0:` entry
  - Need: `iommu=on` in `/etc/default/grub`, `vfio-pci` modules
  - Need: GPU bound to `vfio-pci` at host level to hide from host OS
- **NVIDIA driver inside VM:** Standard Ubuntu/Debian package (`nvidia-driver-535`), not host driver
- **OVMF + Secure Boot:** OVMF (UEFI for VMs) supports Secure Boot with enrolled MOK keys. The VM's UEFI firmware processes MOK just like physical hardware.

## Key Observations

- `/dev/nvidiactl` existing but module not loaded in `lsmod` is impossible in a healthy system — `nvidiactl` is a device created by the nvidia module. If it exists but nvidia-smi fails, check for stale device nodes from a previous boot or container escape.
- `535.309.01` is a stable driver for Maxwell (GM107/Quadro K2200). Compute capability 5.0 is well supported. No need for newer driver versions.
- The DKMS module `.ko.zst` files in `/lib/modules/*/updates/dkms/` are compressed with zstd. `modinfo` handles them transparently.
- On kernel 6.17+, the module format may need explicit zstd support. DKMS handles this automatically.
