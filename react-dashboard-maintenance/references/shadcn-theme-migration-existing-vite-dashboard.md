# Archived source: frontend-design/shadcn-theme-migration-existing-vite-dashboard

---
name: shadcn-theme-migration-existing-vite-dashboard
description: Migrate an existing Vite + React + Tailwind dashboard to shadcn/ui with minimal disruption, preserving behavior while introducing preset-based theming and light/dark support.
license: MIT
---

# shadcn Theme Migration for Existing Vite Dashboards

Use this when:
- A frontend already exists and works, but styling/theming is ad hoc or hard to iterate on.
- The user wants to adopt shadcn/ui or a shadcn preset without rewriting the app.
- The codebase is Vite + React + Tailwind, often with custom components and non-trivial feature logic.
- The goal is better theming/light-dark support while preserving current functionality.

## Core approach

Do not rewrite the app into "stock shadcn".

Instead:
1. Install shadcn as the theme/primitives layer.
2. Preserve feature logic and existing state flows.
3. Migrate primitives first (buttons, inputs, cards, badges).
4. Migrate modal/drawer shells only if behavior parity is easy.
5. Tune tokens after the preset is installed.

This is especially important for dashboards with complex behavior like grid layout editing, drawers, async detail loading, or custom modals.

## Pre-flight checks

Before planning or implementing, inspect:
- package manager and frontend package file
- existing Tailwind setup
- entrypoint (`src/main.tsx`)
- current theme file (`styles.css`, `globals.css`, etc.)
- whether shadcn already exists (`components.json`, `src/components/ui/*`)
- whether helper deps already exist:
  - `class-variance-authority`
  - `clsx`
  - `tailwind-merge`
  - `lucide-react`
  - `@radix-ui/*`

Useful checks:
- Search for `@import "tailwindcss"` or Tailwind config usage.
- Search for `components.json`.
- Search for `@/lib/utils` imports.
- Read `vite.config.ts` and `tsconfig.json` to see whether path aliases already exist.
- Read the current global stylesheet end-to-end before init if the app has custom layout/theme logic; you will need to merge, not replace, what shadcn adds.

## Important experiential findings

1. In an existing Vite monorepo app, shadcn CLI can be initialized directly inside the frontend workspace with:

```bash
npx shadcn@latest init --template vite --cwd apps/frontend --preset <PRESET_ID> --yes
```

2. A very common blocker is missing import aliases. If init fails with:

```text
No import alias found in your tsconfig.json file.
```

add both pieces before retrying:

`apps/frontend/tsconfig.json`
```json
{
  "compilerOptions": {
    "baseUrl": ".",
    "paths": {
      "@/*": ["src/*"]
    }
  }
}
```

`apps/frontend/vite.config.ts`
```ts
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

resolve: {
  alias: {
    "@": path.resolve(__dirname, "src")
  }
}
```

Then rerun init.

3. Current shadcn output in this environment may depend on `radix-ui` (not necessarily `@radix-ui/*`) and may add imports like:
- `@import "tw-animate-css";`
- `@import "shadcn/tailwind.css";`
- `@import "@fontsource-variable/public-sans";`

So always inspect the generated dependency set instead of assuming older shadcn package conventions.

4. `styles.css` may be updated by appending shadcn theme layers after your existing custom CSS. When that happens, you must manually reorder and merge the file so semantic shadcn tokens are the foundation and dashboard-specific utilities/third-party overrides remain intact.

5. A successful preset init may only scaffold a tiny starter set (for example `src/components/ui/button.tsx` plus `src/lib/utils.ts`) and update the global stylesheet. That is normal. Use `npx shadcn@latest add ... --cwd apps/frontend --yes` to bring in the next primitives you actually need, such as:

```bash
npx shadcn@latest add input textarea card badge --cwd apps/frontend --yes
```

6. In this environment, generated primitives may not use `forwardRef` by default. If an existing app passes `ref` to `Button`, `Input`, or `Textarea` (common for anchored popovers/buttons or autofocus inputs), convert those generated components to `React.forwardRef(...)` before adopting them broadly.

7. The preset theme is best treated as a semantic token base, not the final dashboard palette. A practical migration pattern is:
- keep shadcn semantic tokens (`--background`, `--card`, `--muted`, `--accent`, `--primary`, `--border`, `--ring`)
- map your legacy dashboard surface utilities on top of them (`surface-card`, `surface-row`, `text-dim`, etc.)
- add one or two reusable dashboard-specific utilities such as a nested row surface and a stronger active pill state so hierarchy and selected states survive the migration.

8. Watch for regressions caused by conditional screen unmount/remount when the dashboard contains measurement logic (`ResizeObserver`, `offsetHeight`, container width refs, transformed canvases, React Grid Layout wrappers, etc.). If a dashboard view disappears after switching away and back, a common root cause is that effects were attached only on initial mount and did not rebind when the dashboard screen remounted. In that case:
- key measurement/observer effects to the active screen (for example `screen === "dashboard"`)
- bail out of those effects when the dashboard view is not mounted
- re-run width/height synchronization when returning to the dashboard screen
This is especially relevant when Source Catalog / Settings / alternate screens conditionally replace the dashboard DOM.

