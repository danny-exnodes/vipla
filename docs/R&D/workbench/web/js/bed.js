// Print bed: size of the printer, printed parts packed on plates, thin places, faces that look down. The server decides all of it; here it is only shown.
import * as THREE from "three";
import { numberField } from "./numbers.js";

const el = (tag, text = "", cls = "", more = {}) => Object.assign(document.createElement(tag), { textContent: text, className: cls }, more);
const num = (v, d = 0) => v.toLocaleString("vi-VN", { minimumFractionDigits: d, maximumFractionDigits: d });
const SHARP = 0.05;                                                                    // mm: nobody draws such a wall, it is where two faces run into each other; counted apart so that it does not hide the real walls
const realWalls = (t) => t.spots.filter((s) => s.mm >= SHARP);
const count = (t) => { const w = realWalls(t).length, e = t.spots.length - w; return [w && `${w} chỗ`, e && `${e} mép sắc`].filter(Boolean).join(", "); };
const thinnest = (t) => (realWalls(t).length ? `${num(realWalls(t)[0].mm, 2)} mm` : "mép sắc");
const SIZES = [["width_mm", "Rộng"], ["depth_mm", "Sâu"], ["height_mm", "Cao"]];
const GRID = 10;                                                                       // mm

export function register(app) {
  const view = app.scene, plateLines = new THREE.LineSegments(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: "#5b6a74" }));
  const dots = new THREE.Points(new THREE.BufferGeometry(), new THREE.PointsMaterial({ color: "#c4120a", size: 8, sizeAttenuation: false, depthTest: false, transparent: true }));
  const under = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial({ color: "#f08a00", side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }));
  under.matrixAutoUpdate = false; dots.renderOrder = 10;
  for (const x of [plateLines, dots, under]) { x.visible = false; x.frustumCulled = false; view.scene.add(x); }

  let info = null, packed = null, at = 0, before = null, round = 0, asked = 0, part = null, detail = null, running = false;      // info: /api/bed; packed: /api/bed/pack; part: the one shown below
  const chosen = new Map(), thin = new Map();                                          // part -> {sha, i}, the turn asked for; hash -> answer of /api/bed/thin or {error}

  // ---------------------------------------------------------------- panel
  const p = app.panel({ id: "bed", title: "Bàn in", open, close });
  const form = el("form", "", "", { noValidate: true }), fields = {}, save = el("button", "Lưu khổ in và xếp", "", { type: "submit" });
  const sizes = el("div", "", "row"), problem = el("p", "", "bad", { role: "alert", hidden: true }), told = el("p", "", "", { role: "status" });
  for (const [k, label] of SIZES) {
    const l = el("label", `${label}, mm`), f = numberField({ min: 20, max: 1000, name: k });
    l.style.cssText = "display: grid; flex: 1"; f.style.width = "100%"; f.style.minWidth = "0";
    l.append(f); sizes.append(l); fields[k] = f;
  }
  sizes.style.cssText = "flex-wrap: nowrap; margin-bottom: 5px";
  form.append(sizes, save);
  const left = el("div"), nav = el("div", "", "row"), back = el("button", "◀", "", { ariaLabel: "Khay trước" }), next = el("button", "▶", "", { ariaLabel: "Khay sau" }), where = el("strong");
  nav.style.cssText = "align-items: center; margin: 6px 0"; where.style.cssText = "flex: 1; text-align: center; font-weight: 600";
  nav.append(back, where, next);
  const one = el("div"), walls = el("div"), foot = el("p", "Chân đỡ và lỗ thoát nhựa do phần mềm cắt lát quyết định. Chiều cao ở đây chưa cộng chân đỡ. Cách xếp này chỉ để xem trước: chưa chừa lề ở mép khay và chưa xuất ra file được. File in lấy ở Bản lưu, mục Xuất file in, rồi xếp lại trong phần mềm cắt lát.", "note");
  p.body.append(form, problem, told, left, nav, one, walls, foot);
  back.onclick = () => show(at - 1, true); next.onclick = () => show(at + 1, true);
  const say = (text) => { problem.textContent = text; problem.hidden = !text; };

  function list(title, rows, cls = "") {
    if (!rows.length) return [];
    const box = el("details"), ul = el("ul", "", cls);
    ul.style.cssText = "margin: 2px 0; padding-left: 16px; overflow-wrap: anywhere";
    ul.append(...rows.map((r) => el("li", r)));
    box.open = cls === "bad"; box.append(el("summary", `${title}: ${rows.length}`, cls), ul);
    return [box];
  }

  // ---------------------------------------------------------------- open and close: the view goes back to what it was
  function open() {
    before = { hidden: new Set(view.hidden), ghosts: new Set(view.ghosts), eye: view.camera.position.clone(), target: view.controls.target.clone() };
    load();
  }
  function close() {
    round++; asked++;
    leave();
    for (const x of [dots, under]) x.visible = false;
    view.camera.position.copy(before.eye); view.controls.target.copy(before.target); view.controls.update();
    before = null; view.draw();
  }
  function leave() {                                                                   // from the plate back to the robot
    packed = null; plateLines.visible = under.visible = false;
    for (const n of view.meshes.keys()) view.setLocal(n, null);
    view.hidden = new Set(before.hidden); view.ghosts = new Set(before.ghosts);
    view.refresh(); app.emit("look");
  }

  async function load() {
    const mine = ++round;
    say(""); told.textContent = "Đang hỏi máy chủ…"; left.replaceChildren(); nav.hidden = true;
    try { info = await app.api.get("/api/bed"); } catch (e) { if (mine === round) { told.textContent = ""; say(e.message); } return; }
    if (mine !== round) return;
    for (const [k] of SIZES) if (info.bed) fields[k].number = info.bed[k];
    say(info.problem);
    look(app.selection);
    measure();
    if (info.bed) pack(); else {
      told.textContent = "Chưa biết khổ in của máy. Hãy nhập chiều rộng, chiều sâu, chiều cao in được; trước đó chưa xếp mảnh nào.";
      others();
    }
  }
  form.onsubmit = async (e) => {
    e.preventDefault();
    const size = {};
    for (const [k, label] of SIZES) {
      const v = fields[k].number;
      if (!(v >= 20 && v <= 1000)) { say(`${label}: cần một số từ 20 đến 1000 mm.`); fields[k].focus(); return; }
      size[k] = v;
    }
    save.disabled = true; say("");
    try { info = await (await app.api.call("PUT", "/api/bed", size)).json(); if (p.visible) await pack(true); } catch (x) { say(x.message); } finally { save.disabled = false; }
  };

  // ---------------------------------------------------------------- plates
  const sha = (n) => app.model.parts.find((x) => x.name === n)?.sha;
  async function pack(first = !packed) {                                               // first: look at the whole plate
    const mine = ++asked, turns = {};
    for (const [n, c] of chosen) if (sha(n) === c.sha) turns[n] = c.i; else chosen.delete(n);      // another shape: its turns have other numbers
    told.textContent = "Đang tìm hướng đặt và xếp…";
    let r;
    try { r = await app.api.post("/api/bed/pack", { turns }); } catch (e) { if (mine === asked) { leave(); nav.hidden = true; told.textContent = ""; say(e.message); } return; }
    if (mine !== asked || !p.visible) return;
    packed = r; say("");
    const n = r.plates.flat(), kinds = new Set(n.map((i) => i.part)).size, right = n.filter((i) => i.solid !== i.part).length;
    told.textContent = n.length ? `${n.length} mảnh in trên ${r.plates.length} khay: ${kinds} loại${right ? `, thêm ${right} bản phải in đối xứng` : ""}. Hai mảnh cách nhau ít nhất ${num(r.gap)} mm.` : "Không có mảnh nào để xếp.";
    others();
    const home = part ? r.plates.findIndex((x) => x.some((i) => i.part === part)) : -1;
    show(home >= 0 ? home : Math.min(at, r.plates.length - 1), first);
    details();
  }
  function others() {                                                                  // everything that is not on a plate, and why
    const large = packed?.too_large || [];
    left.replaceChildren(...list("Không xếp được", large.map((x) => `${x.part}: ${x.why}`), "bad"), ...list("Không đo và không xếp được", info.not_testable.map((x) => `${x.part}: ${x.why}`), "bad"),
      ...list("Lưu ý", info.remarks, "bad"), ...list("Không ghi vật liệu, tạm coi là mảnh in", info.unknown), ...list("Đồ mua sẵn, không in", info.bought));
  }
  function show(i, whole = false) {
    const n = packed.plates.length;
    nav.hidden = !n; at = Math.max(0, Math.min(i, n - 1));
    const items = packed.plates[at] || [], on = new Set(items.map((x) => x.solid));
    where.textContent = `Khay ${at + 1}/${n}, ${items.length} mảnh`;
    back.disabled = at === 0; next.disabled = at >= n - 1;
    view.ghosts = new Set();
    view.hidden = new Set([...view.meshes.keys()].filter((x) => !on.has(x)));
    view.refresh(); app.emit("look");
    lines(packed.bed); place(); mark();
    if (whole) all(packed.bed);
  }
  function place() {
    if (!packed) return;
    for (const n of view.meshes.keys()) if (view.hidden.has(n)) view.setLocal(n, null);
    for (const i of packed.plates[at] || []) {
      const m = view.meshes.get(i.solid), T = m && app.pose.matrices[m.userData.body];
      if (!m) continue;
      const M = new THREE.Matrix4().set(...i.matrix.flat());                           // on the plate; setLocal wants it within the body
      view.setLocal(i.solid, T ? new THREE.Matrix4().set(...T.flat()).invert().multiply(M) : M);
    }
  }
  function lines({ width_mm: w, depth_mm: d, height_mm: h }) {
    const a = [];
    for (let x = 0; x < w; x += GRID) a.push(x, 0, 0, x, d, 0);
    for (let y = 0; y < d; y += GRID) a.push(0, y, 0, w, y, 0);
    for (const z of [0, h]) a.push(0, 0, z, w, 0, z, w, 0, z, w, d, z, w, d, z, 0, d, z, 0, d, z, 0, 0, z);
    for (const [x, y] of [[0, 0], [w, 0], [w, d], [0, d]]) a.push(x, y, 0, x, y, h);
    plateLines.geometry.dispose();
    plateLines.geometry = new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute(a, 3));
    plateLines.visible = true;
  }
  function all({ width_mm: w, depth_mm: d, height_mm: h }) {
    const c = new THREE.Vector3(w / 2, d / 2, h / 3), half = THREE.MathUtils.degToRad(view.camera.fov / 2), narrow = Math.atan(Math.tan(half) * Math.min(1, view.camera.aspect));
    view.controls.target.copy(c);
    view.camera.position.copy(c).addScaledVector(new THREE.Vector3(-0.35, -1, 0.95).normalize(), (Math.hypot(w, d, h) / 2 / Math.sin(narrow)) * 0.92);
    view.controls.update(); view.draw();
  }

  // ---------------------------------------------------------------- one part
  function look(names) {                                                               // what is selected decides which part is shown below
    const m = view.meshes.get(names.at(-1));
    part = m?.userData.part || null;
    const home = packed && part ? packed.plates.findIndex((x) => x.some((i) => i.solid === m.name)) : -1;
    if (home >= 0 && home !== at) show(home);
    details();
  }
  async function details() {
    const mine = (details.asked = (details.asked || 0) + 1), n = part;
    detail = null; mark(); one.replaceChildren();
    if (!n || !info) { one.append(el("p", "Bấm vào một mảnh để xem mặt úp và đổi hướng đặt.", "soft")); return; }
    one.append(el("h3", n));
    if (info.bought.includes(n)) { one.append(el("p", "Đồ mua sẵn, không in.", "soft")); return; }
    if (info.not_testable.some((x) => x.part === n)) { one.append(el("p", "Không đo và không xếp được, xem lý do ở trên.", "bad")); return; }
    wallsOf(n);
    if (!packed) return;
    const turn = packed.plates.flat().find((i) => i.part === n)?.turn ?? chosen.get(n)?.i;
    let r;
    try { r = await app.api.get(`/api/bed/turns/${encodeURIComponent(n)}${turn === undefined ? "" : `?i=${turn}`}`); } catch (e) { if (mine === details.asked) one.append(el("p", e.message, "bad")); return; }
    if (mine !== details.asked || !p.visible) return;
    const label = el("label", "Hướng đặt, ít mặt úp trước"), pick = el("select");
    label.style.display = "grid"; pick.style.width = "100%";
    if (turn === undefined) pick.append(el("option", "chưa có hướng nào lọt khổ in", "", { value: "" }));
    pick.append(...r.turns.map((t, i) => el("option", `${i + 1}. úp ${num(t.overhang)} mm², cao ${num(t.size[2], 1)} mm`, "", { value: i })));
    pick.value = turn ?? "";
    pick.onchange = () => { if (pick.value === "") return; chosen.set(n, { sha: sha(n), i: +pick.value }); pack(); };
    label.append(pick);
    one.append(label, el("p", "Màu cam là mặt úp: hướng xuống, nghiêng dưới 45° so với khay và không nằm trên khay. Xoay hình nhìn từ dưới lên để thấy.", "soft"));
    if (r.sha !== sha(n)) { one.append(el("p", `Không chỉ được mặt úp: ${CHANGED}.`, "bad")); return; }
    detail = { part: n, faces: r.faces || [] };
    mark();
  }
  function wallsOf(n) {                                                                // the result of the thickness test, also when there is none yet
    const t = thin.get(sha(n)), line = el("p", "", "", { id: "bed-walls" });
    if (!t) line.textContent = "Bề dày: chưa đo tới mảnh này.";
    else if (t.error) { line.textContent = `Chưa đo được bề dày: ${t.error}`; line.className = "bad"; }
    else {
      line.textContent = `${t.spots.length ? `Mỏng hơn ${num(t.limit, 1)} mm: ${count(t)}${realWalls(t).length ? `, mỏng nhất ${thinnest(t)}` : ""}` : `Không gặp chỗ nào mỏng hơn ${num(t.limit, 1)} mm`}. `
        + `Đo ${num(t.samples)} điểm, cách nhau khoảng ${num(t.spacing, 2)} mm; bỏ ${num(t.edges)} điểm ở mép và góc.`;
      line.className = t.spots.length ? "bad" : "";
    }
    const old = document.getElementById("bed-walls");
    if (old) old.replaceWith(line); else one.append(line);
  }

  // ---------------------------------------------------------------- thin places
  const CHANGED = "mảnh đã đổi hình trên máy chủ, hãy bấm Nạp lại";
  async function measure() {
    summary();
    if (running) return;                                                               // the loop below takes the parts of the new model too
    running = true;
    try {
      for (let n; p.visible && (n = info.printed.map((x) => x.part).find((x) => sha(x) && !thin.has(sha(x)))); ) {
        const key = sha(n);
        let r;
        try { r = await app.api.get(`/api/bed/thin/${encodeURIComponent(n)}`); } catch (e) { r = { error: e.message }; }
        thin.set(key, r.sha && r.sha !== key ? { error: CHANGED } : r);
        if (!p.visible) break;
        summary(); mark();
        if (part && sha(part) === key) wallsOf(part);
      }
    } finally { running = false; }
  }
  function summary() {
    const rows = info.printed.map((x) => [x.part, thin.get(sha(x.part))]), done = rows.filter(([, t]) => t && !t.error), failed = rows.filter(([, t]) => t?.error), waiting = rows.length - done.length - failed.length;
    const bad = done.filter(([, t]) => t.spots.length).sort((a, b) => (realWalls(a[1])[0]?.mm ?? 1) - (realWalls(b[1])[0]?.mm ?? 1)), sum = (k) => done.reduce((s, [, t]) => s + t[k], 0), limit = num(info.limit, 1);
    const keep = walls.querySelector("ul")?.scrollTop || 0, ul = el("ul", "", "pairs");
    ul.style.cssText = "max-height: 190px; overflow-y: auto";
    ul.append(...bad.map(([n, t]) => {
      const li = el("li"), b = el("button", "", "", { onclick: () => go(n) });
      b.append(el("span", `${n}: ${count(t)}`), el("span", thinnest(t))); li.append(b);
      return li;
    }));
    walls.replaceChildren(el("h3", `Mỏng hơn ${limit} mm: ${bad.length} trong ${done.length} loại đã đo`));
    if (waiting) walls.append(el("p", `Đang đo bề dày, còn ${waiting} loại…`, "soft"));
    walls.append(ul, ...list("Chưa đo được", failed.map(([n, t]) => `${n}: ${t.error}`), "bad"));
    if (bad.length) walls.append(el("p", "Chấm đỏ trên hình là các chỗ này, thấy được cả khi bị che. Mép sắc: chỗ mỏng dưới 0,05 mm, nơi hai mặt vát vào nhau.", "soft"));
    if (done.length) walls.append(el("p", `Đã đo ${num(sum("samples"))} điểm trên mặt mảnh. Chỗ mỏng hơn nằm giữa hai điểm đo vẫn có thể có. Đã bỏ ${num(sum("edges"))} điểm ở mép nhọn, góc và gờ thấp hơn 1,5 lần bề dày, vì ở đó phép đo này không cho bề dày thành. Vì vậy một mép vát nhọn có thể được nêu ở Sửa tay mà không có trong danh sách này.`, "soft"));
    ul.scrollTop = keep;
  }
  function go(n) {
    app.select([n]);
    if (!view.hidden.has(n)) view.fit([n]);                                            // it is not on a plate if no turn fits
  }

  // ---------------------------------------------------------------- marks in the picture
  function mark() {
    const shown = p.visible && info, a = [], v = new THREE.Vector3();
    if (shown) {
      view.scene.updateMatrixWorld();
      for (const m of view.meshes.values()) {
        if (view.hidden.has(m.name)) continue;
        for (const s of thin.get(sha(m.userData.part))?.spots || []) a.push(...v.set(...s.point).applyMatrix4(m.matrixWorld).toArray());
      }
    }
    dots.geometry.dispose();
    dots.geometry = new THREE.BufferGeometry().setAttribute("position", new THREE.Float32BufferAttribute(a, 3));
    dots.visible = a.length > 0;
    const same = shown && packed && detail ? (packed.plates[at] || []).filter((i) => i.part === detail.part) : [];       // left and right copy; the selected one is painted
    const m = view.meshes.get((same.find((i) => i.solid === app.selection.at(-1)) || same[0])?.solid);
    under.visible = !!m && detail.faces.length > 0;
    if (under.visible) {
      const from = m.geometry.index.array, to = new Uint32Array(3 * detail.faces.length);
      detail.faces.forEach((f, i) => to.set(from.subarray(3 * f, 3 * f + 3), 3 * i));
      under.geometry.dispose();
      under.geometry = new THREE.BufferGeometry().setAttribute("position", m.geometry.getAttribute("position").clone());
      under.geometry.setIndex(new THREE.BufferAttribute(to, 1));
      under.matrix.copy(m.matrixWorld); under.matrixWorldNeedsUpdate = true;
    }
    view.draw();
  }

  app.on("select", ({ names }) => { if (p.visible && info) look(names); });
  app.on("pose", () => { if (p.visible) { place(); mark(); } });                       // the bodies moved, the plate did not
  app.on("model", () => { if (p.visible) { packed = null; load(); } });
}
