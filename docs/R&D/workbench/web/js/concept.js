// The concept picture behind the model, seen by the camera that took it. pixel = P times (x, y, z, 1); pixel (0, 0) is the centre of the first one.
export function fitted([W, H], w, h) {                                                 // the whole picture in a view of w x h
  const scale = Math.min(w / W, h / H);
  return { scale, x: (w - W * scale) / 2, y: (h - H * scale) / 2 };
}
// The same place after zooming by factor: what lies at (px, py) of the view stays there.
export const zoomed = (box, factor, px, py) => ({ scale: box.scale * factor, x: px - (px - box.x) * factor, y: py - (py - box.y) * factor });
// 4x4 by rows, world mm -> clip space of a view of w x h in which the picture lies as in box
export function clipFromP(P, box, w, h, near, far) {
  const n = Math.hypot(P[2][0], P[2][1], P[2][2]), [U, V, W] = P.map((r) => r.map((v) => v / n));
  const a = (far + near) / (far - near), b = (-2 * far * near) / (far - near);
  return [
    W.map((c, i) => (2 / w) * (box.x * c + box.scale * (U[i] + 0.5 * c)) - c),
    W.map((c, i) => c - (2 / h) * (box.y * c + box.scale * (V[i] + 0.5 * c))),
    W.map((c, i) => a * c + (i === 3 ? b : 0)),
    W,
  ];
}

