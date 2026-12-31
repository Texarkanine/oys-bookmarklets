(function () {
  "use strict";
  var all = document.getElementsByTagName("*");
  var i;
  var max;
  for (i = 0, max = all.length; i < max; i += 1) {
    if (all[i].oncopy) {
      all[i].oncopy = null;
    }
    if (all[i].onpaste) {
      all[i].onpaste = null;
    }
  }
})()
