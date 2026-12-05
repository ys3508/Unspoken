/* Old addresses keep working after the restructure (2026-12-03):
   index.html?activity=rNN[&ev=N] (the former Home Replay)  ->  explain.html?activity=rNN[&ev=N]
   care-review.html[#…]                                      ->  prioritize.html[#…] */
(function () {
  var p = location.pathname, q = location.search, h = location.hash;
  if (/care-review\.html$/.test(p)) location.replace("prioritize.html" + q + h);
  else if (/[?&]activity=/.test(q)) location.replace("explain.html" + q + h);
})();
