// node --test "docs/R&D/workbench/tests/versions.test.mjs"
import assert from "node:assert/strict";
import test from "node:test";
import { register } from "../web/js/versions.js";

class El extends EventTarget {                                                        // as much of a page element as the panel uses
  constructor(tag) { super(); Object.assign(this, { tag, kids: [], style: {}, attributes: {}, textContent: "", value: "", dataset: {} }); }
  append(...x) { this.kids.push(...x); }
  replaceChildren(...x) { this.kids = x; }
  setAttribute(k, v) { this.attributes[k] = v; }
  removeAttribute(k) { delete this.attributes[k]; }
  get options() { return this.kids.flatMap((k) => (k.tag === "optgroup" ? k.kids : [k])); }
  get all() { return [this, ...this.kids.flatMap((k) => k.all || [])]; }
  querySelectorAll(tag) { return this.all.filter((e) => e.tag === tag); }
}

test("the button that deletes a version says which one, also after the first press was taken back", async () => {
  globalThis.document = { createElement: (t) => new El(t) };
  globalThis.Option = class extends El { constructor(text, value) { super("option"); Object.assign(this, { textContent: text, value }); } };
  const body = new El("div"), calls = [];
  const v = (id, label) => ({ id, label, module: "tay", created: "2026-12-24 14:49", parts: 1, solids: 1, mb: 1, own_mb: 1, same: false, damaged: [] });
  const answer = { module: "tay", versions: [v(1, "trước"), v(2, "sau")], broken: [], recent: [], older: 0, back: null, used_mb: 2, limit_mb: 600 };
  let open;
  register({
    scene: { meshes: new Map(), ghosts: new Set(), highlight() {} }, selection: [], on() {}, emit() {}, status() {},
    panel(p) { open = p.open; return { body }; },
    api: { get: async () => answer, call: async (...a) => { calls.push(a.slice(0, 2)); } },
  });
  await open();
  const drop = body.querySelectorAll("button").filter((b) => b.textContent === "Xóa")[1], name = drop.attributes["aria-label"];
  assert.match(name, /Xóa bản lưu sau/);
  drop.onclick();
  assert.deepEqual([drop.textContent, drop.attributes["aria-label"], calls.length], ["Bấm lần nữa để xóa hẳn", undefined, 0]);
  drop.onblur();
  assert.deepEqual([drop.textContent, drop.attributes["aria-label"], calls.length], ["Xóa", name, 0]);
  drop.onclick(); drop.onclick();
  assert.deepEqual(calls, [["DELETE", "/api/versions/2"]]);
});
