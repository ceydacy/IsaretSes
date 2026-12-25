/* İşaretSes Canlı Tanıma ve Demo Akışı Modülü */
(() => {
    const DEMO_SIGNS = [
        { word: "Merhaba", confidence: 0.94, source: "demo" },
        { word: "Teşekkür ederim", confidence: 0.91, source: "demo" },
        { word: "Yardım", confidence: 0.88, source: "demo" },
        { word: "Lütfen", confidence: 0.86, source: "demo" }
    ];

    function initRecognition() {
        const videoEl = document.querySelector("[data-camera-video], #cameraVideo, #webcamVideo");
        const startBtn = document.querySelector("[data-camera-start], #startCameraBtn");
        const stopBtn = document.querySelector("[data-camera-stop], #stopCameraBtn");
        const demoBtn = document.querySelector("[data-demo-predict], #demoPredictBtn");
        const speakBtn = document.querySelector("[data-speak-output], #speakOutputBtn");
        const outputEl = document.querySelector("[data-prediction-output], #predictionOutput, #recognizedText");
        const confidenceEl = document.querySelector("[data-prediction-confidence], #predictionConfidence");
        const badgeEl = document.querySelector("[data-mode-badge], #modeBadge");
        const statusEl = document.querySelector("[data-recognition-status], #recognitionStatus");

        if (!videoEl && !startBtn && !outputEl) return;

        let demoIndex = 0;

        function setStatus(message, isError = false) {
            if (!statusEl) return;
            statusEl.textContent = message;
            statusEl.classList.toggle("text-danger", isError);
        }

        function setPrediction(word, confidence, modeLabel = "Demo") {
            if (outputEl) outputEl.textContent = word || "—";
            if (confidenceEl && typeof confidence === "number") {
                confidenceEl.textContent = `%${Math.round(confidence * 100)}`;
            }
            if (badgeEl) badgeEl.textContent = modeLabel;
        }

        startBtn?.addEventListener("click", async () => {
            try {
                setStatus("Kamera başlatılıyor...");
                await window.CameraService.start(videoEl);
                setStatus("Kamera aktif. Ham görüntü kaydedilmez.");
                if (startBtn) startBtn.disabled = true;
                if (stopBtn) stopBtn.disabled = false;
            } catch (error) {
                setStatus(error.message || "Kamera açılamadı.", true);
            }
        });

        stopBtn?.addEventListener("click", () => {
            window.CameraService.stop();
            setStatus("Kamera durduruldu.");
            if (startBtn) startBtn.disabled = false;
            if (stopBtn) stopBtn.disabled = true;
        });

        demoBtn?.addEventListener("click", async () => {
            const sample = DEMO_SIGNS[demoIndex % DEMO_SIGNS.length];
            demoIndex += 1;

            if (window.ApiClient && typeof window.ApiClient.post === "function") {
                try {
                    const res = await window.ApiClient.post("/api/predict/demo", { sample: sample.word }, { timeoutMs: 2500 });
                    if (res && res.word) {
                        setPrediction(res.word, res.confidence ?? sample.confidence, "API Demo");
                        setStatus(`Tahmin güncellendi: ${res.word}`);
                        return;
                    }
                } catch (_) {
                    // Model endpoint'i hazır değilken yerel demo tahminine düşer
                }
            }

            setPrediction(sample.word, sample.confidence, "Demo");
            setStatus(`Demo tahmini gösteriliyor: ${sample.word}`);
        });

        speakBtn?.addEventListener("click", () => {
            const currentWord = (outputEl?.textContent || "").trim();
            if (!currentWord || currentWord === "—") {
                setStatus("Seslendirilecek bir işaret çıktısı yok.");
                return;
            }

            const spoken = window.SpeechService?.speak(currentWord, {
                onFallback: () => setStatus("Seslendirme desteklenmiyor; yazılı çıktı ekranda.")
            });

            if (spoken) {
                setStatus(`"${currentWord}" seslendiriliyor.`);
            }
        });

        window.addEventListener("beforeunload", () => {
            window.CameraService?.stop();
        });

        if (stopBtn) stopBtn.disabled = true;
    }

    document.addEventListener("DOMContentLoaded", initRecognition);
})();