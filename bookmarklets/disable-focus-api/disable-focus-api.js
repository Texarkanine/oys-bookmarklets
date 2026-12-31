(function () {
  function swallow(e) {
    /* Leave focus and blur on form fields and other elements alone. */
    var pageLevel = /visibilitychange$/.test(e.type) || e.target === window || e.target === document;
    if (pageLevel) e.stopImmediatePropagation();
  }
  ["blur", "focus", "visibilitychange", "webkitvisibilitychange"].forEach(function (type) {
    window.addEventListener(type, swallow, true);
  });
  window.onblur = window.onfocus = document.onvisibilitychange = null;

  function always(name, value) {
    Object.defineProperty(document, name, { configurable: true, get: function () { return value; } });
  }
  always("hidden", false);
  always("webkitHidden", false);
  always("visibilityState", "visible");
  always("webkitVisibilityState", "visible");
  document.hasFocus = function () { return true; };
})();
