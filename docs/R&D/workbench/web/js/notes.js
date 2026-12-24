// Notes pinned to a point of a part, with a picture, for the session that builds the parts.
import { day } from "./numbers.js";

const el = (tag, text = "", cls = "") => Object.assign(document.createElement(tag), { textContent: text, className: cls });

export function register(app) {
  const { THREE, scene } = app;
  let notes = [], version = null, draft = null, round = 0;                              // version: the built version that is open, null = the module itself
  const p = app.panel({ id: "notes", title: "Ghi chú", open, close, pick });

  // ---------------------------------------------------------------- pins, drawn over the model
  const dot = Object.assign(document.createElement("canvas"), { width: 64, height: 64 }), g = dot.getContext("2d");
  g.beginPath(); g.arc(32, 32, 24, 0, 7); g.fillStyle = "#ffffff"; g.fill(); g.lineWidth = 10; g.strokeStyle = "#1d2429"; g.stroke();
  const pins = new THREE.Points(new THREE.BufferGeometry(), new THREE.PointsMaterial({ map: new THREE.CanvasTexture(dot), size: 17, sizeAttenuation: false, vertexColors: true, transparent: true, depthTest: false }));
  pins.frustumCulled = false; pins.renderOrder = 10; pins.visible = false;
  scene.scene.add(pins);
  const matrix = (body) => { const M = app.pose.matrices[body]; return M ? new THREE.Matrix4().set(...M.flat()) : new THREE.Matrix4(); };
  const world = (n) => { const m = scene.meshes.get(n.solid); return m && new THREE.Vector3(...n.point_in_body).applyMatrix4(matrix(m.userData.body)); };
  function draw() {
    const rows = [...notes.filter((n) => n.status === "open"), ...(draft ? [draft] : [])].map((n) => [world(n), n === draft ? "#ff9d1e" : "#4fb4ee"]).filter(([v]) => v);
    pins.geometry.setAttribute("position", new THREE.Float32BufferAttribute(rows.flatMap(([v]) => v.toArray()), 3));
    pins.geometry.setAttribute("color", new THREE.Float32BufferAttribute(rows.flatMap(([, c]) => new THREE.Color(c).toArray()), 3));
    pins.visible = p.visible && rows.length > 0;
    scene.draw();
  }

  // ---------------------------------------------------------------- panel
  const hint = el("p", "", "soft"), form = el("form"), text = el("textarea"), save = el("button", "Lưu ghi chú"), drop = el("button", "Bỏ"), said = el("p", "", "bad"), list = el("div"), row = el("div", "", "row");
  said.setAttribute("role", "alert");
  Object.assign(text, { rows: 4, maxLength: 4000, ariaLabel: "Nội dung ghi chú", placeholder: "Cần sửa gì ở chỗ này?" });
  text.style.cssText = "width:100%;resize:vertical;margin:5px 0"; drop.type = "button";
  row.append(save, drop); form.append(text, row);
  p.body.append(hint, form, said, list);
  function show() {
    hint.textContent = draft ? `Ghim vào ${draft.solid}. Ảnh khung nhìn được lưu kèm.` : "Bấm vào chỗ cần sửa trên hình để ghim ghi chú. Bằng bàn phím: vào hình, đưa dấu chữ thập tới chỗ đó rồi bấm Enter.";
    form.hidden = !draft;
    const order = [...notes].sort((a, b) => (a.status === b.status ? b.id - a.id : a.status === "open" ? -1 : 1));
    list.replaceChildren(...order.map(card));
    if (!notes.length) list.replaceChildren(el("p", "Chưa có ghi chú nào.", "soft"));
    draw();
  }
  function card(n) {
    const box = el("article"), known = scene.meshes.has(n.solid), body = el("p", n.text), buttons = el("div", "", "row"), see = el("button", "Xem chỗ này"), done = el("button", n.status === "open" ? "Đã xong" : "Mở lại");
    box.style.cssText = "border-top:1px solid var(--line);padding:6px 0;margin-top:6px";
    body.style.cssText = "white-space:pre-wrap;overflow-wrap:anywhere";                // the text is only ever text
    box.append(el("p", `${n.solid} · ${n.status === "open" ? "chưa làm" : "đã xong"} · ${day(n.created)}`, "soft"), body);
    if ((n.version || null) !== version) box.append(el("p", `Ghim lúc xem ${n.version ? `bản dựng ${n.version}` : "bản gốc"}, hình có thể đã khác.`, "note"));
    if (!known) box.append(el("p", "Mảnh này không còn trong cụm.", "bad"));
    if (n.picture) {
      const a = el("a"), im = el("img");
      Object.assign(a, { href: `/api/notes/${n.id}/picture`, target: "_blank", title: "Mở ảnh to" });
      Object.assign(im, { src: a.href, alt: `Ảnh lúc ghim vào ${n.solid}`, loading: "lazy" });
      im.style.cssText = "display:block;max-width:100%;max-height:110px;margin:4px 0;border:1px solid var(--line)";
      a.append(im); box.append(a);
    }
    see.disabled = !known;
    see.onclick = () => look(n);
    done.onclick = async () => {
      done.disabled = true; said.textContent = "";
      try { Object.assign(n, await app.api.patch(`/api/notes/${n.id}`, { status: n.status === "open" ? "done" : "open" })); } catch (e) { said.textContent = e.message; }
      show();
    };
    buttons.append(see, done); box.append(buttons);
    return box;
  }
  function look(n) {
    const v = n.view;
    if (v.q) app.setPose(Object.fromEntries(Object.entries(v.q).filter(([j]) => j in app.model.joints)));
    if (v.hidden) { scene.hidden = new Set(v.hidden.filter((s) => scene.meshes.has(s))); app.emit("look"); }
    app.select([n.solid]);
    if (v.position && v.target) {
      scene.camera.position.set(...v.position); scene.controls.target.set(...v.target);
      scene.controls.update(); scene.draw();
    } else scene.fit([n.solid]);
  }

  function pick(hit) {
    if (!hit) return false;
    draft = { solid: hit.solid, point_in_body: new THREE.Vector3(...hit.point).applyMatrix4(matrix(hit.body).invert()).toArray() };
    app.select([hit.solid], false, "view");
    said.textContent = "";
    show(); text.focus();
    return true;
  }
  drop.onclick = () => { draft = null; text.value = ""; said.textContent = ""; show(); };
  form.onsubmit = async (e) => {
    e.preventDefault();
    if (!text.value.trim()) { said.textContent = "Ghi chú chưa có chữ."; text.focus(); return; }
    save.disabled = true; said.textContent = "";
    try {
      await app.api.post("/api/notes", {
        ...draft, text: text.value, picture: scene.picture(),
        view: { position: scene.camera.position.toArray(), target: scene.controls.target.toArray(), q: app.pose.q, hidden: [...scene.hidden] },
      });
      draft = null; text.value = "";
      await fetchNotes();
    } catch (x) { said.textContent = x.message; } finally { save.disabled = false; }
  };

  async function fetchNotes() {
    const mine = ++round;
    try {
      const r = await app.api.get("/api/notes");
      if (mine === round) { notes = r.notes; version = r.version; }
    } catch (e) { said.textContent = e.message; }
    show();
  }
  function open() { show(); fetchNotes(); }
  function close() { draft = null; pins.visible = false; scene.draw(); }
  app.on("pose", () => { if (p.visible) draw(); });
  app.on("model", () => { draft = null; notes = []; if (p.visible) fetchNotes(); });
}
