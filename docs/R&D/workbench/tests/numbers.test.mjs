// node --test "docs/R&D/workbench/tests/numbers.test.mjs"
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import test from "node:test";
import { day, decimal, numberField, written } from "../web/js/numbers.js";

test("a comma and a point are the same decimal sign, never dropped", () => {
  for (const [text, v] of [["2,5", 2.5], ["2.5", 2.5], ["0,45", 0.45], [",5", 0.5], ["3,", 3], [" 12 ", 12], ["-1,25", -1.25], ["\u22121,25", -1.25], ["1900", 1900]]) assert.equal(decimal(text), v, text);
});

test("what is not one number is no number, so that the field can say so", () => {
  for (const text of ["", " ", "2,5,1", "1.234,5", "1,234.5", "2 5", "2,5 mm", "abc", "1e3", "-", ","]) assert.ok(Number.isNaN(decimal(text)), text);
});

test("numbers are written with a comma and come back the same", () => {
  for (const v of [0, 0.1, -2.5, 0.134, 1900, 0.1 + 0.2]) assert.ok(Math.abs(decimal(written(v)) - v) < 1e-6);
  assert.equal(written(2.5), "2,5");
  assert.equal(written(""), "");
});

test("a point typed into a field becomes a comma when the field is left, and nonsense stays to be corrected", () => {
  globalThis.document = { createElement: () => new EventTarget() };
  const f = numberField({ value: 2.5 }), type = (text) => { f.value = text; f.dispatchEvent(new Event("change")); return f.value; };
  assert.equal(f.value, "2,5");
  assert.equal(type("0.3"), "0,3");
  assert.equal(f.number, 0.3);
  assert.equal(type("0,3"), "0,3");
  assert.equal(type("1.2.3"), "1.2.3");
  assert.equal(type(""), "");
});

test("no script of the page uses a field of type number", () => {
  const folder = new URL("../web/js/", import.meta.url);
  for (const f of readdirSync(folder)) assert.ok(!/type: "number"/.test(readFileSync(new URL(f, folder), "utf8")), f);
});

test("a day is written the Vietnamese way, and what is no day stays", () => {
  assert.equal(day("2026-12-24 06:54"), "24/12/2026 06:54");
  for (const t of ["", "hôm qua"]) assert.equal(day(t), t);
});
