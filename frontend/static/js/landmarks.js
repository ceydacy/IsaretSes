/* AUTSL / OpenHands: 33 pose + 21 left + 21 right, without mirroring. */
(function (root) {
    "use strict";
    const rounded = x => Math.round(x * 1e6) / 1e6;
    /* heightRatio = frame height / width. MediaPipe scales x and y to 0-1 separately.
       The training videos were square (512x512), so on a wide webcam y must be brought
       to the same unit as x; otherwise the signer looks vertically stretched. */
    function encode(result, heightRatio = 1) {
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
                keypoints.push(c > 0 ? [rounded(p.x), rounded(p.y * heightRatio), rounded(p.z)] : [0, 0, 0]);
                confidences.push(rounded(c));
            }
        }
        return {keypoints, confidences};
    }
    const hasHand = confidences => confidences.slice(33).some(c => c > 0);
    // Tracking may be lost for a moment, so shoulders count as visible from 0.5.
    const hasShoulders = confidences => confidences[11] >= 0.5 && confidences[12] >= 0.5;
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
            // Drop frames before the hand appears and after it is lowered.
            const last = this.confidences.findLastIndex(hasHand);
            const range = last < 0 ? [0] : [this.confidences.findIndex(hasHand), last + 1];
            const payload = {
                keypoints: this.keypoints.slice(...range),
                confidences: this.confidences.slice(...range)
            };
            this.reset();
            return payload;
        }
    }
    const api = {encode, hasHand, hasShoulders, CaptureBuffer};
    if (typeof module === "object" && module.exports) module.exports = api;
    else root.LandmarkService = api;
})(typeof window === "undefined" ? globalThis : window);
