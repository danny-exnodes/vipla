// "Độ bền": hold one place of a part, push another, see where it is strained most. The server calculates (wb/stress.py), this file asks and shows.
// Places are kept in the saved coordinates of the shape, so they stay on the part when a joint turns, and a right part asks the same question as its left one.
import { numberField } from "./numbers.js";

const RAMP = ["#f1ecdc", "#fdd27a", "#f98c3c", "#d9281c", "#6d0021"];                    // from no strain to the largest one
const HELD = "#0b5a8a", PUSHED = "#8a4b00", WORST = "#c2185b";
const PHASES = { first: "tìm thành chịu lực", fine: "lưới chính", coarse: "lưới thô để so" };
const WAYS = { in: "Đẩy vào mặt đã bấm", out: "Kéo ra khỏi mặt đã bấm", "+0": "Sang bên phải robot (+X)", "-0": "Sang bên trái robot (−X)", "+1": "Ra trước (+Y)", "-1": "Ra sau (−Y)", "+2": "Lên trên (+Z)", "-2": "Xuống dưới (−Z)" };
const num = (v, d = 2) => v.toLocaleString("vi-VN", { maximumFractionDigits: d, minimumFractionDigits: d });

export function register(app) {
  const { THREE, scene: view } = app;
  const el = (tag, text = "", cls = "", more = {}) => Object.assign(document.createElement(tag), { textContent: text, className: cls }, more);
  let picking = "fixed", solid = null, place = {}, job = null, round = 0, before = null, plan = null, result = null, answer = null, data = null, kept = null;      // place: {fixed, push}, each {p, n}

  const p = app.panel({ id: "stress", title: "Độ bền", open, close, pick });
  const pickRow = el("div", "", "row"), told = el("p", "", "soft"), form = el("form", "", "", { noValidate: true }), problem = el("p", "", "bad", { hidden: true }), out = el("div");
  told.setAttribute("role", "status"); problem.setAttribute("role", "alert");
  told.style.margin = "6px 0"; problem.style.overflowWrap = told.style.overflowWrap = "anywhere";
  const choose = Object.fromEntries([["fixed", "1. Chỗ giữ"], ["push", "2. Chỗ đẩy"]].map(([k, t]) => [k, el("button", t, "", { type: "button", onclick: () => { picking = k; guide(); } })]));
  const alone = el("button", "Bỏ chọn", "", { type: "button", onclick: () => { stop(); forget(); } });
  pickRow.append(choose.fixed, choose.push, alone);

  // ---------------------------------------------------------------- the question
  const field = {};
  function line(name, label, unit, value, more = {}) {
    const row = el("label"), f = numberField({ step: 0.1, min: 0, value, name, ...more });
    row.style.cssText = "display: grid; grid-template-columns: minmax(0, 1fr) 72px 30px; align-items: center; gap: 0 6px; margin-bottom: 4px";
    f.addEventListener("input", changed);
    row.append(el("span", label), f, el("span", unit, "soft"));
    field[name] = f;
    return row;
  }
  function menu(name, label, options) {
    const row = el("label"), s = el("select", "", "", { name });
    row.style.cssText = "display: grid; grid-template-columns: 74px minmax(0, 1fr); align-items: center; gap: 0 6px; margin-bottom: 4px";
    s.append(...Object.entries(options).map(([value, text]) => el("option", text, "", { value })));
    s.addEventListener("change", changed);
    row.append(el("span", label), s);
    field[name] = s;
    return row;
  }
  const bent = el("p", "Khớp đang xoay: hướng trước, sau, trên, dưới là hướng lúc robot đứng thẳng. Mũi tên trên hình chỉ hướng thật của mảnh.", "soft", { hidden: true });
  bent.style.marginBottom = "4px";
  const assumed = el("p", "Hai số này là giả định, chưa có phiếu đo của nhựa.", "soft");
  assumed.style.marginBottom = "6px";
  const go = el("button", "Tính", "", { type: "submit" }), halt = el("button", "Dừng", "", { type: "button", hidden: true, onclick: () => stop("Đã dừng, không có kết quả.") }), foot = el("div", "", "row");
  foot.append(go, halt);
  form.append(
    line("held", "Bán kính chỗ giữ", "mm", 3), line("area", "Bán kính chỗ đẩy", "mm", 1), menu("way", "Hướng", WAYS), bent, menu("kind", "Cho biết", { shift: "Uốn đi bao xa", force: "Lực đẩy" }),
    line("size", "Uốn đi", "mm", 0.5), menu("resin", "Vật liệu", { plan: "Nhựa của kế hoạch", own: "Tự gõ" }),
    line("E", "Độ cứng E", "MPa", ""), line("nu", "Hệ số nở ngang", "", ""), assumed, line("h", "Cỡ ô, để trống thì máy tự chọn", "mm", ""), foot);
  p.body.append(pickRow, told, form, problem, out);
  field.kind.addEventListener("change", () => { const row = field.size.parentElement.children, f = field.kind.value === "force"; row[0].textContent = f ? "Lực" : "Uốn đi"; row[2].textContent = f ? "N" : "mm"; });
  field.resin.addEventListener("change", resin);
  form.onsubmit = (e) => { e.preventDefault(); run(); };
  function resin() {
    const own = field.resin.value === "own";
    for (const k of ["E", "nu"]) { field[k].disabled = !own; field[k].style.background = own ? "" : "transparent"; if (!own && plan) field[k].number = plan.material[k]; }
  }
  app.api.get("/api/stress").then((d) => { plan = d; resin(); }, (e) => p.disable(`Độ bền: ${e.message}`));

  // ---------------------------------------------------------------- marks in the view
  const marks = new THREE.Group(), paint = new THREE.Group();                             // both lie in the coordinates of the shape
  for (const g of [marks, paint]) { g.matrixAutoUpdate = false; g.visible = false; view.scene.add(g); }
  view.beforeDraw.add(() => {
    const m = view.meshes.get(solid);
    marks.visible = !!m && p.visible; paint.visible = !!m?.visible && p.visible && !!result;
    if (!m) return;
    m.updateMatrixWorld();
    for (const g of [marks, paint]) { g.matrix.copy(m.matrixWorld); g.matrixWorldNeedsUpdate = true; }
  });
  function empty(g) { for (const o of [...g.children]) { o.traverse((x) => { x.geometry?.dispose(); x.material?.dispose(); }); g.remove(o); } }
  function dot(at, colour) {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(at, 3));
    const d = new THREE.Points(g, new THREE.PointsMaterial({ color: colour, size: 10, sizeAttenuation: false, depthTest: false, transparent: true }));
    d.renderOrder = 11; d.frustumCulled = false;
    return d;
  }
  function way() {                                                                     // unit vector in the coordinates of the shape
    const w = field.way.value, n = place.push?.n;
    if (w === "in" || w === "out") return n && n.map((v) => (w === "in" ? -v : v));
    const v = [0, 0, 0], a = +w[1];
    v[a] = (w[0] === "+" ? 1 : -1) * (a === 0 && view.meshes.get(solid)?.userData.mirrored ? -1 : 1);
    return v;
  }
  function draw() {
    empty(marks);
    for (const [k, colour, r] of [["fixed", HELD, field.held.number], ["push", PUSHED, field.area.number]]) {
      if (!place[k]) continue;
      if (r > 0) {
        const ball = new THREE.Mesh(new THREE.SphereGeometry(r, 32, 16), new THREE.MeshBasicMaterial({ color: colour, transparent: true, opacity: 0.35, depthWrite: false }));
        ball.position.set(...place[k].p); ball.renderOrder = 9;
        marks.add(ball);
      }
      marks.add(dot(place[k].p, colour));
    }
    if (place.push) {
      const d = new THREE.Vector3(...way()), at = new THREE.Vector3(...place.push.p), s = view.meshes.get(solid).geometry.boundingSphere.radius, long = Math.min(Math.max(s * 0.4, 3), 15);
      if (d.dot(new THREE.Vector3(...place.push.n)) < 0) at.addScaledVector(d, -long);      // pushing: the tip touches the face
      const arrow = new THREE.ArrowHelper(d, at, long, PUSHED, long * 0.3, long * 0.18);
      arrow.traverse((x) => { if (x.material) { x.material.depthTest = false; x.material.transparent = true; } x.renderOrder = 10; });
      marks.add(arrow);
    }
    if (result) marks.add(dot(result.where, WORST));
    view.draw();
  }

  // ---------------------------------------------------------------- choosing
  function open() {
    before = new Set(view.ghosts);
    const old = kept, m = old && view.meshes.get(old.solid);
    forget();
    if (!m || app.model.parts.find((x) => x.name === m.userData.part)?.sha !== old.sha) return;
    ({ solid, place, answer, data } = old); picking = null; result = answer.result;      // the last answer again, the fields still hold its question
    others(); guide(`Mảnh ${solid}. Kết quả tính lần trước.`); colour(data); show(answer); draw();
  }
  function close() {
    stop();
    kept = result && { solid, place, answer, data, sha: app.model.parts.find((x) => x.name === view.meshes.get(solid)?.userData.part)?.sha };
    solid = null; place = {}; clear(); draw();
    view.ghosts = before || new Set(); before = null;
    view.refresh(); app.emit("look");
  }
  function others() {                                                                  // the rest of the module is see-through while one part is looked at
    if (!p.visible) return;
    view.ghosts = solid ? new Set([...view.meshes.keys()].filter((n) => n !== solid)) : new Set(before);
    view.refresh(); app.emit("look");
  }
  function guide(text) {
    for (const [k, b] of Object.entries(choose)) b.setAttribute("aria-pressed", k === picking);
    choose.push.disabled = !solid;
    alone.hidden = !solid;
    const next = picking === "fixed" ? "Bấm lên mảnh, vào chỗ được giữ chặt." : picking === "push" ? "Bấm vào chỗ bị đẩy, trên cùng mảnh đó." : "Mũi tên là hướng đẩy. Bấm Tính, hoặc chọn lại một chỗ.";
    told.textContent = text || `${solid ? `Mảnh ${solid}. ` : ""}${next}`;
    ready();
  }
  function ready() {
    go.disabled = !!job || !(place.fixed && place.push);
    halt.hidden = !job;
  }
  function forget() { solid = null; place = {}; picking = "fixed"; clear(); problem.hidden = true; others(); guide(); draw(); }
  function pick(hit) {
    if (!hit || !picking) return !!picking;
    if (picking === "push" && hit.solid !== solid) { guide(`Chỗ đẩy phải nằm trên mảnh ${solid}. Muốn tính mảnh khác thì chọn lại chỗ giữ.`); return true; }
    const about = app.model.parts.find((x) => x.name === hit.part);
    if (!about.testable) { guide(`Không tính được mảnh ${hit.part}: ${about.problem}`); return true; }
    stop(); clear(); problem.hidden = true;
    if (hit.solid !== solid) { solid = hit.solid; place = {}; others(); }
    const back = view.meshes.get(solid).matrixWorld.clone().invert(), a = new THREE.Vector3(...hit.point), b = a.clone().add(new THREE.Vector3(...hit.normal));
    a.applyMatrix4(back); b.applyMatrix4(back);
    place[picking] = { p: a.toArray(), n: b.sub(a).normalize().toArray() };
    picking = picking === "fixed" && !place.push ? "push" : null;
    guide(); draw();
    return true;
  }
  function changed() { stop(); clear(); problem.hidden = true; guide(); draw(); }          // an old answer does not belong to a new question
  function clear() {
    result = null; out.replaceChildren(); empty(paint);
    for (const m of view.meshes.values()) m.material.visible = true;
  }

  // ---------------------------------------------------------------- calculating
  function say(text) { problem.textContent = text; problem.hidden = !text; }
  function stop(text) {
    round++;
    if (job) app.api.call("DELETE", `/api/stress/${job}`).catch(() => {});
    if (job && text) told.textContent = text;
    job = null; ready();
  }
  function question() {
    const v = {};
    for (const [k, label] of [["held", "Bán kính chỗ giữ"], ["area", "Bán kính chỗ đẩy"], ["size", field.kind.value === "force" ? "Lực" : "Độ uốn"], ["E", "Độ cứng E"], ["nu", "Hệ số nở ngang"], ["h", "Cỡ ô"]]) {
      const f = field[k];
      if (k === "h" && f.value.trim() === "") continue;
      if (!(f.number > 0) && !(k === "nu" && f.number === 0)) { f.focus(); throw new Error(`${label}: cần một số lớn hơn 0, ví dụ 2,5.`); }
      v[k] = f.number;
    }
    const kind = field.kind.value, area = { point: place.push.p, radius: v.area, [kind]: way().map((x) => x * v.size) };
    return { part: view.meshes.get(solid).userData.part, E: v.E, nu: v.nu, h: v.h, fixed: { point: place.fixed.p, radius: v.held }, [kind === "force" ? "load" : "move"]: area };
  }
  async function run() {
    if (job || !place.fixed || !place.push) return;
    clear(); say(""); draw();
    const mine = ++round;
    try {
      const ask = question();
      job = "…"; ready(); told.textContent = "Đang gửi…";
      const { id } = await app.api.post("/api/stress", ask);
      if (mine !== round) { app.api.call("DELETE", `/api/stress/${id}`).catch(() => {}); return; }
      job = id;
      for (;;) {
        const r = await app.api.get(`/api/stress/${id}`);
        if (mine !== round) return;
        if (r.state === "running") {
          told.textContent = `Đang tính ${PHASES[r.phase] || "(chuẩn bị)"}${r.cells ? `, ${r.cells.toLocaleString("vi-VN")} ô, vòng ${r.iteration}` : ""}. ${num(r.seconds, 0)} giây, nhiều nhất ${plan ? num(plan.seconds, 0) : "120"}.`;
          await new Promise((f) => setTimeout(f, 300));
          if (mine !== round) return;
          continue;
        }
        if (r.state !== "done") throw new Error(`Không có kết quả: ${r.error}`);
        const read = await (await app.api.call("GET", `/api/stress/${id}/field`)).arrayBuffer();
        if (mine !== round) return;
        if (r.result.sha !== app.model.parts.find((x) => x.name === ask.part)?.sha) throw new Error("Mảnh đã đổi hình trong lúc tính, kết quả bị bỏ. Hãy tính lại.");
        result = r.result; answer = r; data = read;
        colour(data); show(r); draw();
        told.textContent = `Mảnh ${solid}. Tính xong sau ${num(r.seconds, 1)} giây.`;
        break;
      }
    } catch (e) { if (mine === round) { say(e.message); told.textContent = `Mảnh ${solid}.`; } } finally { if (mine === round) { job = null; ready(); } }
  }

  // ---------------------------------------------------------------- the answer
  function colour(data) {
    const [nv, nt] = new Uint32Array(data, 0, 2), g = new THREE.BufferGeometry(), s = new Float32Array(data, 8 + 12 * nv + 12 * nt, nv), c = new Float32Array(3 * nv), stops = RAMP.map((x) => new THREE.Color(x)), k = new THREE.Color();
    for (let i = 0; i < nv; i++) {
      const x = Math.min(s[i] / result.max_strain_pct, 1) * (stops.length - 1), a = Math.min(Math.floor(x), stops.length - 2);
      k.lerpColors(stops[a], stops[a + 1], x - a).toArray(c, 3 * i);
    }
    g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(data, 8, 3 * nv), 3));
    g.setAttribute("color", new THREE.BufferAttribute(c, 3));
    g.setIndex(new THREE.BufferAttribute(new Uint32Array(data, 8 + 12 * nv, 3 * nt), 1));
    empty(paint);
    paint.add(new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.8, flatShading: true })));
    view.meshes.get(solid).material.visible = false;                                       // the coloured copy stands in its place; clicks still find the part
  }
  function look() {                                                                    // from outside, square to the surface at the worst point
    const m = paint.children[0], P = m.geometry.getAttribute("position"), I = m.geometry.index, w = new THREE.Vector3(...result.where), [a, b, c] = [0, 1, 2].map(() => new THREE.Vector3()), n = new THREE.Vector3();
    let near = Infinity;
    for (let i = 0; i < I.count; i += 3) {
      a.fromBufferAttribute(P, I.getX(i)); b.fromBufferAttribute(P, I.getX(i + 1)); c.fromBufferAttribute(P, I.getX(i + 2));
      const d = a.distanceToSquared(w) + b.distanceToSquared(w) + c.distanceToSquared(w);
      if (d < near) { near = d; n.copy(b).sub(a).cross(c.clone().sub(a)).normalize(); }
    }
    const M = view.meshes.get(solid).matrixWorld, to = w.clone().applyMatrix4(M), out_ = w.clone().add(n).applyMatrix4(M).sub(to).normalize();
    if (Math.abs(out_.z) > 0.9) out_.add(new THREE.Vector3(0.3, 0.3, 0)).normalize();
    view.controls.target.copy(to);
    view.camera.position.copy(to).addScaledVector(out_, Math.max(40, 25 * result.wall_mm));
    view.controls.update(); view.draw();
  }
  function show(r) {
    const d = r.result, limit = d.limit_pct, top = `Chỗ căng nhất giãn ${num(d.max_strain_pct)} %`;
    const verdict = el("p", d.verdict === "over" ? `${top}, quá mức ${num(limit, 0)} %.` : d.verdict === "under" ? `${top}, dưới mức ${num(limit, 0)} %.` : `Chưa kết luận được. ${top}.`, d.verdict === "over" ? "bad" : d.verdict === "unclear" ? "note" : "");
    verdict.style.fontWeight = 600; verdict.dataset.verdict = d.verdict;
    out.append(el("h3", "Kết quả ước tính"), verdict);
    if (d.other_material) out.append(el("p", `Danh sách mảnh ghi mảnh này là “${d.other_material}”, không phải nhựa in. Số của nhựa và mức ${num(limit, 0)} % không dùng được cho nó.`, "note"));
    const edge = d.edge_strain_pct > d.max_strain_pct;
    out.append(el("p", `Hai cỡ ô lệch nhau ${num(d.change_pct, 0)} %. Với ô thật nhỏ, số này có thể lên khoảng ${num(d.finer_strain_pct)} %${d.verdict === "unclear" && d.finer_strain_pct > limit ? `, tức là quá mức ${num(limit, 0)} %. Thử cỡ ô nhỏ hơn` : ""}.`));
    if (d.held_wall_mm !== null) {
      out.append(el("p", `Vùng giữ ăn vào chân thành mỏng đang uốn (dày ${num(d.wall_mm)} mm), nên đoạn đó bị giữ cứng và số trên không đúng với mảnh thật. ${d.held_wall_mm >= 0.3 ? `Giảm Bán kính chỗ giữ xuống ${num(d.held_wall_mm, 1)} mm hoặc nhỏ hơn` : "Chọn chỗ giữ xa thành mỏng hơn"}, rồi tính lại. Đừng tăng bán kính này.`, "bad"));
    } else if (edge) {
      out.append(el("p", `Số trên không tính vùng sát chỗ giữ và chỗ đẩy. Ở đó giãn nhiều hơn, tới ${num(d.edge_strain_pct)} %${d.edge_strain_pct > limit ? `, quá mức ${num(limit, 0)} %` : ""}, một phần do cách giữ và cách đẩy. Muốn biết chắc, chọn chỗ giữ xa thành mỏng hơn, hoặc tăng bán kính chỗ đẩy, rồi tính lại.`, "note"));
    }
    const walls = { held: "chỗ giữ", pushed: "chỗ đẩy" }, more = d.other_walls.map((k) => walls[k]);
    if (more.length) out.append(el("p", `Vùng ${more.join(" và ")} còn chạm một thành khác ở sau khe. Phép tính chỉ ${d.other_walls.includes("held") ? "giữ" : "đẩy"} thành đã bấm, thành kia để yên.`, "note"));
    if (d.section_pct > 3) out.append(el("p", `Lưới ô làm tiết diện chỗ chịu lực lệch ${num(d.section_pct, 0)} % so với mảnh thật; phần lệch này đã được cộng vào số “có thể lên”.`, "note"));
    const bar = el("div"), ends = el("div"), find = el("button", "Đến chỗ căng nhất", "", { type: "button", onclick: look });
    bar.style.cssText = `height: 12px; margin-top: 6px; border: 1px solid #6c777f; border-radius: 2px; background: linear-gradient(to right, ${RAMP.join(", ")})`;
    bar.setAttribute("role", "img"); bar.ariaLabel = `Thang màu từ 0 đến ${num(d.max_strain_pct)} %`;
    ends.style.cssText = "display: flex; justify-content: space-between; font-variant-numeric: tabular-nums";
    ends.append(el("span", "0 %"), el("span", `${num(d.max_strain_pct / 2)} %`), el("span", `${num(d.max_strain_pct)} %`));
    find.style.margin = "4px 0";
    out.append(bar, ends, el("p", "Màu sẫm nhất là chỗ căng nhất của mảnh này, không có nghĩa là quá mức. Chấm hồng đánh dấu chỗ đó.", "soft"), find);
    const table = el("table"), rows = [["Lực", `${num(d.force_n)} N`], ["Uốn đi", `${num(d.shift_mm)} mm`], ["Ứng suất lớn nhất", `${num(d.max_mises_mpa, 1)} MPa`], ["Độ giãn sát chỗ giữ, chỗ đẩy", `${num(d.edge_strain_pct)} %`],
      ["Thành mỏng nhất chịu lực", `${num(d.wall_mm)} mm`], ["Cỡ ô", `${num(d.h, 3)} mm`], ["Số ô", d.cells.toLocaleString("vi-VN")]];
    for (const [a, b] of rows) { const tr = el("tr"); tr.append(el("th", a, "", { scope: "row" }), el("td", b, "n")); table.append(tr); }
    const { E, nu, plan: same } = d.material;
    out.append(table, el("p", `Vật liệu: E ${num(E, 0)} MPa, hệ số nở ngang ${num(nu)}. Đây là số giả định, chưa có phiếu đo của nhựa.${same ? "" : ` Mức ${num(limit, 0)} % là của nhựa trong kế hoạch, chưa chắc đúng với vật liệu tự gõ.`}`, "note"),
      el("p", d.warning + (d.crumbs ? ` Đã bỏ ${d.crumbs} ô vụn ở mép sắc.` : ""), "note"));
  }

  app.on("pose", ({ q }) => { bent.hidden = !Object.values(q).some(Boolean); });
  app.on("model", () => { kept = null; });
  app.on("model", () => { stop(); before = before && new Set([...before].filter((n) => view.meshes.has(n))); forget(); });
}
