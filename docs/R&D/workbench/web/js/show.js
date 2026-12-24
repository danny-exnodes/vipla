// The showcase: one film in five chapters that the visitor may take in hand at any moment.
// studio.js draws, film.js says what is where at which moment, light.js brings the shapes. Here: data, camera, hands, texts.
import * as THREE from "three";
import { get, post } from "./api.js";
import { CHAPTERS, arrived, between, clamp, count, ease, handleAt, isRobot, isServo, mix, motion, out, stepAt } from "./film.js";
import { camera as pictureCamera } from "./geometry.js";
import { shapes } from "./light.js";
import { Studio } from "./studio.js";

const $ = (id) => document.getElementById(id);
const BEHIND = 0.9, WAIT = 4000, GAP = 1.1;                                            // s to go from chapter to chapter; ms the film waits for the hand to come back
const HOME = -38, FAR = 1026;                                                          // degrees, mm: where the concept camera stands when a module has none
const rad = (d) => (d * Math.PI) / 180, Z = new THREE.Vector3(0, 0, 1);
const calm = matchMedia("(prefers-reduced-motion: reduce)"), phone = matchMedia("(max-width: 760px), (pointer: coarse)").matches;
const vi = (n) => n.toLocaleString("vi-VN");

let studio = null, model = null, facts = null, solids = [], picture = null, film = null, ways = null, steps = 0;
let list = CHAPTERS, now = 0, t = 0, u = 0, playing = !calm.matches, held = 0, on = false, frame = 0, last = 0, ready = false;
let from = null, blend = 1, shown = null, rows = null, seenEye = null;
const hand = { az: 0, el: 0, zoom: 1, wipe: false }, free = { l: 0, t: 0, r: 1, b: 1 };

// ------------------------------------------------------------------ data
async function open() {
  const stage = $("stage"), told = (x) => { const k = x.of ? x.got / x.of : 0; load(k, x.made !== undefined ? "Ảnh concept. Đang chuẩn bị mô hình 3D" : `Ảnh concept. Đang tải mô hình 3D, ${Math.round(100 * k)} %`); };
  const m = await get("/api/model");
  if (!isRobot(m)) { opened = null; $("to-work").click(); return; }
  const [s, c, e] = await Promise.all([shapes(phone ? "phone" : "fine", told), get("/api/concept").catch(() => null), get("/api/explode").catch(() => null)]);
  model = m; ways = e?.ways || {}; steps = Math.max(0, ...Object.values(ways).map((w) => w.step + 1));
  load(1, "Ảnh concept. Đang dựng mô hình 3D");
  await new Promise((r) => setTimeout(r, 30));
  studio = new Studio(stage, { phone });
  studio.build(m, s, (x, p) => p.mounted && p.module !== "stand");
  solids = studio.solids;
  facts = { ...count(m), steps, height: 0 };
  setup();
  const v = c?.views?.find((x) => x.name === "full");
  if (v) picture = v; else $("poster").hidden = true;
  list = CHAPTERS.filter((x) => (x.id !== "concept" || picture) && (x.id !== "build" || steps) && (x.id !== "motion" || facts.joints));
  chapters(); measure();
  if (facts.joints) {
    const q = motion(m.joints);
    post("/api/light/poses", { poses: q }).then((r) => { if (r.forbidden.length) throw new Error("tư thế ngoài giới hạn"); moves(r); dirty(); })
      .catch((x) => { console.warn("showcase without motion:", x.message); drop("motion"); });
  }
  studio.render();                                                                     // compiles the materials while the picture still stands
  ready = true; shown = null; from = null; blend = 1; last = 0;
  document.documentElement.dataset.ready = "";
  $("handle").disabled = false;
  go(0, true);
  if (picture && !calm.matches) { place("whole", 0, studio.rows); from = { rows: Float32Array.from(studio.rows), eye: pictureEye() }; blend = 0; }      // the model first stands exactly where it stands in the picture
  dirty();
}
function drop(id) { const at = list[now].id; list = list.filter((x) => x.id !== id); chapters(); now = Math.max(0, list.findIndex((x) => x.id === at)); if (at === id) go(now); mark(); }
function load(k, text) { $("handle").style.setProperty("--u", k); $("fact").textContent = text; }

