---
name: react-dashboard-maintenance
description: "Maintain Vite/React/Tailwind dashboards: shadcn themes, RGL layout, canvas tokens."
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [react, vite, dashboard, tailwind, shadcn, react-grid-layout, theming, frontend]

---

# React Dashboard Maintenance

## Overview

Use this umbrella when an existing dashboard already works and needs careful frontend evolution rather than a rewrite. It consolidates two narrow dashboard-maintenance skills: shadcn/theme migration for existing Vite dashboards and React Grid Layout transformed-canvas height synchronization.

Detailed legacy notes are preserved in `references/`.

## When to Use

- User wants to adopt shadcn/ui, a preset, or light/dark theme tokens in an existing app.
- Dashboard uses Vite + React + Tailwind and custom feature logic that must be preserved.
- React Grid Layout widgets appear clipped/cut off, especially with CSS scale transforms and wrapper height compensation.
- A frontend refactor risks breaking modals, drawers, async detail flows, grid editing, or `data-testid` hooks.

## Core Principle

This skill provides maintenance and regression discipline rather than a visual-design direction. Load `frontend-design` when its project contracts or control-surface safety notes apply.

Preserve behavior first. Migrate styling, tokens, and primitives incrementally.

Do not rewrite working dashboard logic into a stock component-demo architecture.

## Controlled shadcn/theme Migration

1. Inspect existing package manager, Tailwind setup, global stylesheet, aliases, and current custom utilities.
2. Initialize shadcn in the frontend workspace, not the monorepo root, when applicable.
3. Add path aliases (`@/*`) before/while running shadcn if the CLI requires them.
4. Merge generated CSS/token layers into the existing stylesheet; do not replace app-specific CSS blindly.
5. Migrate primitives first: buttons, inputs, cards, badges.
6. Migrate overlays last and only if behavior parity is straightforward.
7. Preserve test IDs and state ownership.
8. Tune semantic tokens after the preset is installed; do not accept the preset raw as final product design.

## React Grid Layout / Transformed Canvas Height Bugs

Typical symptom: adding a widget near the bottom makes it appear clipped until the user clicks or drags.

Root cause pattern:
- scaled inner canvas uses `transform: scale(...)`
- wrapper height is derived from unscaled canvas height times zoom
- layout height updates before DOM measurement settles

Recommended fix:
- Observe the real grid/canvas element with `ResizeObserver`.
- Ignore observer updates during active drag/resize to avoid jank.
- Run multi-pass measurements after add/remove actions (`requestAnimationFrame`, short timeouts).
- Keep explicit measurements on drag/resize stop.

## Frontend Refactor Safety Checklist

- [ ] Typecheck/build after each migration phase.
- [ ] In split frontend/backend apps, verify the dev proxy targets the local backend route prefix actually used by the API client (for example `/v1` -> `http://127.0.0.1:<backend-port>`), not a stale production host or old `/api` prefix.
- [ ] Start the frontend from the frontend workspace when validating Vite locally; monorepo root argument forwarding can produce confusing host/allowed-host behavior.
- [ ] Smoke-test one real frontend route and one proxied API call before calling the dashboard "accessible".
- [ ] Main dashboard loads, switches screens, and remounts correctly.
- [ ] Grid drag/resize/add/remove works.
- [ ] Modals/drawers preserve async flows and close/open behavior.
- [ ] Light and dark modes both have intentional contrast.
- [ ] Scrollbars and third-party library overrides remain themed.
- [ ] `data-testid` hooks are not removed casually.

## Common Pitfalls

1. Treating theme migration as permission to rewrite feature state.
2. Letting shadcn-generated CSS overwrite custom layout/drag/scrollbar utilities.
3. Forgetting generated primitives may need `forwardRef` if existing code passes refs.
4. Measuring a scaled grid once and assuming the wrapper height is settled.
5. Letting ResizeObserver update state continuously during drag/resize.
6. Missing remount cases when alternate dashboard screens conditionally replace the DOM.

## Verification Pattern

For UI measurement bugs, use browser console sampling immediately after the failing action: compare widget count, grid height, body/html scroll height, and wrapper height at 0/30/80/160/260/500ms. If widgets appear before heights update, the compensation measurement is lagging.

For theme migrations, run typecheck/build and manually verify core dashboard flows after every phase rather than batching all changes into one risky step.
