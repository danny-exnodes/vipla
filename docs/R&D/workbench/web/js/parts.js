// Left panel: every solid under its body; search, hide, show alone, see-through.
import { colourOf } from "./scene.js";
import { entry, found, nothing } from "./words.js";

const BODIES = {
  pelvis: "Hông (khung chậu)", thigh: "Đùi", shin: "Ống chân", foot: "Bàn chân", knee_block: "Khối gối", ankle_cross: "Trục chữ thập cổ chân", yoke: "Càng hông", flange: "Mặt bích hông",
  front_slide: "Tấm trượt trước đùi", slide_wire: "Dây kéo tấm trượt", roll_horn: "Tay servo dang hông", roll_link: "Thanh dang hông", pitch_horn: "Tay servo gập hông", pitch_link: "Thanh gập hông",
  servo_knee: "Servo gối", horn_knee: "Tay servo gối", rod_knee: "Thanh gối", servo_ankle_upper: "Servo cổ chân trên", servo_ankle_lower: "Servo cổ chân dưới",
  horn_ankle_upper: "Tay servo cổ chân trên", horn_ankle_lower: "Tay servo cổ chân dưới", rod_ankle_upper: "Thanh cổ chân trên", rod_ankle_lower: "Thanh cổ chân dưới",
  abdomen: "Bụng", chest: "Ngực", neck: "Cổ", head: "Đầu", shoulder: "Vai", upper_arm: "Bắp tay", arm_lower: "Bắp tay dưới", forearm: "Cẳng tay", hand: "Bàn tay",
};
export function bodyLabel(body, bodies) {
  const right = body.startsWith("R_"), base = right ? body.slice(2) : body;
  return (BODIES[base] || base) + (right ? ", phải" : bodies["R_" + base] ? ", trái" : "");
}

