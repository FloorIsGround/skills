# Proxmox VM storage investigation and online growth

Use this when the user asks whether a VM should gain storage or authorizes a resize. Map the **actual node and VM** before making a capacity claim; storage names in a cluster do not mean every node has the same mounted devices.

## Map guest to host and physical storage

On a trusted node, run read-only checks:

```bash
pvesh get /cluster/status --output-format json
qm list
pct list
qm config VMID
qm guest cmd VMID network-get-interfaces
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS,MODEL
pvesm status
lvs -a -o lv_name,lv_size,data_percent,metadata_percent,origin,pool_lv
vgs -o vg_name,vg_size,vg_free
smartctl --scan
```

Confirm the guest IP/MAC against its `qm config` network device. Map its virtual disk from `scsiN`/`virtioN` to the actual thin volume and physical SSD/HDD. Verify a separate bulk disk with `findmnt` and `pvesm status`: a configured but inactive storage entry is not available capacity. Proxmox root `df`, free VG extents, thin-pool free space, and a separate mount are different resources; do not add them as if directly usable by the VM's existing disk.

## VM backup preflight for a stateful database

1. Map the guest to its **owning node** with `pvesh get /cluster/resources --type vm --output-format json`, `qm config VMID`, and a confirmed guest address/MAC. Enumerate **every** VM disk and its backup flag; a guest PostgreSQL bind mount may live on a second virtual disk that must be captured with the root disk. An `agent: 1` VM configuration does not prove the QEMU guest agent is running: probe `qm guest cmd VMID ping`, then check the package/service inside the guest if it fails.
2. Check `pvesm status`, `findmnt -T /path/to/active/storage`, `df -hT` on the backup destination, and `lvs` for any source/restore LVM-thin pools. Ignore inactive storage entries. Reserve room for the completed archive **and** a disposable restore; do not restore a large VM root disk to a thin pool with less physical free space than its likely allocated blocks just because its nominal virtual size fits. A backup on the same physical drive as a VM disk is not an off-host recovery copy.
3. Decide backup consistency *before* a host write. Proxmox `vzdump` snapshot mode is near-live and calls guest fsfreeze only when the agent is enabled **and running**; otherwise it is a crash-consistent live backup with more cross-disk risk. `stop` mode offers higher consistency but interrupts every service in the VM. Ask for the downtime/guest-agent choice rather than silently falling back to unfrozen snapshot or taking an outage. See the official Proxmox Backup and Restore documentation for the mode contract.
4. After authorization, capture the full VM (configuration and all included disks) to an active backup storage, inspect the job's success and archive, copy it to a separate host with restricted file permissions and matching checksums, and test an isolated restore **without booting a duplicate networked guest**. Archive integrity alone is not proof that PostgreSQL recovers; keep any restore test away from the production IP/network and verify database readiness from a safe isolated environment. Only call recovery *tested* at the layer actually exercised, and keep the original backup until the migration rollback window ends.

## Decide whether to expand

Inside the guest, read `lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS`, `df -hT /`, and `parted -s /dev/DEVICE unit s print free`. Distinguish virtual disk capacity, partition size, filesystem size, and actual available blocks. The `QEMU HARDDISK` model inside a VM does not identify the host's physical disk.

For an LVM thin pool, calculate the remaining **physical** pool space if the proposed extra virtual capacity is eventually written. Leave headroom for other guests and metadata. A guest can report more free space than its host pool and then hit host-level ENOSPC first. Check SMART health, wear/age, and temperature on the host device; SMART PASSED is not a backup. Identify whether a secondary disk is on slower bulk media before proposing a move. Discuss backup availability and resize risk without silently creating a backup or making it a hard blocker after the user accepts the risk.

## Online expansion of a GPT/ext4 root VM via Proxmox guest agent

When the user explicitly authorizes expansion, confirm a GPT virtual disk with ext4 root on its **last partition** (not LVM or encrypted). Inspect backup expectations, pool headroom, guest `lsblk`, and `parted -s /dev/DEVICE unit s print free` before writing. Use the actual VMID, disk bus, device, partition number, start sector, type, GUID, and target size from live inspection; examples below are placeholders, not values to paste verbatim.


If guest SSH cannot sudo but QEMU guest agent is enabled, `qm guest exec VMID -- /usr/bin/id` confirms root execution. Guest-agent commands return a JSON object containing `exitcode`; the SSH command can still exit 0 when the guest command failed, so inspect **that field** after every step.

1. `qm resize VMID scsi0 TARGET_G` (absolute target) on the host; read back `qm config` and guest disk geometry before touching partitions.
2. After a GPT disk expansion, repair the backup GPT at the new end. `parted -s -f /dev/DEVICE resizepart N 100%` may fix the GPT but then **exit 1** because the mounted root partition needs confirmation; it has not resized the partition. Do not proceed to `resize2fs` until both on-disk and kernel partition sizes are verified.
3. If a supported partition grower is unavailable and `parted` cannot accept confirmation, record `sgdisk -i N /dev/DEVICE` (start, type, unique GUID, attributes/name) and the existing filesystem UUID/PARTUUID. Preserve all original metadata while expanding: `sgdisk -d N -n N:ORIGINAL_START:0 -t N:ORIGINAL_TYPE -u N:ORIGINAL_GUID /dev/DEVICE` (restore any nondefault attributes/name). This updates the GPT, not file contents. Then `partx -u -n N /dev/DEVICE` updates the live kernel partition size. Verify `sgdisk -i N`, `sgdisk -v`, `lsblk -b`, and `blkid` before proceeding; the filesystem UUID and PARTUUID must match their original values. An end sector at GPT last usable sector may trigger a nonfatal end-alignment warning; the start alignment determines I/O alignment.
4. Run `qm guest exec VMID --timeout 180 -- /usr/sbin/resize2fs /dev/ROOT_PARTITION` for online ext4 growth. Verify guest `df -hT /`, Proxmox `qm config`/`lvs`, and application health. No reboot should be needed when the kernel partition update succeeds. If the kernel cannot adopt the new size online, stop and schedule a maintenance reboot rather than resizing the filesystem against the old kernel view.

