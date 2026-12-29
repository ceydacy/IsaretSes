/* Cache only a neutral offline notice. Never cache HTML with CSRF/session data,
   API responses, camera input, predictions, external assets or model files. */
const CACHE = "isaretses-pwa-offline-v1";
const OFFLINE = "/static/pwa/offline.html";

self.addEventListener("install", event => {
    event.waitUntil((async () => {
        const response = await fetch(OFFLINE, {cache: "no-store", credentials: "same-origin"});
        if (!response.ok || response.redirected) throw new Error("Offline page unavailable");
        const cache = await caches.open(CACHE);
        await cache.put(OFFLINE, response);
        await self.skipWaiting();
    })());
});

self.addEventListener("activate", event => {
    event.waitUntil((async () => {
        for (const key of await caches.keys()) {
            if (key.startsWith("isaretses-pwa-offline-") && key !== CACHE) {
                await caches.delete(key);
            }
        }
        await self.clients.claim();
    })());
});

self.addEventListener("fetch", event => {
    const request = event.request;
    if (request.method !== "GET" || request.mode !== "navigate") return;
    const url = new URL(request.url);
    if (url.origin !== self.location.origin || url.pathname === "/api" || url.pathname.startsWith("/api/")) return;
    // An HTTP error (including 401/403) must be returned as-is, not hidden.
    event.respondWith(fetch(request).catch(async () => {
        const cache = await caches.open(CACHE);
        const offline = await cache.match(OFFLINE);
        return offline || new Response("İşaretSes sunucusuna ulaşılamıyor.", {
            status: 503, headers: {"Content-Type": "text/plain; charset=utf-8", "Cache-Control": "no-store"}
        });
    }));
});