export function partsPanel(app, root) {
  const view = app.scene;
  root.innerHTML = `
    <div id="find">
      <input type="search" placeholder="Tìm mảnh" aria-label="Tìm mảnh theo tên, nhóm hoặc mô tả, bằng tiếng Việt hoặc tiếng Anh">
      <div class="row">
        <button data-do="hide" title="Phím H trong danh sách">Ẩn</button><button data-do="alone" title="Phím S trong danh sách">Hiện riêng</button><button data-do="ghost" title="Phím T trong danh sách">Trong suốt</button><button data-do="all">Hiện tất cả</button>
      </div>
      <p class="soft" role="status"></p>
    </div>
    <div id="tree" role="tree" aria-label="Mảnh theo khối" aria-multiselectable="true"></div>
    <div id="about"></div>`;
  const search = root.querySelector("input"), tree = root.querySelector("#tree"), about = root.querySelector("#about"), miss = root.querySelector("#find p");
  const button = Object.fromEntries([...root.querySelectorAll("[data-do]")].map((b) => [b.dataset.do, b]));
  const open = new Set();
  let rows = [], parts = new Map();                                                    // row: {el, state, solids, body, solid, text}

  function row(kind, label, level) {
    const el = document.createElement("div"), name = document.createElement("span"), state = document.createElement("span");
    el.className = kind; el.setAttribute("role", "treeitem"); el.setAttribute("aria-level", level); el.tabIndex = -1;
    name.className = "label"; name.textContent = label; el.title = label;
    state.className = "state";
    el.append(name, state);
    return { el, state };
  }
  function build() {
    parts = new Map(app.model.parts.map((p) => [p.name, p]));
    const of = new Map(app.model.solids.map((s) => [s.name, parts.get(s.part)]));
    rows = [];
    for (const [body, solids] of Object.entries(app.model.bodies)) {
      const g = row("group", bodyLabel(body, app.model.bodies), 1);
      rows.push({ ...g, body, solids, solid: null });
      for (const n of solids) {
        const p = of.get(n), r = row("part", n, 2), dot = document.createElement("span");
        dot.className = "dot"; dot.style.background = colourOf(p.colour);
        r.el.prepend(dot);
        rows.push({ ...r, body, solids: [n], solid: n, part: p, text: entry(n, p.what, p.module, bodyLabel(body, app.model.bodies)) });
      }
    }
    tree.replaceChildren(...rows.map((r) => r.el));
    rows.forEach((r) => { r.el.row = r; });
    if (rows[0]) rows[0].el.tabIndex = 0;
    filter();
    update();
  }
  function filter() {
    const asked = search.value.trim(), hits = new Set(rows.filter((r) => r.solid && found(r.text, asked)).map((r) => r.solid));
    for (const r of rows) {
      const some = r.solids.some((n) => hits.has(n)), wide = asked !== "" || open.has(r.body);
      r.el.hidden = r.solid ? !(some && wide) : !some;
      if (!r.solid) r.el.setAttribute("aria-expanded", wide);
    }
    if (!shown().some((r) => r.el.tabIndex === 0)) focusRow(shown()[0], false);
    miss.textContent = nothing(asked, hits.size);
  }
  function update() {
    for (const r of rows) {
      const all = (set) => r.solids.every((n) => set.has(n)), off = all(view.hidden), loose = r.part && !r.part.testable;
      r.el.classList.toggle("off", off);
      r.el.setAttribute("aria-selected", all(view.selected));
      r.state.textContent = loose ? "không kiểm tra được" : off ? "ẩn" : all(view.ghosts) ? "trong suốt" : r.solid ? "" : r.solids.length;
      r.state.classList.toggle("bad", !!loose);
    }
    const chosen = [...view.selected], none = !chosen.length;
    for (const k of ["hide", "alone", "ghost"]) button[k].disabled = none;
    const flag = (k, set) => button[k].setAttribute("aria-pressed", !none && chosen.every((n) => set.has(n)));
    flag("hide", view.hidden); flag("ghost", view.ghosts);
    describe(chosen);
  }
  function describe(chosen) {
    const line = (text, cls = "") => Object.assign(document.createElement("p"), { textContent: text, className: cls });
    if (chosen.length !== 1) { about.replaceChildren(line(chosen.length ? `Đang chọn ${chosen.length} khối.` : matchMedia("(pointer: coarse)").matches ? "Chạm vào mảnh trên hình hoặc trong danh sách." : "Bấm vào mảnh trên hình hoặc trong danh sách. Giữ Ctrl để chọn nhiều.", "soft")); return; }
    const m = view.meshes.get(chosen[0]), p = parts.get(m?.userData.part);
    if (!p) { about.replaceChildren(); return; }
    const name = line(chosen[0]); name.style.fontWeight = 600;
    about.replaceChildren(name, line(bodyLabel(m.userData.body, app.model.bodies), "soft"), ...(p.problem ? [line(p.problem, "bad")] : []), ...(p.mounted ? [] : [line("không lắp vào robot", "soft")]), line(p.what, "soft"));
  }

  const act = {
    hide() { flip(view.hidden); },
    ghost() { flip(view.ghosts); },
    alone() { const keep = new Set(view.selected); if (keep.size) { view.hidden = new Set([...view.meshes.keys()].filter((n) => !keep.has(n))); looks(); } },
    all() { view.hidden.clear(); view.ghosts.clear(); looks(); },
  };
  function flip(set) {
    const S = [...view.selected], on = S.every((n) => set.has(n));
    for (const n of S) if (on) set.delete(n); else set.add(n);
    looks();
  }
  function looks() { view.refresh(); app.emit("look"); }
  for (const [k, b] of Object.entries(button)) b.onclick = act[k];

  const shown = () => rows.filter((r) => !r.el.hidden);
  function focusRow(r, go = true) {
    if (!r) return;
    for (const x of rows) x.el.tabIndex = -1;
    r.el.tabIndex = 0;
    if (go) r.el.focus();
  }
  function expand(r, on) { if (on) open.add(r.body); else open.delete(r.body); filter(); }
  tree.onclick = (e) => {
    const r = e.target.closest("[role=treeitem]")?.row;
    if (!r) return;
    focusRow(r);
    if (!r.solid && !search.value && matchMedia("(pointer: coarse)").matches) expand(r, !open.has(r.body));      // a finger opens the group wherever it lands, and selects it
    else if (!r.solid && !search.value && e.offsetX < 18 && e.target === r.el) return expand(r, !open.has(r.body));
    app.select(r.solids, e.ctrlKey || e.metaKey);
  };
  tree.ondblclick = (e) => { const r = e.target.closest(".group")?.row; if (r) expand(r, !open.has(r.body)); };
  tree.onkeydown = (e) => {
    const r = document.activeElement.row, list = shown(), i = list.indexOf(r);
    if (!r || e.altKey) return;
    const to = { ArrowDown: list[i + 1], ArrowUp: list[i - 1], Home: list[0], End: list.at(-1) };
    if (e.key in to) focusRow(to[e.key]);
    else if (e.key === "ArrowRight" && !r.solid) expand(r, true);
    else if (e.key === "ArrowLeft") { const g = rows.find((x) => !x.solid && x.body === r.body); if (!r.solid || !search.value) expand(g, false); focusRow(g); }
    else if (e.key === "Enter" || e.key === " ") app.select(r.solids, e.ctrlKey || e.metaKey);
    else if (!e.ctrlKey && !e.metaKey && { h: 1, s: 1, t: 1 }[e.key]) {
      if (!r.solids.every((n) => view.selected.has(n))) app.select(r.solids);
      act[{ h: "hide", s: "alone", t: "ghost" }[e.key]]();
    } else return;
    e.preventDefault();
  };
  search.oninput = filter;

  app.on("model", build);
  app.on("look", update);
  app.on("select", ({ from }) => {
    if (from === "view" && view.selected.size === 1) {                                 // picked on the picture: show where it stands in the list
      const r = rows.find((x) => view.selected.has(x.solid));
      if (r) { open.add(r.body); filter(); focusRow(r, false); r.el.scrollIntoView({ block: "nearest" }); }
    }
    update();
  });
}
