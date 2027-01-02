/* Ana ekrana ekleme ve çevrimdışı kullanım. Yükleme kararı kullanıcınındır. */
(() => {
    const button = document.getElementById("pwaInstall");
    const hint = document.getElementById("pwaInstallHint");
    let prompt = null;
    window.addEventListener("beforeinstallprompt", (event) => {
        event.preventDefault();
        prompt = event;
        button.hidden = false;
    });
    button.addEventListener("click", () => {
        button.hidden = true;
        prompt?.prompt();
        prompt = null;
    });
    window.addEventListener("appinstalled", () => { button.hidden = true; });
    // iPhone/iPad yükleme düğmesi sunmaz; yolunu yazıyla gösteririz.
    hint.hidden = navigator.standalone !== false;
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
})();
