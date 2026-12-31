# Allow text selection

Lets you select text on pages that block it.

## What it does

Makes all text selectable and stops the page's `selectstart` handlers. It does the same in open shadow roots and in frames it can reach.

Handlers the page had already registered on `window` to capture `selectstart` still run. Some pages block selection by cancelling `mousedown` instead; [allow-right-click](https://github.com/Texarkanine/oys-bookmarklets/tree/main/bookmarklets/allow-right-click) stops those.
