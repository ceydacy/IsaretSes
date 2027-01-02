/* İşaretSes Türkçe Seslendirme Modülü (Web Speech API) */
const SpeechService = (() => {
    function isSupported() {
        return typeof window !== "undefined" && "speechSynthesis" in window && "SpeechSynthesisUtterance" in window;
    }

    function pickTurkishVoice() {
        if (!isSupported()) return null;
        const voices = window.speechSynthesis.getVoices() || [];
        return voices.find((v) => v.lang && v.lang.toLowerCase().startsWith("tr")) || null;
    }

    function speak(text, { onFallback } = {}) {
        const cleanText = (text || "").trim();
        if (!cleanText || cleanText === "—") return false;

        if (!isSupported()) {
            if (typeof onFallback === "function") onFallback();
            return false;
        }

        const utterance = new SpeechSynthesisUtterance(cleanText);
        utterance.lang = "tr-TR";
        const trVoice = pickTurkishVoice();
        if (trVoice) {
            utterance.voice = trVoice;
        }

        utterance.onerror = (event) => {
            // Yeni bir seslendirmenin eskisini kesmesi hata değildir.
            if (["interrupted", "canceled"].includes(event?.error)) return;
            if (typeof onFallback === "function") onFallback();
        };

        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(utterance);
        return true;
    }

    if (isSupported() && typeof window.speechSynthesis.addEventListener === "function") {
        window.speechSynthesis.addEventListener("voiceschanged", () => {
            pickTurkishVoice();
        });
    }

    return { isSupported, pickTurkishVoice, speak };
})();

window.SpeechService = SpeechService;