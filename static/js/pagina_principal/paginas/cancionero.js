document.body.dataset.pageEnhanced = "cancionero";

const songSearch = document.querySelector("#song-search-input");
const songResults = document.querySelector("#song-search-results");
const songEntries = Array.from(document.querySelectorAll(".song-entry"));
let activeResultIndex = -1;

function closeSongResults() {
    if (!songResults) return;
    songResults.hidden = true;
    songSearch.setAttribute("aria-expanded", "false");
    songSearch.removeAttribute("aria-activedescendant");
    activeResultIndex = -1;
}

function selectSong(entry) {
    const link = entry.querySelector(".song-link");
    if (link) window.location.assign(link.href);
}

if (songSearch && songResults) {
    songSearch.addEventListener("input", () => {
        const query = songSearch.value.trim().toLocaleLowerCase();
        const matches = [];

        songEntries.forEach((entry) => {
            const matchesQuery = query === "" || entry.dataset.search.includes(query);
            entry.hidden = !matchesQuery;
            if (matchesQuery && matches.length < 8) matches.push(entry);
        });

        songResults.replaceChildren();
        activeResultIndex = -1;
        songSearch.removeAttribute("aria-activedescendant");

        if (!query) {
            closeSongResults();
            return;
        }

        if (!matches.length) {
            const emptyResult = document.createElement("p");
            emptyResult.className = "song-search-empty";
            emptyResult.textContent = "No se encontraron canciones.";
            songResults.appendChild(emptyResult);
        } else {
            matches.forEach((entry, index) => {
                const heading = entry.querySelector(".song-heading");
                const title = heading.querySelector("strong").textContent.trim();
                const detail = heading.querySelector("small").textContent.trim();
                const option = document.createElement("button");
                option.type = "button";
                option.className = "song-search-option";
                option.id = `song-result-${index}`;
                option.setAttribute("role", "option");

                const titleText = document.createElement("strong");
                titleText.textContent = title;
                const detailText = document.createElement("small");
                detailText.textContent = detail;
                option.append(titleText, detailText);

                option.addEventListener("mousedown", (event) => event.preventDefault());
                option.addEventListener("click", () => selectSong(entry));
                songResults.appendChild(option);
            });
        }

        songResults.hidden = false;
        songSearch.setAttribute("aria-expanded", "true");
    });

    songSearch.addEventListener("keydown", (event) => {
        const options = Array.from(songResults.querySelectorAll(".song-search-option"));
        if (!options.length) {
            if (event.key === "Escape") closeSongResults();
            return;
        }

        if (event.key === "ArrowDown" || event.key === "ArrowUp") {
            event.preventDefault();
            const direction = event.key === "ArrowDown" ? 1 : -1;
            activeResultIndex = (activeResultIndex + direction + options.length) % options.length;
            options.forEach((option, index) => option.classList.toggle("is-active", index === activeResultIndex));
            const activeOption = options[activeResultIndex];
            songSearch.setAttribute("aria-activedescendant", activeOption.id);
            activeOption.scrollIntoView({ block: "nearest" });
        } else if (event.key === "Enter" && activeResultIndex >= 0) {
            event.preventDefault();
            options[activeResultIndex].click();
        } else if (event.key === "Escape") {
            closeSongResults();
        }
    });

    document.addEventListener("click", (event) => {
        if (!event.target.closest(".song-search")) closeSongResults();
    });
}

document.querySelectorAll(".song-content audio").forEach((audio) => {
    audio.addEventListener("play", () => {
        document.querySelectorAll(".song-content audio").forEach((otherAudio) => {
            if (otherAudio !== audio) otherAudio.pause();
        });
    });
});
