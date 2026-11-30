(function () {
  "use strict";

  window.__siteReady = true;

  var root = document.documentElement;
  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var hasIO = "IntersectionObserver" in window;

  /* ---------- Light / dark theme ----------
     Follows the browser / device theme until the visitor picks one with the toggle. */
  var toggle = document.querySelector("[data-theme-toggle]");
  var themeMeta = document.getElementById("theme-color");
  var schemeMeta = document.getElementById("color-scheme");
  var lightQuery = window.matchMedia("(prefers-color-scheme: light)");

  function savedTheme() {
    try {
      var t = localStorage.getItem("theme");
      return t === "light" || t === "dark" ? t : null;
    } catch (e) { return null; }
  }

  function currentTheme() {
    return root.getAttribute("data-theme") === "light" ? "light" : "dark";
  }

  function applyTheme(theme) {
    root.setAttribute("data-theme", theme);
    // "only light" stops Chrome's auto dark mode from re-darkening the light theme
    if (schemeMeta) schemeMeta.setAttribute("content", theme === "light" ? "only light" : "dark");
    if (themeMeta) themeMeta.setAttribute("content", theme === "light" ? "#f7f7f5" : "#09090b");
    if (toggle) toggle.setAttribute("aria-label", theme === "light" ? "Switch to dark theme" : "Switch to light theme");
  }

  applyTheme(currentTheme());

  if (toggle) {
    toggle.addEventListener("click", function () {
      var next = currentTheme() === "light" ? "dark" : "light";
      try { localStorage.setItem("theme", next); } catch (e) {}
      applyTheme(next);
    });
  }

  function onSystemThemeChange() {
    if (!savedTheme()) applyTheme(lightQuery.matches ? "light" : "dark");
  }
  if (lightQuery.addEventListener) lightQuery.addEventListener("change", onSystemThemeChange);
  else if (lightQuery.addListener) lightQuery.addListener(onSystemThemeChange);

  /* ---------- Fade sections in as they scroll into view ---------- */
  var reveals = Array.prototype.slice.call(document.querySelectorAll(".reveal"));
  if (!hasIO || reduceMotion) {
    root.classList.add("reveal-all");
  } else {
    reveals.forEach(function (el) {
      var siblings = Array.prototype.filter.call(el.parentElement.children, function (c) {
        return c.classList.contains("reveal");
      });
      el.style.transitionDelay = Math.min(siblings.indexOf(el), 4) * 70 + "ms";
    });
    var revealObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        var el = entry.target;
        el.classList.add("in");
        revealObserver.unobserve(el);
        // hand control back to the element's own hover transitions once it has arrived
        setTimeout(function () {
          el.classList.remove("reveal", "in");
          el.style.transitionDelay = "";
        }, 1100);
      });
    }, { rootMargin: "0px 0px -6% 0px", threshold: 0.06 });
    reveals.forEach(function (el) { revealObserver.observe(el); });
  }

  /* ---------- Highlight the section in view in the left menu ---------- */
  var tocLinks = Array.prototype.slice.call(document.querySelectorAll(".toc a"));
  if (hasIO && tocLinks.length) {
    var byId = {};
    var current = null;
    tocLinks.forEach(function (a) { byId[a.hash.slice(1)] = a; });
    var sectionObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        if (current) current.classList.remove("active");
        current = byId[entry.target.id] || null;
        if (current) current.classList.add("active");
      });
    }, { rootMargin: "-35% 0px -60% 0px" });
    Object.keys(byId).forEach(function (id) {
      var section = document.getElementById(id);
      if (section) sectionObserver.observe(section);
    });
  }

  /* ---------- Soft light that follows the mouse ---------- */
  var spot = document.querySelector(".spotlight");
  if (spot && !reduceMotion && window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
    var px = 0, py = 0, frame = 0;
    window.addEventListener("pointermove", function (e) {
      if (e.pointerType && e.pointerType !== "mouse") return;
      px = e.clientX; py = e.clientY;
      if (frame) return;
      frame = requestAnimationFrame(function () {
        spot.style.transform = "translate3d(" + px + "px," + py + "px,0)";
        spot.classList.add("on");
        frame = 0;
      });
    }, { passive: true });
    root.addEventListener("mouseleave", function () { spot.classList.remove("on"); });
  }

  /* ---------- Local time in Hyderabad ---------- */
  var clock = document.getElementById("clock");
  if (clock && window.Intl && Intl.DateTimeFormat) {
    var fmt = new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", hour12: false });
    var tick = function () { clock.textContent = fmt.format(new Date()); };
    tick();
    setInterval(tick, 15000);
  }
})();
