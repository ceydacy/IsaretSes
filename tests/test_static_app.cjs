const {test} = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const SignModel = require("../static_app/src/model.js");
const source = fs.readFileSync(path.join(__dirname, "../static_app/src/api.js"), "utf8");

const cell = (name, inputs, units) => [[name + ".kernel", [inputs, 4 * units]],
    [name + ".recurrent", [units, 4 * units]], [name + ".bias", [4 * units]]];
const TENSORS = [["conv.kernel", [3, 225, 96]],
    ...["gamma", "beta", "mean", "variance"].map(n => ["norm." + n, [96]]),
    ...cell("lstm1.forward", 96, 64), ...cell("lstm1.backward", 96, 64),
    ["layernorm.gamma", [128]], ["layernorm.beta", [128]],
    ...cell("lstm2.forward", 128, 32), ...cell("lstm2.backward", 128, 32),
    ["dense1.kernel", [128, 64]], ["dense1.bias", [64]],
    ["dense2.kernel", [64, 15]], ["dense2.bias", [15]]].map(([name, shape]) => ({name, shape}));

/* Gerçek ağırlıklar depoda yoktur; yapay ağırlıklar mimariyi sınar. */
function syntheticModel(threshold = 0.65) {
    const values = [];
    for (const {name, shape} of TENSORS) {
        const length = shape.reduce((a, b) => a * b, 1);
        for (let i = 0; i < length; i++) {
            const v = Math.sin(values.length * 0.7) * 0.2;
            values.push(name === "norm.variance" ? 0.5 : v);
        }
    }
    const manifest = {labels: Array.from({length: 15}, (_, i) => "K" + i), threshold, tensors: TENSORS};
    return {manifest, buffer: Float32Array.from(values).buffer};
}

function sign(frames, {hand = () => true} = {}) {
    const keypoints = [], confidences = [];
    for (let t = 0; t < frames; t++) {
        const points = Array.from({length: 75}, (_, i) => [0.3 + i / 300 + t / 1000, 0.5, 0]);
        points[11] = [0.6, 0.4, 0]; points[12] = [0.4, 0.4, 0];
        keypoints.push(points);
        confidences.push(Array.from({length: 75}, (_, i) => i < 33 || hand(t) ? 1 : 0));
    }
    return {keypoints, confidences};
}

test("network output matches the Keras reference", () => {
    const {manifest, buffer} = syntheticModel();
    const input = Float32Array.from({length: 30 * 225}, (_, i) => Math.sin(i * 0.37));
    const expected = [0.052843, 0.054803, 0.061858, 0.071786, 0.079859, 0.081, 0.074408, 0.064428,
        0.056268, 0.052825, 0.054917, 0.062077, 0.072024, 0.079982, 0.080923]; // TensorFlow 2.16.1
    const actual = SignModel.create(manifest, buffer).probabilities(input);
    actual.forEach((p, i) => assert.ok(Math.abs(p - expected[i]) < 2e-6, `${i}: ${p}`));
});

test("damaged weights are refused", () => {
    const {manifest, buffer} = syntheticModel();
    assert.throws(() => SignModel.create(manifest, buffer.slice(0, -4)));
    assert.throws(() => SignModel.create(manifest, new ArrayBuffer(buffer.byteLength + 4)), /bozuk/);
});

test("landmarks are centred on the shoulders and resampled to 30 frames", () => {
    const x = SignModel.preprocess(...Object.values(sign(59)));
    assert.equal(x.length, 30 * 225);
    for (const [point, expected] of [[11, [0.5, 0, 1]], [12, [-0.5, 0, 1]]]) {
        expected.forEach((v, i) => assert.ok(Math.abs(x[point * 3 + i] - v) < 1e-6));
    }
    const empty = sign(20, {hand: () => false});
    assert.equal(SignModel.preprocess(empty.keypoints, empty.confidences), null);
});

test("decisions follow the same rules as the server", () => {
    const {manifest, buffer} = syntheticModel();
    const strict = SignModel.create(manifest, buffer);
    assert.equal(strict.predict(sign(9)).reason, "insufficient_frames");
    assert.equal(strict.predict(sign(20, {hand: t => t < 12})).reason, "insufficient_tracking");
    const low = strict.predict(sign(20, {hand: t => t < 13})); // tam %65
    assert.deepEqual([low.status, low.reason, low.word, low.tracked_ratio],
        ["uncertain", "low_confidence", null, 0.65]);
    const accepted = SignModel.create({...manifest, threshold: 0.01}, buffer).predict(sign(20));
    assert.equal(accepted.status, "accepted");
    assert.match(accepted.word, /^K\d+$/);
    assert.throws(() => strict.predict(sign(181)), /geçersiz/);
    assert.throws(() => strict.predict({keypoints: [[]], confidences: [[]]}), /geçersiz/);
});

