/* AUTSL / OpenHands: 33 pose + 21 left + 21 right, without mirroring. */
(function (root) {
    "use strict";
    const rounded = x => Math.round(x * 1e6) / 1e6;
    function encode(result) {
        const keypoints = [], confidences = [];
        for (const [points, count, pose] of [
            [result.poseLandmarks, 33, true],
            [result.leftHandLandmarks, 21, false],
            [result.rightHandLandmarks, 21, false]
        ]) {
            for (let i = 0; i < count; i++) {
                const p = points?.[i];
                const valid = p && [p.x, p.y, p.z].every(Number.isFinite);
                const c = valid ? (pose ? (Number.isFinite(p.visibility) ? Math.max(0, Math.min(1, p.visibility)) : 0) : 1) : 0;
                keypoints.push(c > 0 ? [rounded(p.x), rounded(p.y), rounded(p.z)] : [0, 0, 0]);
                confidences.push(rounded(c));
            }
        }
        return {keypoints, confidences};
    }
    class CaptureBuffer {
        constructor() { this.reset(); }
        reset() { this.active = false; this.keypoints = []; this.confidences = []; }
        start() { this.reset(); this.active = true; }
        append(frame) {
            if (!this.active || this.keypoints.length >= 180) return false;
            this.keypoints.push(frame.keypoints);
            this.confidences.push(frame.confidences);
            return this.keypoints.length < 180;
        }
        finish() {
            const payload = {keypoints: this.keypoints, confidences: this.confidences};
            this.reset();
            return payload;
        }
    }
    const api = {encode, CaptureBuffer};
    if (typeof module === "object" && module.exports) module.exports = api;
    else root.LandmarkService = api;
})(typeof window === "undefined" ? globalThis : window);