// What the film needs of every solid, once
const WAYS = [-1, 0, 1].flatMap((x) => [-1, 0, 1].flatMap((y) => [-1, 0, 1].map((z) => [x, y, z]))).filter((d) => d.some(Boolean));
function outermost(list) {                                                             // of the solids of one body: the furthest corner in 26 directions. Its box would be far too big once it is turned
  const far = WAYS.map(() => -Infinity), at = WAYS.map(() => [0, 0, 0]);
  for (const s of list) for (let P = s.shape.position, i = 0, k = s.mirrored ? -1 : 1; i < P.length; i += 9) {
    const x = k * P[i], y = P[i + 1], z = P[i + 2];
    for (let j = 0; j < WAYS.length; j++) { const d = x * WAYS[j][0] + y * WAYS[j][1] + z * WAYS[j][2]; if (d > far[j]) { far[j] = d; at[j] = [x, y, z]; } }
  }
  return at;
}
function setup() {
  const all = solids.map((s) => s.box), low = Math.min(...all.map((b) => b[2])), high = Math.max(...all.map((b) => b[5])), bodies = new Map();
  for (const s of solids) { const b = bodies.get(s.body); if (!b) bodies.set(s.body, [...s.box]); else for (let i = 0; i < 6; i++) b[i] = (i < 3 ? Math.min : Math.max)(b[i], s.box[i]); }
  facts.height = high - low; facts.low = low; facts.high = high; facts.bodies = bodies;
  for (const s of solids) {
    const w = ways[s.part.name], b = s.box, c = [0, 1, 2].map((i) => (b[i] + b[i + 3]) / 2), B = bodies.get(s.body), side = s.mirrored ? -1 : 1;
    let v = w?.way ? [side * w.way[0], w.way[1], w.way[2]] : c.map((x, i) => x - (B[i] + B[i + 3]) / 2);
    const l = Math.hypot(...v);
    s.way = l > 1e-6 ? v.map((x) => x / l) : [0, 0, 1];
    s.step = w ? w.step : 0; s.high = clamp((c[2] - low) / (high - low)); s.servo = isServo(s.part);
  }
  facts.rest = extent((s) => s.box);
  facts.apart = Array.from({ length: 21 }, (_, i) => extent((s) => { const k = i / 20; if (!s.shell) return s.box; if (gone(s, k) < 0.12) return null; const v = apart(s, k); return s.box.map((x, j) => x + v[j % 3] + (j % 3 === 2 ? raised(k) : 0)); }));
  facts.built = Array.from({ length: 41 }, (_, i) => extent((s) => (arrived(s.step, steps, i / 40) > 0.6 ? s.box : null)));
  for (const T of ["apart", "built"]) for (let k = 0; k < 3; k++) facts[T] = facts[T].map((e, i, a) => e.map((x, j) => (a[Math.max(0, i - 1)][j] + x + a[Math.min(a.length - 1, i + 1)][j]) / 3));
}
function extent(box) {                                                          // [half width, half depth, bottom, top]
  const e = [0, 0, Infinity, -Infinity];
  for (const s of solids) {
    const b = box(s);
    if (!b) continue;
    e[0] = Math.max(e[0], Math.abs(b[0]), Math.abs(b[3])); e[1] = Math.max(e[1], Math.abs(b[1]), Math.abs(b[4]));
    e[2] = Math.min(e[2], b[2]); e[3] = Math.max(e[3], b[5]);
  }
  if (e[2] > e[3]) return [60, 60, facts.low, facts.low + 200];
  const mid = (e[2] + e[3]) / 2, half = Math.max((e[3] - e[2]) / 2, 0.24 * facts.height);  // the first pieces are not blown up to fill the picture
  return [e[0], e[1], mid - half - facts.low, mid + half - facts.low];
}
// Answer of /api/light/poses -> per pose: three rows of the matrix of every body, feet on the floor and where they stood
function moves(r) {
  const at = new Map(r.bodies.map((n, i) => [n, i])), names = [...facts.bodies.keys()], feet = names.filter((n) => facts.bodies.get(n)[2] < facts.low + 8);
  const places = r.m.map((M) => names.map((n) => (at.has(n) ? M[at.get(n)] : [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0])));
  const put = (A, p) => [0, 4, 8].map((k) => A[k] * p[0] + A[k + 1] * p[1] + A[k + 2] * p[2] + A[k + 3]), middle = (b) => [0, 1, 2].map((i) => (b[i] + b[i + 3]) / 2);
  const edge = new Map(names.map((n) => [n, outermost(solids.filter((s) => s.body === n))])), extents = [], matrices = places.map((P) => {
    const low = Math.min(...feet.flatMap((n) => edge.get(n).map((c) => put(P[names.indexOf(n)], c)[2])));
    const off = [0, 1].map((a) => feet.reduce((s, n) => s + middle(facts.bodies.get(n))[a] - put(P[names.indexOf(n)], middle(facts.bodies.get(n)))[a], 0) / feet.length);
    const shift = [...off, facts.low - low], e = [0, 0, 0, 0], flat = new Float32Array(12 * names.length);
    names.forEach((n, i) => {
      const A = [...P[i]];
      for (let a = 0; a < 3; a++) A[4 * a + 3] += shift[a];
      flat.set(A, 12 * i);
      for (const c of edge.get(n)) { const w = put(A, c); e[0] = Math.max(e[0], Math.abs(w[0])); e[1] = Math.max(e[1], Math.abs(w[1])); e[3] = Math.max(e[3], w[2] - facts.low); }
    });
    extents.push(e);
    return flat;
  });
  let E = extents;
  for (let k = 0; k < 6; k++) E = E.map((e, i, a) => e.map((x, j) => (a[Math.max(0, i - 1)][j] + x + a[Math.min(a.length - 1, i + 1)][j]) / 3));
  film = { matrices, extents: E.map((e, i) => e.map((x, j) => Math.max(x, extents[i][j] * 0.97))), index: new Map(names.map((n, i) => [n, i])), one: new Float32Array(12 * names.length) };
}

