/*
 * İşaretSes — Türkçe Seslendirme Modülü (speech.js)
 * Web Speech Synthesis API kullanarak tanınan veya seçilen kelimeleri Türkçe seslendirir.
 * Türkçe ses desteği olmayan cihazlarda hata vermez ve yazılı çıktıyı korur.
 */

(function () {
    "use strict";

    const synth = typeof window !== "undefined" && "speechSynthesis" in window
        ? window.speechSynthesis
        : null;

    let cachedTurkishVoice = null;
    let voicesLoaded = false;
    const statusListeners = new Set();

    function findTurkishVoice() {
        if (!synth) {
            return null;
        }
        const voices = synth.getVoices() || [];
        if (voices.length > 0) {
            voicesLoaded = true;
        }
        // Önce tam tr-TR eşleşmesi, yoksa herhangi bir tr* sesi
        const exact = voices.find((voice) => (voice.lang || "").toLowerCase() === "tr-tr");
        if (exact) {
            return exact;
        }
        return voices.find((voice) => (voice.lang || "").toLowerCase().startsWith("tr")) || null;
    }

    function getStatus() {
        return {
            supported: Boolean(synth),
            voicesLoaded,
            hasTurkishVoice: Boolean(cachedTurkishVoice),
            voiceName: cachedTurkishVoice ? cachedTurkishVoice.name : null
        };
    }

    function updateFallbackBanner() {
        const banner = document.getElementById("speechFallbackNote");
        if (!banner) {
            return;
        }
        const status = getStatus();
        // API hiç yoksa veya ses listesi yüklendiği halde Türkçe ses yoksa bilgi notunu göster
        const shouldShow = !status.supported || (status.voicesLoaded && !status.hasTurkishVoice);
        banner.classList.toggle("d-none", !shouldShow);
    }

    function notifyListeners() {
        const status = getStatus();
        updateFallbackBanner();
        statusListeners.forEach((listener) => {
            try {
                listener(status);
            } catch (err) {
                console.warn("[speech] Durum dinleyicisi hatası:", err);
            }
        });
    }

    function refreshVoices() {
        cachedTurkishVoice = findTurkishVoice();
        notifyListeners();
    }

    function initVoices() {
        if (!synth) {
            notifyListeners();
            return;
        }
        refreshVoices();
        if (typeof synth.addEventListener === "function") {
            synth.addEventListener("voiceschanged", refreshVoices);
        } else if ("onvoiceschanged" in synth) {
            synth.onvoiceschanged = refreshVoices;
        }
    }

    function stop() {
        if (!synth) {
            return;
        }
        if (synth.speaking || synth.pending) {
            synth.cancel();
        }
    }

    function speak(text, options = {}) {
        const cleanText = String(text ?? "").trim();
        if (!cleanText || cleanText === "—") {
            return { ok: false, reason: "empty", usedTurkishVoice: false };
        }

        if (!synth || typeof window.SpeechSynthesisUtterance !== "function") {
            updateFallbackBanner();
            window.IsaretSes?.showToast?.(
                "Bu tarayıcıda seslendirme desteklenmiyor; yazılı çıktı korunuyor.",
                "warning"
            );
            return { ok: false, reason: "unsupported", usedTurkishVoice: false };
        }

        // Aynı anda üst üste ses birikmesini önlemek için önceki konuşmayı durdur
        stop();

        if (!cachedTurkishVoice) {
            cachedTurkishVoice = findTurkishVoice();
        }

        const utterance = new window.SpeechSynthesisUtterance(cleanText);
        utterance.lang = "tr-TR";
        utterance.rate = typeof options.rate === "number" ? options.rate : 1;
        utterance.pitch = typeof options.pitch === "number" ? options.pitch : 1;
        utterance.volume = typeof options.volume === "number" ? options.volume : 1;

        const usedTurkishVoice = Boolean(cachedTurkishVoice);
        if (cachedTurkishVoice) {
            utterance.voice = cachedTurkishVoice;
        }

        if (typeof options.onStart === "function") {
            utterance.onstart = options.onStart;
        }
        if (typeof options.onEnd === "function") {
            utterance.onend = options.onEnd;
        }
        if (typeof options.onError === "function") {
            utterance.onerror = options.onError;
        }

        try {
            synth.speak(utterance);
            updateFallbackBanner();
            return { ok: true, reason: null, usedTurkishVoice };
        } catch (err) {
            console.warn("[speech] Seslendirme başlatılamadı:", err);
            return { ok: false, reason: "error", usedTurkishVoice };
        }
    }

    function onStatusChange(listener) {
        if (typeof listener !== "function") {
            return () => {};
        }
        statusListeners.add(listener);
        listener(getStatus());
        return () => statusListeners.delete(listener);
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initVoices);
    } else {
        initVoices();
    }

    // Sayfadan ayrılırken açık seslendirmeyi temizle
    window.addEventListener("beforeunload", stop);

    window.IsaretSes = {
        ...(window.IsaretSes || {}),
        speech: {
            isSupported: () => Boolean(synth),
            hasTurkishVoice: () => Boolean(cachedTurkishVoice),
            getTurkishVoice: () => cachedTurkishVoice,
            getStatus,
            speak,
            stop,
            onStatusChange
        }
    };
})();
