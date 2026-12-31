(function () {
  function force(el, property, value) {
    el.style.setProperty(property, value, "important");
  }
  var offset = 0;
  [document.documentElement, document.body].forEach(function (el) {
    if (!el) return;
    var style = getComputedStyle(el);
    if (style.position === "fixed") {
      offset = offset || -parseInt(style.top, 10) || 0;
      force(el, "position", "static");
    }
    if (/hidden|clip/.test(style.overflowY)) {
      if (el === document.body) force(el, "overflow", "visible");
      else force(el, "overflow-y", "auto");
    }
  });
  if (offset) window.scrollTo(0, offset);
  ["wheel", "touchmove"].forEach(function (type) {
    window.addEventListener(type, function (e) { e.stopPropagation(); }, true);
  });
})();
