// Right panel: a slider per joint, named poses, what touches, servo load.
import { numberField, written } from "./numbers.js";

// The same names stand in JOINTS of wb/vi.py, for the texts of the server.
const JOINTS = {
  hip_pitch: "Hông gập", hip_roll: "Hông dang", knee: "Gối", ankle_pitch: "Cổ chân gập", ankle_roll: "Cổ chân lật", waist_yaw: "Eo xoay", waist: "Eo xoay",
  crunch: "Bụng gập", neck_yaw: "Cổ xoay", neck_pitch: "Cổ gập", shoulder_pitch: "Vai gập", shoulder_roll: "Vai dang", arm_twist: "Bắp tay xoay", elbow: "Khuỷu tay", wrist: "Cổ tay xoay",
  ankle_upper: "Cổ chân trên", ankle_lower: "Cổ chân dưới",                            // servos of the ankle, not joints
};
const LEG = ["hip_pitch", "hip_roll", "knee", "ankle_pitch", "ankle_roll"], ARM = ["shoulder_pitch", "shoulder_roll", "arm_twist", "elbow", "wrist"];
const GROUPS = ["Khớp của cụm", "Đầu và thân", "Giữa thân", "Tay trái", "Tay phải", "Chân trái", "Chân phải", "Bên trái", "Bên phải"];
const MANY = 12;                                                                       // joints; beyond it only the first groups are open, or what touches lies far down
const split = (n) => (/^[LR]\./.test(n) ? [n[0], n.slice(2)] : ["", n]);
export function jointLabel(n) {
  const [s, j] = split(n);
  return (JOINTS[j] || j) + (s ? (s === "L" ? " trái" : " phải") : "");
}
// Joints under their headings, those that move something first: Map heading -> names
export function grouped(joints) {
  const out = new Map(), all = Object.keys(joints), head = all.some((n) => n.startsWith("neck")), sides = all.some((n) => split(n)[0]);
  const of = (n) => { const [s, j] = split(n); return s ? (LEG.includes(j) ? "Chân" : ARM.includes(j) ? "Tay" : "Bên") + (s === "L" ? " trái" : " phải") : head ? "Đầu và thân" : sides ? "Giữa thân" : "Khớp của cụm"; };
  for (const n of all) out.set(of(n), [...(out.get(of(n)) || []), n]);
  const rank = ([g, names]) => GROUPS.indexOf(g) + (names.some((n) => joints[n].moves) ? 0 : 100);
  return new Map([...out].sort((a, b) => rank(a) - rank(b)));
}
const el = (tag, text = "", cls = "") => Object.assign(document.createElement(tag), { textContent: text, className: cls });
const num = (v, d = 2) => v.toLocaleString("vi-VN", { minimumFractionDigits: d, maximumFractionDigits: d });

