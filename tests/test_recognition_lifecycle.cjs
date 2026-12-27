const {test} = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const LandmarkService = require("../frontend/static/js/landmarks.js");
const script = fs.readFileSync(path.join(__dirname, "../frontend/static/js/recognition.js"), "utf8");
const never = () => new Promise(() => {});
const context2d = {
    drawImage() {}, clearRect() {}, beginPath() {}, arc() {}, fill() {}
};
function setup({result = () => ({}), answer = {}, hangSend = false, hangClose = false, startFails = false, modelData = {ready: true}} = {}) {
    const els = new Map(), queue = new Map(), detectors = [], posts = [];
    let clock = 0, frameTime = 0;
    let active = false, next = 0, stops = 0, attempts = 0;
    function element() {
        return {disabled: false, textContent: "", videoWidth: 640, videoHeight: 480,
            readyState: 4, currentTime: 1, handlers: {},
            addEventListener(type, fn) { this.handlers[type] = fn; },
            getContext() { return context2d; }};
    }
    function $(id) { if (!els.has(id)) els.set(id, element()); return els.get(id); }
    class Holistic {
        constructor() { detectors.push(this); }
        setOptions() {}
        onResults(cb) { this.cb = cb; }
        send({image}) {
            assert.notEqual(image, $("cameraVideo")); // stable canvas snapshot
            if (hangSend && detectors.length === 1) return never();
            this.cb(result());
            return Promise.resolve();
        }
        close() {
            this.closeCalled = true;
            return hangClose && detectors.length === 1 ? never() : Promise.resolve();
        }
    }
    const window = {
        Dom: {show() {}, alertBox(el, msg) {el.textContent = msg;}},
        LandmarkService, Holistic,
        CameraService: {
            async start() {
                attempts++;
                if (startFails && attempts === 1) throw new Error("Kamera izin hatası");
                active = true;
            },
            stop() { active = false; stops++; },
            isActive() { return active; }
        },
        ApiClient: {
            async get() {return {data: modelData, message: "Hazır"};},
            async post(url, payload) {posts.push(payload); return {data: answer};}
        },
        addEventListener() {}
    };
    const document = {
        getElementById: $, createElement: element,
        addEventListener(type, cb) { if (type === "DOMContentLoaded") cb(); }
    };
    vm.runInNewContext(script, {
        document, window, AbortController, performance: {now: () => clock},
        requestAnimationFrame(fn) { const id = ++next; queue.set(id, fn); return id; },
        cancelAnimationFrame(id) { queue.delete(id); },
        setTimeout(fn, ms) {return setTimeout(fn, ms <= 1500 ? 5 : ms);},
        clearTimeout
    });
    async function click(id) {
        const el = $(id);
        assert.equal(el.disabled, false, id + " should be enabled");
        return el.handlers.click();
    }
    function frame() {
        const [id, fn] = queue.entries().next().value;
        queue.delete(id);
        $("cameraVideo").currentTime += 1;
        frameTime += 33;
        return fn(frameTime);
    }
    return {$, click, frame, detectors, posts, wait(ms) {clock += ms;}, get active() {return active;}, get stops() {return stops;}};
}

test("camera starts, stops, and restarts repeatedly", async () => {
    const a = setup();
    for (let i = 0; i < 3; i++) {
        await a.click("startCameraBtn");
        await a.frame();
        assert.equal(a.$("captureBtn").disabled, false);
        assert.equal(a.active, true);
        await a.click("stopCameraBtn");
        assert.equal(a.active, false);
        assert.equal(a.$("startCameraBtn").disabled, false);
        assert.equal(a.$("stopCameraBtn").disabled, true);
    }
    assert.equal(a.detectors.length, 3);
    assert.ok(a.detectors.every(d => d.closeCalled));
});

test("stalled send and close do not lock buttons; stale callback ignored", async () => {
    const a = setup({hangSend: true, hangClose: true});
    await a.click("startCameraBtn");
    const oldFrame = a.frame();
    const stopping = a.click("stopCameraBtn");
    assert.equal(a.active, false); // camera released before MediaPipe finishes
    await stopping;
    await oldFrame;
    assert.equal(a.$("startCameraBtn").disabled, false);
    assert.equal(a.$("stopCameraBtn").disabled, true);
    assert.equal(a.detectors[0].closeCalled, true);
    await a.click("startCameraBtn");
    a.detectors[0].cb({});
    assert.equal(a.$("captureBtn").disabled, true); // no stale readiness
    await a.frame();
    assert.equal(a.$("captureBtn").disabled, false);
    await a.click("stopCameraBtn");
});