const DATA = {
    signs: [
        {id: 2, word: "Işık", category: "genel", description: "", is_recognizable: false, model_label: null},
        {id: 1, word: "Teşekkürler", category: "nezaket", description: "", is_recognizable: true, model_label: "Teşekkür"}
    ],
    lessons: [{id: 1, title: "Ders", content: "İçerik", questions: [
        {id: 1, question_text: "S1", options: {}, correct_option: "A", explanation: "x"},
        {id: 2, question_text: "S2", options: {}, correct_option: "C", explanation: "y"},
        {id: 3, question_text: "S3", options: {}, correct_option: "B", explanation: "z"}
    ]}]
};
function setup({online = true, storage = new Map(), search = ""} = {}) {
    const state = {online, downloads: 0}, target = {dataset: {}};
    const {manifest, buffer} = syntheticModel();
    const window = {ISARETSES_DATA: DATA, SignModel, location: {search}, localStorage: {
        getItem: key => storage.get(key) ?? null, setItem: (key, value) => storage.set(key, value)
    }};
    vm.runInNewContext(source, {
        window, URL, URLSearchParams,
        document: {
            getElementById: id => id === "practiceTargetWord" ? target : null,
            addEventListener(_, run) { run(); }
        },
        async fetch(url) {
            state.downloads++;
            if (!state.online) throw new TypeError("offline");
            return {ok: true, json: async () => manifest, arrayBuffer: async () => buffer};
        }
    });
    return {api: window.ApiClient, state, storage, target};
}
const plain = value => JSON.parse(JSON.stringify(value));

test("dictionary search, categories and paging work without a server", async () => {
    const {api} = setup();
    const words = async query => (await api.get("/api/signs?" + query)).data.items.map(s => s.word);
    assert.deepEqual(plain(await words("search=IŞIK&category=all&page=1&per_page=30")), ["Işık"]);
    assert.deepEqual(plain(await words("search=&category=nezaket")), ["Teşekkürler"]);
    assert.deepEqual(plain(await words("search=yok")), []);
    const {data} = await api.get("/api/signs?page=2&per_page=1");
    assert.deepEqual([data.items.length, data.page, data.pages, data.total], [1, 2, 2, 2]);
    assert.equal("model_label" in data.items[0], false);
});

test("practice mode finds the model label", () => {
    assert.equal(setup({search: "?word=Te%C5%9Fekk%C3%BCrler"}).target.dataset.modelLabel, "Teşekkür");
    assert.equal(setup({search: "?word=yok"}).target.dataset.modelLabel, "");
});

test("quiz is scored on the device and the result is remembered", async () => {
    const storage = new Map(), {api} = setup({storage});
    const {questions} = (await api.get("/api/lessons/1/questions")).data;
    assert.equal(questions.some(q => "correct_option" in q), false);
    const {data} = await api.post("/api/lessons/1/submit", {answers: {1: "A", 2: "B"}});
    assert.deepEqual([data.correct_answers, data.total_questions, data.score], [1, 3, 33.33]);
    assert.deepEqual(plain(data.results.map(r => r.is_correct)), [true, false, false]);
    const again = await setup({storage}).api.get("/api/attempts/me?per_page=10");
    assert.equal(again.data.items[0].score, 33.33);
    storage.set("isaretses_attempts", "{bozuk");
    assert.equal((await api.get("/api/attempts/me")).data.items.length, 0);
    await assert.rejects(api.get("/api/lessons/9"), {status: 404});
    await assert.rejects(api.post("/api/feedback", {}), {status: 404});
});

test("model is downloaded once and a failed download can be retried", async () => {
    const {api, state} = setup({online: false});
    assert.equal((await api.get("/api/model/status")).data.ready, false);
    state.online = true;
    assert.equal((await api.get("/api/model/status")).data.ready, true);
    const before = state.downloads;
    assert.equal((await api.post("/api/predict", sign(20))).data.status, "uncertain");
    assert.equal(state.downloads, before);
});
