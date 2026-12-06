/* Demo bar (Notice, Prioritize, Explain). The data-seam note on step 2 is shown once per visit: on the first arrival
   at Prioritize in this browser session. Without JavaScript, or without session storage, it simply stays visible. */
(function () {
  "use strict";
  var seam = document.getElementById("ws-seam");
  if (!seam) return;
  var KEY = "unspoken-seam-seen";
  try {
    if (sessionStorage.getItem(KEY)) seam.hidden = true;
    else sessionStorage.setItem(KEY, "1");
  } catch (e) { /* storage unavailable: keep the note visible */ }
  var close = document.getElementById("ws-seam-close");
  if (close) close.addEventListener("click", function () {
    seam.hidden = true;
    var next = document.querySelector(".ws__next"); if (next) next.focus();
  });
})();
