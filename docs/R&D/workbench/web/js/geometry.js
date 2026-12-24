// Plain geometry of the tools, without three.js so that node can test it. Points are [x, y, z] in mm, matrices are arrays of rows.
const sub = (a, b) => a.map((v, i) => v - b[i]);
const add = (a, b, k = 1) => a.map((v, i) => v + k * b[i]);
const dot = (a, b) => a.reduce((s, v, i) => s + v * b[i], 0);
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const scale = (a, k) => a.map((v) => v * k);
const unit = (a) => scale(a, 1 / Math.hypot(...a));

export const distance = (a, b) => Math.hypot(...sub(a, b));
export const toWorld = (M, p) => [0, 1, 2].map((i) => dot(M[i].slice(0, 3), p) + M[i][3]);
export function onPart(M, p) {                                                         // inverse of toWorld for a turn and a shift
  const d = [0, 1, 2].map((i) => p[i] - M[i][3]);
  return [0, 1, 2].map((j) => M[0][j] * d[0] + M[1][j] * d[1] + M[2][j] * d[2]);
}

// ------------------------------------------------------------------ circles
export function circle(a, b, c) {                                                      // -> {centre, normal, radius}, null for points in a line
  const u = sub(b, a), v = sub(c, a), n = cross(u, v), nn = dot(n, n);
  if (nn <= 1e-12 * dot(u, u) * dot(v, v) || nn === 0) return null;
  const to = scale(add(scale(cross(v, n), dot(u, u)), cross(n, u), dot(v, v)), 1 / (2 * nn));
  return { centre: add(a, to), normal: unit(n), radius: Math.hypot(...to) };
}

// ------------------------------------------------------------------ camera distance
// How far from the centre the camera must stand so that all corners are inside the picture. axes: {right, up, back} of the camera, unit vectors; tan: of half the opening angle upright.
export function fitDistance(corners, centre, { right, up, back }, tan, aspect, room = 1.07) {
  return Math.max(1e-3, ...corners.map((p) => { const d = sub(p, centre); return dot(d, back) + room * Math.max(Math.abs(dot(d, up)) / tan, Math.abs(dot(d, right)) / (tan * aspect)); }));
}

// ------------------------------------------------------------------ cut
// Can the filled face of a cut be seen? What lies beyond the plane (normal: unit vector, offset: mm along it) is taken away. eye: place of the camera, centre: middle of the picture.
// "seen"; "behind": the camera stands on the side that stays, which hides the face; "edge": it looks along the face
export function cutSight(normal, offset, eye, centre) {
  const over = dot(normal, eye) - offset, at = add(centre, normal, offset - dot(normal, centre));
  return over <= 0 ? "behind" : over < 0.15 * distance(eye, at) ? "edge" : "seen";
}

// ------------------------------------------------------------------ exploded view
// rows: {solid, way: unit vector or null, step, centre, home: middle of its body, mirrored}, all in saved coordinates of the left or middle copy.
// -> Map solid -> shift in mm. What was mounted later goes further, so parts stacked in one direction come apart.
export function explode(rows, t, reach) {
  const last = Math.max(1, ...rows.map((r) => r.step ?? 0)), out = new Map();
  for (const r of rows) {
    const d = r.way || sub(r.centre, r.home), l = Math.hypot(...d);
    const far = t * reach * (r.way ? 0.35 + (0.65 * r.step) / last : 0.35);
    const v = l > 1e-6 ? scale(d, far / l) : [0, 0, 0];
    out.set(r.solid, r.mirrored ? [-v[0], v[1], v[2]] : v);
  }
  return out;
}

// ------------------------------------------------------------------ camera of a picture
// P: 3x4, p = P [x y z 1], u = p0/p2, v = p1/p2; pixel (0, 0) is the MIDDLE of the top left one, v down. Third row of unit length, as in cameras.json.
export function project(P, p) {
  const [a, b, c] = P.map((r) => dot(r.slice(0, 3), p) + r[3]);
  return [a / c, b / c];
}
// The same camera for three.js: world -> eye `view` (looks along -z, y up) and `projection` for a picture of w x h pixels. P must have no skew.
//   camera.matrixAutoUpdate = false; camera.matrixWorldInverse / projectionMatrix .set(...rows.flat()); position is the place of the camera
export function camera(P, w, h, near, far) {
  const M = P.map((r) => r.slice(0, 3)), k = P.map((r) => r[3]), ahead = M[2];
  const cx = dot(M[0], ahead), cy = dot(M[1], ahead), X = add(M[0], ahead, -cx), Y = add(M[1], ahead, -cy), fx = Math.hypot(...X), fy = Math.hypot(...Y);
  const right = scale(X, 1 / fx), down = scale(Y, 1 / fy);
  const t = [(k[0] - cx * k[2]) / fx, (k[1] - cy * k[2]) / fy, k[2]];
  return {
    view: [[...right, t[0]], [...scale(down, -1), -t[1]], [...scale(ahead, -1), -t[2]], [0, 0, 0, 1]],
    projection: [[(2 * fx) / w, 0, 1 - (2 * (cx + 0.5)) / w, 0], [0, (2 * fy) / h, (2 * (cy + 0.5)) / h - 1, 0], [0, 0, -(far + near) / (far - near), (-2 * far * near) / (far - near)], [0, 0, -1, 0]],
    position: [0, 1, 2].map((i) => -(right[i] * t[0] + down[i] * t[1] + ahead[i] * t[2])),
  };
}
