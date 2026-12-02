const filters = document.querySelector("#crossing-filters");
const query = document.querySelector("#crossing-query");
const province = document.querySelector("#crossing-province");
const summary = document.querySelector("#crossing-count");
const normalize = (value) => value.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

const entries = [...document.querySelectorAll("#crossing-list li")].map((item) => {
  const regions = item.dataset.regions.split(" ");
  const provinceNames = [...province.options]
    .filter((option) => regions.includes(option.value))
    .map((option) => option.textContent);
  return {
    item, regions,
    text: normalize([item.textContent, item.dataset.keywords, ...regions, ...provinceNames].join(" ")),
  };
});

function applyFilters() {
  const words = normalize(query.value.trim()).split(/\s+/);
  let count = 0;
  for (const entry of entries) {
    const show = (!province.value || entry.regions.includes(province.value)) &&
      words.every((word) => entry.text.includes(word));
    entry.item.hidden = !show;
    if (show) count++;
  }
  summary.textContent = count ? `${count} ${count === 1 ? "crossing" : "crossings"}` : "No matching crossings. Try another place or clear the filters.";
}

filters.addEventListener("submit", (event) => event.preventDefault());
filters.addEventListener("input", applyFilters);
filters.addEventListener("reset", () => requestAnimationFrame(applyFilters));
filters.hidden = false;
applyFilters();
