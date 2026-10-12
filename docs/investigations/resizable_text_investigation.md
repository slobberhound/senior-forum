# Senior Forum Accessibility: Text Resizer plugin

## Overview
The Text Resizer is a custom Django plugin designed to improve readability for senior users and their caregivers. It provides a widget allowing users to scale the entire forum interface up or down proportionally.

## Technical Architecture
To navigate the architectural constraints of Misago 0.39.6 and React's aggressive DOM management, the widget is built using a **Django Middleware Injection** strategy.

1. **Middleware Injection:** Instead of overriding Misago templates (which risks conflicts with other plugins), the middleware approach intercepts the outgoing HTTP response. It appends the widget's HTML and JavaScript directly before the closing `</body>` tag. This ensures the widget lives outside the React root container and survives page transitions.
2. **Native CSS Zoom:** Rather than modifying the root `font-size` (which Misago's hardcoded pixel values frequently ignore), the widget manipulates the native `document.body.style.zoom` property. This acts identically to the browser's native zoom feature (`Ctrl + / -`), scaling text, images, layouts, and the widget itself perfectly in sync.
3. **State Persistence:** The user's selected zoom level is saved to the browser's `localStorage` (`seniorForumTextSize`). The middleware's injected JavaScript reads this value on every page load to instantly apply the user's preferred sizing.

## Accessibility (WCAG) Guidelines Followed
The interface was designed using a discrete `+/-` button layout to address the motor and visual needs of our senior demographic, adhering to standard Web Content Accessibility Guidelines (WCAG):

* **Sufficient Touch Targets (WCAG 2.5.5):** Sliders require fine motor control and sustained clicking, which is a recognized anti-pattern for users with tremors or arthritis. The interface uses distinct `+` and `-` buttons sized at 44x44 pixels, meeting the WCAG AA requirement for minimum target size.
* **Discrete Cognitive Steps:** The widget adjusts the zoom level in clear, predictable 10% increments rather than an ambiguous sliding scale. 
* **Screen Reader Support (WCAG 4.1.2 & 4.1.3):** 
    * The `+` and `-` buttons utilize descriptive `aria-label` attributes ("Increase text size" / "Decrease text size") instead of relying purely on visual symbols.
    * The current percentage display acts as an `aria-live="polite"` region. When a user clicks a button, screen readers will immediately announce the newly selected percentage without interrupting the user.
* **Visual and Functional Boundaries:** The zoom is constrained between a safe minimum (80%) and maximum (150%) to prevent users from accidentally breaking the layout or making the site unusable. When a limit is reached, the corresponding button visually fades (opacity change) and functionally disables, providing immediate visual feedback that the limit has been hit.
