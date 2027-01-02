/* Derleme sırasında doldurulur: sürüm değişince eski dosyalar silinir. */
const VERSION = "d13037645a30";
const FILES = ["./","dictionary.html","education.html","icons/icon-180.png","icons/icon-192.png","icons/icon-512.png","icons/icon-maskable-512.png","index.html","manifest.webmanifest","model/model.bin","model/model.json","quiz.html","recognition.html","static/css/accessibility.css","static/css/responsive.css","static/css/style.css","static/icons/favicon.svg","static/js/api.js","static/js/camera.js","static/js/data.js","static/js/dictionary.js","static/js/dom.js","static/js/education.js","static/js/landmarks.js","static/js/model.js","static/js/pwa.js","static/js/quiz.js","static/js/recognition.js","static/js/sentence.js","static/js/speech.js"];
const APP = `isaretses-app-${VERSION}`;
// MediaPipe ve Bootstrap adresleri sürüm içerir; içerikleri değişmez.
const CDN = "isaretses-cdn-v1";
const STYLES = [
    "bootstrap@5.3.3/dist/css/bootstrap.min.css",
    "bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js",
    "bootstrap-icons@1.11.3/font/bootstrap-icons.min.css"
].map((file) => `https://cdn.jsdelivr.net/npm/${file}`);

self.addEventListener("install", (event) => {
    event.waitUntil(caches.open(APP)
        .then((cache) => cache.addAll(FILES.map((file) => new Request(file, { cache: "reload" }))))
        // Görünüm dosyaları alınamazsa kurulum yine tamamlanır.
        .then(() => Promise.allSettled(STYLES.map((url) => fromCdn(new Request(url, { mode: "cors" })))))
        .then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
    event.waitUntil(caches.keys()
        .then((keys) => Promise.all(keys
            .filter((key) => key.startsWith("isaretses-") && key !== APP && key !== CDN)
            .map((key) => caches.delete(key))))
        .then(() => self.clients.claim()));
});

async function fromCdn(request) {
    const cache = await caches.open(CDN);
    const saved = await cache.match(request.url);
    if (saved) return saved;
    const response = await fetch(request);
    if (response.status === 200 && response.type === "cors") {
        // Yer kalmadıysa sayfa yine çalışır, yalnızca saklanmaz.
        cache.put(request.url, response.clone()).catch(() => {});
    }
    return response;
}

self.addEventListener("fetch", (event) => {
    const { request } = event;
    const url = new URL(request.url);
    if (request.method !== "GET") return;
    if (url.origin === "https://cdn.jsdelivr.net") {
        event.respondWith(fromCdn(request));
    } else if (url.origin === self.location.origin) {
        event.respondWith(caches.open(APP)
            .then((cache) => cache.match(request, { ignoreSearch: true }))
            .then((saved) => saved || fetch(request)));
    }
});
