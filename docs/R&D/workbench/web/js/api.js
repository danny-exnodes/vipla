// Calls to the server, and the queue that keeps a slider from flooding it.
export async function call(method, path, body) {
  let r;
  try {
    r = await fetch(path, { method, headers: body ? { "Content-Type": "application/json" } : {}, body: body && JSON.stringify(body) });
  } catch {
    throw new Error("không liên lạc được với máy chủ của trang. Cửa sổ lệnh chạy trang có thể đã đóng: mở lại nó rồi tải lại trang này");
  }
  if (r.ok) return r;
  const text = await r.text();
  let said;
  try { said = JSON.parse(text).error; } catch { /* not ours */ }
  throw new Error(said || `máy chủ trả lời ${r.status}`);
}
export const get = async (path) => (await call("GET", path)).json();
export const post = async (path, body = {}) => (await call("POST", path, body)).json();
export const patch = async (path, body = {}) => (await call("PATCH", path, body)).json();

export async function mesh(sha) {
  const b = await (await call("GET", `/api/mesh/${sha}`)).arrayBuffer();
  const [v, t] = new Uint32Array(b, 0, 2);
  return { vertices: new Float32Array(b, 8, 3 * v), triangles: new Uint32Array(b, 8 + 12 * v, 3 * t) };
}

// One question at a time, `gap` ms apart, always the newest one. An answer that was cancelled meanwhile is dropped.
export function latest(ask, done, fail, gap = 0) {
  let next = null, busy = false, last = -Infinity, timer = 0, round = 0;
  async function pump() {
    if (busy || timer || !next) return;
    const wait = last + gap - performance.now();
    if (wait > 0) { timer = setTimeout(() => { timer = 0; pump(); }, wait); return; }
    const { arg } = next, mine = round;
    next = null; busy = true; last = performance.now();
    try {
      const r = await ask(arg);
      if (mine === round) done(r, arg);
    } catch (e) {
      if (mine === round) fail(e, arg);
    } finally {
      busy = false;
      pump();
    }
  }
  return {
    run(arg) { next = { arg }; pump(); },
    cancel() { round++; next = null; },
    get idle() { return !busy && !next; },
  };
}
