/* Deterministic service-worker event tests; not a real-browser or device test. */
const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const source = fs.readFileSync(path.resolve(__dirname, "../frontend/static/pwa/sw.js"), "utf8");

function fixture() {
    const listeners = {};
    const data = new Map(), deleted = [];
    let reject = false, status = 200;
    const offlineResponse = new Response("offline notice");
    const networkResponse = () => new Response("network result", {status});
    const cache = {put: async (key, value) => data.set(key, value), match: async key => data.get(key)};
    const self = {
        location: {origin: "https://example.invalid"},
        clients: {claim: async () => {}},
        skipWaiting: async () => {},
        addEventListener: (event, listener) => {listeners[event] = listener;}
    };
    const context = {
        self, URL, Response,
        caches: {open: async () => cache, keys: async () => ["isaretses-pwa-offline-v0","isaretses-pwa-offline-v1","other-app"], delete: async key => deleted.push(key)},
        fetch: async request => {
            if (reject) throw new Error("offline");
            return request === "/static/pwa/offline.html" ? offlineResponse : networkResponse();
        }
    };
    vm.runInNewContext(source, context);
    const lifecycle = name => {
        let p;
        listeners[name]({waitUntil: value => {p = value;}});
        return p;
    };
    const fetchEvent = (url, method="GET", mode="navigate") => {
        let p;
        listeners.fetch({request:{url,method,mode},respondWith:value=>{p=value;}});
        return p;
    };
    return {data,deleted,lifecycle,fetchEvent,setStatus:x=>{status=x;},offline:()=>{reject=true;}};
}

test("installation and activation cache only offline notice; other app caches preserved",async()=>{
    const f=fixture();await f.lifecycle("install");await f.lifecycle("activate");
    assert.deepEqual([...f.data.keys()],["/static/pwa/offline.html"]);
    assert.deepEqual(f.deleted,["isaretses-pwa-offline-v0"]);
});
test("API, POST, external, and non-navigation requests are not intercepted",()=>{
    const f=fixture();
    assert.equal(f.fetchEvent("https://example.invalid/api"),undefined);
    assert.equal(f.fetchEvent("https://example.invalid/api/predict"),undefined);
    assert.equal(f.fetchEvent("https://example.invalid/","POST"),undefined);
    assert.equal(f.fetchEvent("https://other.invalid/"),undefined);
    assert.equal(f.fetchEvent("https://example.invalid/static/js/api.js","GET","cors"),undefined);
});
test("HTTP denial is preserved and network result does not enter cache",async()=>{
    const f=fixture();await f.lifecycle("install");f.setStatus(401);
    const response=await f.fetchEvent("https://example.invalid/admin");
    assert.equal(response.status,401);assert.deepEqual([...f.data.keys()],["/static/pwa/offline.html"]);
});
test("offline navigation gets only generic message",async()=>{
    const f=fixture();await f.lifecycle("install");f.offline();
    const response=await f.fetchEvent("https://example.invalid/recognition");
    assert.equal(await response.text(),"offline notice");
    assert.equal(f.fetchEvent("https://example.invalid/api/predict","POST"),undefined);
});
test("no cached page on network failure produces generic 503",async()=>{
    const f=fixture();f.offline();
    const response=await f.fetchEvent("https://example.invalid/");
    assert.equal(response.status,503);
    assert.match(await response.text(),/sunucusuna ulaşılamıyor/);
});
