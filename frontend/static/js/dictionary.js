/* İşaretSes TİD Sözlüğü Modülü */
(() => {
    const FALLBACK_ENTRIES = [
        { id: 1, word: "Merhaba", category: "Selamlaşma", level: "Temel", note: "Açık el ile selamlama hareketi.", example: "Merhaba, nasılsınız?" },
        { id: 2, word: "Teşekkür ederim", category: "Nezaket", level: "Temel", note: "Çeneden ileri doğru açılan el hareketi.", example: "Yardımınız için teşekkür ederim." },
        { id: 3, word: "Lütfen", category: "Nezaket", level: "Temel", note: "Göğüs üzerinde dairesel hareket.", example: "Lütfen tekrar eder misiniz?" },
        { id: 4, word: "Yardım", category: "İletişim", level: "Temel", note: "Destek ve iş birliği belirten temel işaret.", example: "Bana yardım edebilir misiniz?" },
        { id: 5, word: "Anlamadım", category: "İletişim", level: "Orta", note: "Tekrar veya açıklama isteme ifadesi.", example: "Son kısmı tam anlamadım." },
        { id: 6, word: "Su", category: "Günlük", level: "Temel", note: "Parmakların ağız hizasında kullanımı.", example: "Bir bardak su alabilir miyim?" }
    ];

    function normalizeText(value) {
        return (value || "").toLocaleLowerCase("tr").trim();
    }

    function renderEntries(container, entries, onSpeak) {
        if (!container) return;

        if (!entries.length) {
            container.innerHTML = `
        <div class="col-12">
          <div class="alert alert-secondary mb-0" role="status">
            Arama veya kategori filtresine uygun TİD kaydı bulunamadı.
          </div>
        </div>`;
            return;
        }

        container.innerHTML = entries
            .map(
                (item) => `
        <div class="col-md-6 col-lg-4">
          <article class="card h-100 shadow-sm border-0">
            <div class="card-body d-flex flex-column">
              <div class="d-flex justify-content-between align-items-start gap-2 mb-2">
                <h2 class="h5 card-title mb-0">${item.word}</h2>
                <span class="badge text-bg-light border">${item.category || "Genel"}</span>
              </div>
              <p class="card-text text-muted small mb-2">${item.note || ""}</p>
              ${item.example ? `<p class="card-text small fst-italic mb-3">Örnek: "${item.example}"</p>` : ""}
              <div class="mt-auto d-flex justify-content-between align-items-center pt-2 border-top">
                <span class="small text-secondary">${item.level || "Temel"}</span>
                <button type="button" class="btn btn-sm btn-outline-primary js-speak-word" data-word="${item.word}">
                  <i class="bi bi-volume-up me-1" aria-hidden="true"></i>Seslendir
                </button>
              </div>
            </div>
          </article>
        </div>`
            )
            .join("");

        container.querySelectorAll(".js-speak-word").forEach((btn) => {
            btn.addEventListener("click", () => {
                const word = btn.getAttribute("data-word") || "";
                if (typeof onSpeak === "function") {
                    onSpeak(word, btn);
                } else if (window.SpeechService) {
                    window.SpeechService.speak(word);
                }
            });
        });
    }

    async function loadEntries() {
        if (window.ApiClient && typeof window.ApiClient.get === "function") {
            try {
                const data = await window.ApiClient.get("/api/dictionary", { timeoutMs: 3500 });
                if (Array.isArray(data) && data.length) return data;
                if (data && Array.isArray(data.items) && data.items.length) return data.items;
            } catch (_) {
                // Backend hazır değilken yerel örnek listeye düşer
            }
        }
        return FALLBACK_ENTRIES;
    }

    async function initDictionary() {
        const listEl = document.querySelector("[data-dictionary-list], #dictionaryList, #wordList");
        const searchEl = document.querySelector("[data-dictionary-search], #dictionarySearch, #searchInput");
        const categoryEl = document.querySelector("[data-dictionary-category], #dictionaryCategory, #categoryFilter");
        const statusEl = document.querySelector("[data-dictionary-status], #dictionaryStatus");

        if (!listEl && !searchEl && !categoryEl) return;

        const allEntries = await loadEntries();

        function applyFilters() {
            const q = normalizeText(searchEl ? searchEl.value : "");
            const cat = categoryEl ? categoryEl.value : "all";

            const filtered = allEntries.filter((item) => {
                const matchesCat = !cat || cat === "all" || item.category === cat;
                const haystack = normalizeText(`${item.word} ${item.category} ${item.note} ${item.example}`);
                const matchesQuery = !q || haystack.includes(q);
                return matchesCat && matchesQuery;
            });

            renderEntries(listEl, filtered, (word, btn) => {
                const ok = window.SpeechService && window.SpeechService.speak(word, {
                    onFallback: () => {
                        if (statusEl) statusEl.textContent = `"${word}" için tarayıcı seslendirmesi desteklenmiyor; yazılı çıktı gösteriliyor.`;
                    }
                });
                if (ok && statusEl) {
                    statusEl.textContent = `"${word}" seslendiriliyor.`;
                } else if (btn && !window.SpeechService) {
                    btn.blur();
                }
            });

            if (statusEl && !statusEl.textContent.includes("seslendiriliyor")) {
                statusEl.textContent = `${filtered.length} işaret kaydı gösteriliyor.`;
            }
        }

        searchEl?.addEventListener("input", applyFilters);
        categoryEl?.addEventListener("change", applyFilters);
        applyFilters();
    }

    document.addEventListener("DOMContentLoaded", initDictionary);
})();