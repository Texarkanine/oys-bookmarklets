(function (top) {
  /* A cascade layer makes these !important rules beat the page's unlayered !important ones, whatever their selectors. */
  var css = "@layer oys-allow-text-selection { * { -webkit-user-select: text !important; user-select: text !important; } }";
  var stop = function (e) { e.stopPropagation(); };

  /* Pages that enforce Trusted Types reject HTML strings, so build the style sheet through CSSOM. */
  function unlock(win, root) {
    var sheet = new win.CSSStyleSheet();
    sheet.replaceSync(css);
    root.adoptedStyleSheets = Array.from(root.adoptedStyleSheets).concat(sheet);
    root.addEventListener("selectstart", stop, true);
    root.querySelectorAll("*").forEach(function (el) {
      /* An inline !important beats any style sheet. */
      if (el.style) {
        el.style.removeProperty("user-select");
        el.style.removeProperty("-webkit-user-select");
      }
      if (el.shadowRoot) unlock(win, el.shadowRoot);
    });
  }

  function visit(win) {
    try {
      /* On window, so that handlers on the document and below never run. */
      win.addEventListener("selectstart", stop, true);
      unlock(win, win.document);
    } catch (e) {
      return; /* a cross-origin frame */
    }
    for (var i = 0; i < win.frames.length; i++) visit(win.frames[i]);
  }

  visit(top);
})(window);
