(function () {
  "use strict";

  SeniorUI.onElement(".page-header-thread-details", (details) => {
    if (details.parentElement.querySelector(":scope > .senior-summary")) return;

    const match = window.location.pathname.match(/\/t\/[^/]+\/(\d+)\//);
    const threadId = match ? match[1] : null;
    if (!threadId) return;

    const wrap = document.createElement("div");
    wrap.className = "senior-summary";
    wrap.style.padding = "8px 0";
    wrap.style.textAlign = "right";

    const button = document.createElement("button");
    button.type = "button";
    button.className = "btn btn-default btn-outline";
    button.textContent = "Summarize This Thread";

    const result = document.createElement("div");
    result.className = "senior-summary-result";
    result.style.marginTop = "8px";
    result.style.display = "none";

    button.addEventListener("click", async () => {
      button.disabled = true;
      button.textContent = "Summarizing...";
      result.style.display = "none";
      result.textContent = "";

      try {
        const response = await fetch(
          `/senior/api/threads/${threadId}/summary/`,
          {
            method: "POST",
            headers: {
              "X-CSRFToken": getCookie("csrftoken"),
              "Content-Type": "application/json",
            },
          }
        );

        const data = await response.json();

        if (!response.ok) {
          throw new Error(data.detail || "Unable to summarize this thread.");
        }

        if (!data.enabled) {
          throw new Error("Thread summarization is currently unavailable.");
        }

        if (!data.summary) {
          throw new Error("A summary could not be generated.");
        }

        result.textContent = data.summary;
        result.style.display = "block";
        button.textContent = "Refresh Summary";
      } catch (error) {
        result.textContent = error.message || "Something went wrong.";
        result.style.display = "block";
        button.textContent = "Try Again";
      } finally {
        button.disabled = false;
      }
    });

    wrap.appendChild(button);
    wrap.appendChild(result);

    details.insertAdjacentElement("afterend", wrap);
  });
})();