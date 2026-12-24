// Assembly steps: every part comes in along the way of the build order, on what stands there at that moment.
// The file records the left side; the right one is its mirror image and stays hidden meanwhile.
const HOLD = 0.35, FADE = 0.9;                                                         // seconds: pause between steps, fading in without a path
const MOVED = "#e08a00", HIT = "#d3281d";

// 4x4 by rows at t = 0 (out) to 1 (mounted) of a path whose first place is the mounted one
export function wayAt(path, t) {
  const x = Math.min(Math.max(1 - t, 0), 1) * (path.length - 1), i = Math.min(Math.floor(x), path.length - 2), f = x - i;
  if (path.length === 1) return path[0];
  return path[i].map((r, a) => r.map((v, b) => v + (path[i + 1][a][b] - v) * f));
}

const num = (v) => v.toLocaleString("vi-VN", { maximumFractionDigits: 2 });

const forgot = (s) => Object.keys(s.forgotten || {}).length > 0, alone = (s) => s.ok && !s.against && !forgot(s);
// The groups of steps worth a look: heading, class of the heading, which steps
const LISTS = [["Vướng", "bad", (s) => s.state === "snag"], ["Vướng nhẹ đã ghi sẵn, không tính là lỗi", "", (s) => s.state === "known"], ["Vướng mảnh mà mục against bỏ sót, cần xem lại", "", forgot],
  ["Chưa có mảnh nào đứng sẵn nên không chứng minh được gì", "", alone], ["Chưa thử được", "soft", (s) => s.state === "untested"]];

// What the replay found for one step -> {text, cls}. running: the replay still goes on
export function verdict(s, running) {
  let text, cls = { snag: "bad", untested: "note" }[s.state] || "";
  if (!s.ready) return { text: running ? "Bước này chưa tính tới." : "Bước này chưa được thử.", cls };
  if (!s.path) text = s.note === "path not in the file" ? "Đường đi không có trong file." : `Chưa thử được: ${s.why}`;
  else if (s.ok === null) text = `Chưa thử được hết: ${s.not_tested.join(", ") || s.why}`;
  else if (alone(s)) { text = "Chưa có mảnh nào đứng sẵn ở bước này, nên đường vào không chứng minh được gì."; cls = "note"; }
  else if (s.ok && forgot(s)) text = "Thông với các mảnh mà mục against của bước kể tên.";
  else if (s.ok) text = `Đường vào thông${s.worst_mm3 ? `, chồng nhiều nhất ${num(s.worst_mm3)} mm³` : ""}.`;
  else text = `${s.state === "known" ? "Vướng nhẹ, đã ghi sẵn trong build-order.json nên không tính là lỗi" : "Vướng"}: ${s.between.join(" × ")}, ${num(s.worst_mm3)} mm³, cách chỗ lắp ${num(s.at_mm)} mm.`;
  if (forgot(s)) {
    text += ` Đường vào vướng vào mảnh đã lắp trước đó mà mục against bỏ sót (tô đỏ): ${Object.entries(s.forgotten).map(([n, v]) => `${n} ${num(v)} mm³`).join(", ")}.`;
    cls ||= "note";
  }
  if (s.hook_between) text += ` Ngàm uốn: ${s.hook_between.join(" × ")}, ${num(s.hook_mm3)} mm³ (tính với ngàm chưa uốn).`;
  if (s.ok && s.state !== "clear") text += ` File ghi bước này vướng ${num(s.recorded_mm3)} mm³${s.snap ? " cả khi ngàm đã uốn" : ", ở đây không thấy"}${s.state === "known" ? ", mức nhỏ nên không tính là lỗi" : ""}.`;
  return { text, cls };
}

// The solids to show in a step. A forgotten one is often on the right side, which is hidden otherwise
export const shown = (s) => new Set([...s.present, ...s.parts, ...Object.keys(s.forgotten || {})]);

export function summary({ total, steps }) {
  const n = (k) => steps.filter((s) => s.state === k).length, none = steps.filter(alone).length, missed = steps.filter((s) => s.state === "clear" && forgot(s)).length;
  return `${total} bước: ${n("clear") - none - missed} thông, ${none ? `${none} chưa có mảnh nào đứng sẵn, ` : ""}${missed ? `${missed} vướng mảnh mà file bỏ sót, ` : ""}${n("snag")} vướng, ${n("known")} vướng nhẹ đã ghi sẵn trong file, ${n("untested")} chưa thử được.`;
}

