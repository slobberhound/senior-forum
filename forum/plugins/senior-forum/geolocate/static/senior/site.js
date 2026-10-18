(function () {
  "use strict";

  // ---------------------------------------------------------------
  // SeniorUI: re-run DOM hooks whenever Misago's React app re-renders
  // ---------------------------------------------------------------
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
    refresh: runAll,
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

  // ---------------------------------------------------------------
  // Helpers
  // ---------------------------------------------------------------
  function csrfToken() {
    const input = document.querySelector('input[name="csrfmiddlewaretoken"]');
    if (input) return input.value;
    const match = document.cookie.match(/(?:^|; )misagocsrftoken=([^;]+)/);
    return match ? decodeURIComponent(match[1]) : "";
  }

  // Thread id when the current page is a thread page, otherwise null.
  function threadIdFromUrl() {
    const match = window.location.pathname.match(/\/t\/[^/]+\/(\d+)\//);
    return match ? match[1] : null;
  }

  function withTimeout(promise, ms) {
    return Promise.race([
      promise,
      new Promise((_, reject) => setTimeout(() => reject(new Error("timeout")), ms)),
    ]);
  }

  function getPosition() {
    return new Promise((resolve, reject) => {
      navigator.geolocation.getCurrentPosition(resolve, reject, {
        enableHighAccuracy: false,
        timeout: 10000,
        maximumAge: 60000,
      });
    });
  }

  // Free client-side reverse geocoding (BigDataCloud). Must be called from the browser
  // that obtained the coordinates, never from our server (see their fair-use policy).
  // The endpoint redirects from api.bigdatacloud.net to api-bdc.io; fetch follows it.
  async function cityFromCoords(lat, lon) {
    const url =
      "https://api.bigdatacloud.net/data/reverse-geocode-client" +
      `?latitude=${encodeURIComponent(lat)}&longitude=${encodeURIComponent(lon)}&localityLanguage=en`;
    const response = await fetch(url, { signal: AbortSignal.timeout(8000) });
    if (!response.ok) throw new Error("lookup failed");
    const data = await response.json();
    const city = data.city || data.locality;
    if (!city) throw new Error("no city found");
    return { city: city, region: data.principalSubdivision || "" };
  }

  // {city, region} from the browser's location, or null if it isn't available.
  async function locateUser(status) {
    try {
      // The browser's own timeout doesn't start until the user answers the permission
      // prompt, so also give up after 20 seconds in total.
      const pos = await withTimeout(getPosition(), 20000);
      status.textContent = "Finding your city...";
      return await cityFromCoords(pos.coords.latitude, pos.coords.longitude);
    } catch (err) {
      console.error("[senior] locateUser failed:", err && err.name, err && err.message);
      return null; // denied, timed out, or the lookup failed: caller falls back to typing
    }
  }

  async function api(threadId, method, body) {
    const response = await fetch(`/senior/api/threads/${threadId}/location/`, {
      method: method,
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
      body: body ? JSON.stringify(body) : undefined,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || "Something went wrong. Please try again.");
    return data;
  }

  // ---------------------------------------------------------------
  // Saved location state. The server embeds it in the page (base.html).
  // ---------------------------------------------------------------
  function readSavedLocation() {
    const el = document.getElementById("senior-thread-location");
    if (!el) return null;
    try {
      return JSON.parse(el.textContent);
    } catch (e) {
      return null;
    }
  }

  let currentLocation = readSavedLocation();

  // Locations of threads seen in lists: threadId (string) -> {city, region} | null
  const locationCache = new Map();

  function formatLocation(loc) {
    return loc.region ? `${loc.city}, ${loc.region}` : loc.city;
  }

  // Where a location tag leads: threads within 25 miles of that place.
  function tagUrl(loc) {
    return (
      "/senior/search/results/?" +
      new URLSearchParams({ city: loc.city, region: loc.region || "", radius: "25" })
    );
  }

  // ---------------------------------------------------------------
  // Thread page widget
  // ---------------------------------------------------------------
  function makeButton(label) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "btn btn-default btn-outline";
    button.textContent = label;
    return button;
  }

  function setBusy(wrap, busy) {
    wrap.querySelectorAll("button").forEach((b) => (b.disabled = busy));
  }

  // Rebuilds the whole widget from currentLocation, so it is always consistent.
  function render(wrap, message) {
    wrap.textContent = "";

    if (currentLocation) {
      const tag = document.createElement("a");
      tag.textContent = "Location: " + formatLocation(currentLocation);
      tag.href = tagUrl(currentLocation);
      tag.title = "Find threads within 25 miles of " + formatLocation(currentLocation);
      tag.style.marginRight = "12px";
      tag.style.fontWeight = "bold";
      wrap.appendChild(tag);
    }

    const status = document.createElement("span");
    status.setAttribute("role", "status");
    status.style.marginLeft = "12px";
    status.textContent = message || "";

    const add = makeButton(currentLocation ? "Change location" : "Add location");
    add.addEventListener("click", () => addLocation(wrap, status));
    wrap.appendChild(add);

    if (currentLocation) {
      const remove = makeButton("Remove location");
      remove.style.marginLeft = "8px";
      remove.addEventListener("click", () => removeLocation(wrap, status));
      wrap.appendChild(remove);
    }

    wrap.appendChild(status);
  }

  async function addLocation(wrap, status) {
    const threadId = threadIdFromUrl();
    if (!threadId) {
      status.textContent = "Couldn't tell which thread this is.";
      return;
    }

    setBusy(wrap, true);
    status.textContent = "Waiting for your browser's permission...";
    let message = "";
    try {
      let body = await locateUser(status);
      if (!body) {
        const city = window.prompt("We couldn't get your location. Which city is this thread about?");
        if (!city) {
          render(wrap, "");
          return;
        }
        body = { city: city };
      }
      status.textContent = "Saving...";
      const result = await api(threadId, "POST", body);
      currentLocation = { city: result.city, region: result.region };
      locationCache.set(threadId, currentLocation);
      message = "Location saved.";
    } catch (err) {
      message = err.message;
    }
    render(wrap, message);
  }

  async function removeLocation(wrap, status) {
    const threadId = threadIdFromUrl();
    if (!threadId || !window.confirm("Remove the location from this thread?")) return;

    setBusy(wrap, true);
    status.textContent = "Removing...";
    let message = "";
    try {
      await api(threadId, "DELETE");
      currentLocation = null;
      locationCache.set(threadId, null);
      message = "Location removed.";
    } catch (err) {
      message = err.message;
    }
    render(wrap, message);
  }

  // ---------------------------------------------------------------
  // Location tags on thread lists
  // ---------------------------------------------------------------
  // Selector for links to threads inside the page. Tighten this to the row title links
  // once you've checked the real markup (otherwise tags may appear in other lists too).
  const LIST_LINK_SELECTOR = '#page-mount a[href^="/t/"]';
  const THREAD_PATH = /^\/t\/[^/]+\/(\d+)\/$/;
  const pendingIds = new Set();
  let flushTimer = null;

  function scheduleFlush() {
    if (flushTimer) return;
    flushTimer = setTimeout(flushPending, 50);
  }

  async function flushPending() {
    flushTimer = null;
    const ids = Array.from(pendingIds).slice(0, 100);
    ids.forEach((id) => pendingIds.delete(id));
    if (!ids.length) return;
    let found = {};
    try {
      const response = await fetch(`/senior/api/locations/?threads=${ids.join(",")}`, {
        credentials: "same-origin",
      });
      if (response.ok) found = (await response.json()).locations || {};
    } catch (err) {
      console.error("[senior] location lookup failed:", err);
    }
    ids.forEach((id) => locationCache.set(id, found[id] || null));
    SeniorUI.refresh();
    if (pendingIds.size) scheduleFlush();
  }

  function applyTag(link, loc) {
    let tag = link.nextElementSibling;
    if (tag && !tag.classList.contains("senior-location-tag")) tag = null;

    if (!loc) {
      if (tag) tag.remove();
      return;
    }
    if (!tag) {
      tag = document.createElement("a");
      tag.className = "senior-location-tag";
      tag.style.cssText =
        "margin-left:8px;padding:2px 8px;border-radius:10px;background:#e9ecef;" +
        "font-size:0.85em;white-space:nowrap;text-decoration:none";
      link.insertAdjacentElement("afterend", tag);
    }
    const text = formatLocation(loc);
    if (tag.textContent !== text) tag.textContent = text;
    tag.title = "Find threads within 25 miles of " + text;
    const href = tagUrl(loc);
    if (tag.getAttribute("href") !== href) tag.setAttribute("href", href);
  }

  SeniorUI.onElement(LIST_LINK_SELECTOR, (link) => {
    if (threadIdFromUrl()) return; // on a thread page the header widget shows the location
    if (window.location.pathname.startsWith("/senior/")) return; // our own pages show their own tags
    const match = THREAD_PATH.exec(link.pathname);
    if (!match) return; // skips "last post" links like /t/slug/2/last/
    const id = match[1];

    if (locationCache.has(id)) {
      applyTag(link, locationCache.get(id));
    } else if (!pendingIds.has(id)) {
      pendingIds.add(id);
      scheduleFlush();
    }
  });

  // ---------------------------------------------------------------
  // Search page: fill the city from the browser's location
  // ---------------------------------------------------------------
  SeniorUI.onElement("#senior-use-location", (button) => {
    if (button.dataset.bound) return;
    button.dataset.bound = "1";

    const input = document.getElementById("senior-city");
    const region = document.getElementById("senior-region");
    const status = document.getElementById("senior-location-status");
    // Typing a different city means the remembered region no longer applies.
    input.addEventListener("input", () => (region.value = ""));

    button.addEventListener("click", async () => {
      button.disabled = true;
      status.textContent = "Waiting for your browser's permission...";
      const place = await locateUser(status);
      button.disabled = false;
      if (!place) {
        status.textContent = "We couldn't get your location. Please type a city.";
        return;
      }
      input.value = place.city;
      region.value = place.region;
      status.textContent = "Searching...";
      input.form.submit();
    });
  });

  // ---------------------------------------------------------------
  // Mount the widget under the thread page header
  // ---------------------------------------------------------------
  SeniorUI.onElement(".page-header-thread-details", (details) => {
    if (details.parentElement.querySelector(":scope > .senior-location")) return;

    const wrap = document.createElement("div");
    wrap.className = "senior-location";
    wrap.style.padding = "8px 0";
    render(wrap, "");
    details.insertAdjacentElement("afterend", wrap);
  });
})();
