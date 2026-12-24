// node --test "docs/R&D/workbench/tests/geometry.test.mjs"
import assert from "node:assert/strict";
import test from "node:test";
import { camera, circle, distance, explode, fitDistance, onPart, project, toWorld } from "../web/js/geometry.js";

const near = (a, b, eps = 1e-9) => a.forEach((v, i) => assert.ok(Math.abs(v - b[i]) <= eps, `${a} is not ${b}`));

test("circle through three points in space", () => {
  const c = circle([5, 0, 1], [0, 5, 1], [-5, 0, 1]);
  near(c.centre, [0, 0, 1]); near([c.radius], [5]); near(c.normal.map(Math.abs), [0, 0, 1]);
  const u = [1 / Math.SQRT2, 1 / Math.SQRT2, 0], v = [0, 0, 1], at = (t) => u.map((x, i) => 100 + 1.5 * (x * Math.cos(t) + v[i] * Math.sin(t)));
  near([circle(at(0.1), at(1), at(4)).radius], [1.5]);
});

test("no circle through points in a line or twice the same point", () => {
  assert.equal(circle([0, 0, 0], [1, 1, 1], [2, 2, 2]), null);
  assert.equal(circle([0, 0, 0], [0, 0, 0], [2, 1, 2]), null);
});

test("fit: every corner of a long thin box is inside the picture, and one of them is near its edge", () => {
  const tan = Math.tan(14 * Math.PI / 180), back = [-1, 0, 0], right = [0, -1, 0], up = [0, 0, 1];
  for (const [box, aspect] of [[[6, 3, 23], 1.29], [[30, 200, 5], 1.29], [[30, 200, 5], 0.5], [[90, 4, 4], 1.29], [[0, 0, 0], 1]]) {
    const corners = [-1, 1].flatMap((x) => [-1, 1].flatMap((y) => [-1, 1].map((z) => [7 + x * box[0], 8 + y * box[1], 9 + z * box[2]])));
    const D = fitDistance(corners, [7, 8, 9], { right, up, back }, tan, aspect);
    const seen = corners.map((p) => { const d = p.map((v, i) => v - [7, 8, 9][i]), away = D + d[0]; return [Math.abs(d[1]) / (away * tan * aspect), Math.abs(d[2]) / (away * tan)]; }).flat();
    if (box[0]) { assert.ok(Math.max(...seen) <= 0.95 && Math.max(...seen) > 0.85, `${box} fills ${Math.max(...seen)}`); assert.ok(D > box[0], "the camera stands outside the box"); }
    else assert.ok(D > 0);
  }
});

test("explode: nothing moves at 0, at 1 every part lies along its own way out", () => {
  const rows = [
    { solid: "a", way: [0, 0, 1], step: 0, centre: [5, 0, 0], home: [0, 0, 0] },
    { solid: "b", way: [0.6, 0.8, 0], step: 7, centre: [5, 0, 0], home: [0, 0, 0] },
    { solid: "R_b", way: [0.6, 0.8, 0], step: 7, centre: [5, 0, 0], home: [0, 0, 0], mirrored: true },
    { solid: "c", way: null, centre: [0, -3, 0], home: [0, 0, 0] },
    { solid: "base", way: null, centre: [1, 1, 1], home: [1, 1, 1] },
  ];
  for (const v of explode(rows, 0, 60).values()) near(v, [0, 0, 0], 0);
  const at = explode(rows, 1, 60), len = (v) => Math.hypot(...v), half = explode(rows, 0.5, 60);
  near(at.get("a").map((x) => x / len(at.get("a"))), [0, 0, 1]);
  near(at.get("b"), [36, 48, 0]);                                            // the last one mounted goes the whole way
  near(at.get("R_b"), [-36, 48, 0]);                                         // the right copy goes to the other side
  near(at.get("c").map((x) => x / len(at.get("c"))), [0, -1, 0]);
  near(at.get("base"), [0, 0, 0]);
  assert.ok(len(at.get("a")) > 0 && len(at.get("a")) < 60, "what is mounted first must stay nearer, or stacked parts would not separate");
  for (const [n, v] of at) near(half.get(n), v.map((x) => x / 2));
});

test("a point stays on its part when the body moves", () => {
  const M = [[0, -1, 0, 10], [1, 0, 0, 20], [0, 0, 1, 30], [0, 0, 0, 1]];
  near(toWorld(M, [1, 2, 3]), [8, 21, 33]);
  near(onPart(M, [8, 21, 33]), [1, 2, 3]);
  near([distance([0, 0, 0], [3, 4, 12])], [13]);
});

// P of cameras.json, pixels calculated with numpy: p = P @ [x, y, z, 1]; p[:2] / p[2]
const CAMERAS = {
  full: { P: [[-2652.0205092514275, 1356.2329404694908, 49.369915379862995, 589991.1957540424], [-484.35281092624814, -541.1798137840575, -2918.4457612576507, 1408265.836834574], [-0.6184620081699918, -0.7857915254182124, 0.006035149646866135, 1024.121216659039]],
    centre: [637.5095525569208, 803.2925252558, 227.77897833632142],
    seen: [[[0, 0, 234], [586.5666895948382, 707.289981216584]], [[80, 20, 30], [423.76320927454765, 1325.3342495008808]], [[-60, -15, 300], [691.8139878215278, 530.2353926366173]]] },
  side2: { P: [[191.7930557225778, -3533.3876184620513, -23.718958515391165, 721916.1190609918], [567.435585123619, -66.33107205058343, -3511.3676448118017, 1686499.222082645], [0.9924077630317404, -0.11680044442750834, -0.038529054697380286, 1233.5616432078848]],
    seen: [[[0, 0, 234], [585.0053601825787, 706.2530138381975]], [[80, 20, 30], [508.5142197838001, 1241.140210144063]], [[-60, -15, 300], [649.6193630220508, 515.4031648646338]]] },
};

test("projection with P is that of Python within 0.1 px", () => {
  for (const { P, seen } of Object.values(CAMERAS)) for (const [x, uv] of seen) near(project(P, x), uv, 0.1);
});

test("the camera made from P puts a point on the same pixel through the matrices of the graphics card", () => {
  const W = 1024, H = 1536, times = (M, p) => M.map((r) => r.reduce((s, v, i) => s + v * p[i], 0));
  for (const { P, seen, centre } of Object.values(CAMERAS)) {
    const c = camera(P, W, H, 10, 5000);
    if (centre) near(c.position, centre, 1e-3);
    for (const [x, [u, v]] of seen) {
      const eye = times(c.view, [...x, 1]), clip = times(c.projection, eye);
      assert.ok(eye[2] < 0 && Math.abs(clip[2] / clip[3]) < 1, "in front of the camera and between near and far");
      near([(clip[0] / clip[3] + 1) / 2 * W - 0.5, (1 - clip[1] / clip[3]) / 2 * H - 0.5], [u, v], 0.1);      // pixel 0 is the middle of the first one
    }
    const R = c.view.slice(0, 3).map((r) => r.slice(0, 3));                    // a turn, not a mirror image: else every face would be inside out
    near([R[0][0] * (R[1][1] * R[2][2] - R[1][2] * R[2][1]) - R[0][1] * (R[1][0] * R[2][2] - R[1][2] * R[2][0]) + R[0][2] * (R[1][0] * R[2][1] - R[1][1] * R[2][0])], [1], 1e-6);
  }
});
