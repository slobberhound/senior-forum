
(function () {
  "use strict";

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

  function displayResults(dropdown, content) {
    const searchResults = dropdown.querySelector(".search-results-list");

    if (!searchResults) return;

    let result = dropdown.querySelector(".senior-ai-search-result");

    if (!result) {
      result = document.createElement("div");
      result.className = "senior-ai-search-result";
      result.style.margin = "8px 0";
      result.style.padding = "12px";
      result.style.backgroundColor = "#fff";
      result.style.border = "1px solid #000";
      result.style.borderRadius = "4px";

      searchResults.parentElement.insertBefore(result, searchResults);
    }

    result.textContent = content;
    result.style.display = content ? "block" : "none";
  }

  async function runAISearch(dropdown, query) {
    if (!query.trim()) return;

    displayResults(dropdown, "Searching...");

    try {
      const response = await fetch("/senior/api/search/", {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCookie("misagocsrftoken"),
        },
        body: JSON.stringify({ query: query.trim() }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "AI search failed.");
      }

      const results = data.results;

      displayResults(
        dropdown,
        typeof results === "string"
          ? results
          : JSON.stringify(results, null, 2)
      );
    } catch (error) {
      displayResults(dropdown, error.message || "Unable to load AI search results.");
    }
  }

  SeniorUI.onElement(".search-dropdown-body", (dropdown) => {
    const searchInput = dropdown.querySelector(".form-control-search");

    if (!searchInput || searchInput.dataset.aiSearchReady) return;

    searchInput.dataset.aiSearchReady = "true";

    // Create the result box, but keep it hidden until a search is submitted.
    displayResults(dropdown, "");

    let lastQuery = "";
    let searching = false;

    function submitSearch() {
      const query = searchInput.value.trim();

      if (!query) {
        displayResults(dropdown, "");
        lastQuery = "";
        return;
      }

      if (searching || query === lastQuery) return;

      searching = true;
      lastQuery = query;

      runAISearch(dropdown, query).finally(() => {
        searching = false;
      });
    }

    // Run AI search when the user presses Enter.
    searchInput.addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        submitSearch();
      }
    });

    // Hide AI results when the search box is cleared.
    searchInput.addEventListener("input", () => {
      if (!searchInput.value.trim()) {
        displayResults(dropdown, "");
        lastQuery = "";
      }
    });

    // Also support searches submitted through the surrounding form.
    const form = searchInput.closest("form");

    if (form) {
      form.addEventListener("submit", submitSearch);
    }
  });
})();