export function register(app) {
  const { THREE, scene } = app, { camera, controls, canvas } = scene;
  let views = [], on = null, setting = false, before = null, lens = null;              // lens: {k, u, v} = magnification and the pixel of the picture in the middle of the view, null = the whole picture
  const p = app.panel({ id: "concept", title: "So với concept", open, close });
  const image = Object.assign(document.createElement("img"), { alt: "", hidden: true });
  image.style.cssText = "position:absolute;max-width:none;pointer-events:none";
  canvas.before(image);                                                                // the canvas is transparent: the picture shows round the model

  p.body.innerHTML = `<div class="row" data-id="views" role="group" aria-label="Góc máy"></div>
    <label style="display:block;margin-top:8px">Độ rõ của mô hình <output data-id="value"></output><input type="range" data-id="clear" min="0" max="100" step="1" value="60" aria-label="Độ rõ của mô hình"></label>
    <p data-id="state" class="soft" role="status" style="margin-top:6px"></p>`;
  const $ = Object.fromEntries([...p.body.querySelectorAll("[data-id]")].map((e) => [e.dataset.id, e]));

  // ---------------------------------------------------------------- camera
  function aim() {                                                                     // before every drawing: a resize or OrbitControls may have changed it
    if (!on) return;
    const { clientWidth: w, clientHeight: h } = canvas.parentElement, box = place();
    image.style.left = `${box.x}px`; image.style.top = `${box.y}px`; image.style.width = `${on.size[0] * box.scale}px`; image.style.height = `${on.size[1] * box.scale}px`;
    camera.position.copy(on.centre); camera.quaternion.copy(on.turn); camera.updateMatrixWorld();
    const M = new THREE.Matrix4().set(...clipFromP(on.P, box, w, h, camera.near, camera.far).flat());
    camera.projectionMatrix.copy(M.multiply(camera.matrixWorld));
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  }
  scene.beforeDraw.add(aim);
  function place() {                                                                   // where the picture lies in the view
    const { clientWidth: w, clientHeight: h } = canvas.parentElement, whole = fitted(on.size, w, h);
    if (!lens) return whole;
    const scale = whole.scale * lens.k;
    return { scale, x: w / 2 - lens.u * scale, y: h / 2 - lens.v * scale };
  }
  function put(box) {
    const { clientWidth: w, clientHeight: h } = canvas.parentElement;
    lens = { k: box.scale / fitted(on.size, w, h).scale, u: (w / 2 - box.x) / box.scale, v: (h / 2 - box.y) / box.scale };
    scene.draw();
  }
  function zoom(factor, px, py) {
    const k = (lens?.k ?? 1) * factor;
    if (k >= 0.5 && k <= 40) put(zoomed(place(), factor, px, py));
  }
  const shift = (dx, dy) => { const b = place(); put({ ...b, x: b.x + dx, y: b.y + dy }); };
  const ours = (e) => { e.preventDefault(); e.stopPropagation(); };                    // before the camera controls get it: picture and model move together, the camera stays that of the picture
  const middle = () => [canvas.clientWidth / 2, canvas.clientHeight / 2];
  let held = null;
  canvas.parentElement.addEventListener("wheel", (e) => {
    if (!on || e.target !== canvas) return;
    ours(e);
    const r = canvas.getBoundingClientRect();
    zoom(Math.exp(-Math.sign(e.deltaY) * Math.min(Math.abs(e.deltaY), 120) * 0.0015), e.clientX - r.left, e.clientY - r.top);
  }, { capture: true, passive: false });
  canvas.parentElement.addEventListener("pointerdown", (e) => {
    if (!on || e.target !== canvas || !(e.button === 2 || (e.button === 0 && e.shiftKey))) return;
    ours(e);
    canvas.setPointerCapture(e.pointerId); held = [e.clientX, e.clientY];
  }, true);
  canvas.addEventListener("pointermove", (e) => { if (held && on) { shift(e.clientX - held[0], e.clientY - held[1]); held = [e.clientX, e.clientY]; } });
  for (const end of ["pointerup", "pointercancel"]) canvas.addEventListener(end, () => { held = null; });
  canvas.parentElement.addEventListener("keydown", (e) => {
    if (!on || e.target !== canvas || e.shiftKey && e.key.startsWith("Arrow") || e.ctrlKey || e.metaKey || e.altKey) return;
    const step = { ArrowLeft: [30, 0], ArrowRight: [-30, 0], ArrowUp: [0, 30], ArrowDown: [0, -30] }[e.key];
    if (step) shift(...step);
    else if (e.key === "+" || e.key === "=") zoom(1.15, ...middle());
    else if (e.key === "-") zoom(1 / 1.15, ...middle());
    else return;
    ours(e);
  }, true);
  function solve(v) {                                                                  // centre and direction of the camera from P
    const [U, V, W] = v.P.map((r) => new THREE.Vector3(r[0], r[1], r[2]));
    const A = new THREE.Matrix3().set(...v.P.flatMap((r) => r.slice(0, 3)));
    const centre = new THREE.Vector3(...v.P.map((r) => -r[3])).applyMatrix3(A.invert());
    const z = W.clone().normalize().negate(), x = U.clone().addScaledVector(z, -U.dot(z)).normalize();      // three looks along -z
    const turn = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, z.clone().cross(x), z));
    return { ...v, centre, turn, ahead: z.negate() };
  }

  function choose(v) {
    if (!v) return;
    if (Object.values(app.pose.q).some((a) => a)) app.setPose({});                     // the concept stands straight
    before ??= { position: camera.position.clone(), target: controls.target.clone() };
    setting = true;
    on = null; lens = null;
    const s = solve(v), middle = scene.bounds(scene.meshes.keys()).getCenter(new THREE.Vector3());
    camera.position.copy(s.centre);
    controls.target.copy(s.centre).addScaledVector(s.ahead, middle.sub(s.centre).dot(s.ahead));
    controls.update();
    on = s;
    setting = false;
    image.src = v.image; image.hidden = false;
    fade(); buttons();
    $.state.className = "soft"; $.state.textContent = matchMedia("(pointer: coarse)").matches ? "Xoay hình thì lớp ảnh tự tắt. Bấm lại góc máy để hiện lại." : "Lăn chuột để phóng, kéo chuột phải để dời: ảnh và mô hình đi cùng nhau. Bấm lại góc máy để về cỡ ban đầu. Xoay hình thì lớp ảnh tự tắt.";
    scene.draw();
  }
  function off(text = "") {
    on = null; image.hidden = true; canvas.style.opacity = "";
    camera.updateProjectionMatrix();
    buttons(); $.state.textContent = text;
    scene.draw();
  }
  controls.addEventListener("change", () => { if (on && !setting) off("Đã tắt lớp ảnh vì góc nhìn đổi. Bấm một góc máy để bật lại."); });
  image.onerror = () => { if (on) { off(); $.state.className = "bad"; $.state.textContent = "Không tải được ảnh concept."; } };

  function fade() {
    $.value.textContent = `${$.clear.value} %`;
    if (on) canvas.style.opacity = $.clear.value / 100;
  }
  $.clear.oninput = fade;
  function buttons() {
    $.views.replaceChildren(...views.map((v) => {
      const b = Object.assign(document.createElement("button"), { textContent: v.label });
      b.setAttribute("aria-pressed", on?.name === v.name);
      b.onclick = () => { choose(v); [...$.views.children].find((x) => x.textContent === v.label)?.focus(); };
      return b;
    }));
  }

  function open() { fade(); choose(views[0]); }
  function close() {
    const was = on;
    off();
    if (was && before) {                                                               // still in the camera of the picture: back to where the view was
      camera.position.copy(before.position); controls.target.copy(before.target);
      controls.update(); scene.draw();
    }
    before = null;
  }
  app.on("model", async () => {
    try {
      const r = await app.api.get("/api/concept");
      views = r.views;
      if (on) choose(views.find((v) => v.name === on.name));
      buttons();
      p.disable(views.length ? "" : r.reason);
    } catch (e) { views = []; p.disable(e.message); }
  });
}
