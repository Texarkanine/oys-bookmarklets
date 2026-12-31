# Remember passwords

Lets the browser offer to save a password on forms that try to stop it.

## What it does

- Sets `autocomplete` to `on` wherever a form or form field declares it.
- Removes each form's `onsubmit` handler.
- Reports how many of each it changed.

Run it before you type your password. Some sites need their `onsubmit` handler to log you in: if submitting stops working, reload the page.

## Also check your browser settings

This bookmarklet changes the page only. If password saving is off in your browser, turn it on.

### Chrome

1. Open the menu (⋮). Select **Passwords and autofill**, then **Google Password Manager**.
2. Select **Settings**.
3. Turn on **Offer to save passwords and passkeys**.
4. If the site is in **Declined sites and apps**, remove it.

Google's instructions: [Manage passwords in Chrome](https://support.google.com/chrome/answer/95606?co=GENIE.Platform%3DDesktop).

### Edge

1. Open **Settings and more** (…). Select **Passwords**.
2. Turn on **Ask to save passwords and passkeys**.

Microsoft's instructions: [Save or forget passwords in Microsoft Edge](https://support.microsoft.com/en-us/article/54fba061-1385-86ad-a62e-42350a9d77db).

If you told Edge never to save the password for this site:

1. Go to `edge://settings/passwords`.
2. Find **Never saved** at the end of the page.
3. Remove the site.

Microsoft's article does not include these steps. They come from a [community answer on Microsoft Q&A](https://learn.microsoft.com/en-us/answers/questions/97723693-ddc5-4d06-aabd-a1591cf1eb29/undoing-never-saved-passwords).

### Firefox

1. Open **Settings**. Select **Passwords and autofill**. In older versions, select **Privacy & Security**.
2. Select **Ask to save passwords**.
3. Select **Manage password exceptions**. If the site is in the list, remove it.

Mozilla's instructions: [Password Manager in Firefox](https://support.mozilla.org/en-US/kb/password-manager-remember-delete-edit-logins).

[LibreWolf](https://codeberg.org/librewolf/settings/src/branch/master/librewolf.cfg), which is based on Firefox, turns password saving off by default. To turn it on:

1. Go to `about:config`.
2. Set `signon.rememberSignons` to `true`.
