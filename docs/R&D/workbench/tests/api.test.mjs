// node --test "docs/R&D/workbench/tests/api.test.mjs"
import assert from "node:assert/strict";
import test from "node:test";
import { latest } from "../web/js/api.js";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

test("a slider that moves all the time is asked for at most 20 times a second, and its last value always arrives", async () => {
  const asked = [], shown = [];
  const q = latest(async (v) => { asked.push([v, performance.now()]); await sleep(5); return v; }, (r) => shown.push(r), assert.fail, 50);
  for (let i = 1; i <= 60; i++) { q.run(i); await sleep(5); }
  while (!q.idle) await sleep(5);
  for (let i = 1; i < asked.length; i++) assert.ok(asked[i][1] - asked[i - 1][1] >= 49);
  assert.equal(shown.at(-1), 60);
  assert.ok(shown.length > 3, "the picture must follow during the drag");
});

test("an answer that was overtaken is not shown", async () => {
  const shown = [];
  const q = latest(async (ms) => { await sleep(ms); return ms; }, (r) => shown.push(r), assert.fail);
  q.run(60);
  await sleep(10);
  q.cancel(); q.run(5);
  while (!q.idle) await sleep(5);
  assert.deepEqual(shown, [5]);
});

test("a failed question is told and the next one still goes out", async () => {
  const shown = [], failed = [];
  const q = latest(async (v) => { if (v < 0) throw new Error("no"); return v; }, (r) => shown.push(r), (e) => failed.push(e.message));
  q.run(-1); await sleep(5); q.run(1); await sleep(5);
  assert.deepEqual([shown, failed], [[1], ["no"]]);
});
