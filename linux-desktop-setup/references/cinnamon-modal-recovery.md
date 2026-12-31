# Cinnamon Modal Recovery — Worked Example

Session 2026-09-02. Cinnamon-Screenshot extension v1.3.2 tucked a full-screen
modal overlay onto the desktop after `Ctrl+Q`, and it would not clear.

## What happened

- User hit the extension hotkey (`Ctrl+Q` opens Cinnamon-Screenshot), then
  alt-tabbed away. The overlay — a dark full-screen Clutter layer with a
  centered "Full Screen / Active Window / Selection / Close" panel and a
  "Timer (s):" control — stayed up, dimming everything and blocking all input.
- Reported as "I hit Ctrl+Q but accidentally alt-tabbed out and it's stuck on
  my screen and I can't interact with it."

## Why finding it was tricky

- `wmctrl -l` did **not** list the overlay — it's a Clutter modal, not a
  managed X window.
- Found it via `xwininfo -root -tree`, which surfaced an unnamed fullscreen
  child at the active monitor's geometry:
  ```
  0x2618bac (has no name): ()  2560x1400+1920+0  +1920+0
  ```
  (2560x1400 at +1920+0 = the right/primary monitor.)
- `ps -eo pid,comm | grep -i screenshot` returned nothing — confirming there
  was **no dedicated screenshot process** to kill. The extension runs in-process
  inside `cinnamon --replace` (PID 1940 at the time).

## What did NOT work (do not retry these)

- XTEST synthetic **Escape** (`xtest.fake_input(...KeyPress/KeyRelease)`) — the
  event never reached the modal; the overlay stayed viewable.
- XTEST synthetic **click** on the red "Close" button at its exact screen
  coords (found by pixel-scanning a `gnome-screenshot` capture for the red
  blob and cross-checking with a `vision_analyze` crop) — also swallowed by the
  modal grab.
- Root cause: a Clutter **modal grab** captures input *at* the overlay, so
  fake/synthetic events injected below it never deliver to its actors.

## What worked

```bash
export DISPLAY=:0
(cinnamon --replace >/tmp/cinnamon-restart.log 2>&1 &)
sleep 4
# overlay gone:
xwininfo -root -tree | grep -c 0x2618bac   # 0
pgrep -af 'cinnamon --replace'             # shell is back
```

Confirmed via a fresh `gnome-screenshot` + `vision_analyze`: overlay gone,
desktop clean, and **all** other apps (Minecraft, Telegram, Firefox, Discord,
Chrome, Steam, Spotify, VSCode, LibreOffice) still open and visible. This is a
shell-only restart; it never touches other X clients.

## Notes for next time

- The extension's own cancel key is `Escape` (`overlay.js` binds
  `KEY_Escape` -> `hideOverlay()`), and `disable()` does **not** clean up a
  live modal — so reload/disable alone may not clear it. `cinnamon --replace`
  is the reliable path.
- If the user would rather not re-trigger it, consider re-binding the hotkey
  away from `Ctrl+Q` (default is `<Control>q`) or disabling the extension.
