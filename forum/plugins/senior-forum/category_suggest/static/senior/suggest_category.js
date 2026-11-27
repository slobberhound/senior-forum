(function () {
  "use strict";

  // ---------------------------------------------------------------
  // SeniorUI: re-run DOM hooks whenever Misago's React app re-renders
  // (same block as the other scripts; whichever loads first wins)
  // ---------------------------------------------------------------
  const handlers = [];

  function runAll() {
    handlers.forEach((h) => {
      document.querySelectorAll(h.selector).forEach((el) => h.fn(el));
    });
  }

  // SeniorUI.onElement(selector, fn)
  // Calls fn(element) for every matching element, on load and again whenever
  // Misago's React app changes the page. fn MUST be idempotent.
  window.SeniorUI = window.SeniorUI || {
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
  // Configuration: everything that depends on Misago's posting form.
  // The two PLACEHOLDER selectors are guesses: replace them after inspecting the form.
  // ---------------------------------------------------------------
  const ENDPOINT = "/senior/api/suggest-category/";
  const FORM_ROOT = "#posting-mount";
  const PREVIEW_BUTTON_TEXT = /preview/i;                      // the existing button we sit next to
  const BODY_SELECTOR = "textarea.markup-editor-textarea";     // confirmed by the voice-to-text script
  const TITLE_SELECTOR = ".posting-dialog-thread-title input";
  const CATEGORY_SELECT_SELECTOR = ".posting-dialog-category-select select";

  const MIN_CHARS = 20;       // the server enforces the same minimum
  const TIMEOUT_MS = 12000;
  const FAIL_TEXT = "Could not create a suggestion.";

  // ---------------------------------------------------------------
  // State. Kept outside the buttons because React can delete and re-create them at any time.
  // phases: idle, loading, suggested, applied, failed, manual
  // ---------------------------------------------------------------
  const state = { phase: "idle", suggestion: null, message: "", ticket: 0 };

  function setState(phase, extra) {
    state.phase = phase;
    if (extra && "suggestion" in extra) state.suggestion = extra.suggestion;
    state.message = (extra && extra.message) || "";
    document.querySelectorAll(".senior-suggest-category").forEach(render);
  }

  function resetState() {
    state.ticket += 1; // discards any request still in flight
    state.suggestion = null;
    setState("idle");
  }

  // ---------------------------------------------------------------
  // Helpers
  // ---------------------------------------------------------------
  function csrfToken() {
    const name =
      typeof window.misago_csrf === "string" && window.misago_csrf
        ? window.misago_csrf
        : "misagocsrftoken";
    for (const part of document.cookie.split("; ")) {
      const [key, ...rest] = part.split("=");
      if (key === name) return decodeURIComponent(rest.join("="));
    }
    return "";
  }

  // Compare names ignoring case, punctuation and the indentation dashes in category lists
  const norm = (s) =>
    String(s || "").replace(/[^\p{L}\p{N}]+/gu, " ").trim().toLowerCase();

  // Misago indents subcategories ("- Name", non-breaking spaces): remove that before using the name
  const cleanName = (text) =>
    String(text || "").replace(/^[\s\u00a0\-\u2013\u2014\u00b7\u2022]+/, "").trim();

  const findTitleField = () => document.querySelector(`${FORM_ROOT} ${TITLE_SELECTOR}`);
  const findBodyField = () => document.querySelector(`${FORM_ROOT} ${BODY_SELECTOR}`);

  // The category chooser: the <select> with the most real (non-empty, enabled) options
  function findCategorySelect() {
    let best = null;
    let bestCount = 1; // a real chooser has at least two selectable options
    for (const select of document.querySelectorAll(`${FORM_ROOT} ${CATEGORY_SELECT_SELECTOR}`)) {
      const count = [...select.options].filter((o) => o.value && !o.disabled).length;
      if (count > bestCount) {
        best = select;
        bestCount = count;
      }
    }
    return best;
  }

  // The real list: whatever the form itself currently offers as categories
  function readCategoriesFromPage() {
    const select = findCategorySelect();
    if (!select) return null; // custom dropdown: the server uses its own list
    return [...select.options]
      .filter((o) => o.value && !o.disabled)
      .map((o) => ({ id: o.value, name: cleanName(o.textContent) }))
      .filter((c) => c.name);
  }

  // Finds the option for a suggestion: by value (the category id) first, then by name
  function findCategoryOption(suggestion) {
    const primary = findCategorySelect();
    const others = [...document.querySelectorAll(`${FORM_ROOT} ${CATEGORY_SELECT_SELECTOR}`)].filter(
      (s) => s !== primary
    );
    for (const select of [...(primary ? [primary] : []), ...others]) {
      const options = [...select.options];
      const option =
        options.find((o) => o.value === String(suggestion.id)) ||
        options.find((o) => norm(cleanName(o.textContent)) === norm(suggestion.name));
      if (option) return { select, option };
    }
    return null;
  }

  // ---------------------------------------------------------------
  // Asking the server for a suggestion
  // ---------------------------------------------------------------
  async function requestSuggestion() {
    const titleField = findTitleField();
    const bodyField = findBodyField();
    const title = titleField ? titleField.value.trim() : "";
    const body = bodyField ? bodyField.value.trim() : "";

    if (title.length + body.length < MIN_CHARS) {
      setState("failed", { message: "Write a title and some text first." });
      return;
    }

    const categories = readCategoriesFromPage();
    const ticket = ++state.ticket;
    setState("loading");

    try {
      const response = await fetch(ENDPOINT, {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
        body: JSON.stringify({ title, body, categories }),
        signal: AbortSignal.timeout(TIMEOUT_MS),
      });
      const data = await response.json().catch(() => ({}));
      if (ticket !== state.ticket) return; // the form was closed, or a newer request started

      // Only present in debug mode, and only for superusers
      if (data && data.debug) {
        console.groupCollapsed("[senior] category suggestion debug");
        console.log("categories read from the page:", categories);
        console.log("SYSTEM prompt:\n" + data.debug.system_prompt);
        console.log("USER message:\n" + data.debug.user_message);
        console.log("RAW model output:", data.debug.raw_output);
        console.log("reason:", data.debug.reason);
        console.log("decision:", data.debug.decision, "| ms:", data.debug.elapsed_ms);
        console.log("everything:", data.debug);
        console.groupEnd();
      }

      const found = data && data.suggestion;
      if (response.ok && found && typeof found.name === "string" && found.name) {
        setState("suggested", { suggestion: found });
      } else {
        setState("failed", {
          message: response.status === 429 || response.status === 400 ? data.detail || "" : "",
        });
      }
    } catch (error) {
      if (ticket !== state.ticket) return;
      setState("failed");
    }
  }

  // ---------------------------------------------------------------
  // Setting the thread's category from the suggestion
  // ---------------------------------------------------------------
  function applySuggestion() {
    const found = findCategoryOption(state.suggestion);
    if (!found) {
      setState("manual");
      return;
    }

    const { select, option } = found;
    const expected = option.value;
    const setValue = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set;
    setValue.call(select, expected);
    select.dispatchEvent(new Event("input", { bubbles: true }));
    select.dispatchEvent(new Event("change", { bubbles: true })); // this is what makes React notice

    setState("applied");

    // If React put the old value back, our change did not register: say so instead of showing green
    window.setTimeout(() => {
      if (state.phase !== "applied") return;
      const again = findCategoryOption(state.suggestion);
      if (again && again.select.value !== expected) setState("manual");
    }, 300);
  }

  // ---------------------------------------------------------------
  // The button
  // ---------------------------------------------------------------
  function labelFor() {
    const name = state.suggestion ? state.suggestion.name : "";
    switch (state.phase) {
      case "loading":
        return "Thinking...";
      case "suggested":
      case "applied":
        return name;
      case "failed":
        return state.message || FAIL_TEXT;
      case "manual":
        return `Choose \u201c${name}\u201d yourself`;
      default:
        return "Suggest category";
    }
  }

  function tooltipFor() {
    switch (state.phase) {
      case "loading":
        return "Please wait";
      case "suggested":
        return "Click to use this category";
      case "applied":
        return "Category set";
      case "failed":
        return "Click to try again";
      case "manual":
        return "The category list didn't accept the change. Click to try again, or choose it yourself.";
      default:
        return "Suggest a category (sends your title and text to an AI service)";
    }
  }

  // Draws the button from the current state. Only writes text when it differs,
  // because changing text is a page change that wakes the observer.
  function render(button) {
    const text = labelFor();
    if (button.textContent !== text) button.textContent = text;
    button.dataset.phase = state.phase;
    button.title = tooltipFor();
    button.disabled = state.phase === "loading";
    button.setAttribute("aria-busy", String(state.phase === "loading"));

    const status = button.nextElementSibling;
    if (status && status.classList.contains("senior-suggest-status") && status.textContent !== text) {
      status.textContent = text; // read out by screen readers
    }
  }

  function onClick() {
    switch (state.phase) {
      case "idle":
      case "failed":
        requestSuggestion();
        break;
      case "suggested":
      case "manual":
        applySuggestion();
        break;
      default:
        break; // loading or already applied
    }
  }

  function ensureStyles() {
    if (document.getElementById("senior-suggest-styles")) return;
    const style = document.createElement("style");
    style.id = "senior-suggest-styles";
    style.textContent = `
      button.senior-suggest-category { margin-left: 8px; }
      button.senior-suggest-category[disabled] { cursor: progress; opacity: .7; }
      button.senior-suggest-category[data-phase="suggested"] {
        border-color: #2c7a7b; color: #1d5557; font-weight: 600;
      }
      button.senior-suggest-category[data-phase="applied"] {
        background: #2e7d32; border-color: #2e7d32; color: #fff;
      }
      button.senior-suggest-category[data-phase="manual"] { border-color: #b9770e; color: #7d5008; }
      button.senior-suggest-category[data-phase="failed"]:hover,
      button.senior-suggest-category[data-phase="failed"]:focus-visible {
        background: #c0392b; border-color: #c0392b; color: #fff;
      }
      .senior-sr-only {
        position: absolute; width: 1px; height: 1px; overflow: hidden;
        clip: rect(0 0 0 0); white-space: nowrap;
      }
    `;
    document.head.appendChild(style);
  }

  function createButton(previewButton) {
    ensureStyles();

    const button = document.createElement("button");
    button.type = "button"; // never submits the posting form
    button.className = previewButton.className + " senior-suggest-category"; // same look as Preview
    button.addEventListener("click", onClick);

    const status = document.createElement("span");
    status.className = "senior-suggest-status senior-sr-only";
    status.setAttribute("role", "status");

    return { button, status };
  }

  // ---------------------------------------------------------------
  // Mount: add the button next to Preview on thread-creation forms
  // ---------------------------------------------------------------
  SeniorUI.onElement(`${FORM_ROOT} button`, (candidate) => {
    if (candidate.classList.contains("senior-suggest-category")) return;
    if (!PREVIEW_BUTTON_TEXT.test(candidate.textContent || "")) return;
    if (!findTitleField()) return; // a reply form: there is no category to suggest

    const existing = candidate.parentElement.querySelector(":scope > .senior-suggest-category");
    if (existing) {
      render(existing); // already there; other buttons may sit between it and Preview
      return;
    }

    const { button, status } = createButton(candidate);
    candidate.insertAdjacentElement("afterend", button);
    button.insertAdjacentElement("afterend", status);
    render(button);
  });

  // Start over when the form is closed
  SeniorUI.onElement("body", () => {
    if (state.phase !== "idle" && !findTitleField()) resetState();
  });

  // After a failure, typing returns the button to "Suggest category"
  document.addEventListener(
    "input",
    (event) => {
      if (state.phase === "failed" && event.target.closest && event.target.closest(FORM_ROOT)) {
        setState("idle");
      }
    },
    true
  );
})();
