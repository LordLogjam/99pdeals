const STORAGE_KEYS = {
  deals: "kindle99p_deals_v1",
  wishlist: "kindle99p_wishlist_v1",
  read: "kindle99p_read_v1",
  theme: "kindle99p_theme_v1"
};

const SAMPLE_DEALS = [
  {
    title: "Children of Time",
    author: "Adrian Tchaikovsky",
    genre: "Sci-Fi",
    price: 0.99,
    rating: 4.5,
    reviews: 18420,
    url: "https://www.amazon.co.uk/Kindle-Deals/b?ie=UTF8&node=3017941031"
  },
  {
    title: "Dungeon Crawler Carl",
    author: "Matt Dinniman",
    genre: "Fantasy",
    price: 0.99,
    rating: 4.7,
    reviews: 14200,
    url: "https://www.amazon.co.uk/Kindle-Deals/b?ie=UTF8&node=3017941031"
  },
  {
    title: "Slow Horses",
    author: "Mick Herron",
    genre: "Thriller",
    price: 0.99,
    rating: 4.3,
    reviews: 22150,
    url: "https://www.amazon.co.uk/Kindle-Deals/b?ie=UTF8&node=3017941031"
  },
  {
    title: "Small Gods",
    author: "Terry Pratchett",
    genre: "Fantasy",
    price: 0.99,
    rating: 4.6,
    reviews: 9840,
    url: "https://www.amazon.co.uk/Kindle-Deals/b?ie=UTF8&node=3017941031"
  },
  {
    title: "The Thursday Murder Club",
    author: "Richard Osman",
    genre: "Crime",
    price: 0.99,
    rating: 4.4,
    reviews: 65300,
    url: "https://www.amazon.co.uk/Kindle-Deals/b?ie=UTF8&node=3017941031"
  },
  {
    title: "Project Hail Mary",
    author: "Andy Weir",
    genre: "Sci-Fi",
    price: 0.99,
    rating: 4.8,
    reviews: 41200,
    url: "https://www.amazon.co.uk/Kindle-Deals/b?ie=UTF8&node=3017941031"
  }
];

let deals = [];
let wishlist = new Set(loadJson(STORAGE_KEYS.wishlist, []));
let readSet = new Set(loadJson(STORAGE_KEYS.read, []));
let activeView = "all";
let lastUpdated = "";

const searchInput = document.getElementById("searchInput");
const genreFilter = document.getElementById("genreFilter");
const ratingFilter = document.getElementById("ratingFilter");
const ratingValue = document.getElementById("ratingValue");
const sortSelect = document.getElementById("sortSelect");
const hideReadToggle = document.getElementById("hideReadToggle");
const dealsGrid = document.getElementById("dealsGrid");
const statusBar = document.getElementById("statusBar");
const jsonUpload = document.getElementById("jsonUpload");
const exportJsonBtn = document.getElementById("exportJsonBtn");
const themeToggle = document.getElementById("themeToggle");
const addDealBtn = document.getElementById("addDealBtn");
const addDealModal = document.getElementById("addDealModal");
const addDealForm = document.getElementById("addDealForm");
const cancelModalBtn = document.getElementById("cancelModalBtn");

function loadJson(key, fallback) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function saveState() {
  localStorage.setItem(STORAGE_KEYS.deals, JSON.stringify(deals));
  localStorage.setItem(STORAGE_KEYS.wishlist, JSON.stringify([...wishlist]));
  localStorage.setItem(STORAGE_KEYS.read, JSON.stringify([...readSet]));
}

function dealKey(deal) {
  return `${(deal.title || "").trim().toLowerCase()}::${(deal.author || "").trim().toLowerCase()}`;
}

function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

// Theme toggle (System -> Light -> Dark)
const themes = ["system", "light", "dark"];
let currentTheme = localStorage.getItem(STORAGE_KEYS.theme) || "system";

function applyTheme(mode) {
  currentTheme = mode;
  localStorage.setItem(STORAGE_KEYS.theme, mode);
  if (mode === "system") {
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    document.documentElement.setAttribute("data-theme", prefersDark ? "dark" : "light");
  } else {
    document.documentElement.setAttribute("data-theme", mode);
  }
  themeToggle.textContent = `Theme: ${mode.charAt(0).toUpperCase() + mode.slice(1)}`;
}

themeToggle.addEventListener("click", () => {
  const nextIndex = (themes.indexOf(currentTheme) + 1) % themes.length;
  applyTheme(themes[nextIndex]);
});

window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
  if (currentTheme === "system") applyTheme("system");
});
applyTheme(currentTheme);

function populateGenres() {
  const previous = genreFilter.value;
  const genres = [...new Set(deals.map(d => d.genre || "General"))].sort();
  genreFilter.innerHTML =
    `<option value="all">All Genres</option>` +
    genres.map(g => `<option value="${escapeHtml(g)}">${escapeHtml(g)}</option>`).join("");
  if (genres.includes(previous)) genreFilter.value = previous;
}

