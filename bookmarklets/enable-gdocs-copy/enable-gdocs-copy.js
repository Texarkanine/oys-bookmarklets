(function () {
  var doc = location.pathname.match(/^\/document\/(u\/\d+\/)?d\/([^\/]{2,})(\/mobilebasic)?/);
  if (location.hostname !== "docs.google.com" || !doc) {
    alert("Open a Google Doc first, then run this bookmarklet.");
    return;
  }

  /* Undo the plain view's copy blocks. Docs rejects HTML strings (Trusted Types), so use CSSOM. */
  function unlock(win) {
    var sheet = new win.CSSStyleSheet();
    sheet.replaceSync("* { -webkit-user-select: text !important; user-select: text !important; }");
    win.document.adoptedStyleSheets = Array.from(win.document.adoptedStyleSheets).concat(sheet);
    ["selectstart", "mousedown", "mouseup", "contextmenu", "dragstart", "copy", "keydown"].forEach(function (type) {
      win.addEventListener(type, function (e) { e.stopImmediatePropagation(); }, true);
    });
  }

  if (doc[3]) {
    unlock(window);
    alert("Selecting and copying are unlocked on this page.");
    return;
  }

  /* This script ends if its own page navigates, so open the plain view in a new tab and unlock it from here. */
  var url = "/document/" + (doc[1] || "") + "d/" + doc[2] + "/mobilebasic" + location.search;
  var view = window.open(url);
  if (!view) {
    location.assign(url);
    return;
  }
  var tries = 0;
  var timer = setInterval(function () {
    tries += 1;
    if (view.closed || tries > 300) {
      clearInterval(timer);
    } else if (view.location.pathname.indexOf("/mobilebasic") > -1 && view.document.readyState === "complete") {
      clearInterval(timer);
      unlock(view);
    }
  }, 100);
})();