// ------------------------------------------------------------------ what is where. R: 16 numbers per solid, as studio.js wants them
const ONE = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0];
const apart = (s, k) => { const g = out(own(s, k)) * (62 + 45 * ((s.step || 0) / Math.max(steps, 1))); return s.way.map((x) => x * g); };
const own = (s, k) => clamp((k - 0.3 * (1 - s.high)) / 0.7), gone = (s, k) => 1 - ease((own(s, k) - 0.45) / 0.5), raised = (k) => 62 * Math.sin(Math.PI * clamp(k / 0.9)) ** 2;      // the robot goes up while the soles come off below it
function place(id, k, R) {
  if (id === "motion" && film) between(film.matrices, k, film.one);
  for (let i = 0; i < solids.length; i++) {
    const s = solids[i], o = 16 * i;
    let v = null, see = 1, glow = 0, bare = 0;
    if (id === "motion" && film) { const b = 12 * film.index.get(s.body); for (let j = 0; j < 12; j++) R[o + j] = film.one[b + j]; } else for (let j = 0; j < 12; j++) R[o + j] = ONE[j];
    if (id === "inside") {
      if (s.shell) { v = apart(s, k); see = gone(s, k); }
      else { const e = ease((k - 0.25) / 0.5); if (s.servo) glow = e; else bare = 0.32 * e; }
      R[o + 11] += raised(k);
    } else if (id === "build") {
      const a = arrived(s.step, steps, k), g = 95 * (1 - out(a / 0.85));
      see = ease(a / 0.3); v = s.way.map((x) => x * g); glow = a > 0 && a < 1 ? 0.7 * Math.sin(Math.PI * a) ** 2 : 0;
    }
    if (v) { R[o + 3] += v[0]; R[o + 7] += v[1]; R[o + 11] += v[2]; }
    R[o + 11] -= facts.low;
    R[o + 12] = see; R[o + 13] = glow; R[o + 14] = bare;
  }
}
const table = (T, k) => { const x = clamp(k) * (T.length - 1), i = Math.min(Math.floor(x), T.length - 2), f = x - i; return T[i].map((a, j) => mix(a, T[i + 1][j], f)); };

