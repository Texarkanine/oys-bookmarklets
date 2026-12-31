(function () {
  var doc = location.pathname.match(/^\/document\/(u\/\d+\/)?d\/([^\/]{2,})/);
  if (location.hostname !== "docs.google.com" || !doc) {
    alert("Open a Google Doc first, then run this bookmarklet.");
    return;
  }
  location.assign("/document/" + (doc[1] || "") + "d/" + doc[2] + "/mobilebasic" + location.search);
})();
