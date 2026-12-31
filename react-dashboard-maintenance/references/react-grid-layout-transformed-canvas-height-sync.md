# Archived source: software-development/react-grid-layout-transformed-canvas-height-sync

---
name: react-grid-layout-transformed-canvas-height-sync
description: Fix clipped or cut-off widgets in React Grid Layout dashboards that use CSS scale transforms and manual height compensation.
license: MIT
---

# React Grid Layout transformed canvas height sync

Use this when a dashboard built with `react-grid-layout` renders inside a scaled canvas (`transform: scale(...)`) and the page uses a separate wrapper height to compensate for the transform. Typical symptom: adding a widget near the bottom makes it appear clipped or cut off until the user clicks, drags, or otherwise triggers another layout update.

## When this applies

- A wrapper sets explicit height like `canvasNaturalHeight * zoom`
- The actual grid canvas is absolutely positioned and scaled with `transform: scale(...)`
- Widget add/remove changes layout height, but the compensation wrapper updates late
- The bug is worse on large viewports or dense layouts
- Interacting with the widget afterwards "fixes" it

## Root cause pattern

The logical layout updates before the measured DOM height settles.

Common bad pattern:
- measure once in a `useEffect([layoutItems])`
- rely on a single `requestAnimationFrame`
- only re-measure on drag/resize stop

`react-grid-layout` can finalize its internal height slightly after the React commit, so the compensation wrapper may remain stale for a frame or longer.

## Recommended fix

### 1. Add a ResizeObserver on the real canvas element

Observe the element whose `offsetHeight` represents the true unscaled grid height.

Example refs:
- `canvasRef` for the transformed inner canvas
- wrapper height derived from `canvasNaturalHeight * zoom`

Update stored height from the observer for non-drag layout changes.

### 2. Guard against drag/resize feedback loops

During active drag/resize, a ResizeObserver can cause extra state updates and lag.
Use a ref flag like:

```ts
const gridInteractingRef = useRef(false);
```

Set it:
- `true` in `onDragStart` / `onResizeStart`
- `false` in `onDragStop` / `onResizeStop`

Ignore observer updates while the flag is true.

### 3. Add multi-pass post-render measurements for add/remove actions

A single measurement is not always enough.
Use a helper that measures repeatedly after the commit:

```ts
function measureCanvasHeight() {
  requestAnimationFrame(() => {
    requestAnimationFrame(() => {
      if (canvasRef.current) setCanvasNaturalHeight(canvasRef.current.offsetHeight);
    });
  });
}

function syncCanvasHeightSoon() {
  measureCanvasHeight();
  window.setTimeout(measureCanvasHeight, 0);
  window.setTimeout(measureCanvasHeight, 80);
  window.setTimeout(measureCanvasHeight, 220);
}
```

Call this from an effect keyed to widget count or other structural layout changes:

```ts
useEffect(() => {
  syncCanvasHeightSoon();
}, [layoutItems.length]);
```

Prefer `layoutItems.length` over the entire layout array when the problem is add/remove clipping rather than every drag pixel.

### 4. Keep explicit measurements on interaction end

Still call a measurement after drag/resize stop:

```ts
onDragStop={(newLayout) => {
  gridInteractingRef.current = false;
  setLayoutItems([...newLayout]);
  measureCanvasHeight();
}}
```

and similarly for `onResizeStop`.

## Verification steps

1. Remove a bottom widget.
2. Add it back using the UI path that previously failed.
3. Immediately check:
   - widget exists in DOM
   - page/body scroll height increased
   - grid height increased
4. Confirm there is no need for a follow-up click to unclip it.
5. Run frontend type-check.

## Good browser-debugging pattern

Use browser console automation to sample layout over time right after the click:

```js
new Promise(resolve => {
  const sample = () => ({
    body: document.body.scrollHeight,
    html: document.documentElement.scrollHeight,
    grid: document.querySelector('.react-grid-layout')?.getBoundingClientRect().height,
    widgets: document.querySelectorAll('[data-testid^="widget-"]').length
  });
  const out = {};
  [0, 30, 80, 160, 260, 500].forEach(ms =>
    setTimeout(() => {
      out['t' + ms] = sample();
      if (ms === 500) resolve(out);
    }, ms)
  );
});
```

If `widgets` increases before `body/html/grid`, the compensation measurement is lagging.

## Pitfalls

- Do not rely on a single `useEffect([layoutItems])` measurement.
- Do not let ResizeObserver continuously update state during drag; it can make interactions janky.
- Do not assume the bug is z-index or overflow if another click fixes it; delayed height sync is a common cause.
- Large monitors and 100% zoom often make this more obvious because more of the layout is visible at once.

## Best fit

This skill is best for transformed dashboard canvases and custom scroll-compensation wrappers. If the app is not using explicit post-transform height compensation, investigate overflow, container clipping, and stacking contexts first.
