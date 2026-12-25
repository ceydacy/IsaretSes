/* İşaretSes Canlı Tanıma Modülü (Faz 4 — AI Entegrasyon Altyapısı)
   Model hazır olmadan uydurma tahmin gösterilmez.
   Normal kullanımda ham kamera görüntüsü kaydedilmez ve sunucuya gönderilmez;
   yalnızca koordinat dizileri (landmarks) /api/predict uç noktasına iletilir. */
document.addEventListener("DOMContentLoaded", async () => {
    const { show, alertBox } = window.Dom;
    const byId = (id) => document.getElementById(id);

    const CONFIDENCE_THRESHOLD = 0.65;
    const SPEAK_COOLDOWN_MS = 2500;

    const video = byId("cameraVideo");
    const startBtn = byId("startCameraBtn");
    const stopBtn = byId("stopCameraBtn");
    const clearBtn = byId("clearResultBtn");
    const speakBtn = byId("speakResultBtn");
    const autoSpeakSwitch = byId("autoSpeakSwitch");
    const wordEl = byId("predictedWord");
    const confidenceEl = byId("confidenceScore");
    const uncertainAlert = byId("uncertainGestureAlert");
    const modelStatusEl = byId("modelConnectionStatus");
    const demoBadgeEl = byId("demoDataBadge");
    const detectionStatusEl = byId("detectionStatus");
    const speechFallbackEl = byId("speechFallbackNote");

    let modelReady = false;
    let inFlight = false;
    let lastRecognizedWord = "";
    let lastSpokenAt = 0;
    let lastLatencyMs = null;

    function setCameraUI(active) {
        startBtn.disabled = active;
        stopBtn.disabled = !active;
        show(byId("cameraPlaceholder"), !active);
        if (detectionStatusEl) {
            detectionStatusEl.textContent = active
                ? (modelReady ? "Kamera açık · Algılamaya hazır" : "Kamera açık · Model bekleniyor")
                : "Hazır";
        }
    }

    function setModelState(ready, message) {
        modelReady = Boolean(ready);
        if (modelStatusEl) {
            modelStatusEl.textContent = modelReady ? "Hazır" : "Hazır değil";
        }
        if (demoBadgeEl) {
            if (message) demoBadgeEl.textContent = message;
            show(demoBadgeEl, !modelReady);
        }
    }

    function formatConfidence(value) {
        if (typeof value !== "number" || Number.isNaN(value)) return "—";
        const pct = value <= 1 ? value * 100 : value;
        return `%${Math.round(pct)}`;
    }

    function speakText(text) {
        const clean = String(text || "").trim();
        if (!clean || clean === "—" || clean === "Algılanamadı") return false;
        return window.SpeechService.speak(clean, {
            onFallback: () => show(speechFallbackEl, true)
        });
    }

    function clearResult() {
        lastRecognizedWord = "";
        lastLatencyMs = null;
        wordEl.textContent = "—";
        confidenceEl.textContent = "—";
        speakBtn.disabled = true;
        show(uncertainAlert, false);
        if (window.speechSynthesis) {
            window.speechSynthesis.cancel();
        }
        if (detectionStatusEl) {
            detectionStatusEl.textContent = window.CameraService.isActive() ? "Kamera açık" : "Hazır";
        }
    }

    /* Gerçek model yanıtını ({ word | label, confidence, status }) ekrana yansıtır.
       Aynı kelimenin art arda tekrarını ve seslendirme spam'ini önler. */
    function applyPrediction(payload, latencyMs = null) {
        const label = String(payload?.word || payload?.label || "").trim();
        const confidence = typeof payload?.confidence === "number" ? payload.confidence : null;
        const normalizedConfidence = confidence === null ? null : (confidence > 1 ? confidence / 100 : confidence);
        const status = payload?.status || (label ? "recognized" : "uncertain");

        const recognized =
            status === "recognized" &&
            label.length > 0 &&
            (normalizedConfidence === null || normalizedConfidence >= CONFIDENCE_THRESHOLD);

        if (typeof latencyMs === "number") {
            lastLatencyMs = Math.round(latencyMs);
        }

        if (!recognized) {
            wordEl.textContent = "Algılanamadı";
            confidenceEl.textContent = formatConfidence(normalizedConfidence);
            speakBtn.disabled = true;
            show(uncertainAlert, true);
            if (detectionStatusEl) {
                detectionStatusEl.textContent = lastLatencyMs !== null
                    ? `Belirsiz hareket (${lastLatencyMs} ms)`
                    : "Belirsiz hareket";
            }
            return { recognized: false, repeated: false };
        }

        const now = Date.now();
        const repeated = label === lastRecognizedWord;

        show(uncertainAlert, false);
        wordEl.textContent = label;
        confidenceEl.textContent = formatConfidence(normalizedConfidence);
        speakBtn.disabled = false;

        if (detectionStatusEl) {
            detectionStatusEl.textContent = lastLatencyMs !== null
                ? `Kelime tanındı (${lastLatencyMs} ms)`
                : "Kelime tanındı";
        }

        if (autoSpeakSwitch?.checked && !repeated && (now - lastSpokenAt >= SPEAK_COOLDOWN_MS)) {
            speakText(label);
            lastSpokenAt = now;
        }
        lastRecognizedWord = label;

        return { recognized: true, repeated };
    }

    /* Landmark koordinat dizisini backend /api/predict uç noktasına gönderir.
       Model hazır değilse (503 MODEL_NOT_READY) uydurma sonuç üretmez. */
    async function predictSequence(sequence) {
        if (!Array.isArray(sequence) || !sequence.length) {
            return { ok: false, reason: "empty_sequence" };
        }
        if (!modelReady) {
            return { ok: false, reason: "model_not_ready" };
        }
        if (inFlight) {
            return { ok: false, reason: "busy" };
        }

        inFlight = true;
        const startedAt = performance.now();
        if (detectionStatusEl) {
            detectionStatusEl.textContent = "Tahmin ediliyor...";
        }

        try {
            const response = await window.ApiClient.post("/api/predict", { sequence }, { timeoutMs: 5000 });
            const elapsed = performance.now() - startedAt;
            const data = response?.data || response;
            const result = applyPrediction(data, elapsed);
            return { ok: true, data, elapsed, ...result };
        } catch (error) {
            const errorCode = error?.payload?.error_code;
            if (error?.status === 503 || errorCode === "MODEL_NOT_READY") {
                setModelState(false, error.message || "Yapay zekâ modeli henüz hazır değil.");
                if (detectionStatusEl) {
                    detectionStatusEl.textContent = "Model hazır değil";
                }
                return { ok: false, reason: "model_not_ready", error };
            }
            alertBox(byId("cameraErrorAlert"), error.message || "Tahmin servisine bağlanılamadı.");
            if (detectionStatusEl) {
                detectionStatusEl.textContent = "Bağlantı hatası";
            }
            return { ok: false, reason: "request_error", error };
        } finally {
            inFlight = false;
        }
    }

    startBtn.addEventListener("click", async () => {
        alertBox(byId("cameraErrorAlert"), "");
        startBtn.disabled = true;
        try {
            await window.CameraService.start(video);
            byId("cameraPermissionStatus").textContent = "Verildi";
            setCameraUI(true);
        } catch (error) {
            byId("cameraPermissionStatus").textContent = "Kamera açılamadı";
            alertBox(byId("cameraErrorAlert"), error.message);
            setCameraUI(false);
        }
    });

    stopBtn.addEventListener("click", () => {
        window.CameraService.stop();
        setCameraUI(false);
    });

    clearBtn.addEventListener("click", clearResult);

    speakBtn.addEventListener("click", () => {
        speakText(wordEl.textContent);
    });

    window.addEventListener("pagehide", () => window.CameraService.stop());
    window.addEventListener("beforeunload", () => window.CameraService.stop());

    // MediaPipe Web / backend tahmin hattının bağlanacağı ortak arayüz
    window.RecognitionUI = {
        applyPrediction,
        predictSequence,
        clearResult,
        isModelReady: () => modelReady,
        getLastLatencyMs: () => lastLatencyMs
    };

    try {
        const { data, message } = await window.ApiClient.get("/api/model/status");
        setModelState(Boolean(data?.ready), message);
    } catch (error) {
        modelReady = false;
        if (modelStatusEl) {
            modelStatusEl.textContent = "Bağlantı yok";
        }
    }
});
