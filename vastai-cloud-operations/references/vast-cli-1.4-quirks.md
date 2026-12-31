# Vast.ai CLI 1.4 Operational Quirks

These notes capture concrete CLI 1.4 behavior. Re-check official docs and live `--help` output when a newer release is installed.

## SSH Key Registration

Passing a `.pub` filename to `vastai create ssh-key` can store the literal filename as the account's `public_key`. Detect this with:

```bash
vastai show ssh-keys --raw
```

A valid value starts with an OpenSSH key type such as `ssh-ed25519`; a value like `/home/user/.ssh/key.pub` is wrong. Read the public key with your file-reading tool (or shell redirection), then pass the actual public-key text:

```bash
PUBKEY="$(< ~/.ssh/id_ed25519.pub)"
vastai create ssh-key "$PUBKEY"
```

For an already-created instance, attach the actual text and retry after a short propagation delay:

```bash
vastai attach ssh INSTANCE_ID "$PUBKEY"
```

Verify the private/public pair locally with `ssh-keygen -y` and fingerprints before blaming the host.

## Direct Versus Proxy SSH

The direct host/port returned by `vastai ssh-url` can reject a newly attached key while the Vast proxy endpoint succeeds. Inspect current instance metadata:

```bash
vastai show instance INSTANCE_ID --raw
```

Use the `ssh_host` and `ssh_port` values from that response with the matching private key:

```bash
ssh -i ~/.ssh/id_ed25519 -o IdentitiesOnly=yes -p SSH_PORT root@SSH_HOST
```

Use `StrictHostKeyChecking=accept-new` only for a newly allocated endpoint whose identity you have just obtained from Vast. Do not disable host-key checking globally.

## Account Credit

In `vastai show user --raw`, usable prepaid funds are in `credit`; `balance` may remain zero. Check `credit` when deciding whether the account can rent.

## Offer Cost Fields

For CLI 1.4 offer JSON:

- `dph_base`: compute price per hour.
- `storage_total_cost`: hourly storage charge for the requested allocation.
- `dph_total`: compute plus allocated storage before transfer.
- `discounted_dph_total`: discounted combined hourly amount, when applicable.
- `storage_cost`: dollars per GB-month, not per hour.
- `inet_down_cost` / `inet_up_cost`: dollars per GB from the instance/host perspective.

The legacy `dph` field may be null. Use `dph_base` as the compute input to the bundled estimator so storage is not counted twice.

## Cleanup Priority

As soon as a paid process exits:

1. Copy result files locally.
2. Verify expected files and checksums/parseability.
3. Destroy the instance non-interactively only after verification:

   ```bash
   vastai destroy instance INSTANCE_ID -y
   ```

   Omitting `-y` opens a confirmation prompt; in a non-interactive agent command it can abort without destroying anything while still returning enough output to be overlooked.
4. Confirm it no longer appears in `vastai show instances-v1 --raw`.
5. Only then write reports, posters, or logbook publication material.

A stopped instance retains its disk and continues storage billing. Treat the post-destroy instance-list check as the success condition, not the CLI's initial “destroying” message.