test("camera error and stalled detector close allow retry", async () => {
    const a = setup({startFails: true, hangClose: true});
    await a.click("startCameraBtn");
    assert.equal(a.$("startCameraBtn").disabled, false);
    assert.equal(a.active, false);
    await a.click("startCameraBtn");
    await a.frame();
    assert.equal(a.$("captureBtn").disabled, false);
    await a.click("stopCameraBtn");
});

test("shows actual graph or eager execution mode", async () => {
    const graph = setup({modelData: {ready: true, execution_mode: "graph"}});
    const eager = setup({modelData: {ready: true, execution_mode: "eager", fallback_from: "graph"}});
    const legacy = setup();
    await new Promise(resolve => setImmediate(resolve));
    assert.equal(graph.$("modelConnectionStatus").textContent, "Hazır (grafik)");
    assert.equal(eager.$("modelConnectionStatus").textContent, "Hazır (eager)");
    assert.equal(legacy.$("modelConnectionStatus").textContent, "Hazır");
});

const points = n => Array.from({length: n}, () => ({x: 0.5, y: 0.5, z: 0, visibility: 1}));

test("only frames with a hand are sent, and lowering the hand finishes the sign", async () => {
    let hand = false;
    const a = setup({
        result: () => ({poseLandmarks: points(33), rightHandLandmarks: hand ? points(21) : undefined}),
        answer: {status: "uncertain", reason: "low_confidence", confidence: 0.4, threshold: 0.65}
    });
    await new Promise(resolve => setImmediate(resolve));
    const run = async n => { for (let i = 0; i < n; i++) { a.wait(33); await a.frame(); } };
    await a.click("startCameraBtn");
    await run(1);
    await a.click("captureBtn");
    await run(20); // the hand is still on the mouse
    assert.equal(a.$("frameCount").textContent, 0);
    assert.equal(a.$("detectionStatus").textContent, "İşareti yapın");
    hand = true;
    await run(40);
    hand = false;
    await run(30);
    await new Promise(resolve => setImmediate(resolve));
    assert.equal(a.posts.length, 1);
    assert.equal(a.posts[0].keypoints.length, 40);
    assert.equal(a.posts[0].keypoints[0][0][1], 0.375); // 480/640 aspect correction
    assert.match(a.$("uncertainGestureAlert").textContent, /güven %40, gereken %65/);
    await a.click("stopCameraBtn");
});

test("missing shoulders are reported before capture", async () => {
    const a = setup({result: () => ({rightHandLandmarks: points(21)})});
    await a.click("startCameraBtn");
    await a.frame();
    assert.match(a.$("detectionStatus").textContent, /Omuzlarınız görünmüyor/);
    await a.click("stopCameraBtn");
});

test("experimental model shows its own 30-word dictionary", async () => {
    const labels = Array.from({length: 30}, (_,i) => "word-" + i);
    const a = setup({modelData: {ready:true, labels, classes:30, experimental:true}});
    await new Promise(resolve => setImmediate(resolve));
    assert.equal(a.$("modelClassCount").textContent, "30 ");
    assert.equal(a.$("supportedSigns").textContent, labels.join(", ") + ".");
    assert.match(a.$("demoDataBadge").textContent, /V3.1/);
});

test("unsupported sign does not present a word or enable speech", async () => {
    let hand = false;
    const a = setup({
        result: () => ({poseLandmarks: points(33), rightHandLandmarks: hand ? points(21) : undefined}),
        answer: {status:"uncertain",reason:"unsupported_sign",word:null,confidence:.96,threshold:.9}
    });
    await new Promise(resolve => setImmediate(resolve));
    const run = async n => { for (let i = 0; i < n; i++) { a.wait(33); await a.frame(); } };
    await a.click("startCameraBtn");
    await run(1);
    await a.click("captureBtn");
    hand = true; await run(40);
    hand = false; await run(30);
    await new Promise(resolve => setImmediate(resolve));
    assert.equal(a.posts.length,1);
    assert.match(a.$("uncertainGestureAlert").textContent,/güvenilir biçimde eşleştirilemedi/);
    assert.equal(a.$("speakResultBtn").disabled,true);
    await a.click("stopCameraBtn");
});
