/* The browser owns installation and any permission prompt. */
(() => {
    const install = document.getElementById("pwaInstall");
    const status = document.getElementById("pwaInstallStatus");
    let deferredPrompt = null;
    window.addEventListener("beforeinstallprompt", event => {
        event.preventDefault();
        deferredPrompt = event;
        if (install) install.hidden = false;
    });
    install?.addEventListener("click", async () => {
        if (!deferredPrompt) return;
        const prompt = deferredPrompt;
        deferredPrompt = null;
        install.hidden = true;
        try {
            await prompt.prompt();
            const choice = await prompt.userChoice;
            if (status) status.textContent = choice.outcome === "accepted"
                ? "Yükleme onaylandı." : "Yükleme yapılmadı.";
        } catch {
            if (status) status.textContent = "Tarayıcının uygulama yükleme menüsünü kullanabilirsiniz.";
        }
    });
    window.addEventListener("appinstalled", () => {
        deferredPrompt = null;
        if (install) install.hidden = true;
        if (status) status.textContent = "İşaretSes uygulaması yüklendi.";
    });
    if ("serviceWorker" in navigator && window.isSecureContext) {
        navigator.serviceWorker.register("/sw.js", {scope: "/"}).catch(() => {
            // The full online site remains available even if installation fails.
        });
    }
})();
