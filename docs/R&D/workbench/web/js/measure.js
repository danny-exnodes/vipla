// Measure: two points, diameter of the round wall near three clicks, smallest gap of two solids. Points stay on their parts when a joint turns.
import * as THREE from "three";
import { latest } from "./api.js";
import { circle, distance, onPart, toWorld } from "./geometry.js";

const el = (tag, text = "", cls = "") => Object.assign(document.createElement(tag), { textContent: text, className: cls });
const num = (v, d = 2) => (Math.abs(v) < 0.5 * 10 ** -d ? 0 : v).toLocaleString("vi-VN", { minimumFractionDigits: d, maximumFractionDigits: d });
const MODES = {
  points: { label: "Hai điểm", need: 2, hint: "Bấm hai điểm trên mô hình." },
  bore: { label: "Đường kính", need: 3, hint: "Bấm ba điểm quanh mép lỗ, hoặc trên thành lỗ, thành trục. Số đo lấy từ thành tròn của hình thật ở chỗ đó, không phải từ ba điểm bấm." },
  gap: { label: "Khe hai mảnh", need: 2, hint: "Bấm hai mảnh." },
};
const SNAP = 8, BESIDE = 10, FLAT = 0.03;                                              // px on the screen: to a corner, to the wall of a hole; mm out of the clicked face

