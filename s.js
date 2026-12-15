/*! sss.marketing visitor counts. No cookies, nothing stored about the visitor.
 *  Counts page views, clicks on the main buttons, and confirmed bookings.
 *  Visit any page with ?notrack=1 to stop counting your own browser (?notrack=0 to undo). */
(function () {
  "use strict";
  var URL_ = "https://zikfxleqejynrwelgpbc.supabase.co/functions/v1/collect";
  try {
    var q = new URLSearchParams(location.search);
    if (q.get("notrack") === "1") localStorage.setItem("sss_notrack", "1");
    if (q.get("notrack") === "0") localStorage.removeItem("sss_notrack");
    if (localStorage.getItem("sss_notrack")) return;
  } catch (e) {}
  if (navigator.webdriver) return;

  function send(ev) {
    ev.k = "site";
    ev.h = location.hostname;
    ev.u = location.pathname;
    ev.lg = (document.documentElement.lang || "").slice(0, 2);
    if (window.SSS_AB) ev.ab = window.SSS_AB;   // colour test arm (see /ab.js), only while the test is on
    var body = JSON.stringify(ev);
    try { if (navigator.sendBeacon && navigator.sendBeacon(URL_, body)) return; } catch (e) {}
    try { fetch(URL_, { method: "POST", body: body, keepalive: true, mode: "no-cors" }); } catch (e) {}
  }

  // Page view, with where the visitor came from.
  var ref = "";
  try {
    if (document.referrer) {
      var r = new URL(document.referrer);
      if (r.hostname !== location.hostname) ref = r.hostname;
    }
  } catch (e) {}
  var p = new URLSearchParams(location.search);
  send({ n: "pageview", r: ref, us: p.get("utm_source"), um: p.get("utm_medium"), uc: p.get("utm_campaign") });

  // The campaign a visit arrived from (an email link's utm values), kept for this tab only,
  // so the button clicks and the booking made later in the visit count toward it.
  var camp = null;
  try {
    if (p.get("utm_campaign") || p.get("utm_source")) {
      camp = { us: p.get("utm_source"), um: p.get("utm_medium"), uc: p.get("utm_campaign") };
      sessionStorage.setItem("sss_utm", JSON.stringify(camp));
    } else {
      camp = JSON.parse(sessionStorage.getItem("sss_utm") || "null");
    }
  } catch (e) {}
  function withCamp(ev) {
    if (camp) { ev.us = camp.us; ev.um = camp.um; ev.uc = camp.uc; }
    return ev;
  }

  // Clicks on the buttons that lead to a booking, the calculator, pricing or email.
  var CTA = ".cta-primary, .cta-nav, .btn, .offer-btn, .hero-try, .pricing-mail, [data-track]";
  document.addEventListener("click", function (e) {
    var a = e.target && e.target.closest ? e.target.closest("a") : null;
    if (!a) return;
    var href = a.getAttribute("href") || "";
    if (!(a.matches(CTA) || /#contact|#calculateur|^mailto:|\/tarifs/.test(href))) return;
    var label = a.getAttribute("data-track") || (a.textContent || "").replace(/\s+/g, " ").trim();
    send(withCamp({ n: "cta_click", l: label.slice(0, 80) }));
  }, true);

  // How far down the page the visitor read (once each at 50% and 90%), and one "engaged" event
  // when a person has been on the page 10 seconds and has scrolled, tapped or typed.
  // Link scanners in mail systems open the page but never do either, so this separates them from people.
  var depth = { 50: false, 90: false }, acted = false, engagedSent = false, t0 = Date.now();
  function onScroll() {
    var h = document.documentElement.scrollHeight - window.innerHeight;
    var pct = h > 0 ? (window.scrollY / h) * 100 : 100;
    [50, 90].forEach(function (d) {
      if (!depth[d] && pct >= d) { depth[d] = true; send(withCamp({ n: "scroll", l: String(d) })); }
    });
  }
  function act() {
    acted = true;
    if (!engagedSent && Date.now() - t0 >= 10000) { engagedSent = true; send(withCamp({ n: "engaged" })); }
  }
  window.addEventListener("scroll", function () { onScroll(); act(); }, { passive: true });
  ["pointerdown", "keydown", "touchstart"].forEach(function (ev) { document.addEventListener(ev, act, { passive: true, capture: true }); });
  setTimeout(function () { if (acted && !engagedSent) { engagedSent = true; send(withCamp({ n: "engaged" })); } }, 10000);

  // A booking confirmed by the booking service (dispatched by the homepage).
  window.addEventListener("sss-booked", function () { send(withCamp({ n: "booked" })); });
})();
