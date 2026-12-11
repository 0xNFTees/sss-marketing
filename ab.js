/*! sss.marketing colour test: clinical blue vs the current cream.
 *  Loaded in <head> before the page draws, so nobody sees a flash of the other colours.
 *
 *  ON = false  Nobody is split. Everyone sees cream. Add ?theme=blue to any URL to preview blue
 *              in your own browser (?theme=cream to go back). Previews are never counted as test data.
 *  ON = true   Each new visitor gets cream or blue at random, 50/50, and keeps it on later visits
 *              (stored in this browser only, no cookie). s.js tags their events with the arm.
 *
 *  To end the test: set ON back to false (everyone returns to cream), or make the winner the default.
 */
(function () {
  "use strict";
  var ON = false;
  var ARM_KEY = "sss_ab_color";      // test assignment, only written while ON
  var PREVIEW_KEY = "sss_theme_preview";
  var theme = "cream", arm = null;
  try {
    var q = new URLSearchParams(location.search).get("theme");
    if (q === "blue" || q === "cream") localStorage.setItem(PREVIEW_KEY, q);
    var preview = localStorage.getItem(PREVIEW_KEY);
    if (preview) {
      theme = preview;
    } else if (ON) {
      arm = localStorage.getItem(ARM_KEY);
      if (arm !== "blue" && arm !== "cream") {
        arm = Math.random() < 0.5 ? "blue" : "cream";
        localStorage.setItem(ARM_KEY, arm);
      }
      theme = arm;
    }
  } catch (e) { arm = null; }
  window.SSS_THEME = theme;   // what this browser shows
  window.SSS_AB = arm;        // test arm, or null when not part of the test
  if (theme !== "blue") return;
  var root = document.documentElement;
  root.setAttribute("data-theme", "blue");
  var meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute("content", "#F3F8FC");
  // Navy logo in place of the near-black one.
  document.addEventListener("DOMContentLoaded", function () {
    var imgs = document.querySelectorAll('img[src="/logo-nav.png"]');
    for (var i = 0; i < imgs.length; i++) {
      imgs[i].srcset = "/logo-nav-navy.png 1x, /logo-nav-navy@2x.png 2x, /logo-nav-navy@3x.png 3x";
      imgs[i].src = "/logo-nav-navy.png";
    }
  });
})();
