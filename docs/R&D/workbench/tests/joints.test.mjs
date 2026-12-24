// node --test "docs/R&D/workbench/tests/joints.test.mjs"
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { grouped, jointLabel } from "../web/js/joints.js";

const J = (...names) => Object.fromEntries(names.map((n) => [n, { moves: true }]));
const both = (...names) => names.flatMap((n) => ["L", "R"].map((s) => `${s}.${n}`));
const LEG = ["hip_pitch", "hip_roll", "knee", "ankle_pitch", "ankle_roll"], ARM = ["shoulder_pitch", "shoulder_roll", "arm_twist", "elbow", "wrist"], ONCE = ["waist_yaw", "crunch", "neck_yaw", "neck_pitch"];

test("a whole robot: head and body, then arms, then legs, every joint once", () => {
  const g = grouped(J(...both(...LEG), "waist_yaw", ...both(...ARM), "crunch", "neck_yaw", "neck_pitch"));
  assert.deepEqual([...g.keys()], ["Đầu và thân", "Tay trái", "Tay phải", "Chân trái", "Chân phải"]);
  assert.deepEqual(g.get("Đầu và thân"), ONCE);
  assert.deepEqual(g.get("Tay phải"), ARM.map((n) => `R.${n}`));
  assert.equal([...g.values()].flat().length, 24);
});

test("a joint that moves nothing here stands last, and an unknown joint is not called a leg", () => {
  const g = grouped({ ...J(...both(...LEG)), waist_yaw: { moves: false } });
  assert.deepEqual([...g.keys()], ["Chân trái", "Chân phải", "Giữa thân"]);
  assert.deepEqual([...grouped(J("L.wing")).keys()], ["Bên trái"]);
  assert.deepEqual([...grouped(J("lid")).keys()], ["Khớp của cụm"], "a box has no waist");
});

test("every joint has a Vietnamese name, the same on the page and in the texts of the server", () => {
  const py = readFileSync(new URL("../wb/vi.py", import.meta.url), "utf8"), table = py.slice(py.indexOf("JOINTS = "), py.indexOf("}", py.indexOf("JOINTS = ")));
  const server = Object.fromEntries([...table.matchAll(/(\w+)="([^"]+)"|"(\w+)": "([^"]+)"/g)].map((m) => [m[1] || m[3], m[2] || m[4]]));
  for (const n of [...LEG, ...ARM, ...ONCE]) {
    assert.ok(server[n], `wb/vi.py: ${n}`);
    assert.equal(jointLabel(n).toLowerCase(), server[n].toLowerCase());
  }
  assert.equal(jointLabel("L.elbow"), "Khuỷu tay trái");
});
