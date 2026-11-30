const { test, beforeEach } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { JSDOM } = require("jsdom");
const vm = require("node:vm");

const pluginPath = process.env.VOICE_TO_TEXT_PLUGIN
  ? path.resolve(process.env.VOICE_TO_TEXT_PLUGIN)
  : path.resolve(__dirname, "../static/senior/voice_to_text.js");
const pluginSource = fs.readFileSync(pluginPath, "utf8");

let dom;
let window;
let document;
let recognitions;

class MockSpeechRecognition {
  constructor() {
    this.lang = "";
    this.continuous = false;
    this.interimResults = true;
    this.started = 0;
    this.stopped = 0;
    recognitions.push(this);
  }

  start() {
    this.started += 1;
  }

  stop() {
    this.stopped += 1;
  }
}

function loadPlugin(html, speechRecognition = true) {
  dom = new JSDOM(
    `<!doctype html>
     <html>
       <head></head>
       <body>${html}</body>
     </html>`,
    { runScripts: "outside-only", pretendToBeVisual: true }
  );

  window = dom.window;
  document = window.document;

  if (speechRecognition) {
    window.SpeechRecognition = MockSpeechRecognition;
  }

  vm.runInContext(pluginSource, dom.getInternalVMContext());

  return { window, document };
}

function speechResult(transcript) {
  return {
    resultIndex: 0,
    results: [
      Object.assign([{ transcript }], { isFinal: true }),
    ],
  };
}

beforeEach(() => {
  recognitions = [];
  if (dom) dom.window.close();
});

test("adds a microphone button to the post editor", () => {
  loadPlugin(`
    <div class="markup-editor">
      <textarea class="markup-editor-textarea"></textarea>
      <div class="markup-editor-toolbar-left"></div>
    </div>
  `);

  const button = document.querySelector(
    ".markup-editor-toolbar-left .microphone-button"
  );

  assert.ok(button);
  assert.equal(button.getAttribute("aria-label"), "Start Voice-To-Text");
  assert.equal(button.getAttribute("aria-pressed"), "false");
  assert.equal(recognitions.length, 1);
  assert.equal(recognitions[0].lang, "en-US");
  assert.equal(recognitions[0].continuous, true);
  assert.equal(recognitions[0].interimResults, false);
});

test("starts and stops speech recognition when the button is clicked", () => {
  loadPlugin(`
    <div class="markup-editor">
      <textarea class="markup-editor-textarea"></textarea>
      <div class="markup-editor-toolbar-left"></div>
    </div>
  `);

  const button = document.querySelector(".microphone-button");
  const recognition = recognitions[0];

  button.click();

  assert.equal(recognition.started, 1);
  assert.equal(button.getAttribute("aria-pressed"), "true");
  assert.ok(button.classList.contains("listening"));
  assert.equal(button.title, "Stop Voice-To-Text");

  button.click();

  assert.equal(recognition.stopped, 1);
});

test("formats dictated text and inserts it at the cursor", () => {
  loadPlugin(`
    <div class="markup-editor">
      <textarea class="markup-editor-textarea">Hello</textarea>
      <div class="markup-editor-toolbar-left"></div>
    </div>
  `);

  const field = document.querySelector("textarea");
  const button = document.querySelector(".microphone-button");
  let inputEvents = 0;

  field.setSelectionRange(5, 5);
  field.addEventListener("input", () => inputEvents++);
  button.click();

  recognitions[0].onresult(speechResult("world"));

  assert.equal(field.value, "Hello World.");
  assert.equal(inputEvents, 1);
});

test("replaces a search query and removes trailing punctuation", () => {
  loadPlugin(`
    <div class="search-input">
      <input class="form-control-search" type="search" value="old query">
    </div>
  `);

  const field = document.querySelector("input");
  const button = document.querySelector(".microphone-button");
  const recognition = recognitions[0];

  assert.ok(button);
  assert.equal(recognition.continuous, false);

  button.click();
  recognition.onresult(speechResult("  find cats?!  "));

  assert.equal(field.value, "find cats");
  assert.equal(button.getAttribute("aria-pressed"), "true");
});

test("shows a helpful message when microphone permission is blocked", () => {
  loadPlugin(`
    <div class="markup-editor">
      <textarea class="markup-editor-textarea"></textarea>
      <div class="markup-editor-toolbar-left"></div>
    </div>
  `);

  const button = document.querySelector(".microphone-button");
  const status = document.querySelector(".voice-status");

  recognitions[0].onerror({ error: "not-allowed" });

  assert.ok(button.classList.contains("voice-error"));
  assert.match(button.title, /Microphone access is blocked/);
  assert.match(status.textContent, /Microphone access is blocked/);
});

test("ignores normal no-speech and aborted recognition errors", () => {
  loadPlugin(`
    <div class="markup-editor">
      <textarea class="markup-editor-textarea"></textarea>
      <div class="markup-editor-toolbar-left"></div>
    </div>
  `);

  const button = document.querySelector(".microphone-button");
  const status = document.querySelector(".voice-status");

  recognitions[0].onerror({ error: "no-speech" });
  recognitions[0].onerror({ error: "aborted" });

  assert.equal(button.classList.contains("voice-error"), false);
  assert.equal(status.textContent, "");
});

test("stops recognition if the input is removed before a result arrives", () => {
  loadPlugin(`
    <div class="markup-editor">
      <textarea class="markup-editor-textarea"></textarea>
      <div class="markup-editor-toolbar-left"></div>
    </div>
  `);

  const field = document.querySelector("textarea");
  const recognition = recognitions[0];

  field.remove();
  recognition.onresult(speechResult("hello"));

  assert.equal(recognition.stopped, 1);
});

test("does not add duplicate microphone buttons when SeniorUI refreshes", () => {
  loadPlugin(`
    <div class="markup-editor">
      <textarea class="markup-editor-textarea"></textarea>
      <div class="markup-editor-toolbar-left"></div>
    </div>
  `);

  window.SeniorUI.refresh();
  window.SeniorUI.refresh();

  assert.equal(document.querySelectorAll(".microphone-button").length, 1);
  assert.equal(recognitions.length, 1);
});

test("hides search microphone buttons when speech recognition is unsupported", () => {
  loadPlugin(`
    <div class="search-input">
      <input class="form-control-search" type="search">
    </div>
  `, false);

  assert.equal(document.querySelectorAll(".microphone-button").length, 0);
});
