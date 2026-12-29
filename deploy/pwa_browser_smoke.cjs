/* Real browser smoke test with a minimal local HTTP fixture, not the full Flask server.
   Run with Playwright+Chromium installed: node deploy/pwa_browser_smoke.cjs */
const { chromium } = require('playwright');
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const assert = require('node:assert/strict');

const root = path.resolve(__dirname, "../frontend/static");
const served = new Map([
    ["/manifest.webmanifest", ["pwa/manifest.webmanifest", "application/manifest+json"]],
    ["/sw.js", ["pwa/sw.js", "application/javascript"]],
    ["/static/js/pwa.js", ["js/pwa.js", "application/javascript"]],
    ["/static/pwa/offline.html", ["pwa/offline.html", "text/html; charset=utf-8"]],
]);
const fixture = "<!doctype html><html lang='tr'><head><link rel='manifest' href='/manifest.webmanifest'></head><body><main>TEST ROUTE (fixture)</main><button id='pwaInstall' hidden>Yükle</button><script src='/static/js/pwa.js' defer></script></body></html>";
const server = http.createServer((req, res) => {
    const url = new URL(req.url, "http://localhost");
    res.setHeader("Cache-Control", "no-store");
    if (url.pathname === "/denied") {
        res.writeHead(401, {"Content-Type":"text/plain"});
        return res.end("DENIED");
    }
    if (url.pathname === "/api/test") {
        res.writeHead(200, {"Content-Type":"application/json"});
        return res.end('{"value":"private-test-response"}');
    }
    let entry = served.get(url.pathname);
    if (!entry && /^\/static\/pwa\/icon-[\w-]+\.png$/.test(url.pathname)) {
        entry = [url.pathname.slice("/static/".length), "image/png"];
    }
    if (entry) {
        if (url.pathname === "/sw.js") res.setHeader("Service-Worker-Allowed", "/");
        res.setHeader("Content-Type", entry[1]);
        return res.end(fs.readFileSync(path.join(root, entry[0])));
    }
    res.setHeader("Content-Type", "text/html; charset=utf-8");
    res.end(fixture);
});

(async () => {
    await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
    const url = "http://127.0.0.1:" + server.address().port;
    let browser;
    try {
        const executablePath = process.env.CHROMIUM_PATH;
        browser = await chromium.launch({headless:true, ...(executablePath ? {executablePath} : {}), args:["--no-sandbox"]});
        const context = await browser.newContext();
        const page = await context.newPage();
        await page.goto(url);
        await page.evaluate(async () => { await navigator.serviceWorker.ready; });
        await page.reload();
        await page.waitForFunction(() => !!navigator.serviceWorker.controller);
        const manifest = await page.evaluate(async () => (await fetch("/manifest.webmanifest")).json());
        assert.equal(manifest.display, "standalone");
        assert.equal(manifest.icons.length, 3);
        const api = await page.evaluate(async () => (await fetch("/api/test")).json());
        assert.equal(api.value, "private-test-response");
        let cached = await page.evaluate(async () => {
            const c = await caches.open("isaretses-pwa-offline-v1");
            return (await c.keys()).map(r => new URL(r.url).pathname);
        });
        assert.deepEqual(cached, ["/static/pwa/offline.html"]);
        const denied = await page.goto(url + "/denied");
        assert.equal(denied.status(), 401);
        assert.match(await page.textContent("body"), /DENIED/);
        await page.goto(url);
        await context.setOffline(true);
        await page.reload();
        assert.match(await page.textContent("main"), /Sunucu bağlantısı yok/);
        await context.setOffline(false);
        await page.reload();
        assert.match(await page.textContent("main"), /TEST ROUTE/);
        console.log("PASS: manifest, worker activation, static-only cache, API uncached, HTTP 401 preserved, offline notice, online recovery.");
    } finally {
        if (browser) await browser.close();
        server.close();
    }
})().catch(error => {console.error(error);process.exitCode=1;});
