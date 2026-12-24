// Exploded view: every part goes the way it leaves by in build-order.json, otherwise away from the middle of its body.
import * as THREE from "three";
import { explode } from "./geometry.js";

const el = (tag, text = "", cls = "") => Object.assign(document.createElement(tag), { textContent: text, className: cls });

export function register(app) {
  const view = app.scene;
  let rows = null, reach = 0, round = 0;

  const p = app.panel({ id: "explode", title: "Tách rời", open: load, close });
  const line = el("div", "", "joint"), slide = el("input"), out = el("span", "0 %"), told = el("p", "", "soft");
  Object.assign(slide, { type: "range", min: 0, max: 100, step: 1, value: 0, ariaLabel: "Mức tách rời, phần trăm" });
  out.style.textAlign = "right";
  slide.oninput = move;
  line.append(el("span", "Mức tách"), slide, out);
  p.body.append(line, told);

  function close() {
    round++; rows = null; slide.value = 0; out.textContent = "0 %";
    for (const n of view.meshes.keys()) view.setLocal(n, null);
  }
  async function load() {
    const mine = ++round, box = new Map(), size = new THREE.Box3();
    let ways = {}, trouble = "";
    rows = null;
    try { ({ ways } = await app.api.get("/api/explode")); } catch (e) { trouble = `Không đọc được hướng tháo: ${e.message}. `; }
    if (mine !== round || !p.visible) return;
    for (const m of view.meshes.values()) {                                            // box of each body in its saved coordinates, right copies on their own side
      const b = m.geometry.boundingBox.clone(), { body, mirrored } = m.userData;
      if (mirrored) [b.min.x, b.max.x] = [-b.max.x, -b.min.x];
      if (!box.has(body)) box.set(body, new THREE.Box3());
      box.get(body).union(b);
      size.union(b);
    }
    rows = [...view.meshes.values()].map((m) => {
      const { solid, part, body, mirrored } = m.userData, home = box.get(body).getCenter(new THREE.Vector3());
      if (mirrored) home.x *= -1;
      return { solid, way: ways[part]?.way || null, step: ways[part]?.step ?? 0, centre: m.geometry.boundingBox.getCenter(new THREE.Vector3()).toArray(), home: home.toArray(), mirrored };
    });
    reach = size.getSize(new THREE.Vector3()).length() * 0.3;
    const parts = app.model.parts, known = parts.filter((x) => ways[x.name]?.way).length;
    told.textContent = `${trouble}${known} mảnh đi theo hướng tháo trong build-order.json, ${parts.length - known} mảnh không có hướng nên đi ra từ tâm khối của nó.`;
    move();
  }
  function move() {
    out.textContent = `${slide.value} %`;
    if (!rows) return;
    for (const [n, v] of explode(rows, slide.value / 100, reach)) view.setLocal(n, new THREE.Matrix4().makeTranslation(...v));
  }
  app.on("model", () => { if (p.visible) load(); });
}
