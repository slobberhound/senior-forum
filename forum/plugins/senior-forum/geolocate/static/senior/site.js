(function () {
  "use strict";

  const handlers = [];

  function runAll() {
    handlers.forEach((h) => {
      document.querySelectorAll(h.selector).forEach((el) => h.fn(el));
    });
  }

  // SeniorUI.onElement(selector, fn)
  // Calls fn(element) for every matching element, on load and again whenever
  // Misago's React app changes the page. fn MUST be idempotent: React can
  // replace nodes at any time, so check whether your UI is already in place.
  window.SeniorUI = {
    onElement(selector, fn) {
      handlers.push({ selector, fn });
      runAll();
    },
  };

  let scheduled = false;
  new MutationObserver(() => {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(() => {
      scheduled = false;
      runAll();
    });
  }).observe(document.body, { childList: true, subtree: true });

  // Placeholder location button on the thread page header.
  SeniorUI.onElement(".page-header-thread-details", (details) => {
    if (details.parentElement.querySelector(":scope > .senior-location")) return;

    const wrap = document.createElement("div");
    wrap.className = "senior-location";
    wrap.style.padding = "8px 0";

    const button = document.createElement("button");
    button.type = "button";
    button.className = "btn btn-default btn-outline";
    button.textContent = "Add location";
    button.addEventListener("click", () => alert("IMPLEMENT ME"));

    wrap.appendChild(button);
    details.insertAdjacentElement("afterend", wrap);
  });
})();
