# Mozilla Strip-On-Share: Real-World Upstream Data Sync Example

## Background

A link-sanitizing Discord bot strips tracking parameters from shared links using Mozilla's "strip-on-share" lists from the Firefox source tree. The bot ships with three JSON files at `src/`:

| File | License | Purpose |
|---|---|---|
| `StripOnShare.json` | MPL2 | Mozilla-maintained MPL-licensed rules |
| `StripOnShareLGPL.json` | LGPL | Mozilla-maintained LGPL-licensed rules (additional sites) |
| `StripOnShareCustom.json` | Custom | User-defined overrides (applied last, highest priority) |

These are committed to the repo as static files — the bot loads them at startup, merges them into a compiled lookup structure, and applies them per-message.

## Updates Are Important

Mozilla adds new sites and tracking parameters over time (e.g., `humblebundle` was added to the MPL2 list mid-2026). The lists are small but curated for Firefox's "strip-on-share" feature.

## Upstream URLs (as of mid-2026)

```
MPL2: https://raw.githubusercontent.com/mozilla-firefox/firefox/refs/heads/release/toolkit/components/antitracking/StripOnShareLists/MPL2/StripOnShare.json
LGPL: https://raw.githubusercontent.com/mozilla-firefox/firefox/refs/heads/release/toolkit/components/antitracking/StripOnShareLists/LGPL/StripOnShareLGPL.json
```

Note: the path changed at some point from `.../StripOnShareLists/StripOnShare.json` to `.../StripOnShareLists/MPL2/StripOnShare.json` (moved into an `MPL2/` subdirectory). The `release` branch should be pinned rather than `main` for stability.

## Format Migration (Mid-2026)

The upstream Mozilla lists changed their JSON schema:

**Legacy format (original):**
```json
{
  "twitter": {
    "queryParams": ["ref_src", "ref_url"],
    "topLevelSites": ["www.twitter.com", "twitter.com", "x.com"]
  },
  "global": {
    "queryParams": ["utm_source", "utm_medium", ...],
    "topLevelSites": ["*"]
  }
}
```

**New format (current):**
```json
{
  "twitter": {
    "queryParams": ["ref_src", "ref_url"],
    "origins": ["www.twitter.com", "twitter.com", "x.com"]
  },
  "global": {
    "isGlobal": true,
    "queryParams": ["utm_source", "utm_medium", ...]
  }
}
```

Changes:
- `topLevelSites` → **`origins`** for per-site rules (renamed, same semantics)
- `topLevelSites: ["*"]` → **`isGlobal: true`** for global rules (boolean instead of sentinel string)
- `queryParams` unchanged

## TypeScript Adaptation

The sanitizer was updated to accept both formats via a `RawStripOnShareRule` union type and a `normalizeRawRule()` function:

```typescript
type RawStripOnShareRule = {
  queryParams: string[];
  topLevelSites?: string[];   // legacy
  isGlobal?: boolean;         // new (global)
  origins?: string[];         // new (per-site)
};

function normalizeRawRule(rule: RawStripOnShareRule): StripOnShareRule {
  if (rule.topLevelSites) {
    return { queryParams: rule.queryParams, topLevelSites: rule.topLevelSites };
  }
  if (rule.isGlobal) {
    return { queryParams: rule.queryParams, topLevelSites: ['*'] };
  }
  return { queryParams: rule.queryParams, topLevelSites: rule.origins ?? [] };
}
```

**Key principle**: the code normalizes during compilation, not before saving. The on-disk JSON is kept in raw upstream format so the update script's SHA256 diff works correctly.

## Update Pipeline (Link-Sanitizer Bot)

A typical deployment uses the full pipeline:

1. **Script** at `scripts/update-strip-lists.sh`:
   - Fetches both MPL2 and LGPL JSONs from raw.githubusercontent.com
   - SHA256-compares each against the local `src/` copy
   - If either changed: overwrites files, runs `npm run build`, restarts `link-sanitizer.service`
   - If nothing changed: silent exit 0

2. **Systemd units**:
   - `update-strip-lists.service` — oneshot, runs as `botuser` (dedicated unprivileged user)
   - `update-strip-lists.timer` — `OnCalendar=daily`, `RandomizedDelaySec=30m`, `Persistent=true`

3. **Sudoers** at `/etc/sudoers.d/link-sanitizer`:
   ```
   botuser ALL=(ALL) NOPASSWD: /usr/bin/systemctl restart link-sanitizer
   ```

4. **Install** via `scripts/install-units.sh` (needs sudo once).

## Testing the Pipeline

1. Run the script manually: `bash scripts/update-strip-lists.sh`
   - First run: "CHANGED" for both files + rebuild + restart
   - Second run: "UNCHANGED" (silent exit 0)
2. Verify timer: `systemctl status update-strip-lists.timer`
3. Check logs: `journalctl -u update-strip-lists -f`
