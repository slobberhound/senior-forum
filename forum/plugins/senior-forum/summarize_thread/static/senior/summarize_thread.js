(function () {
  "use strict";

  // Get the CSRF token from browser cookies
  function getCookie(name) {
    const cookies = document.cookie.split(";");

    for (const cookie of cookies) {
      const [key, ...value] = cookie.trim().split("=");

      if (key === name) {
        return decodeURIComponent(value.join("="));
      }
    }

    return null;
  }

  SeniorUI.onElement(".page-header-thread-details", (details) => {
    const parent = details.parentElement;

    // Check if the wrapper for the button already exists
    const existing = parent.querySelector(".senior-summary");

    // Get the current thread ID
    const match = window.location.pathname.match(/\/t\/[^/]+\/(\d+)\//);
    const threadId = match ? match[1] : null;
    if (!threadId) return;

    // Place the summary and its result on the website
    function placeSummary(wrap, result) {
      const location = parent.querySelector(":scope > .senior-location");

      // If the geolocation plugin is active, connect the summary button to it
      if (location) {
        location.style.display = "flex";
        location.style.alignItems = "center";
        location.style.width = "100%";

        wrap.style.display = "inline-block";
        wrap.style.padding = "0 0 0 12px";
        wrap.style.marginLeft = "auto";
        
        // Connect the button to geolocation wrapper, if not already connected
        if (wrap.parentElement !== location) {
          location.appendChild(wrap);
        }
        // Puts the summary result on its own row
        if (result.parentElement !== parent || result.previousElementSibling !== location) {
          location.insertAdjacentElement("afterend", result);
        }
      } 
      // If the geolocation plugin is not active, make a new wrapper
      else {
        wrap.style.display = "block";
        wrap.style.padding = "8px 0";
        wrap.style.textAlign = "right";
        wrap.style.marginLeft = "0";

        if (
          wrap.parentElement !== parent ||
          wrap.previousElementSibling !== details
        ) {
          details.insertAdjacentElement("afterend", wrap);
        }
        // Puts the summary result on its own row
        if (result.parentElement !== parent || result.previousElementSibling !== wrap) {
          wrap.insertAdjacentElement("afterend", result);
        }
      }
    }

    // Check if the summary button already exists before adding it
    if (existing) {
      const result = parent.querySelector(".senior-summary-result");
      if (result) {
        placeSummary(existing, result);
      }
      return;
    }

    // Create the button
    const wrap = document.createElement("div");
    wrap.className = "senior-summary";

    // Create HTML div for the button
    const button = document.createElement("button");
    button.type = "button";
    button.className = "btn btn-default btn-outline";
    button.textContent = "Summarize This Thread";

    // Create the result box
    const result = document.createElement("div");
    result.className = "senior-summary-result";
    result.style.marginTop = "8px";
    result.style.padding = "12px";
    result.style.backgroundColor = "#fff";
    result.style.border = "1px solid #000";
    result.style.borderRadius = "4px";
    result.style.display = "none";
    
    // Button Clicks
    button.addEventListener("click", async () => {
      button.disabled = true;
      button.textContent = "Summarizing...";
      result.style.display = "none";
      result.textContent = "";
      // Server request
      try {
        const response = await fetch(
          `/senior/api/threads/${threadId}/summary/`,
          {
            method: "POST",
            headers: {
              "X-CSRFToken": getCookie("misagocsrftoken"),
              "Content-Type": "application/json",
            },
          }
        );

        const data = await response.json();
        // Error Handling
        if (!response.ok) {
          throw new Error(data.detail || "Unable to summarize this thread.");
        }
        if (!data.summary) {
          throw new Error("A summary could not be generated.");
        }
        result.textContent = data.summary;
        result.style.display = "block";
      } 
      catch (error) {
        console.error("Summary error:", error);
        result.textContent = error.message || "Something went wrong.";
        result.style.display = "block";
      } 
      finally {
        button.disabled = false;
        button.textContent = "Summarize Again";
      }
    });

    wrap.appendChild(button);

    placeSummary(wrap, result);
  });
})();