export function register(app) {
  const view = app.scene, marks = new THREE.Group();
  const dots = new THREE.Points(new THREE.BufferGeometry(), new THREE.PointsMaterial({ color: "#c2185b", size: 9, sizeAttenuation: false, depthTest: false, transparent: true }));
  const line = new THREE.LineSegments(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: "#c2185b", depthTest: false, transparent: true }));
  dots.renderOrder = line.renderOrder = 10; dots.frustumCulled = line.frustumCulled = false;
  marks.add(line, dots);
  view.scene.add(marks);
  let mode = "points", clicks = [], wall = null;                                       // {solid, body, p, reach}: point in the body, BESIDE in mm there; wall: answer of /api/bore for these clicks

  const p = app.panel({ id: "measure", title: "Đo", open: show, close() { gaps.cancel(); bores.cancel(); marks.visible = false; view.highlight([], "", "measure"); }, pick });
  const row = el("div", "", "row"), told = el("div"), snap = el("input"), label = el("label"), again = el("button", "Đo lại"), chosen = el("button", "Dùng hai mảnh đang chọn");
  const buttons = Object.entries(MODES).map(([id, m]) => { const b = el("button", m.label); b.onclick = () => { mode = id; restart(); }; b.dataset.mode = id; return b; });
  row.append(...buttons);
  snap.type = "checkbox"; snap.checked = true;
  label.append(snap, " Bắt vào góc gần nhất của mặt bấm");
  again.onclick = restart;
  chosen.title = "Chọn hai mảnh trong danh sách bên trái trước, giữ Ctrl để thêm mảnh thứ hai";
  chosen.onclick = () => {
    const s = app.selection;
    if (s.length !== 2) { app.status("Cần chọn đúng hai mảnh trong danh sách."); return; }
    clicks = s.map((solid) => ({ solid })); show();
  };
  told.setAttribute("role", "status"); told.style.margin = "6px 0";
  const foot = el("div", "", "row");
  const rough = el("p", "", "soft");
  rough.style.marginTop = "8px";
  app.on("model", () => { rough.hidden = !view.light; rough.textContent = `Hình trên máy này là bản nhẹ: điểm bấm lệch tới ${num(view.light, 1)} mm so với khối thật. Khe hẹp và lỗ thì máy chủ tính từ khối thật.`; });
  foot.append(again, chosen);
  p.body.append(row, told, label, foot, rough);

  const gaps = latest((a) => app.api.post("/api/gap", a), (r) => {
    if (r.mm3 > 0) say(["Hai mảnh lấn vào nhau", `${num(r.mm3, 3)} mm³`]);
    else say(["Khe nhỏ nhất", r.beyond ? `trên ${num(r.gap_mm, 0)} mm` : `${num(r.gap_mm, 3)} mm`]);
    const names = el("p", `${r.a} × ${r.b}`);
    names.style.overflowWrap = "anywhere";
    told.prepend(names);
    if (r.points) { told.append(el("p", r.mm3 > 0 ? "Chấm hồng trên hình là chỗ lấn nhiều nhất." : "Chấm hồng trên hình là chỗ hẹp nhất.", "soft")); draw(r.points, r.points); }
  }, (e) => say(["Không đo được", e.message]), 150);
  const bores = latest((a) => app.api.post("/api/bore", a), (r) => { wall = r; show(); }, (e) => say(["Không đo được", e.message]));

  function restart() { clicks = []; wall = null; show(); }
  function pick(hit) {
    if (!hit) return true;
    if (clicks.length >= MODES[mode].need) clicks = [];
    wall = null;
    if (mode === "gap") {
      if (clicks[0]?.solid === hit.solid) { app.status("Đây vẫn là mảnh thứ nhất, bấm mảnh khác."); return true; }
      clicks.push({ solid: hit.solid });
    } else {
      clicks.push({ solid: hit.solid, body: hit.body, p: onPart(app.pose.matrices[hit.body], mode === "points" && snap.checked ? corner(hit) : hit.point), reach: millimetres(BESIDE, new THREE.Vector3(...hit.point)) });
    }
    app.status("");
    show();
    return true;
  }
  const millimetres = (px, at) => (px * 2 * at.distanceTo(view.camera.position) * Math.tan(THREE.MathUtils.degToRad(view.camera.fov / 2))) / view.canvas.clientHeight;
  // The nearest corner of the clicked flat face, if it lies within SNAP pixels: the edge of a hole is then hit exactly, and never a corner on the other side of a thin wall.
  function corner(hit) {
    const m = view.meshes.get(hit.solid), at = new THREE.Vector3(...hit.point), n = new THREE.Vector3(...hit.normal), v = new THREE.Vector3(), P = m.geometry.getAttribute("position");
    let best = millimetres(SNAP, at), found = hit.point;
    for (let i = 0; i < P.count; i++) {
      v.fromBufferAttribute(P, i).applyMatrix4(m.matrixWorld);
      const d = v.distanceTo(at);
      if (d < best && Math.abs(v.sub(at).dot(n)) < FLAT) { best = d; found = v.add(at).toArray(); }
    }
    return found;
  }

  function say(...rows) {
    const t = el("table");
    for (const [name, value, strong] of rows) {
      const r = el("tr"), v = el("td", value, "n");
      if (strong ?? rows.length === 1) v.style.fontWeight = 600;
      r.append(el("td", name), v); t.append(r);
    }
    told.replaceChildren(t);
  }
  function draw(points, segments) {
    line.geometry.dispose(); dots.geometry.dispose();
    dots.geometry = new THREE.BufferGeometry().setFromPoints(points.map((x) => new THREE.Vector3(...x)));
    line.geometry = new THREE.BufferGeometry().setFromPoints(segments.map((x) => new THREE.Vector3(...x)));
    marks.visible = true;
    view.draw();
  }
  function show() {
    if (!p.visible) return;
    gaps.cancel(); bores.cancel();
    for (const b of buttons) b.setAttribute("aria-pressed", b.dataset.mode === mode);
    label.hidden = mode !== "points"; chosen.hidden = mode !== "gap";
    const all = clicks.length === MODES[mode].need;
    view.highlight(mode === "gap" ? clicks.map((c) => c.solid) : [], "#e08a1e", "measure");
    if (!all) told.replaceChildren(el("p", clicks.length ? `${MODES[mode].hint} Đã có ${clicks.length}/${MODES[mode].need}.` : MODES[mode].hint, "soft"));
    if (mode === "gap") {
      draw([], []);
      if (all) { told.replaceChildren(el("p", "Đang đo…", "soft")); gaps.run({ q: app.pose.q, a: clicks[0].solid, b: clicks[1].solid }); }
      return;
    }
    const at = clicks.map((c) => toWorld(app.pose.matrices[c.body], c.p));
    if (!all) { draw(at, []); return; }
    if (mode === "points") {
      const d = at[1].map((v, i) => v - at[0][i]);
      say(["Khoảng cách", `${num(distance(...at))} mm`, true], ["Theo X", `${num(d[0])} mm`, false], ["Theo Y", `${num(d[1])} mm`, false], ["Theo Z", `${num(d[2])} mm`, false]);
      draw(at, at);
      return;
    }
    if (wall || clicks.some((c) => c.solid !== clicks[0].solid)) { round(wall || { found: false, reason: "Ba điểm nằm trên các mảnh khác nhau." }, at); return; }
    draw(at, []);
    told.replaceChildren(el("p", "Đang đo…", "soft"));
    bores.run({ solid: clicks[0].solid, points: clicks.map((c) => c.p), reach: Math.min(Math.max(...clicks.map((c) => c.reach)), 100) });
  }
  function round(r, at) {                                                              // r: answer of /api/bore
    const M = app.pose.matrices[clicks[0].body], ring = (centre, axis, radius) => {
      const u = new THREE.Vector3(...axis), c = new THREE.Vector3(...centre), a = new THREE.Vector3(...(Math.abs(axis[0]) < 0.9 ? [1, 0, 0] : [0, 1, 0])).cross(u).setLength(radius), out = [];
      for (let i = 0; i < 96; i++) for (const k of [i, i + 1]) out.push(a.clone().applyAxisAngle(u, (k * Math.PI) / 48).add(c).toArray());
      return out;
    };
    if (r.found) {
      const centre = toWorld(M, r.centre), axis = toWorld(M.map((x) => [...x.slice(0, 3), 0]), r.axis);
      say([r.hole ? "Đường kính lỗ" : "Đường kính trục", `${num(r.diameter)} mm`, true], ["Tâm", centre.map((v) => num(v)).join("; "), false]);
      if (r.off_mm > 0.1) told.append(el("p", `Đo trên thành tròn gần chỗ bấm nhất. Điểm bấm xa nhất cách thành ${num(r.off_mm)} mm.`, "soft"));
      if (r.others.length) told.append(el("p", `Gần đó còn thành tròn ${r.others.map((v) => num(v)).join("; ")} mm. Muốn đo thành đó thì phóng to rồi bấm sát nó hơn.`, "note"));
      draw(at, ring(centre, axis, r.diameter / 2));
      return;
    }
    const c = circle(...at);
    told.replaceChildren(el("p", `${r.reason} Chưa đo được đường kính. Phóng to rồi bấm lại sát thành lỗ.`, "bad"));
    if (c) told.append(el("p", `Đường tròn đi qua ba điểm bấm rộng ${num(2 * c.radius)} mm, đây không phải đường kính của lỗ nào.`, "soft"));
    draw(at, []);
  }
  app.on("pose", () => { if (clicks.length) show(); });
  app.on("model", () => restart());                                                     // the shape may be another one
}
