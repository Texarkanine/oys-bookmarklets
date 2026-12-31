# disable-focus-api

Stops the page from knowing when you switch to another tab or window.

## What it does

- Hides `visibilitychange` events from the page.
- Hides window `focus` and `blur` events from `onfocus`, `onblur` and any listener added after you run it. Form fields keep their own focus events.
- Makes `document.hidden`, `document.visibilityState` and `document.hasFocus()` always report a visible, focused page.

## Limits

- It cannot stop a `focus` or `blur` listener that the page added to `window` before you ran it. Many pages do that, and they will still notice. Stopping them needs a userscript that runs before the page does.
- It does not reach into frames.
- It cannot hide other clues, such as the mouse leaving the window or timers slowing down in a background tab.
