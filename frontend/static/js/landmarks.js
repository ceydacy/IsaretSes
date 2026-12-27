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
    const middleY = (keypoints, a, b) => (keypoints[a][1] + keypoints[b][1]) / 2;
    /* A hand is raised when its wrist is above the waist area. Signs start and end
       with lowered hands, so this marks where the sign itself is. */
    function isRaised({keypoints, confidences}) {
        const shoulders = middleY(keypoints, 11, 12), hips = middleY(keypoints, 23, 24);
        const limit = hips > shoulders ? shoulders + 0.7 * (hips - shoulders) : Infinity;
        return [33, 54].some(wrist => confidences[wrist] > 0 && keypoints[wrist][1] <= limit);
    }
    /* The training videos show the signer down to the waist. Measured on the AUTSL test
       set: accuracy falls from 84% to about 42% when the signer sits close. */
    const isTooClose = (frame, heightRatio = 1) =>
        middleY(frame.keypoints, 23, 24) / heightRatio > 0.86;
    const MARGIN_MS = 535; // time kept before the hand rises and after it is lowered
    class CaptureBuffer {
        constructor() { this.reset(); }
        reset() {
            this.active = false; this.started = false; this.raisedAt = 0;
            this.keypoints = []; this.confidences = []; this.times = [];
        }
        start() { this.reset(); this.active = true; }
        append(frame, time) {
            if (!this.active || this.keypoints.length >= 180) return false;
            this.keypoints.push(frame.keypoints);
            this.confidences.push(frame.confidences);
            this.times.push(time);
            if (isRaised(frame)) {
                this.started = true;
                this.raisedAt = time;
            } else if (!this.started) {
                while (time - this.times[0] > MARGIN_MS) {
                    for (const list of [this.keypoints, this.confidences, this.times]) list.shift();
                }
            }
            return this.keypoints.length < 180;
        }
        finish() {
            let first = 0;
            let end = this.started ? this.times.filter(t => t <= this.raisedAt + MARGIN_MS).length : 0;
            while (first < end && !hasHand(this.confidences[first])) first++;
            while (end > first && !hasHand(this.confidences[end - 1])) end--;
            const payload = {
                keypoints: this.keypoints.slice(first, end),
                confidences: this.confidences.slice(first, end)
            };
            this.reset();
            return payload;
        }
    }
    const api = {encode, hasShoulders, isRaised, isTooClose, CaptureBuffer};
    if (typeof module === "object" && module.exports) module.exports = api;
    else root.LandmarkService = api;
})(typeof window === "undefined" ? globalThis : window);
