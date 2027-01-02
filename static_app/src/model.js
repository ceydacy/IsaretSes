/* V2 modelinin (Conv1D + 2 x BiLSTM) tarayıcıda çalışan karşılığı.
   Ön işleme ve karar kuralları ai/scripts/openhands_features.py ile
   ai/scripts/live_inference.py dosyalarının birebir aynısıdır; biri değişirse
   static_app/verify_model.py ile yeniden karşılaştırın. */
(function (root) {
    "use strict";
    const FRAMES = 30, POINTS = 75, FEATURES = 225;
    const MIN_FRAMES = 10, MAX_FRAMES = 180, MIN_TRACKED_RATIO = 0.65;
    const f32 = Math.fround;

    function median(values) {
        const v = [...values].sort((a, b) => a - b), m = v.length >> 1;
        return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
    }
    const isValid = (point, c) =>
        f32(c) > f32(0.1) && Number.isFinite(point[0]) && Number.isFinite(point[1]);
    const shoulderWidth = frame =>
        Math.hypot(frame[11][0] - frame[12][0], frame[11][1] - frame[12][1]);

    /* Her karede iki omuz ve en az bir elin 5 noktası görünmelidir. */
    function trackedRatio(keypoints, confidences) {
        if (!keypoints.length) return 0;
        let good = 0;
        keypoints.forEach((frame, t) => {
            const ok = i => isValid(frame[i], confidences[t][i]);
            const count = (from, to) => {
                let n = 0;
                for (let i = from; i < to; i++) if (ok(i)) n++;
                return n;
            };
            if (ok(11) && ok(12) && shoulderWidth(frame) > 1e-4 &&
                (count(33, 54) >= 5 || count(54, 75) >= 5)) good++;
        });
        return good / keypoints.length;
    }

    /* Omuzlara göre ortalar ve ölçekler, 30 kareye örnekler. Uygun değilse null. */
    function preprocess(keypoints, confidences) {
        const xs = [], ys = [], sizes = [];
        let handSeen = false;
        keypoints.forEach((frame, t) => {
            const c = confidences[t];
            for (let i = 33; i < POINTS && !handSeen; i++) handSeen = isValid(frame[i], c[i]);
            const width = shoulderWidth(frame);
            if (isValid(frame[11], c[11]) && isValid(frame[12], c[12]) && width > 1e-4) {
                xs.push((frame[11][0] + frame[12][0]) / 2);
                ys.push((frame[11][1] + frame[12][1]) / 2);
                sizes.push(width);
            }
        });
        if (!sizes.length || !handSeen) return null;
        const cx = median(xs), cy = median(ys), size = median(sizes);
        const clip = v => Math.max(-8, Math.min(8, v));
        const out = new Float32Array(FRAMES * FEATURES);
        for (let s = 0; s < FRAMES; s++) {
            const t = Math.round(s * (keypoints.length - 1) / (FRAMES - 1));
            for (let i = 0; i < POINTS; i++) {
                if (!isValid(keypoints[t][i], confidences[t][i])) continue;
                const at = s * FEATURES + i * 3;
                out[at] = clip((keypoints[t][i][0] - cx) / size);
                out[at + 1] = clip((keypoints[t][i][1] - cy) / size);
                out[at + 2] = 1;
            }
        }
        return out;
    }

    const sigmoid = x => 1 / (1 + Math.exp(-x));

    function conv(x, steps, inputs, {kernel, filters}) {
        const out = new Float64Array(steps * filters);
        for (let t = 0; t < steps; t++) for (let k = 0; k < 3; k++) {
            const from = t + k - 1; // padding="same"
            if (from < 0 || from >= steps) continue;
            for (let i = 0; i < inputs; i++) {
                const v = x[from * inputs + i];
                if (v === 0) continue;
                const row = (k * inputs + i) * filters;
                for (let f = 0; f < filters; f++) out[t * filters + f] += v * kernel[row + f];
            }
        }
        return out;
    }

    /* Keras kapı sırası: giriş, unutma, hücre, çıkış. */
    function lstm(x, steps, inputs, {kernel, recurrent, bias, units}, backwards, out, offset) {
        const gates = 4 * units, z = new Float64Array(gates);
        const h = new Float64Array(units), c = new Float64Array(units);
        for (let n = 0; n < steps; n++) {
            const t = backwards ? steps - 1 - n : n;
            z.set(bias);
            for (let i = 0; i < inputs; i++) {
                const v = x[t * inputs + i];
                for (let g = 0; g < gates; g++) z[g] += v * kernel[i * gates + g];
            }
            for (let u = 0; u < units; u++) {
                const v = h[u];
                for (let g = 0; g < gates; g++) z[g] += v * recurrent[u * gates + g];
            }
            for (let u = 0; u < units; u++) {
                c[u] = sigmoid(z[units + u]) * c[u] + sigmoid(z[u]) * Math.tanh(z[2 * units + u]);
                h[u] = sigmoid(z[3 * units + u]) * Math.tanh(c[u]);
                out[t * 2 * units + offset + u] = h[u];
            }
        }
    }
    function bidirectional(x, steps, inputs, forward, backward) {
        const out = new Float64Array(steps * 2 * forward.units);
        lstm(x, steps, inputs, forward, false, out, 0);
        lstm(x, steps, inputs, backward, true, out, forward.units);
        return out;
    }
    function dense(x, {kernel, bias}) {
        const out = Float64Array.from(bias);
        for (let i = 0; i < x.length; i++) {
            for (let j = 0; j < out.length; j++) out[j] += x[i] * kernel[i * out.length + j];
        }
        return out;
    }

    /* manifest: {labels, threshold, tensors: [{name, shape}]}; buffer: ardışık float32 */
    function create(manifest, buffer) {
        const w = {};
        let offset = 0;
        for (const {name, shape} of manifest.tensors) {
            const length = shape.reduce((a, b) => a * b, 1);
            w[name] = new Float32Array(buffer, offset, length);
            offset += length * 4;
        }
        if (offset !== buffer.byteLength) throw new Error("Model dosyası eksik veya bozuk.");
        const cell = name => ({kernel: w[name + ".kernel"], recurrent: w[name + ".recurrent"],
            bias: w[name + ".bias"], units: w[name + ".bias"].length / 4});
        const layer = name => ({kernel: w[name + ".kernel"], bias: w[name + ".bias"]});
        const filters = w["norm.gamma"].length;

        function probabilities(x) {
            let y = conv(x, FRAMES, FEATURES, {kernel: w["conv.kernel"], filters});
            for (let i = 0; i < y.length; i++) { // BatchNormalization + ReLU
                const f = i % filters;
                y[i] = Math.max(0, (y[i] - w["norm.mean"][f]) /
                    Math.sqrt(w["norm.variance"][f] + 1e-3) * w["norm.gamma"][f] + w["norm.beta"][f]);
            }
            const first = cell("lstm1.forward");
            y = bidirectional(y, FRAMES, filters, first, cell("lstm1.backward"));
            const size = 2 * first.units;
            for (let t = 0; t < FRAMES; t++) { // LayerNormalization
                const row = y.subarray(t * size, (t + 1) * size);
                const mean = row.reduce((a, b) => a + b, 0) / size;
                const variance = row.reduce((a, b) => a + (b - mean) ** 2, 0) / size;
                for (let i = 0; i < size; i++) {
                    row[i] = (row[i] - mean) / Math.sqrt(variance + 1e-3) *
                        w["layernorm.gamma"][i] + w["layernorm.beta"][i];
                }
            }
            const second = cell("lstm2.forward");
            y = bidirectional(y, FRAMES, size, second, cell("lstm2.backward"));
            const width = 2 * second.units;
            const pooled = new Float64Array(2 * width); // ortalama + en büyük
            pooled.fill(-Infinity, width);
            for (let t = 0; t < FRAMES; t++) for (let i = 0; i < width; i++) {
                const v = y[t * width + i];
                pooled[i] += v / FRAMES;
                pooled[width + i] = Math.max(pooled[width + i], v);
            }
            const logits = dense(dense(pooled, layer("dense1")).map(v => Math.max(0, v)), layer("dense2"));
            const top = Math.max(...logits);
            const e = logits.map(v => Math.exp(v - top));
            const sum = e.reduce((a, b) => a + b, 0);
            return Array.from(e, v => v / sum);
        }

        function predict({keypoints, confidences}) {
            if (!Array.isArray(keypoints) || keypoints.length !== confidences?.length ||
                keypoints.length > MAX_FRAMES ||
                keypoints.some((frame, t) => frame.length !== POINTS || confidences[t].length !== POINTS)) {
                throw new Error("Landmark dizisi geçersiz.");
            }
            const ratio = trackedRatio(keypoints, confidences);
            const result = (status, extra) => ({status, word: null, confidence: null, reason: null,
                threshold: manifest.threshold, frame_count: keypoints.length, tracked_ratio: ratio, ...extra});
            if (keypoints.length < MIN_FRAMES) return result("uncertain", {reason: "insufficient_frames"});
            if (ratio < MIN_TRACKED_RATIO) return result("uncertain", {reason: "insufficient_tracking"});
            const x = preprocess(keypoints, confidences);
            if (!x) return result("uncertain", {reason: "invalid_landmarks"});
            const p = probabilities(x);
            const confidence = Math.max(...p);
            if (!Number.isFinite(confidence)) throw new Error("Model geçersiz sonuç üretti.");
            if (confidence < manifest.threshold) {
                return result("uncertain", {reason: "low_confidence", confidence});
            }
            return result("accepted", {word: manifest.labels[p.indexOf(confidence)], confidence});
        }
        return {predict, probabilities};
    }

    const api = {create, preprocess, trackedRatio};
    if (typeof module === "object" && module.exports) module.exports = api;
    else root.SignModel = api;
})(typeof window === "undefined" ? globalThis : window);