// ------------------------------------------------------------------ camera
// {az, el: degrees, D: mm from the middle, mid: height of the middle, lean: turn away from looking at the middle, f, g: focal length in px across and upright, px, py: where the axis meets the screen}
const turned = (az, el) => {
  const back = new THREE.Vector3(-Math.sin(rad(az)) * Math.cos(rad(el)), Math.cos(rad(az)) * Math.cos(rad(el)), Math.sin(rad(el))), right = new THREE.Vector3().crossVectors(Z, back).normalize();
  return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(right, new THREE.Vector3().crossVectors(back, right), back));
};
function eyeOf(id, k) {
  if (id === "concept" && picture) return pictureEye();
  const w = { whole: [HOME + 360 * k, 5 + 4 * Math.sin(Math.PI * k)], motion: [HOME + 8 + 62 * ease(k), 7], inside: [HOME + 4 + 70 * k, 8], build: [HOME - 30 + 100 * k, 14 - 7 * k] }[id] || [HOME, 6];
  const e = id === "motion" && film ? table(film.extents, k) : id === "inside" ? table(facts.apart, k) : id === "build" ? table(facts.built, k) : facts.rest;
  const a = rad(w[0]), wide = Math.abs(Math.cos(a)) * e[0] + Math.abs(Math.sin(a)) * e[1], deep = Math.abs(Math.sin(a)) * e[0] + Math.abs(Math.cos(a)) * e[1];
  const D = FAR + 150, near = D - 0.5 * deep, tall = e[3] - e[2];
  const f = near * Math.min((free.b - free.t) / (tall * 1.06), (free.r - free.l) / (2 * wide * 1.03));
  return { az: w[0], el: w[1], D, mid: (e[2] + e[3]) / 2, lean: new THREE.Quaternion(), f, g: f, px: (free.l + free.r) / 2, py: (free.t + free.b) / 2 };
}
let inPicture = null;
function pictureEye() {                                                                // the camera that took the picture, for the picture as it lies on the screen
  const [w, h] = picture.size, r = free.picture, s = r.w / w;
  if (!inPicture) {
    const c = pictureCamera(picture.P, w, h, 1, 10), V = c.view, q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().set(...V.flat()).transpose()), mid = facts.height / 2;
    const d = [c.position[0], c.position[1], c.position[2] - facts.low - mid], D = Math.hypot(...d), az = (Math.atan2(-d[0], d[1]) * 180) / Math.PI, el = (Math.asin(d[2] / D) * 180) / Math.PI, K = c.projection;
    inPicture = { az, el, D, mid, lean: turned(az, el).invert().multiply(q), f: (K[0][0] * w) / 2, g: (K[1][1] * h) / 2, px: ((1 - K[0][2]) * w) / 2, py: ((1 + K[1][2]) * h) / 2 };
  }
  const e = inPicture;
  return { ...e, f: e.f * s, g: e.g * s, px: r.l + e.px * s, py: r.t + e.py * s };
}
const nearest = (a, b) => b + 360 * Math.round((a - b) / 360);                         // b, whole turns added, next to a
function look(e) {
  const W = innerWidth, H = innerHeight, az = e.az + hand.az, el = clamp(e.el + hand.el, -4, 80), q = turned(az, el), back = new THREE.Vector3(0, 0, 1).applyQuaternion(q);
  q.multiply(e.lean);
  const z = hand.zoom;
  studio.look({ position: back.multiplyScalar(e.D).add(new THREE.Vector3(0, 0, e.mid)), turn: q, lens: [(2 * e.f * z) / W, (2 * e.g * z) / H, 1 - (2 * e.px) / W, (2 * e.py) / H - 1], around: rad(az) });
}

