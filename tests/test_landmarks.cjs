const {test} = require("node:test");
const assert = require("node:assert/strict");
const {encode, CaptureBuffer} = require("../frontend/static/js/landmarks.js");
const group = (n, x) => Array.from({length: n}, () => ({x, y: 0.25, z: -0.1, visibility: 0.9}));
test("75 points in correct anatomical order", () => {
  const frame = encode({poseLandmarks: group(33,0.1), leftHandLandmarks: group(21,0.2), rightHandLandmarks: group(21,0.3)});
  assert.equal(frame.keypoints.length,75);
  assert.equal(frame.confidences.length,75);
  assert.equal(frame.keypoints[32][0],.1);
  assert.equal(frame.keypoints[33][0],.2);
  assert.equal(frame.keypoints[54][0],.3);
  assert.equal(frame.confidences[0],.9);
  assert.equal(frame.confidences[33],1);
});
test("missing and invalid landmarks use zeros", () => {
  const frame = encode({leftHandLandmarks:[{x:NaN,y:0,z:0}]});
  assert.ok(frame.confidences.every(c => c === 0));
  assert.ok(frame.keypoints.every(p => p.every(x => x === 0)));
});
test("capture limit and reset", () => {
  const buf = new CaptureBuffer();
  assert.equal(buf.append(encode({})),false);
  buf.start();
  for(let i=0;i<179;i++) assert.equal(buf.append(encode({})),true);
  assert.equal(buf.append(encode({})),false);
  assert.equal(buf.append(encode({})),false);
  assert.equal(buf.finish().keypoints.length,180);
  assert.equal(buf.active,false);
  assert.equal(buf.keypoints.length,0);
});
test("y uses the same unit as x on wide frames", () => {
  const frame = encode({leftHandLandmarks: group(21, 0.2)}, 480 / 640);
  assert.deepEqual(frame.keypoints[33], [0.2, 0.1875, -0.1]);
});
test("frames without a hand are trimmed only at both ends", () => {
  const buf = new CaptureBuffer(), empty = encode({}), hand = encode({leftHandLandmarks: group(21, 0.2)});
  buf.start();
  for (const f of [empty, empty, hand, empty, hand, empty]) buf.append(f);
  assert.equal(buf.finish().keypoints.length, 3);
});
