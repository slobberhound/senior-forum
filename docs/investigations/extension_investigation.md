# Flarum 2.0: Extension & Custom Development Analysis

**Objective:** Determine the development scope for OAuth, Speech-to-Text, and AI Keyword Extraction, specifically identifying what is supported by existing Flarum 2.0 extensions versus what requires custom coding.

---

## 1. OAuth (Authentication)
**Verdict: Use Existing Extensions**
**Custom Code Required: Low**

Flarum has a highly mature ecosystem for third-party authentication. You do not need to build custom OAuth flows or database migrations for this.

*   **Existing Support:** 
    *   The official **Flarum GitHub** extension is maintained by the core team.
    *   The **FoF OAuth** (Friends of Flarum) extension natively supports Google, Facebook, Discord, Twitter, and others. The FoF team aggressively updates their extensions for major releases, making it safe for 2.0.

---

## 2. Speech-to-Text (Accessibility Interface)
**Verdict: Custom Frontend Extension Required**
**Custom Code Required: High**

This is a critical feature. Flarum does not have any native or well-maintained community extensions for voice-to-text dictation.

*   **Existing Support:** None. Flarum's text composer relies strictly on keyboard input and standard markdown parsing.

---

## 3. AI Keyword Extraction
**Verdict: Custom Backend Extension Required**
**Custom Code Required: Medium to High**

We will have to build a highly tailored AI pipeline to automatically tag discussions (e.g., identifying healthcare facilities from raw text). 

*   **Existing Support:** Very low. While there are basic auto-tagging extensions, there is no existing Flarum 2.0 extension that seamlessly pipes post content to an LLM for semantic keyword extraction.

---
