// "Sửa tay": click a face, choose a shape and its size, see it drawn, "Áp dụng" makes a new version and checks it. The server does all geometry; nothing is written before "Áp dụng".
import * as THREE from "three";
import { latest } from "./api.js";
import { numberField } from "./numbers.js";

const MIRROR = new THREE.Matrix4().makeScale(-1, 1, 1), COLOURS = { add: "#0f7a3d", cut: "#d3281d" }, ACROSS = "#0b5a8a", ALONG = "#7a3fa0";
const el = (tag, text = "", cls = "", more = {}) => Object.assign(document.createElement(tag), { textContent: text, className: cls }, more);
const comma = (v, n = 2) => String(+(+v).toFixed(n)).replace(".", ",");

export function register(app) {
  const view = app.scene, drawn = new THREE.Group(), p = app.panel({ id: "edits", title: "Sửa tay", open, close, pick });
  let state = null, click = null, seen = null, fields = new Map(), busy = false, asked = 0;      // click: {solid, part, sha, point, normal, q}; seen: last answer of the preview, null while it is out of date
  view.scene.add(drawn);

  const where = el("p", "", "", { role: "status" }), form = el("form", "", "", { noValidate: true }), told = el("div"), done = el("div"), problem = el("p", "", "bad", { hidden: true, role: "alert" });
  told.setAttribute("aria-live", "polite");
  for (const x of [where, told, done, problem]) x.style.overflowWrap = "anywhere";
  where.style.marginBottom = "6px";
  const shape = el("select"), op = el("select"), other = el("select"), sizeBox = el("div"), place = el("div"), apply = el("button", "Áp dụng", "", { type: "submit" });
  const otherRow = row("Nối với mảnh", other);
  form.append(row("Hình", shape), row("Cách làm", op), otherRow, sizeBox, place, apply);
  p.body.append(where, form, problem, told, done);

  function row(label, input, unit = "") {
    const r = el("label"), t = el("span", label);
    r.style.cssText = `display: grid; grid-template-columns: ${unit ? "minmax(0, 1fr) 68px 24px" : "92px minmax(0, 1fr)"}; align-items: center; gap: 0 6px; margin-bottom: 5px`;
    input.style.minWidth = 0;
    r.append(t, input);
    if (unit) r.append(el("span", unit, "soft"));
    r.said = t;
    return r;
  }
  const number = (name, value, min, max, step) => { const f = numberField({ name, value, min, max, step, oninput: changed }); f.good = () => f.number >= min && f.number <= max; fields.set(name, f); return f; };
  const good = (f) => !f.good || f.good();
  const say = (text) => { problem.textContent = text; problem.hidden = !text; };

  // ---------------------------------------------------------------- the form
  function choose() {                                                                  // another shape: its own sizes, from the usual values
    const S = state.shapes[shape.value], ways = S.two ? [["add", "Chốt ở mảnh vừa bấm"], ["cut", "Lỗ ở mảnh vừa bấm"]] : shape.value === "servo_tray" ? [["add", "Thêm vào"]] : [["cut", "Khoét vào"], ["add", "Thêm vào"]];
    op.replaceChildren(...ways.map(([v, t]) => new Option(t, v)));
    otherRow.hidden = !S.two;
    other.replaceChildren(new Option("Tự tìm", ""));
    fields = new Map();
    sizeBox.replaceChildren(...Object.entries(S.sizes).map(([n, s]) => {
      if (!s.choices) { const r = row(s.label, number(n, s.value, s.min, s.max, s.max < 1 ? 0.01 : 0.1), s.unit), t = el("small", `${comma(s.min)} đến ${comma(s.max)}`, "soft"); t.style.display = "block"; r.said.append(t); return r; }
      const f = typeof s.value === "boolean" ? el("input", "", "", { type: "checkbox", checked: s.value, onchange: changed }) : el("select", "", "", { onchange: changed });
      if (f.tagName === "SELECT") { f.append(...s.choices.map((c) => new Option(c, c))); f.value = s.value; } else f.style.justifySelf = "start";
      fields.set(n, f);
      return row(s.label, f);
    }));
    place.replaceChildren(row("Dời ngang (mũi tên xanh)", number(":u", 0, -300, 300, 0.1), "mm"), row("Dời dọc (mũi tên tím)", number(":v", 0, -300, 300, 0.1), "mm"), row("Xoay trong mặt", number(":a", 0, -360, 360, 5), "°"));
    changed();
  }
  shape.onchange = choose;
  op.onchange = () => { other.replaceChildren(new Option("Tự tìm", "")); changed(); };
  other.onchange = () => changed();

  function wanted() {                                                                  // what the form asks for, null if it is not complete
    if (!click || ![...fields.values()].every(good)) return null;
    const size = {};
    for (const [n, f] of fields) if (n[0] !== ":") size[n] = f.type === "checkbox" ? f.checked : f.good ? f.number : f.value;
    const v = (n) => fields.get(n).number;
    return { q: click.q, solid: click.solid, sha: click.sha, point: click.point, normal: click.normal, op: op.value, shape: shape.value, size, shift: [v(":u"), v(":v")], angle: v(":a"), other: other.value || null };
  }
  function changed() {
    seen = null; say(""); clear(); told.replaceChildren(); preview.cancel();
    for (const f of fields.values()) { const bad = !good(f); f.setAttribute("aria-invalid", bad); f.style.borderColor = bad ? "var(--bad)" : ""; f.style.background = bad ? "var(--bad-soft)" : ""; }
    const w = wanted();
    if (w && p.visible) { told.append(el("p", "Đang tính thử…", "soft")); preview.run(w); }
    else if (click) told.append(el("p", "Có ô chưa phải là một số, hoặc số nằm ngoài khoảng cho phép.", "bad"));
    mark();
  }
  function mark() {
    apply.disabled = busy || !seen?.ok; apply.textContent = busy ? "Đang làm và kiểm tra…" : "Áp dụng";
    for (const x of [shape, op, other, ...fields.values(), ...done.querySelectorAll("button")]) x.disabled = busy;
    where.textContent = click ? `Mặt đã chọn: ${click.solid}. Bấm mặt khác để đổi.` : "Bấm vào mặt cần sửa trên mô hình. Mặt bị che thì ẩn mảnh che nó ở danh sách bên trái trước.";
  }

  // ---------------------------------------------------------------- preview
  const preview = latest((w) => app.api.post("/api/edits/preview", w), show, (e) => { told.replaceChildren(el("p", e.message, "bad")); }, 250);
  function show(r) {
    if (!p.visible) return;
    seen = r;
    const pick = other.value;
    other.replaceChildren(new Option(!pick && r.other ? `Tự tìm: ${r.other}` : "Tự tìm", ""), ...[...new Set([...r.others, ...(pick ? [pick] : [])])].map((n) => new Option(n, n)));
    other.value = pick;
    clear();
    for (const t of r.tools) {
      const g = new THREE.BufferGeometry();
      g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(t.vertices), 3));
      g.setIndex(t.triangles);
      for (const s of app.model.solids.filter((x) => x.part === t.part)) {              // drawn through the part: a hole lies inside it
        const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: COLOURS[t.kind], roughness: 0.7, flatShading: true, transparent: true, opacity: 0.6, depthTest: false }));
        m.matrixAutoUpdate = false; m.renderOrder = 10; m.userData = { body: s.body, mirrored: s.mirrored, kind: t.kind, part: t.part };
        drawn.add(m);
      }
    }
    if (r.frame && click) {                                                            // which way "ngang" and "dọc" go: before the turn, from the place of the shape
      const F = r.frame, a = -(fields.get(":a").number * Math.PI) / 180, axis = (i) => new THREE.Vector3(F[0][i], F[1][i], F[2][i]), x = axis(0), y = axis(1), at = axis(3).addScaledVector(axis(2), 0.2);
      const s = app.model.solids.find((k) => k.name === click.solid), long = Math.min(8, Math.max(4, view.meshes.get(click.solid).geometry.boundingSphere.radius * 0.3)), g = new THREE.Group();
      for (const [d, colour] of [[x.clone().multiplyScalar(Math.cos(a)).addScaledVector(y, Math.sin(a)), ACROSS], [y.clone().multiplyScalar(Math.cos(a)).addScaledVector(x, -Math.sin(a)), ALONG]]) {
        const arrow = new THREE.ArrowHelper(d.normalize(), at, long, colour, long * 0.25, long * 0.14);
        arrow.traverse((k) => { if (k.material) { k.material.depthTest = false; k.material.transparent = true; } k.renderOrder = 11; });
        g.add(arrow);
      }
      g.matrixAutoUpdate = false; g.userData = { body: s.body, mirrored: s.mirrored, axes: true };
      drawn.add(g);
    }
    put();
    const rows = [];
    if (!r.ok) rows.push(el("p", `Không làm được: ${r.refused}.`, "bad"));
    for (const w of r.warnings) rows.push(el("p", `Lưu ý: ${w}.`, "note"));
    if (r.strain_percent !== null) rows.push(el("p", r.strain_percent > 0 ? `Độ giãn khi bấm vào: ${comma(r.strain_percent)} %, cho phép 4 %.` : "Mối nối này không có phần uốn."));
    for (const [n, v] of Object.entries(r.changes)) rows.push(el("p", `${n}: ${v > 0 ? "thêm" : "bớt"} ${comma(Math.abs(v), 1)} mm³${app.model.parts.find((x) => x.name === n)?.copies === 2 ? ", cả bản trái và bản phải" : ""}.`));
    for (const n of r.notes) rows.push(el("p", `${n[0].toUpperCase()}${n.slice(1)}.`, "soft"));
    if (r.tools.length) rows.push(el("p", "Trên hình: xanh lá là phần thêm, đỏ là phần khoét. Chưa ghi gì.", "soft"));
    told.replaceChildren(...rows);
    mark();
  }
  function put() {
    for (const m of drawn.children) {
      const T = app.pose.matrices[m.userData.body];
      if (T) m.matrix.set(...T.flat()); else m.matrix.identity();
      if (m.userData.mirrored) m.matrix.multiply(MIRROR);
      m.matrixWorldNeedsUpdate = true;
    }
    view.draw();
  }
  function clear() {
    for (const m of [...drawn.children]) { m.traverse((k) => { k.geometry?.dispose(); k.material?.dispose(); }); drawn.remove(m); }
    view.draw();
  }

  // ---------------------------------------------------------------- new version, undo
  form.onsubmit = (e) => {
    e.preventDefault();
    const w = wanted();
    if (w && seen?.ok) act("/api/edits/apply", { ...w, other: w.other || seen.other }, "Đã làm bản mới và kiểm tra nhanh.");
  };
  async function act(path, body, text) {
    if (busy) return;
    busy = true; say(""); mark();
    app.status("Đang làm, có thể mất tới vài phút…");
    try {
      await app.api.post(path, body);
      await app.load();                                                                // its "model" event clears the click and fetches the report
      if (!document.getElementById("status").classList.contains("bad")) app.status(text);
    } catch (e) { say(e.message); app.status(""); } finally { busy = false; mark(); }
  }
  function list(title, rows, cls = "") {
    if (!rows.length) return [];
    const ul = el("ul", "", cls);
    ul.style.cssText = "margin: 2px 0 0; padding-left: 16px";
    ul.append(...rows.map((r) => el("li", r)));
    return [el("h3", `${title}: ${rows.length}`), ul];
  }
  function history() {
    done.replaceChildren();
    if (!state?.version) return;
    const { edits, report, version, shapes } = state, last = edits.at(-1), names = [last.part, last.other_part].filter(Boolean);
    const size = (e) => Object.entries(shapes[e.shape].sizes).filter(([n]) => e.size?.[n] !== undefined && e.size[n] !== false).map(([n, s]) => (e.size[n] === true ? s.label.toLowerCase() : s.unit ? `${s.label.toLowerCase()} ${comma(e.size[n])}` : e.size[n]));
    const line = (e) => `${e.other_part ? (e.op === "add" ? "Chốt" : "Lỗ") : e.op === "add" ? "Thêm" : "Khoét"}: ${shapes[e.shape].label} (${size(e).join(", ")}${shapes[e.shape].sizes.model ? "" : " mm"}), ${e.part}${e.other_part ? ` với ${e.other_part}` : ""}`;
    done.append(...list("Chỗ đã sửa tay", edits.map(line)), el("button", "Hoàn tác chỗ sửa cuối", "", { type: "button", onclick: () => act("/api/edits/undo", {}, "Đã mở lại bản trước. Bản vừa rời còn ở Bản lưu, mục Bản tạm gần đây.") }), el("p", `Bản ${version}. Bản gốc không bị sửa.`, "soft"));
    const warned = edits.flatMap((e, i) => (e.warnings || []).map((w) => (edits.length > 1 ? `Chỗ sửa ${i + 1}, ${w}` : `${w[0].toUpperCase()}${w.slice(1)}`))), unknown = edits.filter((e) => !e.warnings).length;      // the check below does not measure walls
    done.append(...list("Cần xem lại ở chỗ sửa tay", warned, "bad"));
    if (unknown) done.append(el("p", `${unknown} chỗ sửa làm từ trước không còn giữ lời cảnh báo lúc xem thử.`, "note"));
    if (!report) return;
    const about = (t) => names.some((n) => new RegExp(`(^|[^\\w])(R_)?${n}([^\\w]|$)`).test(t)), mine = report.problems.filter(about), verdict = el("p", !report.ok ? `Kiểm tra nhanh: ${report.problems.length} lỗi, ${mine.length} lỗi có tên mảnh vừa sửa.` : warned.length ? `Kiểm tra nhanh không thấy va chạm mới, nhưng còn ${warned.length} điều cần xem lại ở trên.` : `Kiểm tra nhanh: không thấy lỗi${report.but ? `, nhưng ${report.but}` : ""}.`, report.ok && !warned.length && !report.but ? "" : "bad");
    verdict.style.fontWeight = 600;
    done.append(verdict, el("p", `Ước tính trên máy, ${report.note}.`, "soft"), ...list("Lỗi", [...mine, ...report.problems.filter((t) => !about(t))], "bad"), ...list("Chỉ giữ bằng ma sát", report.escape.no_positive_catch, "bad"), ...list("Chưa kiểm tra", report.not_tested));
  }

  // ---------------------------------------------------------------- page events
  function pick(hit) {
    if (!hit || busy || !state) return !!hit;
    const part = app.model.parts.find((x) => x.name === hit.part);
    click = { solid: hit.solid, part: hit.part, sha: part.sha, point: hit.point, normal: hit.normal, q: { ...app.pose.q } };
    if (other.options.length > 1) other.replaceChildren(new Option("Tự tìm", ""));
    changed();
    return true;
  }
  function open() { if (state) changed(); }
  function close() { preview.cancel(); clear(); seen = null; told.replaceChildren(); }
  app.on("pose", put);
  app.on("model", async () => {
    if (click && app.model.parts.find((x) => x.name === click.part)?.sha !== click.sha) click = null;
    const mine = ++asked;
    try {
      const s = await app.api.get("/api/edits");
      if (mine !== asked) return;
      const first = !state;
      state = s;
      if (first) { shape.append(...Object.entries(s.shapes).map(([n, x]) => new Option(x.label, n))); shape.value = "cylinder"; choose(); } else changed();
      history(); mark();
    } catch (e) { if (mine === asked) say(e.message); }
  });
  mark();
}