// ------------------------------------------------------------------ a frame
function paint(final) {
  const c = list[now], k = ease(blend), R = studio.rows;
  place(c.id, u, R);
  let e = eyeOf(c.id, u);
  if (from && blend < 1) {
    for (let i = 0; i < R.length; i++) R[i] = mix(from.rows[i], R[i], k);
    const a = from.eye, b = e;
    e = { lean: a.lean.clone().slerp(b.lean, k), az: mix(nearest(b.az, a.az), b.az, k) };
    for (const x of ["el", "D", "mid", "px", "py"]) e[x] = mix(a[x], b[x], k);
    for (const x of ["f", "g"]) e[x] = Math.exp(mix(Math.log(a[x]), Math.log(b[x]), k));
  } else from = null;
  shown = { rows: R, eye: e };
  studio.changed(0);
  look(e);
  studio.render(final);
  overlay(c, k);
}
function overlay(c, k) {                                                               // the concept picture over the model, the word behind it
  const on = c.id === "concept" ? k : from?.id === "concept" ? 1 - k : first > 0 ? first : 0, turnedAway = clamp(1 - (Math.abs(hand.az) + Math.abs(hand.el) + 40 * Math.abs(hand.zoom - 1)) / 5);
  const p = $("poster"), x = c.id === "concept" ? mix(free.l, free.r, u) : innerWidth;
  p.style.opacity = first > 0 ? first : on * turnedAway;
  p.style.clipPath = first > 0 || c.id !== "concept" ? "none" : `inset(0 ${Math.max(0, free.picture.l + free.picture.w - x)}px 0 0)`;
  $("wipe").style.opacity = c.id === "concept" ? k * turnedAway : 0;
  $("wipe").style.transform = `translateX(${x}px)`;
  $("mast").style.opacity = c.id === "whole" ? (1 - first) * (from ? k : 1) : from?.id === "whole" ? 1 - k : 0;
}
let first = 1;                                                                         // 1: the picture still covers the model
function tick(time) {
  frame = 0;
  if (!on || !ready) return;
  const dt = last ? Math.min((time - last) / 1000, 0.1) : 0.016, busy = hands.size > 0 || sliding;
  last = time;
  const waiting = busy || time < held;
  let more = false;
  if (first > 0) { first = calm.matches ? 0 : Math.max(0, first - dt / 1.4); more = true; if (!first) held = 0; }
  else if (blend < 1) { blend = calm.matches ? 1 : Math.min(1, blend + dt / BEHIND); more = true; }
  if (!waiting) {                                                                       // the camera goes back to its way
    const k = Math.exp(-dt * 2.6);
    if (hand.az || hand.el || hand.zoom !== 1) {
      if (playing) { hand.az *= k; hand.el *= k; hand.zoom = 1 + (hand.zoom - 1) * k; more = true; }
      if (Math.abs(hand.az) + Math.abs(hand.el) + Math.abs(hand.zoom - 1) < 0.02) { hand.az = hand.el = 0; hand.zoom = 1; }
    }
    if (playing && !first) {
      t += dt; more = true;
      if (t >= list[now].seconds) go((now + 1) % list.length); else u = handleAt(list[now].id, t);
    }
  } else if (time < held) more = playing;
  paint(!more && !busy); say();
  pace(dt, more);
  if (more || busy) dirty(); else last = 0;
}
export function dirty() { if (!frame && on && ready) frame = requestAnimationFrame(tick); }

// Slow device: fewer pixels first, then no mirror in the floor
let ratio = Math.min(devicePixelRatio || 1, 2), slow = 0, fast = 0;
function pace(dt, more) {
  if (!more || blend < 1) return;
  if (dt > 0.036) slow++; else fast++;
  if (slow + fast < 45) return;
  if (slow > 25) { if (ratio > 1.25) { ratio = Math.max(1.25, ratio - 0.35); measure(); } else if (studio.mirrored !== false) { studio.mirrored = false; studio.floor.material.uniforms.shine.value = 0; } }
  slow = fast = 0;
}