export function jointsPanel(app, root) {
  const poseBox = el("section", "", "box"), hitBox = el("section", "", "box"), loadBox = el("section", "", "box");
  poseBox.ariaLabel = "Khớp"; hitBox.ariaLabel = "Chỗ chạm"; loadBox.ariaLabel = "Lực servo";
  root.append(poseBox, hitBox, loadBox);
  const fields = new Map(), folds = new Map(), shut = new Map();                       // folds: heading -> {box, names, title}; shut: what the user closed or opened

  function build() {
    fields.clear(); folds.clear();
    const names = Object.keys(app.model.joints), buttons = el("div", "", "row");
    for (const p of names.length ? app.model.presets : []) {
      const b = el("button", p.label);
      b.onclick = () => app.setPose(p.q);
      buttons.append(b);
    }
    poseBox.replaceChildren(el("h2", "Khớp"), buttons);
    buttons.style.margin = "5px 0";
    if (!names.length) {
      poseBox.append(el("p", app.model.missing.includes("kinematics.json") ? "Cụm này không có thông tin khớp nên không xoay được." : "Thông tin khớp của cụm không ghi giới hạn khớp nào.", "note"));
      return;
    }
    let shown = 0;
    for (const [title, list] of grouped(app.model.joints)) {
      const box = el("details"), head = el("summary", title);
      box.append(head);
      box.open = shut.has(title) ? !shut.get(title) : names.length <= MANY || shown + list.length <= MANY;
      if (box.open) shown += list.length;
      head.onclick = () => shut.set(title, box.open);                                  // before it changes
      poseBox.append(box);
      folds.set(title, { box, head, list });
      for (const n of list) box.append(joint(n));
    }
  }
  function joint(n) {
    const [, j] = split(n), [lo, hi] = app.model.joints[n].range;
    const line = el("div", "", "joint"), slide = el("input"), field = numberField({ min: lo, max: hi, value: 0 }), why = el("p", "", "note why");
    Object.assign(slide, { type: "range", min: lo, max: hi, step: 0.5, value: 0, ariaLabel: `${jointLabel(n)}, từ ${written(lo)} đến ${written(hi)} độ` });
    field.ariaLabel = `${jointLabel(n)}, số độ`;
    why.hidden = true; why.setAttribute("role", "status");
    const name = el("span", JOINTS[j] || j);
    name.title = `${n}: ${written(lo)}° đến ${written(hi)}°`;
    slide.oninput = () => { field.number = slide.value; app.turn(n, +slide.value); };
    field.onchange = () => { if (Number.isNaN(field.number)) field.number = Math.round((app.pose.q[n] || 0) * 100) / 100; else app.turn(n, field.number); };      // not a number: back to where the joint stands
    line.append(name, slide, field, why);
    if (!app.model.joints[n].moves) line.append(el("p", "Khớp này không làm mảnh nào của cụm chuyển động.", "soft why"));
    fields.set(n, { slide, field, why });
    return line;
  }

  function show({ q, reasons }) {
    for (const [n, f] of fields) {
      const v = Math.round((q[n] || 0) * 100) / 100;
      if (+f.slide.value !== v) f.slide.value = v;
      if (f.field.number !== v) f.field.number = v;
      f.why.hidden = !reasons[n];
      f.why.textContent = reasons[n] ? `Dừng ở ${num(v, 1)}°: ${reasons[n]}` : "";
    }
    for (const [title, { head, list }] of folds) {                                     // a closed group must not hide that a joint in it is turned
      const n = list.filter((x) => q[x]).length;
      head.textContent = n ? `${title} · ${n} khớp đang xoay` : title;
    }
  }

  function pairs(rows, right) {
    const ul = el("ul", "", "pairs");
    for (const c of rows) {
      const b = el("button"), li = el("li");
      b.append(el("span", `${c.a} × ${c.b}`), el("span", right(c)));
      b.title = "Chọn hai mảnh này và nhìn vào chỗ đó";
      b.onclick = () => { app.select([c.a, c.b]); app.scene.fit([c.a, c.b]); };
      li.append(b); ul.append(li);
    }
    return ul;
  }
  function hits(r) {
    hitBox.replaceChildren(el("h2", r?.contacts?.length ? `Chỗ chạm: ${r.contacts.length} cặp` : "Chỗ chạm"));
    loadBox.replaceChildren(el("h2", "Lực servo"));
    if (!r || r.error) {
      const text = r ? `Chưa kiểm tra được: ${r.error}` : "Đang tính…";
      hitBox.append(el("p", text, r ? "bad" : "soft")); loadBox.append(el("p", text, r ? "bad" : "soft"));
      return;
    }
    const turned = Object.keys(r.q).filter((n) => r.q[n]);
    if (r.rules.length) {
      const box = el("div", "", "note"), ul = el("ul");
      ul.append(...r.rules.map((t) => el("li", t)));
      box.append(el("p", "Tư thế này nằm ngoài quy định góc của cụm, lệnh kiểm tra không thử nó:"), ul);
      hitBox.append(box);
    }
    if (r.standing?.length) hitBox.append(el("p", `Chồng nhau ngay khi đứng thẳng, chưa có trong hồ sơ của cụm: ${r.standing.length} cặp.`, "bad"), pairs(r.standing, (c) => `${num(c.mm3)} mm³`));
    if (!fields.size) hitBox.append(el("p", "Không có khớp nên không có tư thế khác để so.", "soft"));
    else if (r.contacts.length) hitBox.append(pairs(r.contacts, (c) => `${num(c.mm3)} mm³`));
    else if (turned.length && turned.every((n) => !app.model.joints[n]?.moves)) hitBox.append(el("p", "Chưa thử được gì: khớp đang xoay không làm mảnh nào của cụm chuyển động.", "note"));
    else hitBox.append(el("p", "Không chạm thêm so với tư thế thẳng.", "soft"));
    if (r.allowed.length) hitBox.append(el("p", `Không tính là va chạm: ${r.allowed.map((c) => `${c.a} × ${c.b} (${c.why})`).join("; ")}.`, "soft"));
    if (r.not_testable.length) hitBox.append(el("p", `Không kiểm tra được, chưa biết có chạm hay không: ${r.not_testable.join(", ")}.`, "bad"));
    const T = Object.entries(r.torques);
    if (!T.length) { loadBox.append(el("p", r.torques_problem || "Không có servo nào tính được trong cụm này.", "soft")); return; }
    const t = el("table"), head = el("tr"), two = T.some(([n]) => split(n)[0]), rows = new Map();
    head.append(el("th", "Servo, kg cm"), ...(two ? [el("th", "Trái", "n"), el("th", "Phải", "n")] : [el("th", "Lực", "n")]), el("th", "Cho phép", "n"));
    t.append(head);
    for (const [n, x] of T) { const [s, j] = split(n); rows.set(j, { ...rows.get(j), [s]: x }); }                    // left and right side by side: 22 servos of a whole robot in 12 rows
    for (const [j, r] of rows) {
      const tr = el("tr"), cell = (x) => el("td", x ? num(x.servo_kgcm) : "", x && x.servo_kgcm > x.rated ? "n bad" : "n");
      tr.append(el("td", JOINTS[j] || j), ...(r[""] ? [Object.assign(cell(r[""]), { colSpan: two ? 2 : 1, style: two ? "text-align: center" : "" })] : [cell(r.L), cell(r.R)]), el("td", num(Object.values(r)[0].rated), "n"));
      t.append(tr);
    }
    const over = T.filter(([, x]) => x.servo_kgcm > x.rated).map(([n]) => jointLabel(n));
    if (over.length) loadBox.append(el("p", `Quá mức cho phép: ${over.join(", ")}.`, "bad"));
    loadBox.append(t, el("p", "Chỉ tính trọng lượng, thân giữ yên, chân không chạm đất.", "soft"));
  }

  app.on("model", () => { build(); hits(null); });
  app.on("pose", show);
  app.on("contacts", hits);
}
