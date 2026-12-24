// Starts the page and holds the state all tools share.
//
// What a tool gets: export function register(app) in the file named in tools.js. app has
//   api          {get, post, patch, call, mesh}; a failed call throws an Error with a Vietnamese message
//   scene        View of scene.js: meshes, setLocal, highlight(names, colour, layer), pick, fit, picture, hidden, ghosts, refresh, renderer, camera, controls, scene, beforeDraw, draw
//   model        answer of /api/model
//   pose         {q, matrices, reasons} as shown now; setPose(q), turn(joint, degrees)
//   contacts     last answer of /api/contacts, null while it is calculated
//   selection    array of solid names; select(names, add)
//   on(event, f) "model" new shapes, "pose" pose shown, "contacts", "select", "look" hidden or see-through changed; returns a function that ends it
//   panel({id, title, open, close, pick}) -> {body, show(), hide(), disable(reason), visible}; one tool panel is open at a time.
//                pick(hit) gets clicks on the model while the panel is open; return true to keep the click from selecting
//   status(text, bad), reload(), load(), idle()
import * as THREE from "three";
import * as api from "./api.js";
import { jointsPanel } from "./joints.js";
import { partsPanel } from "./parts.js";
import { View } from "./scene.js";
import { isRobot } from "./film.js";
import { shapes } from "./light.js";
import { TOOLS as ALL, missing } from "./tools.js";

const FILES = { "kinematics.json": "thông tin khớp", "build-order.json": "thứ tự lắp" };
const $ = (id) => document.getElementById(id), open = "public" in document.documentElement.dataset;   // open: the public link
const TOOLS = ALL.filter((t) => !(open && t.home));
const listeners = new Map(), faulty = new WeakSet();
const narrow = matchMedia("(max-width: 760px)");
let wanted = {}, contactTimer = 0, openPanel = null, fade = 0;

