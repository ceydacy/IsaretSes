/*
 * İşaretSes — Canlı İşaret Tanıma Ekranı Kontrolcüsü (recognition.js)
 * camera.js ve speech.js modüllerini birleştirir.
 * Model henüz entegre edilmediği için tahminler açıkça DEMO verisidir.
 * Gerçek model entegrasyonu Faz 4'te api.js üzerinden bağlanacaktır.
 */

(function () {
    "use strict";

    // Güven eşiği (bu değerin altındaki sonuçlar "belirsiz/tanınmayan hareket" olarak uyarılır)
    const CONFIDENCE_THRESHOLD = 0.65;

    // Faz 2 testleri için açıkça etiketlenmiş temsili (demo) tahmin verileri
    const DEMO_PREDICTIONS = [
        { label: "Merhaba", confidence: 0.92, status: "recognized", source: "demo" },
        { label: "Teşekkür Ederim", confidence: 0.89, status: "recognized", source: "demo" },
        { label: "Yardım", confidence: 0.85, status: "recognized", source: "demo" },
        { label: "Su", confidence: 0.81, status: "recognized", source: "demo" },
        { label: null, confidence: 0.41, status: "uncertain", source: "demo" },
        { label: "Görüşürüz", confidence: 0.87, status: "recognized", source: "demo" }
    ];

    let demoIndex = 0;
    let lastRecognizedWord = "";

    function getElements() {
        return {
            startBtn: document.getElementById("startCameraBtn"),
            stopBtn: document.getElementById("stopCameraBtn"),
            demoPredictBtn: document.getElementById("demoPredictBtn"),
            clearBtn: document.getElementById("clearResultBtn"),
            speakBtn: document.getElementById("speakResultBtn"),
            autoSpeakSwitch: document.getElementById("autoSpeakSwitch"),
            detectionStatus: document.getElementById("detectionStatus"),
            modelStatus: document.getElementById("modelConnectionStatus"),
            predictedWord: document.getElementById("predictedWord"),
            confidenceScore: document.getElementById("confidenceScore"),
            uncertainAlert: document.getElementById("uncertainGestureAlert"),
            demoBadge: document.getElementById("demoDataBadge")
        };
    }

    function formatConfidence(value) {
        if (typeof value !== "number" || Number.isNaN(value)) {
            return "—";
        }
        return `%${Math.round(value * 100)}`;
    }

    function setDetectionStatus(text) {
        const { detectionStatus } = getElements();
        if (detectionStatus) {
            detectionStatus.textContent = text;
        }
    }

    function showUncertainAlert(show) {
        const { uncertainAlert } = getElements();
        if (!uncertainAlert) {
            return;
        }
        uncertainAlert.classList.toggle("d-none", !show);
    }

    function clearResult() {
        const { predictedWord, confidenceScore, speakBtn } = getElements();
        lastRecognizedWord = "";

        if (predictedWord) {
            predictedWord.textContent = "—";
        }
        if (confidenceScore) {
            confidenceScore.textContent = "—";
        }
        if (speakBtn) {
            speakBtn.disabled = true;
        }
        showUncertainAlert(false);
        window.IsaretSes?.speech?.stop?.();

        const isCameraActive = window.IsaretSes?.camera?.isActive?.();
        setDetectionStatus(isCameraActive ? "Kamera açık (Demo modu)" : "Hazır");
    }

    function renderPrediction(prediction) {
        const { predictedWord, confidenceScore, speakBtn, autoSpeakSwitch, demoBadge, modelStatus } = getElements();
        const isDemo = !prediction || prediction.source !== "live";

        if (demoBadge) {
            demoBadge.classList.toggle("d-none", !isDemo);
        }
        if (modelStatus) {
            modelStatus.textContent = isDemo ? "Demo Modu (Model bağlı değil)" : "Bağlı";
        }

        const confidence = typeof prediction?.confidence === "number" ? prediction.confidence : null;
        const label = prediction?.label ? String(prediction.label).trim() : "";
        const isRecognized =
            prediction?.status === "recognized" &&
            label.length > 0 &&
            (confidence === null || confidence >= CONFIDENCE_THRESHOLD);

        if (!isRecognized) {
            if (predictedWord) {
                predictedWord.textContent = "Algılanamadı";
            }
            if (confidenceScore) {
                confidenceScore.textContent = formatConfidence(confidence);
            }
            if (speakBtn) {
                speakBtn.disabled = true;
            }
            showUncertainAlert(true);
            setDetectionStatus(isDemo ? "Belirsiz hareket (DEMO)" : "Belirsiz hareket");
            return;
        }

        showUncertainAlert(false);
        if (predictedWord) {
            predictedWord.textContent = label;
        }
        if (confidenceScore) {
            confidenceScore.textContent = formatConfidence(confidence);
        }
        if (speakBtn) {
            speakBtn.disabled = false;
        }
        setDetectionStatus(isDemo ? "Demo tahmin gösterildi" : "Kelime tanındı");

        // Aynı kelimenin art arda otomatik seslendirilmesini önle
        const shouldAutoSpeak = Boolean(autoSpeakSwitch && autoSpeakSwitch.checked);
        if (shouldAutoSpeak && label !== lastRecognizedWord) {
            window.IsaretSes?.speech?.speak?.(label);
        }
        lastRecognizedWord = label;
    }

    function runDemoPrediction() {
        const sample = DEMO_PREDICTIONS[demoIndex % DEMO_PREDICTIONS.length];
        demoIndex += 1;
        renderPrediction(sample);
        window.IsaretSes?.showToast?.(
            "Bu sonuç test amaçlı DEMO verisidir; gerçek model henüz bağlı değildir.",
            "info",
            2800
        );
    }

    function handleSpeakClick() {
        const { predictedWord } = getElements();
        const word = predictedWord ? predictedWord.textContent.trim() : "";
        if (!word || word === "—" || word === "Algılanamadı") {
            return;
        }
        const result = window.IsaretSes?.speech?.speak?.(word);
        if (result && result.ok && !result.usedTurkishVoice) {
            window.IsaretSes?.showToast?.(
                "Türkçe ses paketi bulunamadı; tarayıcının varsayılan sesi denendi.",
                "warning"
            );
        }
    }

    function syncButtons(cameraState) {
        const { startBtn, stopBtn } = getElements();
        const isActive = Boolean(cameraState && cameraState.active);
        const isStarting = Boolean(cameraState && cameraState.starting);

        if (startBtn) {
            window.IsaretSes?.setLoading?.(startBtn, isStarting, "Açılıyor...");
            if (!isStarting) {
                startBtn.disabled = isActive;
            }
        }
        if (stopBtn) {
            stopBtn.disabled = !isActive && !isStarting;
        }

        if (isStarting) {
            setDetectionStatus("Kamera başlatılıyor...");
        } else if (isActive) {
            setDetectionStatus("Kamera açık (Demo modu)");
        } else {
            setDetectionStatus("Hazır");
        }
    }

    function init() {
        const { startBtn, stopBtn, demoPredictBtn, clearBtn, speakBtn, modelStatus } = getElements();
        // Yalnızca canlı tanıma sayfasında çalış
        if (!startBtn || !stopBtn) {
            return;
        }

        if (modelStatus) {
            modelStatus.textContent = "Demo Modu (Model bağlı değil)";
        }

        const camera = window.IsaretSes?.camera;
        if (camera) {
            camera.onStateChange(syncButtons);

            startBtn.addEventListener("click", async () => {
                const res = await camera.start();
                if (res.ok) {
                    window.IsaretSes?.showToast?.("Kamera başlatıldı. Görüntüler kaydedilmez.", "success");
                }
            });

            stopBtn.addEventListener("click", () => {
                camera.stop();
                window.IsaretSes?.showToast?.("Kamera durduruldu ve medya akışı kapatıldı.", "info");
            });
        }

        if (demoPredictBtn) {
            demoPredictBtn.addEventListener("click", runDemoPrediction);
        }
        if (clearBtn) {
            clearBtn.addEventListener("click", clearResult);
        }
        if (speakBtn) {
            speakBtn.addEventListener("click", handleSpeakClick);
        }
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }

    // Faz 4'te gerçek model yanıtını doğrudan ekrana basmak için dışa açık fonksiyon
    window.IsaretSes = {
        ...(window.IsaretSes || {}),
        recognition: {
            renderPrediction,
            clearResult,
            runDemoPrediction
        }
    };
})();
