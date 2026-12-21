const list = document.getElementById("repository-list");
const repositories = [...list.querySelectorAll(".repository")];
const languageButtons = [...document.querySelectorAll(".language")];
const clearLanguage = document.getElementById("clear-language");
const recentOnly = document.getElementById("recent-only");
const sort = document.getElementById("sort-repos");
const resultCount = document.getElementById("result-count");
const emptyResults = document.getElementById("empty-results");
const url = new URL(window.location.href);
const byName = new Intl.Collator("en", { sensitivity: "base", numeric: true });

let language = languageButtons.find((button) => button.dataset.language === url.searchParams.get("language"))
    ?.dataset.language ?? null;
recentOnly.checked = url.searchParams.get("recent") === "1";
sort.value = url.searchParams.get("sort") === "name" ? "name" : "recent";

function applyFilters() {
    let visible = 0;
    const ordered = sort.value === "name"
        ? [...repositories].sort((first, second) => byName.compare(
            first.querySelector("a").textContent, second.querySelector("a").textContent,
        ))
        : repositories;

    for (const repository of ordered) {
        const matchesLanguage = language === null || repository.dataset.language === language;
        const matchesActivity = !recentOnly.checked || repository.dataset.recent === "true";
        repository.hidden = !(matchesLanguage && matchesActivity);
        visible += Number(!repository.hidden);
        list.append(repository);
    }

    for (const button of languageButtons) {
        button.setAttribute("aria-pressed", String(button.dataset.language === language));
    }
    clearLanguage.setAttribute("aria-pressed", String(language === null));
    const scope = language === null ? "" : ` · ${language || "Unclassified"}`;
    resultCount.textContent = `${visible} of ${repositories.length} ${repositories.length === 1 ? "project" : "projects"}${scope}`;
    emptyResults.hidden = visible > 0;

    url.searchParams.delete("language");
    url.searchParams.delete("recent");
    url.searchParams.delete("sort");
    if (language !== null) url.searchParams.set("language", language);
    if (recentOnly.checked) url.searchParams.set("recent", "1");
    if (sort.value === "name") url.searchParams.set("sort", "name");
    const updated = new URL(window.location.href);
    updated.search = url.search;
    if (updated.href !== window.location.href) window.history.replaceState(null, "", updated);
}

for (const button of languageButtons) {
    button.disabled = false;
    button.addEventListener("click", () => {
        language = language === button.dataset.language ? null : button.dataset.language;
        applyFilters();
    });
}

clearLanguage.addEventListener("click", () => {
    language = null;
    applyFilters();
});
recentOnly.addEventListener("change", applyFilters);
sort.addEventListener("change", applyFilters);
clearLanguage.hidden = false;
document.getElementById("filter-hint").hidden = false;
document.getElementById("controls").hidden = false;
applyFilters();
