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
  const FORM_ROOT = "#posting-mount";
  const PREVIEW_BUTTON_TEXT = /preview/i;                   // the button we anchor to
  const BODY_SELECTOR = "textarea.markup-editor-textarea";  // the post text
  const SUGGEST_BUTTON = ".senior-suggest-category";        // we sit directly to the left of this
  const LABEL = "Clean up text";
  const FLASH_MS = 2500;

  // ---------------------------------------------------------------
  // State. Kept outside the elements because React can redraw the page around them.
  // ---------------------------------------------------------------
  const state = { message: "", timer: null };
  const statusFor = new WeakMap(); // button -> its screen-reader status element

  function flash(message) {
    state.message = message;
    clearTimeout(state.timer);
    state.timer = setTimeout(() => {
      state.message = "";
      renderAll();
    }, FLASH_MS);
    renderAll();
  }

  function renderAll() {
    document.querySelectorAll(".senior-cleanup").forEach(render);
  }

  // Draws the button from the current state. Only writes when something differs,
  // because changing text is a page change that wakes the observer.
  function render(button) {
    const text = state.message || LABEL;
    if (button.textContent !== text) button.textContent = text;

    const title = "Clean up spelling and grammar"; // PART 2: add the AI-service disclosure here
    if (button.title !== title) button.title = title;

    const status = statusFor.get(button);
    if (status && status.textContent !== state.message) status.textContent = state.message;
  }

  // ---------------------------------------------------------------
  // PART 2 attaches here: send `text` to the server and resolve with the cleaned text.
  // ---------------------------------------------------------------
  async function requestCleanup(text) {
    throw new Error("not connected");
  }

  async function onClick(button) {
    const editor = button.closest(".markup-editor");
    const field = editor && editor.querySelector(BODY_SELECTOR);
    const text = field ? field.value.trim() : "";

    if (!text) {
      flash("Write some text first.");
      return;
    }

    try {
      await requestCleanup(text);
      // PART 2: put the cleaned text into the field here
    } catch (error) {
      flash("Clean-up isn't connected yet.");
    }
  }

  // ---------------------------------------------------------------
  // The button
  // ---------------------------------------------------------------
  function ensureStyles() {
    if (document.getElementById("senior-cleanup-styles")) return;
    const style = document.createElement("style");
    style.id = "senior-cleanup-styles";
    style.textContent = `
      button.senior-cleanup { margin-left: 8px; }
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
})();
