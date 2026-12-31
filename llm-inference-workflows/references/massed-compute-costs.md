# Massed Compute cost audit

Refresh primary sources before quoting prices:
- https://vm.massedcompute.com/pricing
- https://vm-docs.massedcompute.com/docs/billing/overview
- https://vm-docs.massedcompute.com/docs/running-instances/instance-elements
- https://vm-docs.massedcompute.com/docs/persistent-storage/pricing-and-billing
- https://vm-docs.massedcompute.com/docs/persistent-storage/limitations
- https://vm-docs.massedcompute.com/docs/persistent-storage/faq

Distinguish normal VM traffic from persistent object-storage reads. The VM public rate card says no bandwidth charges; beta Persistent Storage separately bills downloads, including reads by the attached VM. Never extend the VM's free-network claim to its storage service.

At inspection, beta storage was $0.085/decimal GB-month, month=730h, billed minutely from account balance. Storage charge uses each day's high-water amount, deletions stop charges next day, measurements may lag one day. Downloads have a free allowance of 3x average stored GB per UTC calendar month, then $0.05/GB; uploaded data is not charged. Overage is assessed daily and not refunded if the average/free allowance later increases. Refresh rates before calculations.

Stop retains the VM allocation and continues full hourly billing; Delete/terminate ends VM billing and destroys local disk. Separate persistent data remains billable after instance deletion. Leaving the beta hides storage management but does NOT stop charges; delete data/storage before leaving or contact support.

Persistent Storage is object storage behind a filesystem, not a persistent local NVMe block volume. Copy model/dataset once to included local disk, run hot workloads there, then upload results; every uncached object fetch can add storage-download volume. Uploads are asynchronous: `sync /persistent/<name>` must finish before terminating; plain `sync` does not wait for the storage uploader. Do not attach one store to simultaneous instances.

VM billing docs say per-minute deductions after deploy; marketing mentions a 1-hour minimum term. Do not assert a guaranteed sub-hour minimum without resolving that discrepancy. Setup/download/kernel-compile time consumes rented VM time even if networking itself has no transfer fee. Auto-recharge charges a card at the balance threshold (minimum threshold $5), so a funded balance alone is not a hard experiment spending cap. No public evidence for per-account taxes/payment fees or guaranteed link throughput should be invented.