// ------------------------------------------------------------------ chapters and texts
export function go(i, at_once = false) {
  if (!ready) return;
  if (!at_once && shown) from = { rows: Float32Array.from(shown.rows), eye: { ...shown.eye, az: shown.eye.az + hand.az, el: shown.eye.el + hand.el, f: shown.eye.f * hand.zoom, g: shown.eye.g * hand.zoom }, id: list[now].id };
  hand.az = hand.el = 0; hand.zoom = 1;
  now = i; t = 0; blend = at_once ? 1 : 0; held = 0;
  u = calm.matches || !playing ? still(list[i].id) : handleAt(list[i].id, 0);
  if (!playing) t = timeOf(list[i].id, u);
  const h = $("line"), c = list[i];
  h.textContent = c.line(facts);
  $("say").classList.remove("in"); void $("say").offsetWidth; $("say").classList.add("in");
  $("hint").textContent = c.handle; $("handle").setAttribute("aria-label", c.handle);
  mark(); say(); dirty();
}
const still = (id) => ({ whole: 0, motion: 0.75, inside: 0.85, build: 0.6, concept: 0.5 })[id];
function timeOf(id, k) {                                                                // moment of the film at which the handle is nearest to k
  const T = list.find((c) => c.id === id).seconds;
  let best = 0, off = 9;
  for (let x = 0; x <= T; x += 0.05) { const d = Math.abs(handleAt(id, x) - k); if (d < off - 1e-6) { off = d; best = x; } }
  return best;
}
let said = "", spoken = "";
function say() {
  const c = list[now], n = facts, s = $("handle");
  const text = { whole: () => `${vi(n.pieces)} mảnh, ${n.joints} khớp, ${n.servos} servo`, motion: () => "Tư thế trong giới hạn của khớp", inside: () => "Vàng: servo", build: () => `Bước ${stepAt(steps, u)} / ${steps}`, concept: () => "Trái: ảnh concept. Phải: mô hình 3D" }[c.id]();
  if (text !== said) { $("fact").textContent = said = text; $("fact").classList.toggle("runs", c.id === "build"); }
  const read = c.id === "build" ? text : `${Math.round(100 * u)} %`;
  if (read !== spoken) s.setAttribute("aria-valuetext", spoken = read);
  s.value = u; s.style.setProperty("--u", u);
  $("chapters").children[now]?.style.setProperty("--done", playing ? clamp(t / c.seconds) : 1);
}
function chapters() {
  $("chapters").replaceChildren(...list.map((c, i) => {
    const b = document.createElement("button");
    b.textContent = c.tab; b.onclick = () => go(i);
    return b;
  }));
}
function mark() { [...$("chapters").children].forEach((b, i) => { b.toggleAttribute("aria-current", i === now); if (i === now) b.setAttribute("aria-current", "true"); b.style.setProperty("--done", 0); }); }
function run(yes) {
  playing = yes;
  $("play").setAttribute("aria-label", yes ? "Dừng phim" : "Chạy phim"); $("play").classList.toggle("on", yes);
  held = 0; if (yes) t = timeOf(list[now].id, u);
  dirty();
}

