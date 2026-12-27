const {test} = require("node:test");
const assert = require("node:assert/strict");
const {encode, CaptureBuffer, isTooClose} = require("../frontend/static/js/landmarks.js");
let clock = 0;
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
  const buf = new CaptureBuffer(), hand = encode({leftHandLandmarks: group(21, 0.2)});
  assert.equal(buf.append(hand, clock += 33),false);
  buf.start();
  for(let i=0;i<179;i++) assert.equal(buf.append(hand, clock += 33),true);
  assert.equal(buf.append(hand, clock += 33),false);
  assert.equal(buf.append(hand, clock += 33),false);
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
  for (const f of [empty, empty, hand, empty, hand, empty]) buf.append(f, clock += 33);
  assert.equal(buf.finish().keypoints.length, 3);
});
const person = (wrist, hips = 0.8) => {
  const pose = group(33, 0.5).map((p, i) => ({...p, y: i === 23 || i === 24 ? hips : 0.5}));
  return encode({poseLandmarks: pose, rightHandLandmarks: group(21, 0.5).map(p => ({...p, y: wrist}))});
};
test("waiting with lowered but visible hands is left out", () => {
  const buf = new CaptureBuffer(), low = person(0.78), up = person(0.5);
  buf.start();
  for (const [f, n] of [[low, 40], [up, 20], [low, 12], [up, 20], [low, 30]]) for (let i = 0; i < n; i++) buf.append(f, clock += 33);
  assert.equal(buf.finish().keypoints.length, 17 + 20 + 12 + 20 + 16);
});
test("hands that are never raised give an empty capture", () => {
  const buf = new CaptureBuffer();
  buf.start();
  for (let i = 0; i < 300; i++) assert.equal(buf.append(person(0.78), clock += 33), true);
  assert.equal(buf.finish().keypoints.length, 0);
});
test("sitting too close is detected", () => {
  assert.equal(isTooClose(person(0.5, 0.8)), false);
  assert.equal(isTooClose(person(0.5, 1.1)), true);
  assert.equal(isTooClose(person(0.5, 0.6), 0.75), false);
});
