// Otynx website: theme toggle, copy buttons, mobile menu, tabs, docs table of contents.
// No tracking, no third-party code.
(function () {
  "use strict";

  // ---- theme ----
  var root = document.documentElement;
  var toggle = document.querySelector(".theme-toggle");
  function currentTheme() {
    var set = root.getAttribute("data-theme");
    if (set) return set;
    return window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
  }
  function updateToggleLabel() {
    if (!toggle) return;
    var next = currentTheme() === "dark" ? "light" : "dark";
    toggle.setAttribute("aria-label", "Switch to " + next + " mode");
  }
  if (toggle) {
    updateToggleLabel();
    toggle.addEventListener("click", function () {
      var next = currentTheme() === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("otynx-theme", next); } catch (e) { /* private mode */ }
      updateToggleLabel();
    });
  }

  // ---- copy buttons ----
  function copyText(text, button) {
    function done() {
      var old = button.textContent;
      button.textContent = "Copied";
      setTimeout(function () { button.textContent = old; }, 1500);
    }
    if (navigator.clipboard && window.isSecureContext) {
      navigator.clipboard.writeText(text).then(done, function () { fallback(text); done(); });
    } else {
      fallback(text); done();
    }
  }
  function fallback(text) {
    var area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "absolute";
    area.style.left = "-9999px";
    document.body.appendChild(area);
    area.select();
    try { document.execCommand("copy"); } catch (e) { /* nothing else to try */ }
    document.body.removeChild(area);
  }
  document.querySelectorAll("[data-copy]").forEach(function (button) {
    button.addEventListener("click", function () {
      var target = button.getAttribute("data-copy");
      var text = target
        ? target
        : (button.closest(".code") || button.parentElement).querySelector("code").innerText;
      copyText(text.replace(/\n$/, ""), button);
    });
  });

  // ---- mobile menu ----
  var menuButton = document.querySelector(".menu-btn");
  var links = document.getElementById("nav-links");
  if (menuButton && links) {
    menuButton.addEventListener("click", function () {
      var open = links.classList.toggle("open");
      menuButton.setAttribute("aria-expanded", open ? "true" : "false");
    });
    links.addEventListener("click", function (event) {
      if (event.target.tagName === "A") {
        links.classList.remove("open");
        menuButton.setAttribute("aria-expanded", "false");
      }
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && links.classList.contains("open")) {
        links.classList.remove("open");
        menuButton.setAttribute("aria-expanded", "false");
        menuButton.focus();
      }
    });
  }

  // ---- tabs (arrow keys move between tabs) ----
  document.querySelectorAll(".tabs").forEach(function (tabs) {
    var buttons = Array.prototype.slice.call(tabs.querySelectorAll('[role="tab"]'));
    function select(button) {
      buttons.forEach(function (b) {
        var selected = b === button;
        b.setAttribute("aria-selected", selected ? "true" : "false");
        b.tabIndex = selected ? 0 : -1;
        document.getElementById(b.getAttribute("aria-controls")).hidden = !selected;
      });
    }
    buttons.forEach(function (button, index) {
      button.addEventListener("click", function () { select(button); });
      button.addEventListener("keydown", function (event) {
        var next = null;
        if (event.key === "ArrowRight") next = buttons[(index + 1) % buttons.length];
        if (event.key === "ArrowLeft") next = buttons[(index - 1 + buttons.length) % buttons.length];
        if (event.key === "Home") next = buttons[0];
        if (event.key === "End") next = buttons[buttons.length - 1];
        if (next) { event.preventDefault(); select(next); next.focus(); }
      });
    });
  });

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---- demo video: plays only while visible, never if you prefer less motion ----
  var video = document.getElementById("demo-video");
  var videoToggle = document.querySelector(".demo-toggle");
  if (video && videoToggle) {
    video.removeAttribute("controls");   // our own Play/Pause button instead
    videoToggle.hidden = false;
    var userPaused = reduceMotion;       // reduced motion: wait for a click
    function label() { videoToggle.textContent = video.paused ? "Play video" : "Pause video"; }
    function tryPlay() {
      var played = video.play();
      if (played && played.catch) played.catch(function () { label(); });
    }
    video.addEventListener("play", label);
    video.addEventListener("pause", label);
    videoToggle.addEventListener("click", function () {
      if (video.paused) { userPaused = false; tryPlay(); } else { userPaused = true; video.pause(); }
    });
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting && !userPaused) tryPlay();
          if (!entry.isIntersecting && !video.paused) video.pause();
        });
      }, { threshold: 0.35 }).observe(video);
    } else if (!userPaused) {
      tryPlay();
    }
    label();
  }

  // ---- scroll reveal on the home page (staggered, like the video) ----
  // Only when the page is actually on screen: a background tab may never report
  // scrolling, and content must never stay hidden.
  if (!reduceMotion && document.visibilityState === "visible" &&
      !document.querySelector(".docs") && "IntersectionObserver" in window) {
    var selectors = [
      ".hero .container > *", ".section-head", ".demo-frame", ".story > *", ".tier", ".also .panel",
      ".steps li", ".levels > div", ".example", ".table-wrap", ".promises li", ".split > *",
      ".faq details", ".cta .container > *",
    ];
    var revealer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) { entry.target.classList.add("in"); revealer.unobserve(entry.target); }
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
    document.querySelectorAll(selectors.join(",")).forEach(function (el) {
      // Siblings enter one after another, 70 ms apart (capped so lists don't drag).
      var index = Array.prototype.indexOf.call(el.parentElement.children, el);
      el.style.setProperty("--reveal-delay", Math.min(index, 6) * 70 + "ms");
      el.classList.add("reveal");
      revealer.observe(el);
    });
  }

  // ---- docs: table of contents ----
  var toc = document.querySelector(".toc");
  if (toc) {
    // Open the contents box on wide screens, keep it folded on phones.
    var wide = window.matchMedia("(min-width: 901px)");
    function syncToc() { if (wide.matches) toc.setAttribute("open", ""); }
    syncToc();
    if (wide.addEventListener) wide.addEventListener("change", syncToc);

    // Fold it again after picking a section on a phone.
    toc.addEventListener("click", function (event) {
      if (event.target.tagName === "A" && !wide.matches) toc.removeAttribute("open");
    });

    // Highlight the section you're reading.
    var tocLinks = Array.prototype.slice.call(toc.querySelectorAll('a[href^="#"]'));
    var byId = {};
    tocLinks.forEach(function (a) { byId[a.getAttribute("href").slice(1)] = a; });
    if ("IntersectionObserver" in window) {
      var observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting && byId[entry.target.id]) {
            tocLinks.forEach(function (a) { a.classList.remove("active"); a.removeAttribute("aria-current"); });
            byId[entry.target.id].classList.add("active");
            byId[entry.target.id].setAttribute("aria-current", "true");
          }
        });
      }, { rootMargin: "-80px 0px -70% 0px" });
      Object.keys(byId).forEach(function (id) {
        var el = document.getElementById(id);
        if (el) observer.observe(el);
      });
    }
  }
})();
