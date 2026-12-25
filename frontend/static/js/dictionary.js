/*
 * İşaretSes — Türk İşaret Dili Sözlüğü Kontrolcüsü (dictionary.js)
 * Kelime kartlarını oluşturur, Türkçe uyumlu arama ve kategori filtrelemesi yapar,
 * detay panelini ve Türkçe seslendirmeyi yönetir.
 *
 * Not: Aşağıdaki liste Faz 2 için temsili DEMO verisidir.
 * Faz 3'te Ali Sadi'nin /api/signs uç noktasından gerçek veritabanı verileri çekilecektir.
 * Sözlükteki kelimeler ile yapay zekâ modelinin tanıyabildiği kelimeler ayrı etiketlenir.
 */

(function () {
    "use strict";

    const CATEGORY_LABELS = {
        selamlasma: "Selamlaşma",
        ihtiyac: "Temel İhtiyaç",
        nezaket: "Nezaket"
    };

    // Faz 2 için temsili (demo) sözlük verisi — gerçek görsel/video kaynakları lisans kontrolü sonrası eklenecek
    const DEMO_SIGNS = [
        {
            id: 1,
            word: "Merhaba",
            category: "selamlasma",
            description: "Günlük karşılamada kullanılan temel selamlaşma işaretidir. (Doğrulanmış görsel/video Faz 3+ aşamasında eklenecektir.)",
            modelPlanned: true
        },
        {
            id: 2,
            word: "Günaydın",
            category: "selamlasma",
            description: "Sabah saatlerinde selamlaşmak için kullanılan ifadedir. (Doğrulanmış görsel/video Faz 3+ aşamasında eklenecektir.)",
            modelPlanned: false
        },
        {
            id: 3,
            word: "Görüşürüz",
            category: "selamlasma",
            description: "Vedalaşma sırasında kullanılan temel ifadedir. (Doğrulanmış görsel/video Faz 3+ aşamasında eklenecektir.)",
            modelPlanned: true
        },
        {
            id: 4,
            word: "Teşekkür Ederim",
            category: "nezaket",
            description: "Minnet veya memnuniyet belirtmek için kullanılan nezaket ifadesidir. (Doğrulanmış görsel/video Faz 3+ aşamasında eklenecektir.)",
            modelPlanned: true
        },
        {
            id: 5,
            word: "Lütfen",
            category: "nezaket",
            description: "Rica bildirirken kullanılan nezaket ifadesidir. (Doğrulanmış görsel/video Faz 3+ aşamasında eklenecektir.)",
            modelPlanned: false
        },
        {
            id: 6,
            word: "Özür Dilerim",
            category: "nezaket",
            description: "Hata veya rahatsızlık sonrası kullanılan nezaket ifadesidir. (Doğrulanmış görsel/video Faz 3+ aşamasında eklenecektir.)",
            modelPlanned: false
        },
        {
            id: 7,
            word: "Yardım",
            category: "ihtiyac",
            description: "Destek veya yardım istendiğini belirtmek için kullanılan temel ihtiyaç kelimesidir. (Doğrulanmış görsel/video Faz 3+ aşamasında eklenecektir.)",
            modelPlanned: true
        },
        {
            id: 8,
            word: "Su",
            category: "ihtiyac",
            description: "İçme suyu ihtiyacını ifade eden temel kelimedir. (Doğrulanmış görsel/video Faz 3+ aşamasında eklenecektir.)",
            modelPlanned: true
        },
        {
            id: 9,
            word: "Evet",
            category: "ihtiyac",
            description: "Onay veya olumlu yanıt bildirmek için kullanılır. (Doğrulanmış görsel/video Faz 3+ aşamasında eklenecektir.)",
            modelPlanned: false
        }
    ];

    let allSigns = [...DEMO_SIGNS];
    let selectedSign = null;

    function getElements() {
        return {
            searchInput: document.getElementById("dictionarySearch"),
            categorySelect: document.getElementById("dictionaryCategory"),
            grid: document.getElementById("dictionaryGrid"),
            emptyState: document.getElementById("dictionaryEmptyState"),
            detailPanel: document.getElementById("dictionaryDetailPanel"),
            detailWord: document.getElementById("detailWord"),
            detailDescription: document.getElementById("detailDescription"),
            detailModelBadge: document.getElementById("detailModelBadge"),
            detailSpeakBtn: document.getElementById("detailSpeakBtn"),
            closeDetailBtn: document.getElementById("closeDetailBtn")
        };
    }

    function normalizeTr(text) {
        return String(text || "")
            .trim()
            .toLocaleLowerCase("tr-TR");
    }

    function escapeText(value) {
        if (window.IsaretSes?.escapeHtml) {
            return window.IsaretSes.escapeHtml(value);
        }
        const div = document.createElement("div");
        div.textContent = value == null ? "" : String(value);
        return div.innerHTML;
    }

    function getModelBadgeInfo(sign) {
        if (sign.modelSupported) {
            return {
                text: "Model tarafından destekleniyor",
                className: "badge text-bg-success"
            };
        }
        if (sign.modelPlanned) {
            return {
                text: "Demo · Model hedef kelimesi (henüz bağlı değil)",
                className: "badge text-bg-warning"
            };
        }
        return {
            text: "Sözlük kaydı (Model kapsamında değil)",
            className: "badge text-bg-light border text-secondary"
        };
    }

    function speakWord(word) {
        const result = window.IsaretSes?.speech?.speak?.(word);
        if (result && result.ok && !result.usedTurkishVoice) {
            window.IsaretSes?.showToast?.(
                "Türkçe ses paketi bulunamadı; tarayıcının varsayılan sesi denendi.",
                "warning"
            );
        }
    }

    function openDetail(sign) {
        const { detailPanel, detailWord, detailDescription, detailModelBadge, closeDetailBtn } = getElements();
        if (!detailPanel || !sign) {
            return;
        }
        selectedSign = sign;
        const badge = getModelBadgeInfo(sign);

        if (detailWord) {
            detailWord.textContent = sign.word;
        }
        if (detailDescription) {
            detailDescription.textContent = sign.description;
        }
        if (detailModelBadge) {
            detailModelBadge.className = `${badge.className} mb-2`;
            detailModelBadge.textContent = badge.text;
        }

        detailPanel.classList.remove("d-none");
        const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        detailPanel.scrollIntoView({ behavior: prefersReduced ? "auto" : "smooth", block: "nearest" });
        if (closeDetailBtn) {
            closeDetailBtn.focus({ preventScroll: true });
        }
    }

    function closeDetail() {
        const { detailPanel } = getElements();
        selectedSign = null;
        if (detailPanel) {
            detailPanel.classList.add("d-none");
        }
    }

    function renderCards(signs) {
        const { grid, emptyState } = getElements();
        if (!grid) {
            return;
        }

        if (!signs.length) {
            grid.innerHTML = "";
            if (emptyState) {
                emptyState.classList.remove("d-none");
            }
            return;
        }

        if (emptyState) {
            emptyState.classList.add("d-none");
        }

        grid.innerHTML = signs.map((sign) => {
            const categoryLabel = CATEGORY_LABELS[sign.category] || "Genel";
            const badge = getModelBadgeInfo(sign);
            return `
                <div class="col-sm-6 col-lg-4">
                    <article class="is-card p-3 h-100 d-flex flex-column">
                        <div class="rounded-3 d-flex flex-column justify-content-center align-items-center text-center mb-3 p-3"
                             style="background-color: var(--is-bg); min-height: 120px;">
                            <i class="bi bi-hand-index-thumb fs-2 mb-1" style="color: var(--is-navy);" aria-hidden="true"></i>
                            <small class="text-secondary">İşaret görseli / videosu eklenecek</small>
                        </div>

                        <div class="mb-2 d-flex flex-wrap gap-1">
                            <span class="badge text-bg-light border text-dark">${escapeText(categoryLabel)}</span>
                            <span class="${escapeText(badge.className)}">${escapeText(badge.text)}</span>
                        </div>

                        <h2 class="h5 fw-bold mb-1" style="color: var(--is-navy);">${escapeText(sign.word)}</h2>
                        <p class="small text-secondary flex-grow-1 mb-3">${escapeText(sign.description)}</p>

                        <div class="d-flex gap-2 mt-auto">
                            <button type="button" class="btn btn-outline-secondary btn-sm flex-grow-1"
                                    data-action="detail" data-sign-id="${escapeText(sign.id)}">
                                <i class="bi bi-info-circle me-1" aria-hidden="true"></i>Detay
                            </button>
                            <button type="button" class="btn btn-accent btn-sm"
                                    data-action="speak" data-sign-id="${escapeText(sign.id)}"
                                    aria-label="${escapeText(sign.word)} kelimesini Türkçe seslendir">
                                <i class="bi bi-volume-up" aria-hidden="true"></i>
                            </button>
                        </div>
                    </article>
                </div>
            `;
        }).join("");
    }

    function applyFilters() {
        const { searchInput, categorySelect } = getElements();
        const query = normalizeTr(searchInput ? searchInput.value : "");
        const category = categorySelect ? categorySelect.value : "all";

        const filtered = allSigns.filter((sign) => {
            const matchesCategory = category === "all" || sign.category === category;
            const matchesQuery =
                !query ||
                normalizeTr(sign.word).includes(query) ||
                normalizeTr(sign.description).includes(query);
            return matchesCategory && matchesQuery;
        });

        renderCards(filtered);
    }

    function handleGridClick(event) {
        const button = event.target.closest("button[data-action]");
        if (!button) {
            return;
        }
        const signId = Number(button.dataset.signId);
        const sign = allSigns.find((item) => item.id === signId);
        if (!sign) {
            return;
        }

        if (button.dataset.action === "detail") {
            openDetail(sign);
        } else if (button.dataset.action === "speak") {
            speakWord(sign.word);
        }
    }

    function init() {
        const { searchInput, categorySelect, grid, detailSpeakBtn, closeDetailBtn } = getElements();
        // Yalnızca sözlük sayfasında çalış
        if (!grid) {
            return;
        }

        applyFilters();

        if (searchInput) {
            searchInput.addEventListener("input", applyFilters);
        }
        if (categorySelect) {
            categorySelect.addEventListener("change", applyFilters);
        }
        grid.addEventListener("click", handleGridClick);

        if (detailSpeakBtn) {
            detailSpeakBtn.addEventListener("click", () => {
                if (selectedSign) {
                    speakWord(selectedSign.word);
                }
            });
        }
        if (closeDetailBtn) {
            closeDetailBtn.addEventListener("click", closeDetail);
        }
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }

    // Faz 3'te API'den gelen gerçek sözlük verilerini yüklemek için dışa açık fonksiyon
    window.IsaretSes = {
        ...(window.IsaretSes || {}),
        dictionary: {
            setSigns(signs) {
                if (Array.isArray(signs)) {
                    allSigns = signs;
                    applyFilters();
                }
            },
            applyFilters
        }
    };
})();
