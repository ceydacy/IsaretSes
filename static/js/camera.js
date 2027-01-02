/* İşaretSes Kamera Yönetimi Modülü (getUserMedia) */
const CameraService = (() => {
    let stream = null;
    let activeVideo = null;

    function isSupported() {
        return (
            typeof navigator !== "undefined" &&
            Boolean(navigator.mediaDevices) &&
            typeof navigator.mediaDevices.getUserMedia === "function"
        );
    }

    function mapErrorMessage(error) {
        if (!error) return "Kamera başlatılamadı.";
        if (error.name === "NotAllowedError" || error.name === "PermissionDeniedError") {
            return "Kamera izni reddedildi. Tarayıcı ayarlarından izin verin.";
        }
        if (error.name === "NotFoundError" || error.name === "DevicesNotFoundError") {
            return "Bağlı bir kamera bulunamadı.";
        }
        if (error.name === "NotReadableError" || error.name === "TrackStartError") {
            return "Kamera başka bir uygulama tarafından kullanılıyor olabilir.";
        }
        return "Kamera akışı başlatılırken bir hata oluştu.";
    }

    async function start(videoEl, { facingMode = "user" } = {}) {
        if (!videoEl) {
            throw new Error("Video elementi bulunamadı.");
        }
        if (!isSupported()) {
            throw new Error("Bu tarayıcı kamera erişimini desteklemiyor.");
        }

        stop();

        const constraints = {
            video: {
                facingMode,
                width: { ideal: 640 },
                height: { ideal: 480 }
            },
            audio: false
        };

        try {
            stream = await navigator.mediaDevices.getUserMedia(constraints);
            activeVideo = videoEl;
            videoEl.srcObject = stream;
            videoEl.muted = true;
            await videoEl.play();
            return stream;
        } catch (error) {
            stop();
            throw new Error(mapErrorMessage(error));
        }
    }

    function stop() {
        if (stream) {
            stream.getTracks().forEach((track) => track.stop());
            stream = null;
        }
        if (activeVideo) {
            activeVideo.srcObject = null;
            activeVideo = null;
        }
    }

    function isActive() {
        return Boolean(stream && stream.getTracks().some((t) => t.readyState === "live"));
    }

    return { isSupported, start, stop, isActive };
})();

window.CameraService = CameraService;