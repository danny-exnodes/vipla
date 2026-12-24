// Cut: clipping while the slider moves, exact filled faces from the server when it is let go.
import * as THREE from "three";
import { latest } from "./api.js";
import { cutSight } from "./geometry.js";
import { numberField } from "./numbers.js";

const AXES = [["X", [1, 0, 0], "Cắt ngang thân, từ bên này sang bên kia"], ["Y", [0, 1, 0], "Cắt từ trước ra sau"], ["Z", [0, 0, 1], "Cắt theo chiều cao"]];
const el = (tag, text = "", cls = "") => Object.assign(document.createElement(tag), { textContent: text, className: cls });

export function register(app) {
  const view = app.scene, plane = new THREE.Plane(), faces = new THREE.Group(), ink = new THREE.LineBasicMaterial({ color: "#0a3f61" });
  let axis = null, flipped = false, waitFace = false, empty = false;                                  // axis: unit vector; what lies beyond the plane on its side is taken away, or the other side if flipped. empty: the plane meets no solid
  faces.matrixAutoUpdate = false;
  view.scene.add(faces);

  const p = app.panel({ id: "section", title: "Cắt lớp", open, close, pick });
  const row = el("div", "", "row"), line = el("div", "", "joint"), slide = el("input"), field = numberField({ step: 0.5 }), told = el("p", "", "soft"), open_ = el("p", "", "bad");
  const buttons = AXES.map(([name, n, title]) => { const b = el("button", name); b.title = title; b.onclick = () => choose(n, b); return b; });
  const face = el("button", "Theo mặt bấm"), flip = el("button", "Đổi phía"), look = el("button", "Nhìn vào mặt cắt"), hint = el("div", "", "note"), why = el("p"), turn = el("button", "Xoay hình tới mặt cắt");
  face.title = "Bấm vào một mặt của mô hình, mặt cắt song song với mặt đó";
  face.onclick = () => { waitFace = true; clear(); clip(false); mark(face); told.textContent = "Bấm vào một mặt trên mô hình."; };
  flip.onclick = () => { if (axis) { flipped = !flipped; moved(); ask(); } };
  look.title = "Xoay hình để nhìn thẳng vào mặt cắt";
  look.onclick = turn.onclick = () => { if (axis) { const n = normal(); view.fit(null, Math.abs(n[2]) > 0.99 ? [n[0], n[1] + 0.001, n[2]] : n); } };
  turn.style.marginTop = "4px";
  hint.append(why, turn); hint.setAttribute("role", "status"); hint.hidden = true;
  row.append(...buttons, face, flip, look);
  Object.assign(slide, { type: "range", step: 0.1, ariaLabel: "Vị trí mặt cắt, mm" });
  field.ariaLabel = "Vị trí mặt cắt, mm";
  slide.oninput = () => { field.number = slide.value; moved(); };
  slide.onchange = () => ask();
  field.onchange = () => { if (!Number.isNaN(field.number)) slide.value = field.number; field.number = slide.value; moved(); ask(); };
  line.append(el("span", "Vị trí (mm)"), slide, field);
  told.setAttribute("role", "status");
  p.body.append(row, line, told, hint, open_);

  const cuts = latest((a) => app.api.post("/api/section", a), show, (e) => { told.className = "bad"; told.textContent = `Chưa tô được mặt cắt: ${e.message}`; }, 150);
  const normal = () => axis.map((v) => (flipped ? -v : v) + 0);
  const offset = () => (flipped ? -1 : 1) * +slide.value;

  function mark(b) { for (const x of [...buttons, face]) x.setAttribute("aria-pressed", x === b); }
  function choose(n, button, at) {
    waitFace = false; axis = n; mark(button);
    flipped = view.camera.position.clone().sub(view.controls.target).dot(new THREE.Vector3(...n)) < 0;      // the camera shall look at the cut
    range();
    slide.value = at ?? (+slide.min + +slide.max) / 2;
    field.number = slide.value;
    clip(true); moved(); ask();
  }
  function range() {
    const b = view.bounds([...view.meshes.keys()]);
    if (b.isEmpty()) return;
    const c = b.getCenter(new THREE.Vector3()), h = b.getSize(new THREE.Vector3()).multiplyScalar(0.5);
    const mid = c.x * axis[0] + c.y * axis[1] + c.z * axis[2], far = h.x * Math.abs(axis[0]) + h.y * Math.abs(axis[1]) + h.z * Math.abs(axis[2]);
    slide.min = Math.floor(mid - far); slide.max = Math.ceil(mid + far);
  }
  function pick(hit) {
    if (!waitFace) return false;
    if (hit) choose(hit.normal, face, hit.normal.reduce((s, v, i) => s + v * hit.point[i], 0));
    return true;
  }

  function clip(on) {
    for (const m of view.meshes.values()) {
      m.material.clippingPlanes = on ? [plane] : null;
      m.material.side = on ? THREE.DoubleSide : THREE.FrontSide;                        // the inside is seen while there is no filled face yet
      m.material.needsUpdate = true;
    }
    view.renderer.localClippingEnabled = on;
    view.draw();
  }
  function clear() {
    cuts.cancel();
    for (const m of [...faces.children]) { m.geometry.dispose(); if (m.isMesh) m.material.dispose(); faces.remove(m); }
    open_.textContent = "";
    view.draw();
  }
  function moved() {
    if (!axis) return;
    clear();
    plane.normal.set(...normal()).negate(); plane.constant = offset();
    told.className = "soft"; told.textContent = "Đang cắt…"; empty = false;
  }
  function ask() { if (p.visible && axis && !waitFace) cuts.run({ q: app.pose.q, normal: normal(), offset: offset() }); }

  function show(r) {
    if (!p.visible || !axis || waitFace) return;
    clear();
    faces.matrix.set(...r.frame.flat()); faces.matrixWorldNeedsUpdate = true;
    for (const s of r.solids) {
      const from = view.meshes.get(s.name);
      if (!from) continue;
      const flat = new Float32Array(s.outlines.flat().flatMap(([x, y]) => [x, y, 0])), edge = [], g = new THREE.BufferGeometry(), e = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.BufferAttribute(flat, 3));
      g.setIndex(s.triangles.flat());
      const m = new THREE.Mesh(g, from.material.clone());
      Object.assign(m.material, { clippingPlanes: null, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });       // the outline lies on top of the face
      for (let start = 0, i = 0; i < s.outlines.length; start += s.outlines[i++].length) s.outlines[i].forEach((_, k, o) => edge.push(start + k, start + ((k + 1) % o.length)));
      e.setAttribute("position", g.getAttribute("position")); e.setIndex(edge);
      const l = new THREE.LineSegments(e, ink);
      m.userData.from = l.userData.from = s.name;
      faces.add(m, l);
    }
    const n = r.solids.length;
    empty = !n;
    told.textContent = n ? `Cắt qua ${n} khối. Mặt cắt tính từ khối thật.` : "Mặt này không cắt qua khối nào.";
    open_.textContent = r.not_testable.length ? `Lưới không kín nên không tô được: ${r.not_testable.join(", ")}` : "";
    view.draw();
  }
  view.beforeDraw.add(() => {
    if (!p.visible) return;
    const seen = !axis || waitFace || empty ? "seen" : cutSight(normal(), offset(), view.camera.position.toArray(), view.controls.target.toArray());
    if (hint.dataset.seen === seen) return;                                            // a screen reader says it once, not at every frame
    hint.dataset.seen = seen; hint.hidden = seen === "seen";
    why.textContent = { behind: "Nửa còn lại đang che mặt cắt nên không thấy phần tô.", edge: "Đang nhìn dọc theo mặt cắt nên gần như không thấy phần tô." }[seen] || "";
  });
  view.beforeDraw.add(() => {                                                           // colour, marks and hiding of the part go for its cut face too
    for (const f of faces.children) {
      const m = view.meshes.get(f.userData.from);
      f.visible = !!m?.visible && !(f.isLine && view.ghosts.has(m.name));
      if (!m || !f.isMesh) continue;
      const a = f.material, b = m.material;
      a.color.copy(b.color); a.emissive.copy(b.emissive); a.emissiveIntensity = b.emissiveIntensity;
      a.opacity = b.opacity; a.depthWrite = b.depthWrite;
      if (a.transparent !== b.transparent) { a.transparent = b.transparent; a.needsUpdate = true; }
    }
  });

  function open() { choose(axis || AXES[0][1], axis ? buttons[AXES.findIndex(([, n]) => n === axis)] || face : buttons[0], axis ? +slide.value : undefined); }
  function close() { waitFace = false; clear(); clip(false); }
  let shown = "";
  app.on("pose", () => {
    const now = JSON.stringify(app.pose.q);
    if (!p.visible || waitFace || now === shown) return;
    shown = now; moved(); ask();
  });
  app.on("model", () => { shown = ""; if (p.visible) { clear(); clip(!waitFace); } });     // new materials; the pose that follows asks for the faces
}
