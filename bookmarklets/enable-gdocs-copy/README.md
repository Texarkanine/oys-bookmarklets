# Allow copy in Google Docs

Opens the current Google Doc in a plain view where you can select and copy.

## What it does

Google Docs draws the editor on a canvas, so there is no selected text for the browser to copy, even with the Docs key handling removed.

Run it on the Doc. It opens the Doc's `/mobilebasic` view, which is ordinary HTML, in a new tab, and removes that page's blocks on selecting and copying. Leave the editor tab open while you copy.

If your popup blocker stops the new tab, the plain view opens in the same tab instead. Run the bookmarklet again there. Do the same if the new tab opens but you still cannot select or copy.

Google does not promise that view will stay, and it may not open for every Doc.
