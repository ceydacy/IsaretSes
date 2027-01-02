/* Real isolated sign recognition, using the same landmark order as training. */
document.addEventListener("DOMContentLoaded", () => {
    const {show, alertBox} = window.Dom;
    const $ = id => document.getElementById(id);
    const video = $("cameraVideo"), canvas = $("landmarkCanvas");
    const flipPreview = $("flipPreviewSwitch");
    // CSS affects only visible elements, never the separate raw detector input.
    if (flipPreview) {
        const syncPreview = () => {
            video.classList.toggle("is-preview-flipped", flipPreview.checked);
            canvas.classList.toggle("is-preview-flipped", flipPreview.checked);
        };
        flipPreview.checked = true;
        flipPreview.addEventListener("change", syncPreview);
        syncPreview();
    }
    const start = $("startCameraBtn"), stop = $("stopCameraBtn"), button = $("captureBtn");
    const practiceBanner = $("practiceModeBanner");
    const practiceTargetEl = $("practiceTargetWord");
    const practiceSuccessEl = $("practiceSuccessBanner");
    const params = typeof window.location !== "undefined" ? new URLSearchParams(window.location.search || "") : null;
    const practiceTarget = params ? (params.get("word") || "").trim() : "";
    if (practiceTarget && practiceBanner && practiceTargetEl) {
        practiceTargetEl.textContent = practiceTarget;
        show(practiceBanner, true);
    }
    const normalizeWord = (w) => String(w || "").trim().toLocaleLowerCase("tr-TR");
    // The model label can differ from the dictionary word (Teşekkürler -> Teşekkür).
    const practiceWords = [practiceTarget, practiceTargetEl?.dataset?.modelLabel].map(normalizeWord).filter(Boolean);
    const capture = new window.LandmarkService.CaptureBuffer();
    // Only static MediaPipe resources are downloaded. Frames are processed in the browser.
    const cdn = "https://cdn.jsdelivr.net/npm/@mediapipe/holistic@0.5.1675471629/";
    let modelReady = false, session = null, starting = false, closing = false;
    let revision = 0, pending = false, timer = null, accepted = null;
    let scriptPromise = null, progress = "";
    // Large MediaPipe files and their uncompressed sizes (bytes) for the progress display.
    const assets = {"holistic_solution_packed_assets.data": 16877755, "pose_landmark_heavy.tflite": 27709200};
    const READY = "Hazır — “İşareti Başlat” düğmesine basıp işareti yapın";
    const TOO_CLOSE = "Kameraya çok yakınsınız. Beliniz ve aşağıdaki elleriniz görünene kadar geriye çekilin.";
    let raisedAt = 0, tooClose = false;
    const status = message => { $("detectionStatus").textContent = message; };
    const warn = message => alertBox($("uncertainGestureAlert"), message, "warning");
    const fail = message => alertBox($("cameraErrorAlert"), message);
    const frames = () => { $("frameCount").textContent = capture.started ? capture.keypoints.length : 0; };
    const clearTimer = () => { if (timer) clearTimeout(timer); timer = null; };
    function update() {
        start.disabled = Boolean(session || starting || closing);
        stop.disabled = !session;
        button.disabled = !modelReady || !session?.ready || pending;
        button.textContent = capture.active ? "İşareti Bitir" :
            starting || (session && !session.ready) ? "Hazırlanıyor…" + progress : "İşareti Başlat";
        show($("cameraPlaceholder"), !session);
    }
    function cancelCapture() {
        revision++;
        pending = false;
        clearTimer();
        capture.reset();
        frames();
        update();
    }
    function clearResult() {
        accepted = null;
        $("predictedWord").textContent = "—";
        $("confidenceScore").textContent = "—";
        $("predictionTime").textContent = "—";
        $("speakResultBtn").disabled = true;
        warn("");
        if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    }
    function speak() {
        if (!accepted) return;
        if (!window.SpeechService.pickTurkishVoice()) {
            show($("speechFallbackNote"), true);
            return;
        }
        show($("speechFallbackNote"), false);
        window.SpeechService.speak(accepted, {onFallback: () => show($("speechFallbackNote"), true)});
    }
    // Fill the browser cache first, so a slow connection does not use up the
    // time limit of the first camera frame. Only a stalled download is an error.
    async function downloadAssets() {
        const total = Object.values(assets).reduce((a, b) => a + b, 0);
        let loaded = 0;
        await Promise.all(Object.keys(assets).map(async name => {
            const abort = new AbortController();
            let stalled = setTimeout(() => abort.abort(), 30000);
            try {
                const response = await fetch(cdn + name, {signal: abort.signal});
                if (!response.ok) throw new Error("HTTP " + response.status);
                const reader = response.body.getReader();
                for (;;) {
                    const {done, value} = await reader.read();
                    if (done) break;
                    clearTimeout(stalled);
                    stalled = setTimeout(() => abort.abort(), 30000);
                    loaded += value.length;
                    progress = " %" + Math.min(99, Math.floor(loaded / total * 100));
                    status("Algılama dosyaları indiriliyor" + progress + " (yalnızca ilk açılışta uzun sürer)");
                    update();
                }
            } catch (_) {
                throw new Error("Algılama dosyaları indirilemedi. İnternet bağlantınızı kontrol edip tekrar deneyin.");
            } finally {
                clearTimeout(stalled);
            }
        })).finally(() => { progress = ""; });
    }
    function loadHolistic() {
        if (window.Holistic) return Promise.resolve();
        if (!scriptPromise) scriptPromise = downloadAssets().then(() => new Promise((resolve, reject) => {
            const script = document.createElement("script");
            script.src = cdn + "holistic.js";
            script.integrity = "sha384-uPgv3xhUPhBy7PuniMrm0xGTB8Wme5XMJWg98sFaqvxMAbPeOSa2De2R46nuG8Sw";
            script.crossOrigin = "anonymous";
            const timeout = setTimeout(() => {
                script.remove();
                reject(new Error("MediaPipe indirme zaman aşımı."));
            }, 30000);
            script.onload = () => {
                clearTimeout(timeout);
                window.Holistic ? resolve() : reject(new Error("MediaPipe yüklenemedi."));
            };
            script.onerror = () => { clearTimeout(timeout); script.remove(); reject(new Error("MediaPipe indirilemedi.")); };
            document.head.append(script);
        })).catch(error => { scriptPromise = null; throw error; });
        return scriptPromise;
    }
    // The server explains every uncertain result; tell the user what to change.
    function explain(data) {
        if (data.reason === "low_confidence") {
            return "Belirsiz: hareket görüldü ama model emin olamadı (güven %" +
                Math.round(data.confidence * 100) + ", gereken %" + Math.round(data.threshold * 100) +
                "). " + (tooClose ? TOO_CLOSE : "İşareti daha net ve tek seferde yapın.");
        }
        if (data.reason === "insufficient_frames") return "Belirsiz: işaret çok kısa sürdü. Biraz daha yavaş yapın.";
        return "Belirsiz: karelerin yalnızca %" + Math.round((data.tracked_ratio || 0) * 100) +
            " kadarında iki omuz ve el birlikte görüldü. Geriye çekilin, ışığı artırın, elinizi kadrajda tutun.";
    }
    function draw(frame, heightRatio) {
        if (!video.videoWidth) return;
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        const ctx = canvas.getContext("2d");
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        frame.keypoints.forEach(([x, y], i) => {
            if (frame.confidences[i] < 0.5) return;
            ctx.fillStyle = i < 33 ? "#62d4f0" : "#f9d45c";
            ctx.beginPath();
            ctx.arc(x * canvas.width, y / heightRatio * canvas.height, 3, 0, Math.PI * 2);
            ctx.fill();
        });
    }
    // Shutdown must not hold the UI hostage to a stalled MediaPipe/WASM promise.
    // This does not cancel a Promise; late callbacks are ignored by session identity.
    function within(promise, maxMs, signal) {
        let timeout, abort;
        return Promise.race([
            Promise.resolve(promise),
            new Promise((_, reject) => {
                abort = () => reject(new Error("Kamera durduruldu."));
                timeout = setTimeout(() => reject(new Error("MediaPipe zaman aşımı.")), maxMs);
                if (signal?.aborted) abort();
                else signal?.addEventListener("abort", abort, {once: true});
            })
        ]).finally(() => {
            clearTimeout(timeout);
            signal?.removeEventListener("abort", abort);
        });
    }
    async function releaseDetector(detector, inflight) {
        if (!detector) return;
        try { await within(inflight, 1000); } catch (_) {}
        try { await within(Promise.resolve().then(() => detector.close()), 1500); } catch (_) {}
    }
    async function endSession(message = "Kamera kapalı") {
        const old = session;
        if (!old && closing) return;
        session = null; // Invalidate pending results before touching the camera.
        closing = Boolean(old);
        try {
            if (old?.raf) cancelAnimationFrame(old.raf);
            old?.abort.abort();
            window.CameraService.stop(); // Release the camera immediately, even if inference stalls.
            cancelCapture();
            clearResult();
            canvas.getContext("2d")?.clearRect(0, 0, canvas.width, canvas.height);
            status(old ? message + " — kaynaklar serbest bırakılıyor…" : message);
            update();
            if (old) await releaseDetector(old.detector, old.inflight);
        } finally {
            // Clear the transient input snapshot; never persist camera frames.
            if (old?.input) { old.input.width = 0; old.input.height = 0; }
            closing = false;
            status(message);
            update();
        }
    }
    async function tick(current, timestamp) {
        if (session !== current) return;
        if (!window.CameraService.isActive()) { await endSession("Kamera bağlantısı kesildi"); return; }
        // Sequential sends; do not process the same video frame twice.
        if (video.readyState >= 2 && timestamp - current.last >= 30 && video.currentTime !== current.videoTime) {
            current.last = timestamp;
            current.videoTime = video.currentTime;
            try {
                if (!video.videoWidth || !video.videoHeight) throw new Error("Kamera boyutu geçersiz.");
                // Give MediaPipe a stable in-memory copy; stop() can detach the video
                // while the current frame finishes without invalidating its input.
                if (current.input.width !== video.videoWidth) current.input.width = video.videoWidth;
                if (current.input.height !== video.videoHeight) current.input.height = video.videoHeight;
                current.input.getContext("2d").drawImage(video, 0, 0);
                current.inflight = Promise.resolve(current.detector.send({image: current.input}));
                await within(current.inflight, current.ready ? 10000 : 120000, current.abort.signal);
                current.inflight = null;
            } catch (_) {
                if (session === current) {
                    await endSession("Algılama hatası");
                    fail("MediaPipe çalıştırılamadı. İnternet ve tarayıcı uyumunu kontrol edip tekrar deneyin.");
                }
                return;
            }
        }
        if (session === current) current.raf = requestAnimationFrame(t => tick(current, t));
    }
    start.addEventListener("click", async () => {
        if (starting || session || closing) return;
        starting = true;
        fail("");
        clearResult();
        status("MediaPipe hazırlanıyor");
        update();
        let detector = null;
        const attempt = ++revision;
        try {
            await loadHolistic();
            if (attempt !== revision) return;
            detector = new window.Holistic({locateFile: name => cdn + name});
            detector.setOptions({modelComplexity: 2, smoothLandmarks: true, refineFaceLandmarks: false,
                enableSegmentation: false, minDetectionConfidence: 0.5, minTrackingConfidence: 0.5, selfieMode: false});
            await window.CameraService.start(video);
            if (attempt !== revision) { window.CameraService.stop(); await releaseDetector(detector); return; }
            const input = document.createElement("canvas");
            const current = {detector, input, abort: new AbortController(), ready: false, last: 0, videoTime: -1, inflight: null, raf: null};
            session = current;
            detector.onResults(result => {
                if (session !== current) return;
                if (!current.ready) {
                    current.ready = true;
                    status(READY);
                    update();
                }
                const heightRatio = input.width && input.height ? input.height / input.width : 1;
                const frame = window.LandmarkService.encode(result, heightRatio);
                draw(frame, heightRatio);
                const raised = window.LandmarkService.isRaised(frame);
                tooClose = window.LandmarkService.isTooClose(frame, heightRatio);
                if (!pending) {
                    status(!window.LandmarkService.hasShoulders(frame.confidences) ?
                        "Omuzlarınız görünmüyor — geriye çekilin" :
                        !capture.active ? (tooClose ? TOO_CLOSE : READY) :
                        capture.started ? "İşaret yakalanıyor — bitince ellerinizi indirin" : "İşareti yapın");
                }
                if (capture.active) {
                    if (raised) {
                        if (!capture.started) startTimer();
                        raisedAt = performance.now();
                    } else if (capture.started && performance.now() - raisedAt > 800) {
                        finishCapture();
                        return;
                    }
                    const more = capture.append(frame, performance.now());
                    frames();
                    if (!more) { cancelCapture(); warn("Kare sınırı aşıldı. Daha kısa bir işaret yakalayın."); status("Hazır"); }
                }
            });
            $("cameraPermissionStatus").textContent = "Verildi";
            status("Kamera açık — algılama hazırlanıyor");
            current.raf = requestAnimationFrame(t => tick(current, t));
        } catch (error) {
            window.CameraService.stop();
            await releaseDetector(detector);
            session = null;
            $("cameraPermissionStatus").textContent = "Başlatılamadı";
            status("Hazır");
            fail(error.message);
        } finally {
            starting = false;
            update();
        }
    });
    stop.addEventListener("click", () => endSession());
    $("clearResultBtn").addEventListener("click", () => {
        if (!starting) cancelCapture();
        clearResult();
        if (session?.ready) status("Hazır");
    });
    $("speakResultBtn").addEventListener("click", speak);
    function startTimer() {
        clearTimer();
        timer = setTimeout(() => {
            const seen = capture.started;
            cancelCapture();
            warn(seen ? "8 saniye sınırı aşıldı. Tek bir kısa işaret deneyin." :
                "Eliniz kamerada görünmedi. Elinizi omuzlarınızla birlikte kadraja alın.");
            status("Hazır");
        }, 8000);
    }
    button.addEventListener("click", async () => {
        if (!session?.ready || !modelReady || pending) return;
        if (!capture.active) {
            clearResult();
            capture.start();
            frames();
            status("İşareti yapın");
            if (tooClose) warn(TOO_CLOSE);
            startTimer();
            update();
            return;
        }
        await finishCapture();
    });
    async function finishCapture() {
        clearTimer();
        const payload = capture.finish();
        update();
        if (payload.keypoints.length < 10) {
            warn(payload.keypoints.length ? "İşaret çok kısa sürdü. Biraz daha yavaş yapın." :
                "Eliniz kamerada görünmedi. Elinizi omuzlarınızla birlikte kadraja alın.");
            status("Belirsiz");
            return;
        }
        const requestId = ++revision;
        pending = true;
        update();
        status("Tahmin hesaplanıyor…");
        const began = performance.now();
        try {
            const {data} = await window.ApiClient.post("/api/predict", payload, {timeoutMs: 15000});
            if (requestId !== revision || !session) return;
            $("predictionTime").textContent = Math.round(performance.now() - began) + " ms";
            $("confidenceScore").textContent = Number.isFinite(data.confidence) ?
                "%" + (data.confidence * 100).toFixed(1).replace(".", ",") : "—";
            if (data.status === "accepted" && typeof data.word === "string" && data.word) {
                accepted = data.word;
                $("predictedWord").textContent = accepted;
                window.SentenceBar?.add(accepted);
                $("speakResultBtn").disabled = false;
                status("Tahmin tamamlandı");
                if (practiceTarget && practiceSuccessEl) {
                    const matched = practiceWords.includes(normalizeWord(accepted));
                    if (matched) {
                        alertBox(practiceSuccessEl, `Tebrikler! "${practiceTarget}" işaretini doğru yaptınız.`, "success");
                    } else {
                        alertBox(practiceSuccessEl, "", "success");
                    }
                }
                if ($("autoSpeakSwitch").checked) speak();
            } else {
                warn(explain(data));
                status("Belirsiz");
            }
        } catch (error) {
            if (requestId !== revision) return;
            fail(error.message);
            status("Tahmin başarısız");
        } finally {
            if (requestId === revision) { pending = false; update(); }
        }
    }
    window.addEventListener("pagehide", () => endSession());
    async function modelStatus() {
        try {
            const {data, message} = await window.ApiClient.get("/api/model/status", {timeoutMs: 120000});
            modelReady = Boolean(data.ready);
            const mode = data.execution_mode === "graph" ? "grafik" :
                data.execution_mode === "eager" ? "eager" : "";
            $("modelConnectionStatus").textContent = modelReady ?
                ("Hazır" + (mode ? " (" + mode + ")" : "")) : "Hazır değil";
            $("demoDataBadge").textContent = message;
            show($("demoDataBadge"), !modelReady);
        } catch (_) {
            $("modelConnectionStatus").textContent = "Bağlantı yok";
            $("demoDataBadge").textContent = "Model sunucusu yanıt vermedi.";
        }
        update();
    }
    update();
    modelStatus();
});