function renderDeals() {
  const query = searchInput.value.trim().toLowerCase();
  const genre = genreFilter.value;
  const minRating = parseFloat(ratingFilter.value);
  const sortBy = sortSelect.value;
  const hideRead = hideReadToggle.checked;

  ratingValue.textContent = minRating.toFixed(1);

  const filtered = deals.filter(d => {
    const key = dealKey(d);
    const title = (d.title || "").toLowerCase();
    const author = (d.author || "").toLowerCase();
    const matchesQuery = !query || title.includes(query) || author.includes(query);
    const matchesGenre = genre === "all" || (d.genre || "General") === genre;
    const matchesRating = Number(d.rating || 0) >= minRating;
    const matchesView = activeView === "all" || wishlist.has(key);
    const matchesRead = !hideRead || !readSet.has(key);
    return matchesQuery && matchesGenre && matchesRating && matchesView && matchesRead;
  });

  filtered.sort((a, b) => {
    if (sortBy === "rating-desc") return Number(b.rating || 0) - Number(a.rating || 0);
    if (sortBy === "reviews-desc") return Number(b.reviews || 0) - Number(a.reviews || 0);
    if (sortBy === "price-asc") return Number(a.price || 0) - Number(b.price || 0);
    return (a.title || "").localeCompare(b.title || "");
  });

  const updatedNote = lastUpdated ? ` · Updated ${lastUpdated}` : "";
  statusBar.textContent = `Showing ${filtered.length} of ${deals.length} deals · ${wishlist.size} wishlisted · ${readSet.size} read${updatedNote}`;

  if (filtered.length === 0) {
    dealsGrid.innerHTML = `<div class="empty-state">No deals match your current filters.</div>`;
    return;
  }

  dealsGrid.innerHTML = filtered.map(d => {
    const key = dealKey(d);
    const isWish = wishlist.has(key);
    const isRead = readSet.has(key);
    const safeUrl = d.url || "https://www.amazon.co.uk/Kindle-Deals/b?ie=UTF8&node=3017941031";
    return `
      <article class="card ${isRead ? "is-read" : ""}" data-key="${escapeHtml(key)}">
        <div class="card-top">
          <span class="genre-badge">${escapeHtml(d.genre || "General")}</span>
          <span class="price">£${Number(d.price ?? 0.99).toFixed(2)}</span>
        </div>
        <div class="book-title">${escapeHtml(d.title)}</div>
        <div class="book-author">${escapeHtml(d.author)}</div>
        <div class="rating">${Number(d.rating || 0).toFixed(1)} / 5.0 (${Number(d.reviews || 0).toLocaleString()} reviews)</div>
        <a href="${escapeHtml(safeUrl)}" target="_blank" rel="noopener noreferrer">View on Amazon UK →</a>
        <div class="card-actions">
          <button type="button" class="btn-tiny wish-btn ${isWish ? "active" : ""}">
            ${isWish ? "Wishlisted" : "Wishlist"}
          </button>
          <button type="button" class="btn-tiny read-btn ${isRead ? "active" : ""}">
            ${isRead ? "Read" : "Mark Read"}
          </button>
          <button type="button" class="btn-tiny delete delete-btn" aria-label="Delete deal">Delete</button>
        </div>
      </article>
    `;
  }).join("");
}

dealsGrid.addEventListener("click", (e) => {
  const card = e.target.closest(".card");
  if (!card) return;
  const key = card.dataset.key;

  if (e.target.closest(".wish-btn")) {
    wishlist.has(key) ? wishlist.delete(key) : wishlist.add(key);
    saveState();
    renderDeals();
  } else if (e.target.closest(".read-btn")) {
    readSet.has(key) ? readSet.delete(key) : readSet.add(key);
    saveState();
    renderDeals();
  } else if (e.target.closest(".delete-btn")) {
    deals = deals.filter(d => dealKey(d) !== key);
    saveState();
    populateGenres();
    renderDeals();
  }
});

document.querySelectorAll(".chip[data-view]").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".chip[data-view]").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    activeView = btn.dataset.view;
    renderDeals();
  });
});

[searchInput, genreFilter, ratingFilter, sortSelect, hideReadToggle].forEach(el =>
  el.addEventListener("input", renderDeals)
);

addDealBtn.addEventListener("click", () => addDealModal.showModal());
cancelModalBtn.addEventListener("click", () => addDealModal.close());

addDealForm.addEventListener("submit", (e) => {
  e.preventDefault();
  const newDeal = {
    title: document.getElementById("dealTitle").value.trim(),
    author: document.getElementById("dealAuthor").value.trim(),
    genre: document.getElementById("dealGenre").value.trim() || "General",
    price: parseFloat(document.getElementById("dealPrice").value) || 0.99,
    rating: parseFloat(document.getElementById("dealRating").value) || 0,
    reviews: parseInt(document.getElementById("dealReviews").value, 10) || 0,
    url: document.getElementById("dealUrl").value.trim() || "https://www.amazon.co.uk/Kindle-Deals/b?ie=UTF8&node=3017941031"
  };
  deals.unshift(newDeal);
  saveState();
  populateGenres();
  renderDeals();
  addDealForm.reset();
  addDealModal.close();
});

jsonUpload.addEventListener("change", (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => {
    try {
      const parsed = JSON.parse(reader.result);
      deals = Array.isArray(parsed) ? parsed : (parsed.deals || []);
      lastUpdated = parsed.updated || "";
      saveState();
      populateGenres();
      renderDeals();
    } catch {
      statusBar.textContent = "Invalid JSON file format.";
    }
  };
  reader.readAsText(file);
  e.target.value = "";
});

exportJsonBtn.addEventListener("click", () => {
  const blob = new Blob([JSON.stringify(deals, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "deals.json";
  a.click();
  URL.revokeObjectURL(a.href);
});

async function init() {
  try {
    const res = await fetch(`deals.json?t=${Date.now()}`);
    if (!res.ok) throw new Error("No deals.json found");
    const data = await res.json();
    deals = Array.isArray(data) ? data : (data.deals || []);
    lastUpdated = data.updated || res.headers.get("last-modified") || "";
    if (!deals.length) throw new Error("Empty deals.json");
  } catch {
    const saved = loadJson(STORAGE_KEYS.deals, null);
    deals = saved && saved.length ? saved : SAMPLE_DEALS;
  }
  populateGenres();
  renderDeals();
}

init();