const app = {
  THREE, api: { get: api.get, post: api.post, patch: api.patch, call: api.call, mesh: api.mesh },
  scene: new View($("canvas")), model: null, pose: { q: {}, matrices: {}, reasons: {} }, contacts: null, tools: {}, errors: [],
  get selection() { return [...this.scene.selected]; },

  on(event, f) {
    if (!listeners.has(event)) listeners.set(event, new Set());
    listeners.get(event).add(f);
    return () => listeners.get(event).delete(f);
  },
  emit(event, data) {
    for (const f of listeners.get(event) || []) {
      try { f(data); } catch (e) {                                                    // one tool must not stop the others; told once, not at every move of a slider
        if (!faulty.has(f)) { faulty.add(f); trouble(`lỗi khi xử lý "${event}"`, e); }
      }
    }
  },
  status(text = "", bad = false) {                                                    // what is done goes away after a while; faults and work that goes on ("…") stay
    clearTimeout(fade);
    $("status").textContent = text; $("status").classList.toggle("bad", bad);
    if (text && !bad && !text.endsWith("…") && !/^Đang /.test(text)) fade = setTimeout(() => { $("status").textContent = ""; }, 8000);
  },

  select(names, add = false, from = "list") {
    const S = this.scene.selected, list = [...names].filter((n) => this.scene.meshes.has(n));
    if (add && list.length && list.every((n) => S.has(n))) list.forEach((n) => S.delete(n));
    else { if (!add) S.clear(); list.forEach((n) => S.add(n)); }
    this.scene.refresh();
    this.emit("select", { names: [...S], from });
  },

  setPose(q) { wanted = { ...q }; stale(); poses.run(wanted); },
  turn(joint, degrees) { this.setPose({ ...wanted, [joint]: degrees }); },
  async idle() { while (!poses.idle || !contacts.idle || contactTimer) await new Promise((r) => setTimeout(r, 10)); },

  // Fetch the model the server has open now, keep pose, camera and what is hidden.
  async load() {
    const first = !this.model;
    poses.cancel(); stale();
    this.model = await api.get("/api/model");
    const light = open || narrow.matches ? await shapes(narrow.matches ? "phone" : "fine", (x) => this.status(x.of ? `Đang tải hình, ${Math.round((100 * x.got) / x.of)} %` : "Đang chuẩn bị hình…")) : null;      // exact shapes only at home on a big screen: 145 MB
    const failed = await this.scene.load(this.model, (n, all) => this.status(`Đang nạp hình ${n}/${all}`), light);
    const name = open ? "VPII Tusker" : this.model.name;                             // the folder name says nothing to a visitor
    $("name").textContent = name; $("name").title = name;
    if (document.documentElement.dataset.face !== "show") document.title = `${name} – Bàn thợ`;
    $("to-show").hidden = !isRobot(this.model);
    const { parts, solids, missing } = this.model, bad = parts.filter((p) => !p.testable).length;
    $("summary").textContent = `${open ? `${solids.length} mảnh, ${parts.length} kiểu` : `${parts.length} mảnh, ${solids.length} khối`}${bad ? `, ${bad} mảnh không kiểm tra được` : ""}${missing.length ? `. Thiếu ${missing.map((n) => FILES[n] || n).join(", ")}` : ""}`;
    this.status(failed.length ? `Không có hình để hiện: ${failed.join(", ")}` : "", failed.length > 0);
    this.emit("model", this.model);
    checkNeeds();
    this.emit("select", { names: this.selection, from: "load" });
    if (first) this.scene.fit(null, [-0.55, 1, 0.22]);
    this.setPose(Object.fromEntries(Object.entries(wanted).filter(([n]) => n in this.model.joints)));
  },
  async reload() {
    $("reload").disabled = true;
    this.status("Đang đọc lại thư mục…");
    try {
      await api.post("/api/reload");
      await this.load();
      if (!$("status").textContent) this.status("Đã nạp lại.");
    } catch (e) { this.status(e.message, true); } finally { $("reload").disabled = false; }
  },

  panel({ id, title, open: begin, close, pick }) {
    const button = toolButton(id, title), box = document.createElement("section"), head = document.createElement("header"), body = document.createElement("div"), x = document.createElement("button");
    box.className = "box"; box.id = `panel-${id}`; box.ariaLabel = title; box.hidden = true; box.tabIndex = -1;
    head.innerHTML = "<h2></h2>"; head.firstChild.textContent = title;
    x.textContent = "Đóng"; head.append(x); box.append(head, body);
    $("tool-panels").append(box);
    const run = (f, ...a) => { try { return f?.(...a); } catch (e) { trouble(`công cụ ${title} gặp lỗi`, e); } };
    const p = {
      id, body, title, button, pick: (hit) => run(pick, hit),
      get visible() { return !box.hidden; },
      show() {
        if (p.visible || button.getAttribute("aria-disabled")) return;
        openPanel?.hide();
        openPanel = p; box.hidden = false; button.setAttribute("aria-pressed", "true"); tab("tool"); $("right").scrollTop = 0;
        run(begin);
      },
      hide() {
        if (!p.visible) return;
        openPanel = null; box.hidden = true; button.setAttribute("aria-pressed", "false");
        if (narrow.matches && $("right").dataset.tab === "tool") side("right", false);
        run(close);
      },
      disable(reason) { if (reason) p.hide(); switchOff(button, reason); },          // "" = usable again
    };
    x.onclick = () => { p.hide(); button.focus(); };
    button.onclick = () => (button.getAttribute("aria-disabled") ? app.status(button.title) : p.visible && !(narrow.matches && ($("right").hidden || $("right").dataset.tab !== "tool")) ? p.hide() : p.visible ? tab("tool") : (p.show(), box.focus({ preventScroll: true })));      // the next Tab is in the tool, not on the rest of the toolbar
    switchOff(button, "");
    this.tools[id] = p;
    return p;
  },
};
window.wb = app;                                                                      // handle for browser tests

function trouble(text, e) { console.error(text, e); app.errors.push(`${text}: ${e?.message || e}`); app.status(`${text}: ${e?.message || e}`, true); }

// ------------------------------------------------------------------ pose and contacts
const poses = api.latest((q) => api.post("/api/pose", { q }), (r, asked) => {
  for (const [n, v] of Object.entries(r.q)) if (wanted[n] === asked[n]) wanted[n] = v;     // the slider goes back to where the joint stopped, unless it moved on
  app.pose = r;
  app.scene.setPose(r.matrices);
  app.emit("pose", wanted === asked ? r : { ...r, q: { ...r.q, ...wanted } });
}, (e) => app.status(e.message, true), 50);
const contacts = api.latest((q) => api.post("/api/contacts", { q }), (r) => tell(r), (e) => tell({ error: e.message, contacts: [] }));
function tell(r) {
  app.contacts = r;
  app.scene.highlight([...new Set(r.contacts.flatMap((c) => [c.a, c.b]))], "#d3281d", "contacts");
  app.emit("contacts", r);
}
function stale() {                                                                    // the pose changes: an old red mark would be wrong
  contacts.cancel();
  clearTimeout(contactTimer);
  if (app.contacts) { app.contacts = null; app.scene.highlight([], "", "contacts"); app.emit("contacts", null); }
  contactTimer = setTimeout(() => { contactTimer = 0; contacts.run(wanted); }, 150);
}

