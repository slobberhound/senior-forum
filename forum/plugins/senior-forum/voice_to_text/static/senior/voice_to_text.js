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
  // Browser Speech Recognition
  // ---------------------------------------------------------------
  const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;

  // ---------------------------------------------------------------
  // Text helpers
  // ---------------------------------------------------------------
  // Dictation (post editor): capital letter and a full stop
  function formatSentence(text) {
    text = text.trim();
    if (!text) return "";

    text = text.charAt(0).toUpperCase() + text.slice(1);

    if (!/[.!?]$/.test(text)) {
      text += ".";
    }

    return text;
  }

  // Search: tidy only, no capital letter and no full stop
  function formatQuery(text) {
    return text.trim().replace(/[.!?]+$/, "");
  }

  // Put text into a <textarea> or <input>. The "input" event is what makes
  // React notice the change.
  function setFieldText(field, text, replace) {
    if (!text) return;

    if (replace) {
      field.setRangeText(text, 0, field.value.length, "end");
    } else {
      const start = field.selectionStart;
      const end = field.selectionEnd;
      const separator =
        start > 0 && !/\s$/.test(field.value.slice(0, start)) ? " " : "";
      field.setRangeText(separator + text, start, end, "end");
    }

    field.dispatchEvent(new Event("input", { bubbles: true }));
  }

  // ---------------------------------------------------------------
  // Microphone button
  // ---------------------------------------------------------------
  // Built like Misago's own toolbar buttons: <button><span class="material-icon">name</span></button>.
  // "mic" is a glyph in Misago's Material Icons font.
  function makeButton(label, className) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = className;
    button.title = label;
    button.setAttribute("aria-label", label);
    button.setAttribute("aria-pressed", "false");

    const icon = document.createElement("span");
    icon.className = "material-icon";
    icon.setAttribute("aria-hidden", "true");
    icon.textContent = "mic";
    button.appendChild(icon);

    return button;
  }

  // Styles for the in-field search button and for the listening/error states.
  // Added once; move these into a real stylesheet if you prefer.
  function ensureVoiceStyles() {
    if (document.getElementById("senior-voice-styles")) return;
    const style = document.createElement("style");
    style.id = "senior-voice-styles";
    style.textContent = `
      .voice-status-hidden { position:absolute; width:1px; height:1px; overflow:hidden;
                             clip:rect(0 0 0 0); white-space:nowrap; }

      /* the button that sits over the right end of a search box */
      .microphone-button.voice-overlay {
        display: inline-flex; align-items: center; justify-content: center;
        padding: 0; border: 0; background: transparent; box-shadow: none;
        border-radius: 50%; cursor: pointer; z-index: 2; color: #555;
      }
      .microphone-button.voice-overlay .material-icon { font-size: 22px; }

      /* states (last, so they win) */
      .microphone-button:disabled { opacity: .45; cursor: not-allowed; }
      .microphone-button.listening { background: #c0392b; color: #fff; }
      .microphone-button.voice-error { outline: 2px solid #c0392b; }
    `;
    document.head.appendChild(style);
  }

  // ---------------------------------------------------------------
  // Placing the button over the right end of an input, whatever the layout around it is
  // ---------------------------------------------------------------
  const BUTTON_SIZE = 36;

  function placeOverInput(input, button) {
    const parent = button.parentElement;
    if (!parent || !input.offsetWidth) return; // hidden for now; we're called again when it appears

    // Absolute positioning is measured from the nearest positioned ancestor
    if (getComputedStyle(parent).position === "static") {
      parent.style.position = "relative";
    }

    // Keep typed text from running under the icon
    input.style.paddingRight = BUTTON_SIZE + 12 + "px";

    button.style.position = "absolute";
    button.style.width = BUTTON_SIZE + "px";
    button.style.height = BUTTON_SIZE + "px";
    button.style.left = input.offsetLeft + input.offsetWidth - BUTTON_SIZE - 6 + "px";
    button.style.top = input.offsetTop + (input.offsetHeight - BUTTON_SIZE) / 2 + "px";
  }

  function keepOverInput(input, button) {
    placeOverInput(input, button);
    if (typeof ResizeObserver === "undefined") return;

    const observer = new ResizeObserver(() => placeOverInput(input, button));
    observer.observe(input);
    if (input.parentElement) observer.observe(input.parentElement);
  }

  // ---------------------------------------------------------------
  // The shared voice control
  //   field    the <textarea> or <input> that receives the text
  //   host     the element the microphone button is added to
  //   options  continuous        keep listening until stopped (true) or stop after one phrase (false)
  //            format            function that tidies each phrase
  //            replace           replace the field's text instead of inserting at the cursor
  //            className         classes for the button
  //            iconOnly          no visible status text (a hidden status is still read by screen readers)
  //            overlay           place the button over the right end of the field
  //            hideIfUnsupported add no button at all when the browser has no speech recognition
  //            submitForm        submit the field's form after a phrase
  // ---------------------------------------------------------------
  function attachVoiceInput(field, host, options) {
    if (!SpeechRecognition && options.hideIfUnsupported) return;

    ensureVoiceStyles();

    const button = makeButton("Start Voice-To-Text", options.className);
    const status = document.createElement("span");
    status.className = options.iconOnly
      ? "voice-status voice-status-hidden"
      : "voice-status";
    status.setAttribute("role", "status");
    if (!options.iconOnly) status.style.marginLeft = "8px";

    const say = (text) => {
      status.textContent = text;
    };

    host.appendChild(button);
    host.appendChild(status);

    if (options.overlay) {
      button.classList.add("voice-overlay");
      keepOverInput(field, button);
    }

    if (!SpeechRecognition) {
      button.disabled = true;
      button.title = "Speech recognition is not supported in this browser";
      say("Speech recognition unsupported");
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = "en-US";
    recognition.continuous = options.continuous;
    recognition.interimResults = false;

    let listening = false;
    let hadError = false;

    function showIdle() {
      listening = false;
      button.classList.remove("listening");
      button.setAttribute("aria-pressed", "false");
      button.title = "Start Voice-To-Text";
      button.setAttribute("aria-label", "Start Voice-To-Text");
    }

    // Insert the recognized text into the field
    recognition.onresult = (event) => {
      // The field can be removed while we listen (a search dropdown closing, for example)
      if (!field.isConnected) {
        recognition.stop();
        return;
      }

      let text = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        if (event.results[i].isFinal) {
          text += event.results[i][0].transcript;
        }
      }

      setFieldText(field, options.format(text), options.replace);

      // requestSubmit (not submit) so the page's own submit handler runs
      if (options.submitForm && field.form && text.trim()) {
        field.form.requestSubmit();
      }
    };

    // Recognition error handling
    recognition.onerror = (event) => {
      // Silence and the user pressing stop are normal, not errors
      if (event.error === "no-speech" || event.error === "aborted") return;

      hadError = true;
      const message =
        event.error === "not-allowed" || event.error === "service-not-allowed"
          ? "Microphone access is blocked. Allow it in the browser's address bar, then try again."
          : "Speech recognition error: " + event.error;
      button.classList.add("voice-error");
      button.title = message;
      say(message);
    };

    // Reset the button when recognition ends
    recognition.onend = () => {
      showIdle();
      // Keep an error message on screen; otherwise clear (or say "Stopped." in the editor)
      if (!hadError) say(options.iconOnly ? "" : "Stopped.");
    };

    // Start or stop recognition when clicked
    button.addEventListener("click", () => {
      hadError = false;
      button.classList.remove("voice-error");

      if (listening) {
        recognition.stop();
        if (!options.iconOnly) say("Stopping...");
        return;
      }

      try {
        recognition.start(); // the first call makes the browser ask for microphone permission
        listening = true;
        button.classList.add("listening");
        button.setAttribute("aria-pressed", "true");
        button.title = "Stop Voice-To-Text";
        button.setAttribute("aria-label", "Stop Voice-To-Text");
        say("Listening...");
      } catch (error) {
        button.classList.add("voice-error");
        say("Could not begin speech recognition.");
      }
    });
  }

  // ---------------------------------------------------------------
  // Where the microphone appears
  // ---------------------------------------------------------------

  // 1. The post/reply editor toolbar: dictation, with status text
  SeniorUI.onElement(".markup-editor-toolbar-left", (toolbar) => {
    if (toolbar.querySelector(".microphone-button")) return;

    const container = toolbar.closest(".markup-editor");
    if (!container) return;

    const field = container.querySelector("textarea.markup-editor-textarea");
    if (!field) return;

    attachVoiceInput(field, toolbar, {
      continuous: true,
      format: formatSentence,
      replace: false,
      className: "btn btn-markup-editor microphone-button",
    });
  });

  // 2. Search boxes: one spoken phrase replaces the query, icon only.
  //    Navbar search (inspected):
  //      <div class="search-input"><input class="form-control form-control-search">
  //    Search page (inspected): the input sits inside
  //      div.page.page-search ... div.page-header-details.page-header-search-form
  //    Both selectors are specific to Misago's search UI, so no other input matches them.
  const NAVBAR_SEARCH_INPUT = ".search-input input.form-control-search";
  const SEARCH_PAGE_INPUT =
    "#page-mount .page-search .page-header-search-form input.form-control";

  SeniorUI.onElement(`${NAVBAR_SEARCH_INPUT}, ${SEARCH_PAGE_INPUT}`, (input) => {
    if (input.type !== "text" && input.type !== "search") return;

    const host = input.parentElement;
    if (!host || host.querySelector(".microphone-button")) return;

    attachVoiceInput(input, host, {
      continuous: false,
      format: formatQuery,
      replace: true,
      iconOnly: true,
      overlay: true,
      hideIfUnsupported: true,
      submitForm: false, // spoken text fills the box; the person presses Enter
      className: "microphone-button",
    });
  });
})();