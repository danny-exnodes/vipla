// node --test "docs/R&D/workbench/tests/film.test.mjs"
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import test from "node:test";

const here = new URL("../web/js/film.js", import.meta.url), there = existsSync(here);          // the showcase is installed by hand; before that there is nothing to test
const F = there ? await import(here.href) : null, L = there ? await import(new URL("../web/js/light.js", import.meta.url).href) : null;
const it = (name, f) => test(name, { skip: !there && "the showcase is not installed yet" }, f);
const near = (a, b, e = 1e-9) => assert.ok(Math.abs(a - b) <= e, `${a} is not ${b}`);

const JOINTS = Object.fromEntries([...["hip_pitch", "hip_roll", "knee", "ankle_pitch", "ankle_roll", "shoulder_pitch", "shoulder_roll", "elbow"].flatMap((j) => [["L." + j, { moves: true }], ["R." + j, { moves: true }]]), ["neck_yaw", { moves: true }]]);

it("numbers on the page are counted from the model, never written down", () => {
  const model = {
    parts: [{ name: "s", what: "Feetech STS3032, uncut", kind: "frame" }, { name: "h", what: "horn of the STS3032", kind: "frame" }, { name: "a", what: "white shell, over the SCS0009", kind: "shell", mounted: true }, { name: "p", what: "closes the socket when the robot is off the stand", kind: "shell", mounted: false }],
    solids: [{ part: "s" }, { part: "s" }, { part: "h" }, { part: "a" }, { part: "p" }], joints: { x: { moves: true }, y: { moves: false } },
  };
  const n = F.count(model);
  assert.equal(n.pieces, 5); assert.equal(n.servos, 2); assert.equal(n.joints, 1);
  assert.equal(n.armour, 1);                                                                  // the page says "under N pieces of armour": a loose plug in the box is not on the robot
});

it("only a whole robot has a show: the stand or an arm alone would be called a robot of no height", () => {
  const joints = (...n) => ({ joints: Object.fromEntries(n.map((x) => [x, { moves: true }])) });
  assert.equal(F.isRobot(joints("L.knee", "R.knee", "L.elbow", "neck_yaw")), true);
  assert.equal(F.isRobot(joints("L.elbow", "L.wrist")), false);
  assert.equal(F.isRobot(joints()), false);
});

it("the film never asks for a joint the module does not have, and comes back to where it began", () => {
  const Q = F.motion(JOINTS);
  assert.ok(Q.every((q) => Object.keys(q).every((n) => n in JOINTS)));
  assert.deepEqual(Q[0], {}); assert.deepEqual(Q.at(-1), {});
  assert.ok(Q.some((q) => q["L.knee"] !== q["R.knee"]), "both legs do the same all the time");
  assert.ok(Q.length <= 240, "more poses than the server takes at once");
});

it("between two poses the curve goes through both and stays near them", () => {
  const rows = [[0], [1], [3], [3]], into = [0];
  for (const [i, v] of [0, 1, 3, 3].entries()) near(F.between(rows, i / 3, into)[0], v);
  for (let u = 0; u <= 1; u += 0.01) { const v = F.between(rows, u, into)[0]; assert.ok(v > -0.2 && v < 3.3, `${u}: ${v}`); }
});

it("building: nothing stands at the start, all of it at the end, in the order of the steps", () => {
  const N = 292;
  for (let s = 0; s < N; s++) { assert.equal(F.arrived(s, N, 0), 0); near(F.arrived(s, N, 1), 1); }
  for (let u = 0; u <= 1; u += 0.05) for (let s = 1; s < N; s++) assert.ok(F.arrived(s, N, u) <= F.arrived(s - 1, N, u));
  assert.equal(F.stepAt(N, 0), 0); assert.equal(F.stepAt(N, 1), N);
  for (let u = 0; u <= 1; u += 0.01) { const n = F.stepAt(N, u); if (n > 0) assert.ok(F.arrived(n - 1, N, u) > 0.9, `the counter says ${n} before that piece is there`); }
});

it("the handle stays on its track in every chapter, without a jump", () => {
  for (const c of F.CHAPTERS) for (let t = 0, last = F.handleAt(c.id, 0); t <= c.seconds; t += 0.02) {
    const u = F.handleAt(c.id, t);
    assert.ok(u >= 0 && u <= 1); assert.ok(Math.abs(u - last) < 0.02, `${c.id} at ${t}`);
    last = u;
  }
});

it("a shape is read from bytes that come in any pieces", async () => {
  const bytes = Uint8Array.from({ length: 50 }, (_, i) => i), cut = [3, 1, 20, 26];
  const stream = new ReadableStream({ start(c) { let at = 0; for (const n of cut) { c.enqueue(bytes.slice(at, at + n)); at += n; } c.close(); } });
  const take = L.reader(stream);
  assert.deepEqual([...await take(10)], [...bytes.slice(0, 10)]); assert.deepEqual([...await take(40)], [...bytes.slice(10)]);
  await assert.rejects(take(1), /ngắt/);
});

it("one triangle, byte by byte", () => {
  // corners (0,0,0) (2,0,0) (0,1,0) mm above the origin 5,5,5 with 0.01 mm steps; normal +z is 2047.5 in both numbers: 2048 is the nearest
  const lo = (v) => v & 255, hi = (v) => (v >> 8) & 255, rows = [[0, 200, -200], [0, 0, 100], [0, 0, 0]].flatMap((r) => [...r.map(lo), ...r.map(hi)]), n = [2048, 2048, 2048], normals = [...n.map(lo), ...n.map(hi), ...n.map(lo), ...n.map(hi)];
  const s = L.unpack(Uint8Array.from([...rows, ...normals, ...Array(9).fill(0)]), { v: 3, t: 1, origin: [5, 5, 5], step: 0.01 });
  assert.deepEqual([...s.index], [0, 1, 2]);
  [5, 5, 5, 7, 5, 5, 5, 6, 5].forEach((v, i) => near(s.position[i], v, 1e-5));
  assert.ok(s.normal[2] > 32760);
});