// ------------------------------------------------------------------ toolbar
function toolButton(id, label) {
  let b = $(`tool-${id}`);
  if (!b) {
    b = document.createElement("button");
    b.id = `tool-${id}`; b.textContent = label; b.setAttribute("aria-pressed", "false");
    $("tools").querySelector(`[data-group="${ALL.find((t) => t.id === id)?.group || "look"}"]`).append(b);
  }
  return b;
}
function switchOff(b, reason) {                                                       // stays reachable by keyboard so the reason can be read
  if (reason) { b.setAttribute("aria-disabled", "true"); b.title = reason; } else { b.removeAttribute("aria-disabled"); b.removeAttribute("title"); }
}
function checkNeeds() {
  for (const t of TOOLS) if (t.needs && app.tools[t.id]) app.tools[t.id].disable(app.model.missing.includes(t.needs) ? `Cụm này không có ${FILES[t.needs] || t.needs}` : "");
}
async function loadTools() {
  for (const t of TOOLS) {
    const b = toolButton(t.id, t.label);
    switchOff(b, `${t.label}: đang nạp`);
    b.onclick = () => app.status(b.title);
  }
  const broken = missing(await api.get("/api/tools")), off = new Set(broken.map((x) => x.id));
  for (const x of broken) app.errors.push(`${x.label}: ${x.why}`);
  await Promise.all(TOOLS.filter((t) => !off.has(t.id)).map(async (t) => {
    try {
      await (await import(`./${t.file}`)).register(app);
    } catch (e) {
      trouble(`công cụ ${t.label} không chạy được`, e);
      delete app.tools[t.id];                                                          // or checkNeeds would switch the half made one on again
      broken.push({ id: t.id, label: t.label, why: `lỗi trong web/js/${t.file} (${e.message})` });
    }
  }));
  for (const x of broken) if (x.id) switchOff($(`tool-${x.id}`), `${x.label} không dùng được: ${x.why}`);
  tellBroken(broken);
}
function tellBroken(rows) {                                                           // stays until it is closed: a tool that is not there must not go unnoticed
  const list = document.createElement("ul"), close = document.createElement("button"), text = document.createElement("div");
  list.append(...rows.map((x) => Object.assign(document.createElement("li"), { textContent: `${x.label}: ${x.why}` })));
  text.append(Object.assign(document.createElement("p"), { textContent: `${rows.length} công cụ không nạp được. Phần còn lại của trang vẫn dùng được. Sửa xong thì chạy lại lệnh serve rồi tải lại trang.` }), list);
  close.textContent = "Đóng"; close.onclick = () => { $("faults").hidden = true; };
  $("faults").replaceChildren(text, close);
  $("faults").hidden = !rows.length;
}
// ------------------------------------------------------------------ side panels; on a phone they are one sheet under the picture
function side(which, on) {
  const other = which === "left" ? "right" : "left";
  if (on && narrow.matches && !$(other).hidden) { $(other).hidden = true; $("page").classList.add(`no-${other}`); }
  $(which).hidden = !on;
  $("page").classList.toggle(`no-${which}`, !on);
  if (narrow.matches) sheet(on ? Math.max(high, 1) : 0);
  pressed();
}
function tab(which) { $("right").dataset.tab = which; side("right", true); }         // "pose" or "tool": only the phone shows one at a time
function pressed() {
  $("show-left").setAttribute("aria-pressed", !$("left").hidden);
  $("show-right").setAttribute("aria-pressed", !$("right").hidden && !(narrow.matches && $("right").dataset.tab === "tool"));
}
$("show-left").onclick = () => side("left", $("left").hidden);
$("show-right").onclick = () => (narrow.matches && $("right").dataset.tab !== "pose" ? tab("pose") : side("right", $("right").hidden));