## Biggest risks

1. `styles.css`/theme file gets overwritten in a way that breaks app-specific utilities.
   - Common casualties: scrollbar styling, layout helpers, grid/drag CSS, custom utilities.
2. Overlay components (modal/drawer/sheet) are migrated too aggressively and break working flows.
3. The app loses compact dashboard density because stock shadcn defaults are more spacious.
4. Aliases expected by generated components (`@/...`) are missing.

## Recommended migration order

### Phase 1: Foundation only
- Run shadcn init in the frontend workspace with the desired preset.
- Inspect generated files:
  - `components.json`
  - `package.json`
  - `src/components/ui/*`
  - changes to `styles.css` / theme file
- Immediately run typecheck/build.

### Phase 2: Alias compatibility
If generated files use imports like:

```ts
import { cn } from "@/lib/utils"
```

then add:
- Vite alias in `vite.config.ts`
- TS paths in `tsconfig.json`
- `src/lib/utils.ts` with `cn()` helper

Do this before re-running `shadcn init` if the CLI aborts on alias validation.

Canonical helper:

```ts
import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
```

### Phase 3: Merge theme layers, do not replace them
Treat the generated theme file as a merge target, not a full replacement.

Preferred structure:
1. Tailwind/shadcn imports
2. shadcn root theme variables
3. dark theme variables
4. app shell styling
5. dashboard-specific utilities
6. library overrides (e.g. react-grid-layout)

Preserve existing app-specific CSS such as:
- drag state classes
- layout compensation styles
- custom scrollbars
- widget/row density helpers
- third-party library overrides

### Phase 4: Migrate primitives, not business logic
Replace first:
- buttons
- inputs
- textareas
- badges
- cards
- separators/tabs where useful

Keep:
- current handlers
- current state ownership
- current async flows
- current `data-testid` hooks

Good strategy:
- Wrap existing markup with shadcn primitives.
- Avoid changing feature logic unless necessary.
- For generated primitives that do not forward refs, upgrade them to `React.forwardRef(...)` before attaching refs from existing code (for example, buttons used with `ref={...}` anchors or inputs with `autoFocus`).

Also add theme bootstrapping early:
- apply stored theme class to `document.documentElement` in `src/main.tsx` before initial render to avoid flash-of-wrong-theme
- add a small `useTheme()` hook/provider for `light | dark | system`
- expose the visible mode toggle only after theme tokens are stable

### Phase 5: Evaluate overlays last
For existing modal/drawer components:
- Keep the current shell if it already behaves correctly.
- Only switch to `Dialog` / `Sheet` / `Drawer` if parity is straightforward.

Rule of thumb:
If the component has pagination, async fetching, pin/unpin flows, refresh logic, or special close/open behavior, preserve logic first and migrate visuals second.

### Phase 6: Tune the preset for the product
Do not accept the preset raw as final design.

For dashboards, tune:
- page background vs card vs nested row contrast
- one authoritative accent family
- compact spacing/density
- light and dark mode readability
- scrollbar theming derived from semantic tokens

## Semantic token guidance

After migration, prefer semantic variables over ad hoc colors:
- `--background`
- `--foreground`
- `--card`
- `--card-foreground`
- `--popover`
- `--border`
- `--input`
- `--muted`
- `--muted-foreground`
- `--accent`
- `--accent-foreground`
- `--destructive`
- `--ring`

Use these to drive custom utilities instead of hardcoded palette values.

For custom scrollbars, derive from theme variables so they work in both modes.

## What not to do

- Do not replace React Grid Layout or another working layout engine just because shadcn is being added.
- Do not refactor business state and theming in the same step.
- Do not convert the app into a generic shadcn example layout.
- Do not remove test IDs casually.
- Do not migrate every component in one giant change.

## Verification checklist

After each phase:

```bash
pnpm --filter @your/frontend check
pnpm --filter @your/frontend build
```

Manual checks:
- app loads
- main screens still open
- modals/drawers still work
- grid drag/resize still works
- filters/search still work
- async refresh/pin actions still work
- light mode looks intentional
- dark mode looks intentional
- Chrome scrollbars are still on-theme

## Good deliverables

When the user asks for planning first, create a plan document that includes:
- exact files likely to change
- preservation goals for current behavior
- explicit non-goals
- phase-by-phase migration order
- risk notes about CSS merge and overlay parity
- the exact shadcn init command with `--cwd` and preset

## Best-fit use case

This approach is ideal when the user says something like:
- "Can we move this app onto shadcn without losing current functionality?"
- "Theming is getting hard; I wish we'd started with a framework."
- "I have a shadcn preset I want to use, but the current app already exists."

The correct response is not a rewrite. The correct response is a controlled migration plan with theme foundations first.