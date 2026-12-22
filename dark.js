/*! sss.marketing light / dark switch.
 *  Loaded in <head> right after /ab.js, before the page draws, so a dark visitor never sees a light flash.
 *  Everyone starts in light. The choice is kept in this browser only (no cookie) and follows the visitor
 *  from page to page. The colours live in /dark.css; the button markup is in each page's header.
 */
(function () {
  "use strict";
  var KEY = "sss_mode", root = document.documentElement;
  var LABEL = { fr: ["Passer en mode sombre", "Passer en mode clair"], en: ["Switch to dark mode", "Switch to light mode"] };
  var meta, light;
  function stored() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function apply(mode) {
    var dark = mode === "dark";
    root.setAttribute("data-mode", dark ? "dark" : "light");
    meta = meta || document.querySelector('meta[name="theme-color"]');
    if (meta) {
      light = light || meta.getAttribute("content");
      meta.setAttribute("content", dark ? "#0B1C2C" : light);
    }
    var text = (LABEL[(root.lang || "fr").slice(0, 2)] || LABEL.en)[dark ? 1 : 0];
    var b = document.querySelectorAll(".mode-btn");
    for (var i = 0; i < b.length; i++) { b[i].setAttribute("aria-label", text); b[i].title = text; }
  }
  apply(stored());
  // Dark visitors see neither colour of the cream / blue test, so they are not counted in it.
  if (root.getAttribute("data-mode") === "dark") window.SSS_AB = null;
  document.addEventListener("DOMContentLoaded", function () {
    apply(root.getAttribute("data-mode"));
    var b = document.querySelectorAll(".mode-btn");
    for (var i = 0; i < b.length; i++) b[i].addEventListener("click", function () {
      var next = root.getAttribute("data-mode") === "dark" ? "light" : "dark";
      try { localStorage.setItem(KEY, next); } catch (e) {}
      apply(next);
    });
  });
})();