let high = 0;                                                                          // of the sheet: 0 closed, 1 half, 2 full
const NAMES = ["đóng", "nửa màn hình", "hết màn hình"];
function heights() { const h = $("page").clientHeight; return [0, Math.round(h * 0.5), h - 52]; }      // even the full sheet leaves the row of views
function sheet(level) {
  high = level;
  const px = heights()[level];
  $("work").style.setProperty("--sheet", `${px}px`); $("work").style.setProperty("--seen", `${heights()[Math.min(level, 1)]}px`);      // the picture stays whole above the half sheet
  $("grab").setAttribute("aria-label", `Bảng: ${NAMES[level]}. Bấm hoặc kéo để đổi chiều cao`);
}
{
  const g = $("grab");
  let from = null, moved = false;
  g.addEventListener("pointerdown", (e) => { g.setPointerCapture(e.pointerId); from = [e.clientY, heights()[high], e.timeStamp]; moved = false; });
  g.addEventListener("pointermove", (e) => {
    if (!from || (!moved && Math.abs(e.clientY - from[0]) < 5)) return;
    moved = true;
    $("work").style.setProperty("--sheet", `${Math.min(Math.max(from[1] + from[0] - e.clientY, 40), heights()[2])}px`);
  });
  const end = (e) => {
    if (!from) return;
    const at = from[1] + from[0] - e.clientY, speed = (from[0] - e.clientY) / Math.max(e.timeStamp - from[2], 1), H = heights();
    from = null;
    if (!moved) return;
    let to = H.reduce((b, h, i) => (Math.abs(h - at) < Math.abs(H[b] - at) ? i : b), 0);
    if (Math.abs(speed) > 0.5) to = Math.min(Math.max(high + Math.sign(speed), 0), 2);  // a flick
    if (to) sheet(to); else for (const s of ["left", "right"]) if (!$(s).hidden) side(s, false);
  };
  g.addEventListener("pointerup", end); g.addEventListener("pointercancel", end);
  g.onclick = () => { if (!moved) sheet(high === 1 ? 2 : 1); moved = false; };
  g.addEventListener("keydown", (e) => { const d = { ArrowUp: 1, ArrowDown: -1 }[e.key]; if (d) { e.preventDefault(); if (high + d > 0) sheet(Math.min(high + d, 2)); else for (const s of ["left", "right"]) if (!$(s).hidden) side(s, false); } });
}
function arrange() { $("right").dataset.tab ||= "pose"; for (const s of ["left", "right"]) side(s, !narrow.matches && innerHeight > 500 && (s === "right" || innerWidth > 999)); if (narrow.matches) sheet(0); }      // a small screen begins with the picture; the list is one tap away
narrow.addEventListener("change", arrange);
new ResizeObserver(() => { if (narrow.matches) sheet(high); }).observe($("page"));
arrange();
if (open) $("reload").hidden = true;
$("reload").onclick = () => app.reload();
const VIEWS = { front: [0, 1, 0], back: [0, -1, 0], side: [-1, 0, 0], top: [0, 0.001, 1] };
const fit = () => app.scene.fit(app.selection);
$("views").onclick = (e) => { const v = e.target.dataset.view; if (v === "fit") fit(); else if (v) app.scene.fit(null, VIEWS[v]); };
addEventListener("keydown", (e) => {
  if (e.key === "Escape" && openPanel && !e.defaultPrevented && !e.target.closest("#find") && !(e.target.tagName === "TEXTAREA" && e.target.value.trim())) {      // never throws away what was written
    const b = openPanel.button;
    openPanel.hide(); b.focus();
  }
  if (e.key.toLowerCase() === "f" && !e.ctrlKey && !e.metaKey && !e.altKey && !e.target.closest("input, textarea, select")) fit();
});

// ------------------------------------------------------------------ clicks on the model
let down = null;
$("canvas").addEventListener("pointerdown", (e) => { down = e.button === 0 ? [e.clientX, e.clientY] : null; });
$("canvas").addEventListener("pointerup", (e) => {
  if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 4) return;      // it was a turn of the camera
  point(e, e.ctrlKey || e.metaKey);
});
function point(at, add) {                                                             // at: {clientX, clientY}
  const hit = app.scene.pick(at);
  if (openPanel?.pick(hit)) return;
  app.select(hit ? [hit.solid] : [], add, "view");
}
$("canvas").addEventListener("keydown", (e) => {                                      // Enter = a click where the cross is, in the middle of the picture
  if (e.altKey) return;
  const r = $("canvas").getBoundingClientRect();
  if (e.key === "Enter") point({ clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 }, e.ctrlKey || e.metaKey);
  else if (e.ctrlKey || e.metaKey) return;                                            // the browser's own zoom
  else if (e.key === "+" || e.key === "=") app.scene.controls.dollyIn(0.88);
  else if (e.key === "-") app.scene.controls.dollyOut(0.88);
  else return;
  e.preventDefault();
});

// ------------------------------------------------------------------ start
partsPanel(app, $("left"));
jointsPanel(app, $("pose-panels"));
app.ready = (async () => {
  try {
    await loadTools();
    await app.load();
    await app.idle();
  } catch (e) { trouble("Không mở được cụm", e); }
})();

export function shown() { app.scene.resize(); if (app.model) document.title = `${$("name").textContent} – Bàn thợ`; }      // the other face of the page was there before
