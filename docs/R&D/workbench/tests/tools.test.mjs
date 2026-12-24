// node --test "docs/R&D/workbench/tests/tools.test.mjs"
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import test from "node:test";
import { TOOLS, missing } from "../web/js/tools.js";

const files = TOOLS.map((t) => t.file);
// Asked by the page itself and by no tool: the light shapes are for the showcase, and for the workbench on a phone. If the file does not load, missing() names it without a tool.
const SHARED = ["light"];

test("a tool whose server part did not load is named with its reason", () => {
  const rows = missing({ files, broken_api: { api_steps: "ImportError: cannot import name 'x'" } });
  assert.deepEqual(rows.map((r) => [r.id, r.label]), [["steps", "Bước lắp"]]);
  assert.match(rows[0].why, /wb\/api_steps\.py.*ImportError: cannot import name 'x'/);
});

test("one server file can switch off several tools, and a script that is not there is named too", () => {
  assert.deepEqual(missing({ files, broken_api: { api_section: "x" } }).map((r) => r.id), ["section", "measure", "explode"]);
  const [r] = missing({ files: files.filter((f) => f !== "bed.js"), broken_api: {} });
  assert.equal(r.id, "bed"); assert.match(r.why, /web\/js\/bed\.js/);
});

test("a broken file that belongs to no tool is not kept back", () => {
  const [r] = missing({ files, broken_api: { api_new: "SyntaxError: x" } });
  assert.equal(r.id, null); assert.match(r.label + r.why, /api_new.*SyntaxError/);
});

test("nothing is reported when all is there", () => assert.deepEqual(missing({ files, broken_api: {} }), []));

test("every call of a tool to the server is covered by its api list, and every server file belongs to a tool or to the page itself", () => {
  const read = (f) => readFileSync(new URL(f, import.meta.url), "utf8"), wb = readdirSync(new URL("../wb/", import.meta.url)).filter((f) => /^api_.*\.py$/.test(f));
  const routes = wb.flatMap((f) => [...read(`../wb/${f}`).matchAll(/\("(?:GET|POST|PUT|PATCH|DELETE)", "(\/api\/\w+)/g)].map((m) => [m[1], f.slice(4, -3)]));
  const own = new Map(routes);
  assert.deepEqual([...new Set(own.values())].sort(), [...new Set([...TOOLS.flatMap((t) => t.api), ...SHARED])].sort());
  for (const t of TOOLS) {
    const asks = new Set([...read(`../web/js/${t.file}`).matchAll(/["`](\/api\/\w+)/g)].map((m) => own.get(m[1])).filter(Boolean));
    assert.deepEqual([...asks].sort(), [...t.api].sort(), t.file);
  }
});

test("every field written as HTML has a name of its own", () => {
  // <label>Text <output></output><input></label> names the output, not the input: a screen reader then says only "slider, 60"
  const folder = new URL("../web/js/", import.meta.url);
  const fields = readdirSync(folder).flatMap((f) => [...readFileSync(new URL(f, folder), "utf8").matchAll(/<(?:input|select|textarea)\b[^>]*>/g)].map((m) => [f, m[0]]));
  assert.ok(fields.length > 3);
  for (const [f, html] of fields) assert.match(html, /aria-label="[^"]+"/, `${f}: ${html}`);
});
