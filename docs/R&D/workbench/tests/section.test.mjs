// node --test "docs/R&D/workbench/tests/section.test.mjs"
import assert from "node:assert/strict";
import test from "node:test";
import { cutSight } from "../web/js/geometry.js";

// What lies on the side the normal points to is taken away, so the filled face looks that way.
const robot = [0, 10, 230];                                                            // middle of the picture, off the plane
test("the filled face is seen from the side that was taken away, and only from there", () => {
  assert.equal(cutSight([1, 0, 0], 20, [900, 10, 230], robot), "seen");
  assert.equal(cutSight([1, 0, 0], 20, [-900, 10, 230], robot), "behind");
  assert.equal(cutSight([-1, 0, 0], -20, [-900, 10, 230], robot), "seen", "'Đổi phía' turns the face round");
  assert.equal(cutSight([-1, 0, 0], -20, [900, 10, 230], robot), "behind");
  assert.equal(cutSight([0, 0, 1], 100, [0, 600, 500], robot), "seen");
  assert.equal(cutSight([0, 0, 1], 100, [0, 600, 50], robot), "behind", "the camera stands lower than the cut and looks at the half that stays");
});

test("a camera on the right side that looks along the face sees next to nothing of it", () => {
  assert.equal(cutSight([1, 0, 0], 0, [60, 900, 230], robot), "edge");
  assert.equal(cutSight([1, 0, 0], 0, [0, 900, 230], robot), "behind");
});

test("where the camera stands counts, not where it looks: the plane may lie far from the middle of the picture", () => {
  assert.equal(cutSight([1, 0, 0], 80, [60, 900, 230], robot), "behind", "between the middle and the plane, still on the side that stays");
  assert.equal(cutSight([1, 0, 0], -80, [130, 900, 230], robot), "seen");
});
