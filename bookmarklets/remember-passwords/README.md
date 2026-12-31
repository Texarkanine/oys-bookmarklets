# Remember passwords

Lets the browser offer to save a password on forms that try to stop it.

## What it does

- Sets `autocomplete` to `on` wherever a form or form field declares it.
- Removes each form's `onsubmit` handler.
- Reports how many of each it changed.

Run it before you type your password. Some sites need their `onsubmit` handler to log you in: if submitting stops working, reload the page.

## Also check your browser settings

Three things can stop your browser from saving a password:

1. The site tells the browser not to save it. This bookmarklet changes that.
2. You told the browser never to save it for this site. Remove the site from the list.
3. Password saving is off for all sites. Turn it on.

The bookmarklet cannot change 2 or 3. Use the steps for your browser.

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

### LibreWolf, Tor Browser and Mullvad Browser

These browsers are based on Firefox, and they turn password saving off for all sites. In Firefox, the setting is `signon.rememberSignons`.

**LibreWolf** ([its settings file](https://codeberg.org/librewolf/settings/src/branch/master/librewolf.cfg)):

1. Go to `about:config`.
2. Set `signon.rememberSignons` to `true`.

**Tor Browser** turns saving off so that it does not keep this data on disk ([its settings file](https://gitlab.torproject.org/tpo/applications/tor-browser/-/blob/HEAD/browser/app/profile/001-base-profile.js)). If you turn it on, you lose some of that protection. A separate password manager is a safer choice. To turn it on:

1. Go to `about:config`.
2. Set `signon.rememberSignons` to `true`.
3. In **Settings**, turn off **Always use private browsing mode**.
4. Restart the browser.

These steps come from a [2023 answer on the Tor Project Forum](https://forum.torproject.org/t/how-to-re-enable-login-saving-on-tor-browser-desktop/7926).

**Mullvad Browser** locks the setting off. You cannot change it in `about:config`. Use a separate password manager.
