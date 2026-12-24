// Light shapes: one gzip stream with every shape of the module (wb/api_light.py), read while it arrives.
import { call, get } from "./api.js";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const row = (b, at, n, i) => b[at + i] | (b[at + n + i] << 8);                         // two rows of bytes, the low ones first

// Bytes of one shape -> {position: Float32Array 3 per corner, normal: Int16Array 4 per corner (the last is free), index: Uint32Array}
export function unpack(b, { v, t, origin, step }) {
  const position = new Float32Array(3 * v), normal = new Int16Array(4 * v), index = new Uint32Array(3 * t), at = 6 * v, tri = 10 * v, n = 3 * t;
  for (let a = 0; a < 3; a++) for (let i = 0, x = 0; i < v; i++) { x = (x + row(b, 2 * a * v, v, i)) & 0xffff; position[3 * i + a] = origin[a] + step * x; }
  for (let i = 0; i < v; i++) {
    let x = row(b, at, v, i) / 2047.5 - 1, y = row(b, at + 2 * v, v, i) / 2047.5 - 1;
    const z = 1 - Math.abs(x) - Math.abs(y);
    if (z < 0) [x, y] = [(1 - Math.abs(y)) * (x < 0 ? -1 : 1), (1 - Math.abs(x)) * (y < 0 ? -1 : 1)];
    const k = 32767 / Math.hypot(x, y, z);
    normal[4 * i] = x * k; normal[4 * i + 1] = y * k; normal[4 * i + 2] = z * k;
  }
  for (let i = 0, next = 0; i < n; i++) { const p = next - (b[tri + i] | (b[tri + n + i] << 8) | (b[tri + 2 * n + i] << 16)); index[i] = p; if (p === next) next++; }
  return { position, normal, index };
}

// The bytes of a stream in pieces of the size that is asked for
export function reader(stream) {
  const r = stream.getReader();
  let have = [], size = 0;
  return async function take(n) {
    while (size < n) {
      const { value, done } = await r.read();
      if (done) throw new Error("đường truyền bị ngắt giữa chừng");
      have.push(value); size += value.length;
    }
    const out = new Uint8Array(n);
    let at = 0;
    while (at < n) {
      const c = have[0], k = Math.min(c.length, n - at);
      out.set(c.subarray(0, k), at); at += k;
      if (k === c.length) have.shift(); else have[0] = c.subarray(k);
    }
    size -= n;
    return out;
  };
}

// -> Map hash -> shape. tell({made: 0 to 1} while the server still makes them, {got, of} in bytes while they arrive)
export async function lightShapes(level, tell = () => {}) {
  let s = await get("/api/light");
  while (s.state === "running" && !s.levels[level].bytes) {
    tell({ made: s.done / s.total });
    await sleep(700);
    s = await get("/api/light");
  }
  if (!s.levels[level].bytes) throw new Error(s.error || "không có hình nhẹ");
  const of = s.levels[level].bytes, r = await call("GET", `/api/light/pack/${level}`), out = new Map();
  let got = 0;
  const counted = r.body.pipeThrough(new TransformStream({ transform(c, to) { got += c.length; tell({ got: Math.min(got, of), of }); to.enqueue(c); } }));
  const take = reader(counted.pipeThrough(new DecompressionStream("gzip")));
  const n = new DataView((await take(4)).buffer).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(await take(n)));
  out.mm = s.levels[level].mm;                                                         // how far a light shape may lie beside the exact one
  for (const h of head.shapes) out.set(h.sha, unpack(await take(10 * h.v + 9 * h.t), h));
  return out;
}

const asked = new Map();                                                               // both faces of the page share what was fetched
export function shapes(level, tell) {
  if (!asked.has(level)) asked.set(level, lightShapes(level, tell).catch((e) => { asked.delete(level); throw e; }));
  return asked.get(level);
}
