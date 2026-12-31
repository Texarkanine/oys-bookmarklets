# Allow right-click

Brings back the right-click menu, copy and paste on pages that block them.

## What it does

Stops the page's own handlers from seeing these events: `contextmenu`, `copy`, `cut`, `paste`, `mousedown`, `mouseup`, `beforeunload` and `beforeprint`. It does the same in frames it can reach.

Because it covers `mousedown` and `mouseup`, parts of a page that depend on them may stop responding until you reload.
