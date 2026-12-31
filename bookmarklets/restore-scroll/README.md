# Restore scrolling

Lets you scroll a page that has locked scrolling.

## What it does

- Overrides `overflow: hidden` and `position: fixed` on the page's `html` and `body` elements.
- Stops the page from intercepting the mouse wheel and touch scrolling.

It does not remove the overlay that often comes with a scroll lock, and it does not unlock scrolling inside other boxes on the page.
