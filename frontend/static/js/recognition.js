/* İşaretSes Canlı Tanıma Modülü
   Model hazır olmadan tahmin gösterilmez. Kamera görüntüsü sunucuya gönderilmez. */
document.addEventListener("DOMContentLoaded", async () => {
    const { show, alertBox } = window.Dom;
    const byId = (id) => document.getElementById(id);
    const video = byId("cameraVideo");
    const startBtn = byId("startCameraBtn");
    const stopBtn = byId("stopCameraBtn");
    const speakBtn = byId("speakResultBtn");
    const word = byId("predictedWord");

    function setCamera(active) {
        startBtn.disabled = active;
        stopBtn.disabled = !active;
        show(byId("cameraPlaceholder"), !active);
        byId("detectionStatus").textContent = active ? "Kamera açık" : "Hazır";
    }

    startBtn.addEventListener("click", async () => {
        alertBox(byId("cameraErrorAlert"), "");
        startBtn.disabled = true;
        try {
            await window.CameraService.start(video);
            byId("cameraPermissionStatus").textContent = "Verildi";
            setCamera(true);
        } catch (error) {
            byId("cameraPermissionStatus").textContent = "Kamera açılamadı";
            alertBox(byId("cameraErrorAlert"), error.message);
            setCamera(false);
        }
    });

    stopBtn.addEventListener("click", () => {
        window.CameraService.stop();
        setCamera(false);
    });

    byId("clearResultBtn").addEventListener("click", () => {
        word.textContent = "—";
        byId("confidenceScore").textContent = "—";
        speakBtn.disabled = true;
    });

    speakBtn.addEventListener("click", () => {
        window.SpeechService.speak(word.textContent, {
            onFallback: () => show(byId("speechFallbackNote"), true)
        });
    });

    window.addEventListener("pagehide", () => window.CameraService.stop());

    try {
        const { data, message } = await window.ApiClient.get("/api/model/status");
        byId("modelConnectionStatus").textContent = data.ready ? "Hazır" : "Hazır değil";
        if (message) byId("demoDataBadge").textContent = message;
        show(byId("demoDataBadge"), !data.ready);
    } catch (error) {
        byId("modelConnectionStatus").textContent = "Bağlantı yok";
    }
});
