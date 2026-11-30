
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

  async function requestAISearch(query) {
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

    return typeof data.results === "string"
      ? data.results
      : JSON.stringify(data.results, null, 2);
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

      // Place AI results above the existing search results
      searchResults.parentElement.insertBefore(result, searchResults);
    }

    result.textContent = content;
    result.style.display = content ? "block" : "none";
  }

  function displayPageResults(searchForm, content) {
    let result = searchForm.parentElement.querySelector(
      ".senior-ai-search-page-result"
    );

    if (!result) {
      result = document.createElement("div");
      result.className = "senior-ai-search-page-result";
      result.style.margin = "16px 0";
      result.style.padding = "12px";
      result.style.backgroundColor = "#fff";
      result.style.border = "1px solid #000";
      result.style.borderRadius = "4px";

      // Place AI results directly below the full search form
      searchForm.insertAdjacentElement("afterend", result);
    }

    result.textContent = content;
    result.style.display = content ? "block" : "none";
  }

  async function runAISearch(dropdown, query) {
    if (!query.trim()) return;

    displayResults(dropdown, "Searching...");

    try {
      const results = await requestAISearch(query);
      displayResults(dropdown, results);
    } catch (error) {
      displayResults(
        dropdown,
        error.message || "Unable to load AI search results."
      );
    }
  }

  async function runAIPageSearch(searchForm, query) {
    if (!query.trim()) return;

    displayPageResults(searchForm, "Searching...");

    try {
      const results = await requestAISearch(query);
      displayPageResults(searchForm, results);
    } catch (error) {
      displayPageResults(
        searchForm,
        error.message || "Unable to load AI search results."
      );
    }
  }

  // AI search in the search dropdown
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

  // AI search on the full search results page
  SeniorUI.onElement(
    ".page-header-details.page-header-search-form",
    (searchForm) => {
      if (searchForm.dataset.aiSearchReady) return;

      const searchInput = searchForm.querySelector("input");

      if (!searchInput) return;

      searchForm.dataset.aiSearchReady = "true";

      function submitPageSearch() {
        const query = searchInput.value.trim();

        if (query) {
          runAIPageSearch(searchForm, query);
        } else {
          const result = searchForm.parentElement.querySelector(
            ".senior-ai-search-page-result"
          );

          if (result) {
            result.style.display = "none";
          }
        }
      }

      // Run AI search when the user submits the search form
      const form = searchInput.closest("form");

      if (form) {
        form.addEventListener("submit", submitPageSearch);
      }

      // Also run AI search when the user presses Enter
      searchInput.addEventListener("keydown", (event) => {
        if (event.key === "Enter") {
          submitPageSearch();
        }
      });

      // Run AI search for the query already displayed on the page
      submitPageSearch();
    }
  );
})();