export function register(app) {
  const { THREE, scene } = app;
  let data = null, at = 0, t = 1, playing = false, last = 0, frame = 0, wait = 0, before = null, asking = 0;
  const p = app.panel({ id: "steps", title: "Bước lắp", open, close });

  p.body.innerHTML = `
    <p class="soft" data-id="progress" role="status"></p><div data-id="lists"></div>
    <div class="row" style="margin-top:6px"><button data-id="back" aria-label="Bước trước">◀ Lùi</button><button data-id="play">Chạy</button><button data-id="next" aria-label="Bước sau">Tới ▶</button>
      <select data-id="speed" aria-label="Tốc độ"><option value="0.5">0,5×</option><option value="1" selected>1×</option><option value="2">2×</option><option value="4">4×</option></select>
      <button data-id="look" title="Đưa mảnh đang lắp vào giữa khung">Nhìn mảnh</button></div>
    <input type="range" data-id="slide" min="1" max="1" step="1" aria-label="Bước số" style="margin:8px 0 4px">
    <p data-id="count" style="font-weight:600"></p><p data-id="name"></p><p data-id="parts" class="soft" style="overflow-wrap:anywhere"></p>
    <p data-id="verdict" style="margin-top:4px"></p>
    <p class="soft" style="margin-top:6px">File ghi các bước của bên trái và phần giữa. Bên phải lắp y như vậy, đối xứng, nên được ẩn.</p>`;
  const $ = Object.fromEntries([...p.body.querySelectorAll("[data-id]")].map((e) => [e.dataset.id, e]));

  // ---------------------------------------------------------------- data
  async function ask() {
    const mine = ++asking;
    try {
      while (mine === asking && p.visible) {
        const r = await app.api.get("/api/steps");
        if (mine !== asking || !p.visible) return;
        const first = !data, ready = data?.steps[at]?.ready;
        data = r;
        $.progress.textContent = r.state === "running" ? `Đang thử đường lắp: ${r.done}/${r.total} bước…` : r.error || summary(r);
        $.progress.className = r.state === "failed" ? "bad" : "soft";
        lists(r);
        if (r.steps.length) { if (first) go(0, 1, true); else if (!ready && r.steps[at]?.ready) say(); }
        controls();
        if (r.state !== "running") return;
        await new Promise((f) => setTimeout(f, 1000));
      }
    } catch (e) { $.progress.textContent = e.message; $.progress.className = "bad"; }
  }
  function lists(r) {                                                                  // which steps these are, each a button that goes there
    const el = (tag, text = "", cls = "") => Object.assign(document.createElement(tag), { textContent: text, className: cls });
    $.lists.replaceChildren();
    if (r.state !== "done") return;
    for (const [title, cls, which] of LISTS) {
      const some = r.steps.map((s, i) => [s, i]).filter(([s]) => which(s)), fold = cls === "soft";
      if (!some.length) continue;
      const box = el(fold ? "details" : "div"), row = el("div", "", "row");
      box.append(el(fold ? "summary" : "p", `${title}: ${fold ? some.length : "bước"}`, cls), row);
      box.style.marginTop = "5px";
      for (const [s, i] of some) {
        const b = el("button", String(i + 1));
        b.title = s.step; b.ariaLabel = `Tới bước ${i + 1}: ${s.step}`;
        b.onclick = () => { play(false); jump(i, 1); };
        row.append(b);
      }
      $.lists.append(box);
    }
  }

  // ---------------------------------------------------------------- one step
  const S = () => data.steps[at];
  function go(i, time = 1, fit = false) {
    at = Math.min(Math.max(i, 0), data.steps.length - 1); t = time; wait = 0;
    const s = S(), on = shown(s);
    scene.ghosts.clear();
    scene.hidden = new Set([...scene.meshes.keys()].filter((n) => !on.has(n)));
    scene.highlight(s.parts, MOVED, "steps");
    scene.highlight(Object.keys(s.forgotten || {}), HIT, "steps-hit");
    const q = Object.fromEntries(Object.entries(s.pose).map(([j, v]) => [j in app.model.joints ? j : `L.${j}`, v]));
    if (JSON.stringify(q) !== JSON.stringify(app.pose.q)) app.setPose(q);
    app.emit("look");
    say(); place(); controls();
    if (fit || !seen(s)) scene.fit([...on]);
  }
  function seen(s) {                                                                   // is the mounted place of the moved parts inside the picture?
    const b = scene.bounds(s.parts), c = b.getCenter(new THREE.Vector3()).project(scene.camera);
    return b.isEmpty() || (Math.abs(c.x) < 0.95 && Math.abs(c.y) < 0.95 && c.z < 1);
  }
  function say() {
    const s = S();
    $.count.textContent = `Bước ${at + 1}/${data.steps.length}${s.group ? ` · ${s.group}` : ""}`;
    $.name.textContent = s.step;
    $.parts.textContent = s.parts.join(", ");
    $.slide.max = data.steps.length; $.slide.value = at + 1;
    $.slide.setAttribute("aria-valuetext", `${at + 1}: ${s.step}`);
    const v = verdict(s, data.state === "running");
    $.verdict.textContent = v.text; $.verdict.className = v.cls;
  }
  function place() {
    const s = S(), M = s.path ? wayAt(s.path, t) : null;
    for (const n of s.parts) {
      const m = scene.meshes.get(n);
      if (!m) continue;
      if (M) {                                                                         // the way is in the world, setLocal wants it in the body
        const T = new THREE.Matrix4().set(...(app.pose.matrices[m.userData.body] || I).flat());
        scene.setLocal(n, T.clone().invert().multiply(new THREE.Matrix4().set(...M.flat())).multiply(T));
      }
      const see = M ? 1 : t, k = m.material;
      if (k.transparent !== see < 1) { k.transparent = see < 1; k.needsUpdate = true; }
      k.opacity = see;
    }
    scene.draw();
  }
  const I = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]];
  function clear() { for (const n of data?.steps[at]?.parts || []) scene.setLocal(n, null); }

  // ---------------------------------------------------------------- playing
  function length(s) {                                                                 // seconds of the move
    if (!s.path) return FADE;
    const a = s.path[0], b = s.path.at(-1);
    return Math.min(Math.max(Math.hypot(...[0, 1, 2].map((i) => b[i][3] - a[i][3])) / 45, 0.6), 1.8);
  }
  function tick(now) {
    if (!playing) return;
    const dt = Math.min((now - last) / 1000, 0.1) * +$.speed.value;
    last = now;
    if (t < 1) { t = Math.min(t + dt / length(S()), 1); place(); }
    else if ((wait += dt) > HOLD) {
      if (at === data.steps.length - 1) { play(false); return; }
      move(1, 0);
    }
    frame = requestAnimationFrame(tick);
  }
  function play(on) {
    if (on && !data?.steps.length) return;
    cancelAnimationFrame(frame);
    playing = on;
    $.play.textContent = on ? "Dừng" : "Chạy"; $.play.setAttribute("aria-pressed", on);
    if (!on) return;
    if (t >= 1) { if (at === data.steps.length - 1) jump(0, 0); else { t = 0; wait = 0; place(); } }
    last = performance.now();
    frame = requestAnimationFrame(tick);
  }
  function jump(i, time) { clear(); go(i, time); }
  const move = (d, time) => jump(at + d, time);
  function controls() {
    const n = data?.steps.length || 0;
    for (const k of ["play", "slide", "look"]) $[k].disabled = !n;
    $.back.disabled = !n || at === 0; $.next.disabled = !n || at === n - 1;
  }
  $.play.onclick = () => play(!playing);
  $.next.onclick = () => { move(1, 0); if (!playing) play1(); };
  $.back.onclick = () => { play(false); move(-1, 1); };
  $.slide.oninput = () => { play(false); jump(+$.slide.value - 1, 1); };
  $.look.onclick = () => scene.fit(S().parts);
  function play1() {                                                                   // one step only
    const here = at;
    last = performance.now();
    const run = (now) => {
      if (playing || at !== here || t >= 1 || !p.visible) return;
      t = Math.min(t + (Math.min((now - last) / 1000, 0.1) * +$.speed.value) / length(S()), 1); last = now;
      place();
      requestAnimationFrame(run);
    };
    requestAnimationFrame(run);
  }

  // ---------------------------------------------------------------- open and close: the view goes back to what it was
  function open() {
    before = { hidden: new Set(scene.hidden), ghosts: new Set(scene.ghosts), q: { ...app.pose.q }, eye: [scene.camera.position.clone(), scene.controls.target.clone()] };
    data = null; at = 0; t = 1;
    $.progress.textContent = "Đang hỏi máy chủ…";
    controls(); ask();
  }
  function close() {
    play(false); asking++;
    clear();
    scene.highlight([], "", "steps"); scene.highlight([], "", "steps-hit");
    scene.hidden = before.hidden; scene.ghosts = before.ghosts;
    scene.refresh();
    app.emit("look");
    app.setPose(before.q);
    if (before.eye) { scene.camera.position.copy(before.eye[0]); scene.controls.target.copy(before.eye[1]); scene.controls.update(); }      // or the picture stays close at the last small part
    data = null;
  }
  app.on("pose", () => { if (p.visible && data?.steps.length) place(); });
  app.on("model", () => { if (p.visible) { play(false); data = null; at = 0; before.eye = null; ask(); } });      // another shape: the old view may not fit it
}
