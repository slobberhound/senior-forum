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
  // Configuration
  // ---------------------------------------------------------------
  const ENDPOINT = "/senior/api/clean-text/";
  const FORM_ROOT = "#posting-mount";
  const PREVIEW_BUTTON_TEXT = /preview/i;                   // the button we anchor to
  const BODY_SELECTOR = "textarea.markup-editor-textarea";  // the post text
  const SUGGEST_BUTTON = ".senior-suggest-category";        // we sit directly to the left of this
  const LABEL = "Clean up text";
  const FAIL_TEXT = "Could not clean up the text.";
  const MIN_CHARS = 10;       // the server enforces the same limits
  const MAX_CHARS = 6000;
  const TIMEOUT_MS = 35000;
  const FLASH_MS = 3000;

  // ---------------------------------------------------------------
  // State. Kept outside the elements because React can redraw the page around them.
  // phase: idle | loading | done
  // undo:  { field, original, cleaned } while the cleaned text is still in the box
  // ---------------------------------------------------------------
  const state = { phase: "idle", message: "", timer: null, ticket: 0, undo: null, applying: false };
  const statusFor = new WeakMap(); // button -> its screen-reader status element

  function setPhase(phase) {
    state.phase = phase;
    renderAll();
  }

  function flash(message) {
    state.message = message;
    clearTimeout(state.timer);
    state.timer = setTimeout(() => {
      state.message = "";
      renderAll();
    }, FLASH_MS);
    renderAll();
  }

  function resetState() {
    state.ticket += 1; // discards any request still in flight
    state.undo = null;
    state.message = "";
    setPhase("idle");
  }

  function renderAll() {
    document.querySelectorAll(".senior-cleanup").forEach(render);
  }

  function labelFor() {
    if (state.message) return state.message;
    if (state.phase === "loading") return "Cleaning up...";
    if (state.phase === "done") return "Undo clean-up";
    return LABEL;
  }

  function tooltipFor() {
    if (state.phase === "loading") return "Please wait";
    if (state.phase === "done") return "Put your original text back";
    return "Clean up spelling and grammar (sends your text to an AI service)";
  }

  function spokenFor() {
    if (state.message) return state.message;
    if (state.phase === "loading") return "Cleaning up";
    if (state.phase === "done") return "Text cleaned up. Press the button to undo.";
    return "";
  }

  // Draws the button from the current state. Only writes when something differs,
  // because changing text is a page change that wakes the observer.
  function render(button) {
    const label = labelFor();
    if (button.textContent !== label) button.textContent = label;
    button.dataset.phase = state.phase;
    button.disabled = state.phase === "loading";
    button.setAttribute("aria-busy", String(state.phase === "loading"));

    const title = tooltipFor();
    if (button.title !== title) button.title = title;

    const status = statusFor.get(button);
    const spoken = spokenFor();
    if (status && status.textContent !== spoken) status.textContent = spoken;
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

  const findField = (button) => {
    const editor = button.closest(".markup-editor");
    return editor && editor.querySelector(BODY_SELECTOR);
  };

  // Replace the whole text. The "input" event is what makes React notice the change.
  function setFieldText(field, text) {
    state.applying = true;
    field.setRangeText(text, 0, field.value.length, "end");
    field.dispatchEvent(new Event("input", { bubbles: true }));
    state.applying = false;
  }

  // ---------------------------------------------------------------
  // Asking the server to clean the text. Resolves with the cleaned text or throws an Error
  // whose message is safe to show to the user.
  // ---------------------------------------------------------------
  async function requestCleanup(text) {
    const response = await fetch(ENDPOINT, {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
      body: JSON.stringify({ text }),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    const data = await response.json().catch(() => ({}));

    // Only present in debug mode, and only for superusers
    if (data && data.debug) {
      console.groupCollapsed("[senior] text clean-up debug");
      console.log("SYSTEM prompt:\n" + data.debug.system_prompt);
      console.log("USER message:\n" + data.debug.user_message);
      console.log("RAW model output:", data.debug.raw_output);
      console.log("finish reason:", data.debug.finish_reason);
      console.log("decision:", data.debug.decision, "| ms:", data.debug.elapsed_ms);
      console.log("provider error:", data.debug.error, "| HTTP", data.debug.http_status, "| body:", data.debug.http_body);
      console.log("everything:", data.debug);
      console.groupEnd();
    }

    if (response.ok && data && typeof data.cleaned === "string" && data.cleaned) return data.cleaned;
    if (response.status === 400 || response.status === 429) throw new Error(data.detail || FAIL_TEXT);
    if (data && data.enabled === false) throw new Error("Clean-up isn't available right now.");
    throw new Error(FAIL_TEXT);
  }

  // ---------------------------------------------------------------
  // Clicking: clean up, or undo the last clean-up
  // ---------------------------------------------------------------
  function undoCleanup(field) {
    const undo = state.undo;
    if (!undo || undo.field !== field || field.value !== undo.cleaned) {
      state.undo = null;
      setPhase("idle");
      flash("Can't undo: the text has changed since.");
      return;
    }
    setFieldText(field, undo.original);
    state.undo = null;
    setPhase("idle");
  }

  async function onClick(button) {
    if (state.phase === "loading") return;
    const field = findField(button);
    if (!field) return;

    if (state.phase === "done") {
      undoCleanup(field);
      return;
    }

    const text = field.value;
    if (text.trim().length < MIN_CHARS) {
      flash("Write some text first.");
      return;
    }
    if (text.length > MAX_CHARS) {
      flash(`Too long to clean up at once (limit ${MAX_CHARS} characters).`);
      return;
    }

    const ticket = ++state.ticket;
    setPhase("loading");

    try {
      const cleaned = await requestCleanup(text);
      if (ticket !== state.ticket || !field.isConnected) return; // the form was closed

      if (field.value !== text) {
        // The author kept typing while we waited: never overwrite newer text
        setPhase("idle");
        flash("The text changed while cleaning. Please try again.");
      } else if (cleaned === text) {
        setPhase("idle");
        flash("No changes needed.");
      } else {
        setFieldText(field, cleaned);
        state.undo = { field, original: text, cleaned };
        setPhase("done");
      }
    } catch (error) {
      if (ticket !== state.ticket) return;
      setPhase("idle");
      flash(error.message || FAIL_TEXT);
    }
  }

  // Editing the cleaned text ends the chance to undo
  document.addEventListener(
    "input",
    (event) => {
      if (state.applying || state.phase !== "done" || !state.undo) return;
      if (event.target === state.undo.field && state.undo.field.value !== state.undo.cleaned) {
        state.undo = null;
        setPhase("idle");
      }
    },
    true
  );

  // ---------------------------------------------------------------
  // The button
  // ---------------------------------------------------------------
  function ensureStyles() {
    if (document.getElementById("senior-cleanup-styles")) return;
    const style = document.createElement("style");
    style.id = "senior-cleanup-styles";
    style.textContent = `
      button.senior-cleanup { margin-left: 8px; }
      button.senior-cleanup[disabled] { cursor: progress; opacity: .7; }
      button.senior-cleanup[data-phase="done"] { border-color: #2e7d32; color: #1b5e20; font-weight: 600; }
      .senior-cleanup-sr-only {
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
    button.className = previewButton.className + " senior-cleanup"; // same look as Preview
    button.addEventListener("click", () => onClick(button));

    const status = document.createElement("span");
    status.className = "senior-cleanup-status senior-cleanup-sr-only";
    status.setAttribute("role", "status");
    statusFor.set(button, status);

    return button;
  }

  // Puts the button where it belongs, and only moves it if it is out of place:
  //   with a suggest button:  [Preview] [Clean up] [status] [Suggest] ...
  //   without one:            [Preview] [Clean up] [status] ...
  function place(preview, button) {
    const status = statusFor.get(button);
    const suggest = preview.parentElement.querySelector(`:scope > ${SUGGEST_BUTTON}`);

    if (suggest) {
      if (button.nextElementSibling !== status || status.nextElementSibling !== suggest) {
        suggest.before(button, status);
      }
    } else if (button.previousElementSibling !== preview || button.nextElementSibling !== status) {
      preview.after(button, status);
    }
  }

  // ---------------------------------------------------------------
  // Mount: next to Preview on every posting form
  // ---------------------------------------------------------------
  SeniorUI.onElement(`${FORM_ROOT} button`, (candidate) => {
    if (candidate.classList.contains("senior-cleanup")) return;
    if (!PREVIEW_BUTTON_TEXT.test(candidate.textContent || "")) return;
    if (!candidate.closest(".markup-editor")) return; // only the editor's own footer

    let button = candidate.parentElement.querySelector(":scope > .senior-cleanup");
    if (!button) button = createButton(candidate);

    place(candidate, button);
    render(button);
  });

  // Start over when the form is closed
  SeniorUI.onElement("body", () => {
    if (state.phase !== "idle" && !document.querySelector(`${FORM_ROOT} ${BODY_SELECTOR}`)) resetState();
  });
})();
