/*
 * İşaretSes — Kamera Kontrol Modülü (camera.js)
 * MediaDevices getUserMedia API ile yalnızca görüntü (audio: false) akışını yönetir.
 * Kamera kapatıldığında veya sayfadan ayrılındığında bütün medya akışları durdurulur.
 * Normal kullanımda ham kamera görüntüleri kaydedilmez ve sunucuya gönderilmez.
 */

(function () {
    "use strict";

    let activeStream = null;
    let isStarting = false;
    const stateListeners = new Set();

    function getElements() {
        return {
            video: document.getElementById("cameraVideo"),
            canvas: document.getElementById("landmarkCanvas"),
            placeholder: document.getElementById("cameraPlaceholder"),
            permissionStatus: document.getElementById("cameraPermissionStatus"),
            errorAlert: document.getElementById("cameraErrorAlert")
        };
    }

    function isSupported() {
        return Boolean(
            navigator.mediaDevices && typeof navigator.mediaDevices.getUserMedia === "function"
        );
    }

    function isSecureForCamera() {
        if (window.isSecureContext) {
            return true;
        }
        const host = window.location.hostname;
        return host === "localhost" || host === "127.0.0.1";
    }

    function setPermissionText(text) {
        const { permissionStatus } = getElements();
        if (permissionStatus) {
            permissionStatus.textContent = text;
        }
    }

    function showError(message) {
        const { errorAlert } = getElements();
        if (!errorAlert) {
            return;
        }
        errorAlert.textContent = message;
        errorAlert.classList.remove("d-none");
    }

    function clearError() {
        const { errorAlert } = getElements();
        if (!errorAlert) {
            return;
        }
        errorAlert.textContent = "";
        errorAlert.classList.add("d-none");
    }

    function notifyState(active, extra = {}) {
        const state = {
            active,
            starting: isStarting,
            ...extra
        };
        stateListeners.forEach((listener) => {
            try {
                listener(state);
            } catch (err) {
                console.warn("[camera] Durum dinleyicisi hatası:", err);
            }
        });
    }

    function syncCanvasSize() {
        const { video, canvas } = getElements();
        if (!video || !canvas) {
            return;
        }
        if (video.videoWidth > 0 && video.videoHeight > 0) {
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
        }
    }

    function clearCanvas() {
        const { canvas } = getElements();
        if (!canvas) {
            return;
        }
        const ctx = canvas.getContext("2d");
        if (ctx) {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
        }
    }

    function mapCameraError(err) {
        const name = err && err.name ? err.name : "";
        switch (name) {
            case "NotAllowedError":
            case "PermissionDeniedError":
                setPermissionText("Reddedildi");
                return "Kamera izni reddedildi. Tarayıcı adres çubuğundaki izin ayarından kamera erişimini açıp tekrar deneyin.";
            case "NotFoundError":
            case "DevicesNotFoundError":
                setPermissionText("Kamera bulunamadı");
                return "Cihazınızda kullanılabilir bir kamera bulunamadı. Bağlantıyı kontrol edip tekrar deneyin.";
            case "NotReadableError":
            case "TrackStartError":
                setPermissionText("Kullanımda");
                return "Kamera başka bir uygulama tarafından kullanılıyor veya başlatılamıyor. Diğer uygulamaları kapatıp tekrar deneyin.";
            case "OverconstrainedError":
                setPermissionText("Uyumsuz ayar");
                return "İstenen kamera çözünürlüğü cihazınızla uyumlu değil. Lütfen tekrar deneyin.";
            case "SecurityError":
                setPermissionText("Güvenli bağlam gerekli");
                return "Kamera erişimi yalnızca localhost veya HTTPS bağlantısı üzerinden çalışır.";
            default:
                setPermissionText("Hata");
                return "Kamera başlatılırken beklenmeyen bir hata oluştu. Lütfen izinleri kontrol edip tekrar deneyin.";
        }
    }

    function stopTracks(stream) {
        if (!stream) {
            return;
        }
        stream.getTracks().forEach((track) => {
            try {
                track.stop();
            } catch (err) {
                console.warn("[camera] Track durdurma hatası:", err);
            }
        });
    }

    function stop(options = {}) {
        const { silent = false } = options;
        const { video, placeholder } = getElements();

        stopTracks(activeStream);
        activeStream = null;
        isStarting = false;

        if (video) {
            video.srcObject = null;
            video.pause();
        }
        clearCanvas();
        if (placeholder) {
            placeholder.classList.remove("d-none");
        }
        if (!silent) {
            setPermissionText("Bekleniyor");
        }
        notifyState(false, { reason: "stopped" });
    }

    async function start() {
        if (activeStream) {
            return { ok: true, stream: activeStream };
        }
        if (isStarting) {
            return { ok: false, reason: "starting" };
        }

        clearError();

        if (!isSecureForCamera()) {
            const msg = "Kamera erişimi için sayfayı localhost veya HTTPS üzerinden açmalısınız.";
            setPermissionText("Güvenli bağlam gerekli");
            showError(msg);
            notifyState(false, { reason: "insecure" });
            return { ok: false, reason: "insecure" };
        }

        if (!isSupported()) {
            const msg = "Tarayıcınız kamera erişimini (getUserMedia) desteklemiyor. Güncel Chrome veya Edge kullanın.";
            setPermissionText("Desteklenmiyor");
            showError(msg);
            notifyState(false, { reason: "unsupported" });
            return { ok: false, reason: "unsupported" };
        }

        const { video, placeholder } = getElements();
        if (!video) {
            return { ok: false, reason: "missing_video" };
        }

        isStarting = true;
        setPermissionText("İzin isteniyor...");
        notifyState(false, { reason: "starting" });

        try {
            const stream = await navigator.mediaDevices.getUserMedia({
                video: {
                    facingMode: "user",
                    width: { ideal: 1280 },
                    height: { ideal: 720 }
                },
                audio: false
            });

            // İzin beklenirken Durdur'a basıldıysa veya sayfadan çıkıldıysa akışı hemen kapat
            if (!isStarting) {
                stopTracks(stream);
                return { ok: false, reason: "cancelled" };
            }

            activeStream = stream;
            isStarting = false;

            video.srcObject = stream;
            video.addEventListener("loadedmetadata", syncCanvasSize, { once: true });
            await video.play().catch(() => {
                // Bazı tarayıcılar oynatmayı kullanıcı etkileşiminden bağımsız reddedebilir
            });

            if (placeholder) {
                placeholder.classList.add("d-none");
            }
            setPermissionText("İzin verildi");
            notifyState(true, { reason: "started" });
            return { ok: true, stream };
        } catch (err) {
            isStarting = false;
            const message = mapCameraError(err);
            showError(message);
            notifyState(false, { reason: "error", error: err });
            return { ok: false, reason: "error", error: err };
        }
    }

    function onStateChange(listener) {
        if (typeof listener !== "function") {
            return () => {};
        }
        stateListeners.add(listener);
        listener({ active: Boolean(activeStream), starting: isStarting });
        return () => stateListeners.delete(listener);
    }

    // Sayfadan ayrılırken kamerayı mutlaka kapat
    window.addEventListener("beforeunload", () => stop({ silent: true }));
    window.addEventListener("pagehide", () => stop({ silent: true }));

    window.IsaretSes = {
        ...(window.IsaretSes || {}),
        camera: {
            isSupported,
            isActive: () => Boolean(activeStream),
            getStream: () => activeStream,
            getVideoElement: () => getElements().video,
            getCanvasElement: () => getElements().canvas,
            start,
            stop,
            clearError,
            onStateChange
        }
    };
})();
