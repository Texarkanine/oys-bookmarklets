# Remember passwords

Lets the browser offer to save a password on forms that try to stop it.

## What it does

- Sets `autocomplete` to `on` wherever a form or form field declares it.
- Removes each form's `onsubmit` handler.
- Reports how many of each it changed.

Run it before you type your password. Some sites need their `onsubmit` handler to log you in: if submitting stops working, reload the page.
