/* İşaretSes TİD Sözlüğü Modülü */
(() => {
    const { el, show } = window.Dom;
    const CATEGORY_LABELS = {
        selamlasma: "Selamlaşma",
        ihtiyac: "Temel İhtiyaç",
        nezaket: "Nezaket",
        genel: "Genel"
    };
    const categoryLabel = (category) => CATEGORY_LABELS[category] || category;

    document.addEventListener("DOMContentLoaded", () => {
        const grid = document.getElementById("dictionaryGrid");
        const search = document.getElementById("dictionarySearch");
        const category = document.getElementById("dictionaryCategory");
        const empty = document.getElementById("dictionaryEmptyState");
        const detail = document.getElementById("dictionaryDetailPanel");
        const more = document.getElementById("dictionaryMore");
        let page = 1;
        let lastRequest = 0;
        let selectedWord = "";

        function openDetail(sign) {
            selectedWord = sign.word;
            document.getElementById("detailWord").textContent = sign.word;
            document.getElementById("detailDescription").textContent =
                sign.description || "Açıklama henüz eklenmedi.";
            document.getElementById("detailModelBadge").textContent = sign.is_recognizable
                ? "Model tarafından tanınıyor"
                : "Yalnızca sözlükte";
            const media = document.getElementById("detailMedia");
            show(media, Boolean(sign.media_url));
            if (sign.media_url) media.href = sign.media_url;
            show(detail, true);
            detail.scrollIntoView({ block: "nearest" });
        }

        function card(sign) {
            return el("div", { class: "col-md-6 col-lg-4" },
                el("article", { class: "is-card p-3 h-100 d-flex flex-column" },
                    el("div", { class: "d-flex justify-content-between align-items-start gap-2 mb-2" },
                        el("h2", { class: "h5 mb-0" }, sign.word),
                        el("span", { class: "badge text-bg-light border" }, categoryLabel(sign.category))),
                    el("div", { class: "mb-2" },
                        el("span", {
                            class: sign.is_recognizable
                                ? "badge text-bg-success"
                                : "badge text-bg-light border text-secondary"
                        }, sign.is_recognizable ? "Modelde tanınıyor" : "Yalnızca sözlükte")),
                    el("p", { class: "text-secondary small" }, sign.description),
                    el("div", { class: "mt-auto d-flex gap-2" },
                        el("button", {
                            type: "button", class: "btn btn-sm btn-accent",
                            "aria-label": `${sign.word}: ayrıntıları göster`,
                            onclick: () => openDetail(sign)
                        }, "Ayrıntı"),
                        el("button", {
                            type: "button", class: "btn btn-sm btn-outline-secondary",
                            "aria-label": `${sign.word}: seslendir`,
                            onclick: () => window.SpeechService.speak(sign.word)
                        }, "Seslendir"))));
        }

        function fillCategories(categories) {
            if (category.options.length > 1) return;
            categories.forEach((value) => category.append(el("option", { value }, categoryLabel(value))));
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
                if (page === 1) grid.replaceChildren();
                grid.append(...data.items.map(card));
                fillCategories(data.categories);
                empty.textContent = "Arama veya kategori kriterine uygun kelime bulunamadı.";
                show(empty, data.total === 0);
                show(more, page < data.pages);
            } catch (error) {
                if (requestId !== lastRequest) return;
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
        more.addEventListener("click", () => load(page + 1));
        document.getElementById("closeDetailBtn").addEventListener("click", () => show(detail, false));
        document.getElementById("detailSpeakBtn").addEventListener("click", () => {
            window.SpeechService.speak(selectedWord);
        });
        load();
    });
})();