// ------------------------------------------------------------------ hands
const hands = new Map();
let sliding = false, apartAt = 0;
function hold() { held = performance.now() + WAIT; }
function wire() {
  const s = $("stage"), h = $("handle");
  s.addEventListener("pointerdown", (e) => {
    if (!ready || (e.pointerType === "mouse" && e.button)) return;
    s.setPointerCapture(e.pointerId); hands.set(e.pointerId, [e.clientX, e.clientY]);
    hand.wipe = hands.size === 1 && list[now].id === "concept" && Math.abs(e.clientX - mix(free.l, free.r, u)) < 34;
    apartAt = 0; hold(); dirty();
  });
  s.addEventListener("pointermove", (e) => {
    const p = hands.get(e.pointerId);
    if (!p) return;
    const dx = e.clientX - p[0], dy = e.clientY - p[1];
    hands.set(e.pointerId, [e.clientX, e.clientY]);
    if (hands.size === 2) {
      const [a, b] = [...hands.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]);
      if (apartAt) hand.zoom = clamp((hand.zoom * d) / apartAt, 0.8, 4);
      apartAt = d;
    } else if (hand.wipe) { u = clamp((e.clientX - free.l) / (free.r - free.l)); t = timeOf("concept", u); }
    else { const k = 230 / Math.min(innerWidth, 900) / Math.sqrt(hand.zoom); hand.az -= dx * k; hand.el = clamp(hand.el + dy * k * 0.7, -30, 75); }
    hold(); dirty();
  });
  const up = (e) => { hands.delete(e.pointerId); apartAt = 0; hand.wipe = false; hold(); dirty(); };
  s.addEventListener("pointerup", up); s.addEventListener("pointercancel", up);
  s.addEventListener("wheel", (e) => { if (!ready || e.ctrlKey) return; e.preventDefault(); hand.zoom = clamp(hand.zoom * Math.exp(-e.deltaY / 900), 0.8, 4); hold(); dirty(); }, { passive: false });
  s.addEventListener("dblclick", () => { hand.az = hand.el = 0; hand.zoom = 1; dirty(); });
  s.addEventListener("keydown", (e) => {                                                // Shift and arrows turn, + and - go closer
    const k = { ArrowLeft: [12, 0], ArrowRight: [-12, 0], ArrowUp: [0, 8], ArrowDown: [0, -8] }[e.key];
    if (e.shiftKey && k) { hand.az += k[0]; hand.el = clamp(hand.el + k[1], -30, 75); }
    else if (e.key === "+" || e.key === "=") hand.zoom = clamp(hand.zoom * 1.15, 0.8, 4); else if (e.key === "-") hand.zoom = clamp(hand.zoom / 1.15, 0.8, 4); else return;
    e.preventDefault(); e.stopPropagation(); hold(); dirty();
  });
  h.addEventListener("input", () => { u = +h.value; t = timeOf(list[now].id, u); blend = Math.max(blend, 0.5); hold(); dirty(); });
  h.addEventListener("pointerdown", () => { sliding = true; }); for (const x of ["pointerup", "pointercancel", "change"]) h.addEventListener(x, () => { sliding = false; hold(); dirty(); });
  $("play").onclick = () => run(!playing);
  addEventListener("keydown", (e) => {
    if (!on || !ready || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || e.target.matches("input")) return;
    if (e.key === "ArrowRight") go((now + 1) % list.length); else if (e.key === "ArrowLeft") go((now + list.length - 1) % list.length);
    else if (e.key === " " && !e.target.matches("button")) run(!playing); else return;
    e.preventDefault();
  });
  let sx = null;                                                                       // a swipe over the text: next or last chapter
  $("desk").addEventListener("pointerdown", (e) => { sx = e.target.closest("input, button") ? null : [e.clientX, e.clientY]; });
  addEventListener("pointerup", (e) => { if (!sx) return; const d = e.clientX - sx[0]; if (Math.abs(d) > 40 && Math.abs(d) > 1.5 * Math.abs(e.clientY - sx[1])) go((now + (d < 0 ? 1 : list.length - 1)) % list.length); sx = null; });
  new ResizeObserver(() => { measure(); dirty(); }).observe($("show"));
  calm.addEventListener("change", () => run(!calm.matches));
}
// The part of the screen that is free for the robot: #room in the page, laid out by the style sheet
function measure() {
  const r = $("room").getBoundingClientRect(), p = $("poster").getBoundingClientRect();
  if (!r.width) return;
  Object.assign(free, { l: r.left, t: r.top, r: r.right, b: r.bottom, picture: { l: p.left, t: p.top, w: p.width, h: p.height } });
  studio?.resize(innerWidth, innerHeight, ratio);
}

// ------------------------------------------------------------------ the page
let opened = null;
export function start() {
  on = true; last = 0;
  if (!opened) {
    wire(); $("play").classList.toggle("on", playing); $("play").setAttribute("aria-label", playing ? "Dừng phim" : "Chạy phim");
    opened = open().catch((e) => { console.error(e); $("fact").textContent = "Ảnh concept. Chưa tải được mô hình 3D, hãy mở lại trang."; $("show").classList.add("failed"); });
  }
  measure(); dirty();
  return opened;
}
export function stop() { on = false; cancelAnimationFrame(frame); frame = 0; }
export const state = () => ({ ready, chapter: list[now].id, u, t, playing, ratio, info: studio?.renderer.info.render, first });
export function set(id, k) { const i = list.findIndex((c) => c.id === id); run(false); go(i, true); u = k; first = 0; t = timeOf(id, k); dirty(); }        // for pictures and tests
