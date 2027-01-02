/* Cümle / Konuşma Çubuğu: tanınan kelimeleri sırayla biriktirir.
   Cümle yalnızca bu sayfada tutulur; sunucuya gönderilmez ve kaydedilmez. */
document.addEventListener("DOMContentLoaded", () => {
    const $ = (id) => document.getElementById(id);
    const output = $("sentenceText");
    if (!output) return;
    const status = $("sentenceStatus");
    const buttons = ["speakSentenceBtn", "copySentenceBtn", "undoWordBtn", "clearSentenceBtn"].map($);
    const [speakBtn, copyBtn, undoBtn, clearBtn] = buttons;
    let words = [];

    // "Ben", "Yemek" -> "Ben yemek" (Türkçe İ/ı kurallarıyla)
    const text = () => words
        .map((word, i) => (i ? word.toLocaleLowerCase("tr-TR") : word))
        .join(" ");

    function render(message = "") {
        output.textContent = text() || "Henüz kelime yok.";
        output.classList.toggle("text-secondary", !words.length);
        status.textContent = message;
        // Devre dışı kalan düğmedeki klavye odağı kaybolmasın.
        if (!words.length && buttons.includes(document.activeElement)) output.focus();
        buttons.forEach((button) => { button.disabled = !words.length; });
    }

    function add(word) {
        const clean = String(word || "").trim();
        if (!clean) return;
        words.push(clean);
        render(); // Kelimeyi "Tahmin Sonucu" alanı zaten duyurur.
    }

    speakBtn.addEventListener("click", () => {
        const fallback = () => { status.textContent = "Bu cihazda Türkçe seslendirme bulunamadı; cümleyi kopyalayabilirsiniz."; };
        status.textContent = "";
        if (!window.SpeechService.pickTurkishVoice()) fallback();
        else window.SpeechService.speak(text(), { onFallback: fallback });
    });

    copyBtn.addEventListener("click", async () => {
        try {
            await navigator.clipboard.writeText(text());
            status.textContent = "Cümle kopyalandı.";
        } catch (_) {
            // Pano yalnızca HTTPS veya localhost üzerinde kullanılabilir.
            status.textContent = "Kopyalanamadı. Cümleyi seçip elle kopyalayın.";
        }
    });

    undoBtn.addEventListener("click", () => render(`"${words.pop()}" silindi.`));
    clearBtn.addEventListener("click", () => { words = []; render("Cümle temizlendi."); });

    window.SentenceBar = { add };
    render();
});
