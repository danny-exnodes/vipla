// node --test "docs/R&D/workbench/tests/steps.test.mjs"
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { clipFromP, fitted, zoomed } from "../web/js/concept.js";
import { shown, summary, verdict, wayAt } from "../web/js/steps.js";

const cam = JSON.parse(readFileSync(new URL("../../leg-straight/cameras.json", import.meta.url)));

test("a world point falls on the pixel of the concept picture that P gives", () => {
  for (const name of ["full", "side2", "back"]) {
    const P = cam.views[name].P;
    for (const [w, h] of [[1000, 700], [500, 900]]) {
      const box = fitted([1104, 1472], w, h), M = clipFromP(P, box, w, h, 100, 5000);
      for (const X of [[0, 0, 0], [-57.5, 6.7, 245.8], [60, -40, 468]]) {
        const p = P.map((r) => r[0] * X[0] + r[1] * X[1] + r[2] * X[2] + r[3]);
        const c = M.map((r) => r[0] * X[0] + r[1] * X[1] + r[2] * X[2] + r[3]);
        const sx = (c[0] / c[3] + 1) / 2 * w, sy = (1 - c[1] / c[3]) / 2 * h;
        // pixel (0, 0) is the CENTRE of the first pixel, so the edge of the picture is at -0.5
        assert.ok(Math.abs((sx - box.x) / box.scale - 0.5 - p[0] / p[2]) < 0.1 && Math.abs((sy - box.y) / box.scale - 0.5 - p[1] / p[2]) < 0.1);
        assert.ok(Math.abs(c[2] / c[3]) < 1, "between the near and the far plane");
      }
    }
  }
});

test("zooming the concept keeps the point under the pointer, for the picture and for the model", () => {
  const P = cam.views.full.P, [w, h] = [1000, 700], f = fitted([1104, 1472], w, h), X = [-57.5, 6.7, 245.8];
  const pixel = (box) => {
    const M = clipFromP(P, box, w, h, 100, 5000), c = M.map((r) => r[0] * X[0] + r[1] * X[1] + r[2] * X[2] + r[3]);
    return [(c[0] / c[3] + 1) / 2 * w, (1 - c[1] / c[3]) / 2 * h];
  };
  const at = pixel(f);
  let box = zoomed(f, 3, ...at);
  assert.ok(Math.abs(box.scale / f.scale - 3) < 1e-9);
  near2(pixel(box), at);
  box = zoomed(box, 1 / 3, ...at);
  near2([box.x, box.y, box.scale], [f.x, f.y, f.scale]);
});
const near2 = (a, b) => a.forEach((v, i) => assert.ok(Math.abs(v - b[i]) < 1e-6, `${a} is not ${b}`));

const shift = (x, y, z) => [[1, 0, 0, x], [0, 1, 0, y], [0, 0, 1, z], [0, 0, 0, 1]];

test("a part starts at the far end of its way out and ends mounted", () => {
  const path = [shift(0, 0, 0), shift(10, 0, 0), shift(10, 20, 0)];
  assert.deepEqual(wayAt(path, 0), path[2]);
  assert.deepEqual(wayAt(path, 1), path[0]);
  assert.deepEqual(wayAt(path, 0.25), shift(10, 10, 0));
});

const free = { ready: true, ok: true, state: "clear", path: [shift(0, 0, 0)], worst_mm3: 0, against: 3, forgotten: {}, present: ["base"], parts: ["mid"] };

test("a way that nothing could block is not called free", () => {
  assert.equal(verdict(free).text, "Đường vào thông.");
  const alone = verdict({ ...free, against: 0 });
  assert.match(alone.text, /Chưa có mảnh nào đứng sẵn/); assert.doesNotMatch(alone.text, /thông/); assert.equal(alone.cls, "note");
});

test("a part the file forgot is named with its volume and shown, on the right side too", () => {
  const s = { ...free, forgotten: { R_lid: 12.345 } }, v = verdict(s);
  assert.match(v.text, /R_lid 12,35 mm³/); assert.doesNotMatch(v.text, /^Đường vào thông/); assert.equal(v.cls, "note");
  assert.deepEqual([...shown(s)].sort(), ["R_lid", "base", "mid"]);
  assert.doesNotMatch(verdict({ ...s, against: 0 }).text, /Chưa có mảnh nào/, "something does stand there");
});

test("the summary counts a step once, and only a proven way as free", () => {
  const known = { ...free, ok: false, state: "known" }, steps = [free, free, { ...free, against: 0 }, { ...free, forgotten: { lid: 1 } }, known, { ...free, ok: null, state: "untested" }];
  assert.equal(summary({ total: 6, steps }), "6 bước: 2 thông, 1 chưa có mảnh nào đứng sẵn, 1 vướng mảnh mà file bỏ sót, 0 vướng, 1 vướng nhẹ đã ghi sẵn trong file, 1 chưa thử được.");
  assert.equal(summary({ total: 1, steps: [free] }), "1 bước: 1 thông, 0 vướng, 0 vướng nhẹ đã ghi sẵn trong file, 0 chưa thử được.");
});

test("a step without a result says whether it is still to come", () => {
  assert.match(verdict({ ready: false, state: "untested" }, true).text, /chưa tính tới/);
  assert.match(verdict({ ready: false, state: "untested" }, false).text, /chưa được thử/);
  assert.equal(verdict({ ready: true, state: "untested", path: null, note: "path not in the file" }).text, "Đường đi không có trong file.");
});
