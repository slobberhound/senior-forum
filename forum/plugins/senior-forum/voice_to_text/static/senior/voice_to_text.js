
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
  // Helpers
  // ---------------------------------------------------------------
  function formatText(text) {
    text = text.trim();
    if (!text) return "";

    // Capitalize the first letter
    text = text.charAt(0).toUpperCase() + text.slice(1);

    // Add a period if there is no punctuation
    if (!/[.!?]$/.test(text)) {
      text += ".";
    }

    return text;
  }
  
  // Insert the recorded text as input
  function insertText(editor, text) {
    if (!text) return;

    const start = editor.selectionStart;
    const end = editor.selectionEnd;
    const separator =
      start > 0 && !/\s$/.test(editor.value.slice(0, start)) ? " " : "";

    editor.setRangeText(
      separator + text,
      start,
      end,
      "end"
    );

    editor.dispatchEvent(new Event("input", { bubbles: true }));
  }

  // ---------------------------------------------------------------
  // Voice-To-Text widget
  // ---------------------------------------------------------------

  // Creates a microphone button
  function makeButton(label) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "btn btn-markup-editor microphone-button";
    button.title = label;
    button.setAttribute("aria-label", label);
    button.textContent = "🎤";
    return button;
  }

  // Adds the microphone button to the toolbar
  function addButton(toolbar) {
    if (toolbar.querySelector(".microphone-button")) return;

    const editorContainer = toolbar.closest(".markup-editor");
    if (!editorContainer) return;

    const editor = editorContainer.querySelector(
      "textarea.markup-editor-textarea"
    );
    if (!editor) return;

    const button = makeButton("Start Voice-To-Text");
    const status = document.createElement("span");
    status.className = "voice-status";
    status.setAttribute("role", "status");
    status.style.marginLeft = "8px";

    toolbar.appendChild(button);
    toolbar.appendChild(status);

    if (!SpeechRecognition) {
      button.disabled = true;
      status.textContent = "Speech recognition unsupported";
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = "en-US";
    recognition.continuous = true;
    recognition.interimResults = false;

    let listening = false;

    // Insert text into the editor
    recognition.onresult = (event) => {
      let text = "";

      for (let i = event.resultIndex; i < event.results.length; i++) {
        if (event.results[i].isFinal) {
          text += event.results[i][0].transcript;
        }
      }

      insertText(editor, formatText(text));
    };

    // Recognition Error Handling
    recognition.onerror = (event) => {
      status.textContent = "Speech recognition error: " + event.error;
    };

    // Reset the button when recognition ends
    recognition.onend = () => {
      listening = false;
      button.textContent = "🎤";
      button.title = "Start Voice-To-Text";
      button.setAttribute("aria-label", "Start Voice-To-Text");
      status.textContent = "Stopped.";
    };

    // Start or stop recognition when clicked
    button.addEventListener("click", () => {
      if (listening) {
        recognition.stop();
        status.textContent = "Stopping...";
        return;
      }

      try {
        recognition.start();
        listening = true;
        button.textContent = "⏹";
        button.title = "Stop Voice-To-Text";
        button.setAttribute("aria-label", "Stop Voice-To-Text");
        status.textContent = "Listening...";
      } catch (error) {
        status.textContent = "Could not begin speech recognition.";
      }
    });
  }

  // ---------------------------------------------------------------
  // Mount the microphone button in the markup editor toolbar
  // ---------------------------------------------------------------
  SeniorUI.onElement(".markup-editor-toolbar-left", addButton);

})();