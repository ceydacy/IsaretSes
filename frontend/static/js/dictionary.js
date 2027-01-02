/* İşaretSes TİD Sözlüğü Modülü */
(() => {
    const { el, show, mediaPreview } = window.Dom;
    const FAVORITES_KEY = "isaretses_favorite_signs";
    const CATEGORY_LABELS = {
        selamlasma: "Selamlaşma",
        ihtiyac: "Temel İhtiyaç",
        nezaket: "Nezaket",
        genel: "Genel"
    };
    const categoryLabel = (category) => CATEGORY_LABELS[category] || category;

    function loadFavorites() {
        try {
            const raw = window.localStorage.getItem(FAVORITES_KEY);
            const parsed = raw ? JSON.parse(raw) : [];
            return new Set(Array.isArray(parsed) ? parsed.map(Number).filter(Number.isFinite) : []);
        } catch (_) {
            return new Set();
        }
    }

    function saveFavorites(set) {
        try {
            window.localStorage.setItem(FAVORITES_KEY, JSON.stringify([...set]));
        } catch (_) {
            // Depolama kapalıysa sayfa yine çalışmaya devam eder
        }
    }

    function tidDictionaryUrl(word) {
        return `https://tidsozluk.aile.gov.tr/tr/Kelime/Ara?kelime=${encodeURIComponent(word || "")}`;
    }

    document.addEventListener("DOMContentLoaded", () => {
        const grid = document.getElementById("dictionaryGrid");
        const search = document.getElementById("dictionarySearch");
        const category = document.getElementById("dictionaryCategory");
        const favoritesOnly = document.getElementById("dictionaryFavoritesOnly");
        const favoriteCount = document.getElementById("favoriteCount");
        const empty = document.getElementById("dictionaryEmptyState");
        const detail = document.getElementById("dictionaryDetailPanel");
        const detailMediaPreview = document.getElementById("detailMediaPreview");
        const detailFavoriteBtn = document.getElementById("detailFavoriteBtn");
        const detailTidLink = document.getElementById("detailTidLink");
        const detailPracticeLink = document.getElementById("detailPracticeLink");
        const more = document.getElementById("dictionaryMore");

        const favorites = loadFavorites();
        let allLoadedItems = [];
        let page = 1;
        let lastRequest = 0;
        let selectedSign = null;

        function updateFavoriteCounter() {
            if (favoriteCount) {
                favoriteCount.textContent = String(favorites.size);
            }
        }

        function syncDetailFavoriteButton() {
            if (!detailFavoriteBtn || !selectedSign) return;
            const active = favorites.has(Number(selectedSign.id));
            detailFavoriteBtn.setAttribute("aria-pressed", String(active));
            detailFavoriteBtn.classList.toggle("btn-warning", active);
            detailFavoriteBtn.classList.toggle("btn-outline-warning", !active);
            const icon = el("i", {
                class: `bi ${active ? "bi-star-fill" : "bi-star"} me-1`,
                "aria-hidden": "true"
            });
            detailFavoriteBtn.replaceChildren(icon, active ? "Favorilerden Çıkar" : "Favorilere Ekle");
        }

        function toggleFavorite(signId) {
            const id = Number(signId);
            if (favorites.has(id)) {
                favorites.delete(id);
            } else {
                favorites.add(id);
            }
            saveFavorites(favorites);
            updateFavoriteCounter();
            syncDetailFavoriteButton();
            renderCurrent();
        }

        function openDetail(sign) {
            selectedSign = sign;
            document.getElementById("detailWord").textContent = sign.word;
            document.getElementById("detailDescription").textContent =
                sign.description || "Açıklama henüz eklenmedi.";
            document.getElementById("detailModelBadge").textContent = sign.is_recognizable
                ? "Model tarafından tanınıyor"
                : "Yalnızca sözlükte";

            if (detailMediaPreview) {
                const previewNode = sign.media_url && mediaPreview
                    ? mediaPreview(sign.media_url, `${sign.word} işareti`)
                    : null;
                detailMediaPreview.replaceChildren(...(previewNode ? [previewNode] : []));
            }

            const media = document.getElementById("detailMedia");
            show(media, Boolean(sign.media_url));
            if (sign.media_url) media.href = sign.media_url;

            if (detailTidLink) {
                detailTidLink.href = tidDictionaryUrl(sign.word);
            }
            if (detailPracticeLink) {
                const target = sign.model_label || sign.word;
                detailPracticeLink.href = sign.is_recognizable
                    ? `/recognition?word=${encodeURIComponent(target)}`
                    : "/recognition";
                detailPracticeLink.textContent = sign.is_recognizable
                    ? "Kamerada Dene (Pratik)"
                    : "Canlı Tanımaya Git";
            }

            syncDetailFavoriteButton();
            show(detail, true);
            detail.scrollIntoView({ block: "nearest" });
        }

        function card(sign) {
            const isFav = favorites.has(Number(sign.id));
            return el("div", { class: "col-md-6 col-lg-4" },
                el("article", { class: "is-card p-3 h-100 d-flex flex-column" },
                    el("div", { class: "d-flex justify-content-between align-items-start gap-2 mb-2" },
                        el("h2", { class: "h5 mb-0" }, sign.word),
                        el("div", { class: "d-flex align-items-center gap-1" },
                            el("span", { class: "badge text-bg-light border" }, categoryLabel(sign.category)),
                            el("button", {
                                type: "button",
                                class: `btn btn-sm py-0 px-1 ${isFav ? "text-warning" : "text-secondary"}`,
                                "aria-label": isFav
                                    ? `${sign.word}: favorilerden çıkar`
                                    : `${sign.word}: favorilere ekle`,
                                "aria-pressed": String(isFav),
                                onclick: () => toggleFavorite(sign.id)
                            }, el("i", {
                                class: `bi ${isFav ? "bi-star-fill" : "bi-star"}`,
                                "aria-hidden": "true"
                            })))),
                    el("div", { class: "mb-2 d-flex flex-wrap gap-1" },
                        el("span", {
                            class: sign.is_recognizable
                                ? "badge text-bg-success"
                                : "badge text-bg-light border text-secondary"
                        }, sign.is_recognizable ? "Modelde tanınıyor" : "Yalnızca sözlükte")),
                    el("p", { class: "text-secondary small" }, sign.description),
                    el("div", { class: "mt-auto d-flex flex-wrap gap-2" },
                        el("button", {
                            type: "button", class: "btn btn-sm btn-accent",
                            "aria-label": `${sign.word}: ayrıntıları göster`,
                            onclick: () => openDetail(sign)
                        }, "Ayrıntı"),
                        el("button", {
                            type: "button", class: "btn btn-sm btn-outline-secondary",
                            "aria-label": `${sign.word}: seslendir`,
                            onclick: () => window.SpeechService.speak(sign.word)
                        }, "Seslendir"),
                        ...(sign.is_recognizable
                            ? [el("a", {
                                href: `/recognition?word=${encodeURIComponent(sign.model_label || sign.word)}`,
                                class: "btn btn-sm btn-outline-primary",
                                "aria-label": `${sign.word}: kamerada pratik yap`
                            }, "Dene")]
                            : []))));
        }

        function fillCategories(categories) {
            if (category.options.length > 1) return;
            categories.forEach((value) => category.append(el("option", { value }, categoryLabel(value))));
        }

        function renderCurrent() {
            const onlyFavs = Boolean(favoritesOnly && favoritesOnly.checked);
            const visible = onlyFavs
                ? allLoadedItems.filter((item) => favorites.has(Number(item.id)))
                : allLoadedItems;
            grid.replaceChildren(...visible.map(card));
            if (onlyFavs && visible.length === 0) {
                empty.textContent = "Henüz favorilere eklediğiniz bir kelime yok. Kartlardaki yıldız simgesine tıklayarak ekleyebilirsiniz.";
                show(empty, true);
            } else if (visible.length === 0) {
                empty.textContent = "Arama veya kategori kriterine uygun kelime bulunamadı.";
                show(empty, true);
            } else {
                show(empty, false);
            }
        }

        async function load(nextPage = 1) {
            const requestId = ++lastRequest;
            const query = new URLSearchParams({
                search: search.value.trim(), category: category.value, page: nextPage, per_page: 30
            });
            try {
                const { data } = await window.ApiClient.get(`/api/signs?${query}`);
                if (requestId !== lastRequest) return; // daha yeni bir arama başladı
                page = data.page;
                allLoadedItems = page === 1 ? [...data.items] : [...allLoadedItems, ...data.items];
                fillCategories(data.categories);
                renderCurrent();
                show(more, page < data.pages);
            } catch (error) {
                if (requestId !== lastRequest) return;
                allLoadedItems = [];
                grid.replaceChildren();
                empty.textContent = `Sözlük yüklenemedi: ${error.message}`;
                show(empty, true);
                show(more, false);
            }
        }

        let timer;
        search.addEventListener("input", () => {
            clearTimeout(timer);
            timer = setTimeout(() => load(), 250);
        });
        category.addEventListener("change", () => load());
        favoritesOnly?.addEventListener("change", renderCurrent);
        more.addEventListener("click", () => load(page + 1));
        document.getElementById("closeDetailBtn").addEventListener("click", () => show(detail, false));
        document.getElementById("detailSpeakBtn").addEventListener("click", () => {
            if (selectedSign) window.SpeechService.speak(selectedSign.word);
        });
        detailFavoriteBtn?.addEventListener("click", () => {
            if (selectedSign) toggleFavorite(selectedSign.id);
        });

        updateFavoriteCounter();
        load();
    });
})();
