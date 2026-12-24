// What the showcase shows at which moment. Only numbers and texts, no picture, so that node can test it.
export const clamp = (v, a = 0, b = 1) => Math.min(Math.max(v, a), b);
export const ease = (x) => { x = clamp(x); return clamp(x * x * x * (x * (6 * x - 15) + 10)); };
export const out = (x) => 1 - (1 - clamp(x)) ** 3;
export const mix = (a, b, k) => a + (b - a) * k;

// ------------------------------------------------------------------ what is counted
// A servo is a part whose description begins with its type, like "Feetech STS3032, uncut" or "bought: Feetech SCS0009, …"; horns, clamps and covers of a servo do not.
export const isServo = (p) => /^(bought: *)?(\w+ )?(STS|SCS|SG|MG)\d+/.test(p.what);
// pieces: everything in the kit. armour: only what the robot wears, so without the plug that closes the socket of the stand.
export function count(model) {
  const parts = new Map(model.parts.map((p) => [p.name, p])), of = (f) => model.solids.filter((s) => f(parts.get(s.part))).length;
  return { pieces: model.solids.length, armour: of((p) => p.kind === "shell" && p.mounted), servos: of(isServo), joints: Object.values(model.joints).filter((j) => j.moves).length };
}

// The show speaks of the robot, its height and its name. A module that is only an arm or the stand has no show.
export const isRobot = (model) => ["knee", "elbow", "neck"].every((j) => Object.keys(model.joints).some((n) => n.includes(j)));

// ------------------------------------------------------------------ motion
// The poses the robot goes through: [seconds, {joint: degrees}]. A joint without a side is meant for both. What a pose does not name goes back to 0. The server puts every pose inside the limits of the module.
const KEYS = [
  [0, {}],
  [1.6, { neck_yaw: 32, neck_pitch: -4, waist_yaw: 8 }],
  [3.0, { neck_yaw: -32, neck_pitch: 4, waist_yaw: -8, shoulder_roll: 10 }],
  [4.8, { hip_pitch: 35, knee: 53, ankle_pitch: 18, hip_roll: 6, shoulder_roll: 22, elbow: 40, neck_pitch: 6 }],
  [6.6, { hip_roll: 12, ankle_roll: -9, shoulder_roll: 76, elbow: 62, neck_yaw: 20 }],
  [8.4, { hip_roll: 12, ankle_roll: -9, shoulder_pitch: 82, shoulder_roll: 20, elbow: 10, waist_yaw: 0 }],
  [10.4, { "L.hip_pitch": 32, "L.knee": 48, "L.ankle_pitch": 16, "R.hip_pitch": 5, "R.knee": 20, "R.ankle_pitch": 15, hip_roll: 8, waist_yaw: 15, neck_yaw: -15, "L.shoulder_pitch": 65, "L.shoulder_roll": 12, "L.elbow": 45, "R.shoulder_pitch": 20, "R.shoulder_roll": 25, "R.elbow": 55 }],
  [12.0, { "R.hip_pitch": 32, "R.knee": 48, "R.ankle_pitch": 16, "L.hip_pitch": 5, "L.knee": 20, "L.ankle_pitch": 15, hip_roll: 8, waist_yaw: -15, neck_yaw: 15, "R.shoulder_pitch": 65, "R.shoulder_roll": 12, "R.elbow": 45, "L.shoulder_pitch": 20, "L.shoulder_roll": 25, "L.elbow": 55 }],
  [14.0, {}],
];
export const MOVE = KEYS.at(-1)[0], PER = 6;                                           // seconds; poses asked for per second
const both = (q, joints) => Object.fromEntries(Object.entries(q).flatMap(([n, v]) => (n in joints ? [[n, v]] : [["L." + n, v], ["R." + n, v]].filter(([m]) => m in joints))));
// -> poses at even times, without the joints this module does not have
export function motion(joints, keys = KEYS) {
  const K = keys.map(([t, q]) => [t, both(q, joints)]), names = [...new Set(K.flatMap(([, q]) => Object.keys(q)))], n = Math.round(K.at(-1)[0] * PER);
  return Array.from({ length: n + 1 }, (_, i) => {
    const t = i / PER, k = Math.max(0, K.findIndex(([x]) => x >= t - 1e-9) - 1), [a, A] = K[k], [b, B] = K[k + 1], f = ease((t - a) / (b - a));
    return Object.fromEntries(names.map((j) => [j, Math.round(1000 * mix(A[j] || 0, B[j] || 0, f)) / 1000]).filter(([, v]) => v));
  });
}
// Between the places the server worked out: a cubic curve through the four nearest ones, number by number. rows: arrays of equal length at even times, u: 0 to 1
export function between(rows, u, into) {
  const x = clamp(u) * (rows.length - 1), i = Math.min(Math.floor(x), rows.length - 2), f = x - i, at = (k) => rows[Math.min(Math.max(k, 0), rows.length - 1)];
  const [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)], w = [-f * (1 - f) ** 2 / 2, 1 + f * f * (1.5 * f - 2.5), f * (0.5 + f * (2 - 1.5 * f)), f * f * (f - 1) / 2];
  for (let k = 0; k < b.length; k++) into[k] = w[0] * a[k] + w[1] * b[k] + w[2] * c[k] + w[3] * d[k];
  return into;
}

// ------------------------------------------------------------------ building
// Where a part of step `step` is when `u` of the film has gone: 0 = not there yet, 1 = in its place. Every step has the same share of the film; a part needs as long as FLY steps.
export const FLY = 13;
export const arrived = (step, steps, u) => clamp((u * (steps + FLY) - step) / FLY);
export const stepAt = (steps, u) => Math.round(clamp((u * (steps + FLY) - FLY) / steps) * steps);

// ------------------------------------------------------------------ chapters
const cm = (mm) => Math.round(mm / 10);
export const CHAPTERS = [
  { id: "whole", tab: "Toàn thân", seconds: 13, handle: "Kéo để xoay", line: (n) => `Robot mô hình lắp\u00a0ráp, cao\u00a0${cm(n.height)}\u00a0cm` },
  { id: "motion", tab: "Cử động", seconds: MOVE + 0.6, line: (n) => `${n.joints} khớp, ${n.servos} servo`, handle: "Kéo để cử động" },
  { id: "inside", tab: "Bên trong", seconds: 12, line: (n) => `Tháo ${n.armour} mảnh giáp, lộ khung và\u00a0${n.servos}\u00a0servo`, handle: "Kéo để mở giáp" },
  { id: "build", tab: "Lắp ráp", seconds: 27, line: (n) => `${n.steps} bước lắp, không\u00a0ốc\u00a0vít, không\u00a0keo`, handle: "Kéo để lắp" },
  { id: "concept", tab: "Bản vẽ", seconds: 10, line: () => "Từ ảnh concept đến mô hình từng mảnh", handle: "Kéo để so" },
];
// Place of the handle when the film of a chapter has run for t seconds
export function handleAt(id, t) {
  if (id === "whole") return clamp(t / 13);
  if (id === "motion") return clamp(t / MOVE);
  if (id === "inside") return t < 9.6 ? ease((t - 0.3) / 4.2) : 1 - ease((t - 9.6) / 2.2);
  if (id === "build") return clamp((t - 0.2) / 24);
  if (id === "concept") return t < 1.2 ? 1 : t < 5 ? mix(1, 0.12, ease((t - 1.2) / 3.8)) : mix(0.12, 0.5, ease((t - 5) / 2.4));
  return 0;
}
