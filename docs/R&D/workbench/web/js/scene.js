// The 3D view. Units mm, z up, the robot looks along +y. Draws only when something changed.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { mesh as fetchMesh } from "./api.js";
import { fitDistance } from "./geometry.js";

const COLOURS = { white: "#e9ecea", black: "#33373b", light: "#bcc1c4", gunmetal: "#7b7a74", mesh: "#25292c", carbon: "#3b4247", gold: "#c98f35" };
const MIRROR = new THREE.Matrix4().makeScale(-1, 1, 1);
const SELECTED = "#1273b0";
export const colourOf = (name) => COLOURS[name] || (/^#[0-9a-f]{6}$/i.test(name) ? name : "#8d959b");

export class View {
  constructor(canvas) {
    this.canvas = canvas;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });   // transparent: the colour behind comes from the page, a picture can lie there
    this.renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(28, 1, 1, 5000);
    this.camera.up.set(0, 0, 1);
    this.controls = new OrbitControls(this.camera, canvas);
    this.controls.listenToKeyEvents(canvas);
    this.controls.addEventListener("change", () => this.draw());
    this.scene.add(new THREE.HemisphereLight("#ffffff", "#79828a", 1.7));
    const lamp = new THREE.DirectionalLight("#ffffff", 2.1);                            // travels with the camera, so nothing is ever unlit
    lamp.position.set(-0.6, 0.9, 1);
    this.camera.add(lamp, lamp.target);
    lamp.target.position.set(0, 0, -1);
    this.scene.add(this.camera);
    this.meshes = new Map();                                                           // solid name -> Mesh; mesh.userData = {solid, part, body, mirrored, colour}
    this.shapes = new Map();                                                           // hash -> geometry, shared by left and right
    this.light = 0;                                                                     // light shapes: a clicked point can lie beside the exact surface
    this.hidden = new Set(); this.ghosts = new Set(); this.selected = new Set();
    this.layers = new Map();                                                           // highlight: layer -> {names, colour}
    this.local = new Map();                                                            // solid -> Matrix4, a shift of one solid within its body
    this.matrices = {};
    this.beforeDraw = new Set();
    new ResizeObserver(() => this.resize()).observe(canvas.parentElement);
    this.resize();
  }

  // ---------------------------------------------------------------- drawing
  resize() {
    const { clientWidth: w, clientHeight: h } = this.canvas.parentElement;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.draw();
  }
  draw() {
    this.waiting ??= requestAnimationFrame(() => { this.waiting = null; this.render(); });
  }
  render() {
    for (const f of this.beforeDraw) f();
    this.renderer.render(this.scene, this.camera);
  }
  picture() {                                                                          // PNG of the view as a data URL
    this.renderer.setClearColor(getComputedStyle(this.canvas.parentElement).backgroundColor, 1);
    this.render();
    const url = this.canvas.toDataURL("image/png");
    this.renderer.setClearColor(0, 0);
    this.draw();
    return url;
  }

  // ---------------------------------------------------------------- model
  // light: Map hash -> {position, normal, index} of light.js, or null for the exact shapes of the server. -> parts whose shape could not be fetched
  async load(model, progress = () => {}, light = null) {
    this.light = light?.mm || 0;
    const parts = new Map(model.parts.map((p) => [p.name, p])), failed = [];
    const need = [...new Set(model.parts.map((p) => p.sha))].filter((s) => !this.shapes.has(s));
    let done = 0;
    const work = async () => {
      for (let sha; (sha = need.pop()) !== undefined; progress(++done, done + need.length)) {
        try {
          const soft = light?.get(sha), { vertices, triangles } = soft ? { vertices: soft.position, triangles: soft.index } : await fetchMesh(sha);
          const g = new THREE.BufferGeometry();
          g.setAttribute("position", new THREE.BufferAttribute(vertices, 3));
          if (soft) g.setAttribute("normal", new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(soft.normal, 4), 3, 0, true));
          g.setIndex(new THREE.BufferAttribute(triangles, 1));
          g.computeBoundingBox(); g.computeBoundingSphere();
          this.shapes.set(sha, g);
        } catch { /* named below */ }
      }
    };
    await Promise.all(Array.from({ length: 6 }, work));
    for (const m of this.meshes.values()) { this.scene.remove(m); m.material.dispose(); }
    this.meshes.clear();
    for (const s of model.solids) {
      const p = parts.get(s.part), g = this.shapes.get(p.sha);
      if (!g) { if (!s.mirrored) failed.push(p.name); continue; }
      const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ roughness: 0.62, flatShading: !g.hasAttribute("normal") }));
      m.name = s.name; m.matrixAutoUpdate = false;
      m.userData = { solid: s.name, part: s.part, body: s.body, mirrored: s.mirrored, colour: colourOf(p.colour) };
      this.meshes.set(s.name, m);
      this.scene.add(m);
    }
    const used = new Set(model.parts.map((p) => p.sha));
    for (const [sha, g] of this.shapes) if (!used.has(sha)) { g.dispose(); this.shapes.delete(sha); }
    for (const set of [this.hidden, this.ghosts, this.selected]) for (const n of set) if (!this.meshes.has(n)) set.delete(n);
    this.local.clear();
    this.refresh();
    this.place();
    return failed;
  }

  setPose(matrices) { this.matrices = matrices; this.place(); }                        // {body: 4x4 by rows}
  setLocal(solid, matrix) {                                                            // Matrix4 in saved coordinates of the body, null = back in place
    if (matrix) this.local.set(solid, matrix.clone()); else this.local.delete(solid);
    this.place([solid]);
  }
  place(names = this.meshes.keys()) {
    for (const n of names) {
      const m = this.meshes.get(n), T = m && this.matrices[m.userData.body];
      if (!m) continue;
      if (T) m.matrix.set(...T.flat()); else m.matrix.identity();
      if (this.local.has(n)) m.matrix.multiply(this.local.get(n));
      if (m.userData.mirrored) m.matrix.multiply(MIRROR);
      m.matrixWorldNeedsUpdate = true;
    }
    this.draw();
  }

  // ---------------------------------------------------------------- look
  highlight(names, colour = "#d3281d", layer = "tool") {                              // empty names = off; a later layer wins
    this.layers.delete(layer);
    if (names?.length || names?.size) this.layers.set(layer, { names: new Set(names), colour });
    this.refresh();
  }
  refresh() {
    for (const [n, m] of this.meshes) {
      let c = m.userData.colour;
      for (const l of this.layers.values()) if (l.names.has(n)) c = l.colour;
      const k = m.material, ghost = this.ghosts.has(n), chosen = this.selected.has(n);
      k.color.set(c);
      k.emissive.set(chosen ? SELECTED : "#000000");
      k.emissiveIntensity = 0.55;
      if (k.transparent !== ghost) { k.transparent = ghost; k.needsUpdate = true; }
      k.opacity = ghost ? 0.16 : 1;
      k.depthWrite = !ghost;
      m.visible = !this.hidden.has(n);
    }
    this.draw();
  }

  // ---------------------------------------------------------------- camera
  bounds(names) {
    this.scene.updateMatrixWorld();
    const b = new THREE.Box3(), one = new THREE.Box3();
    for (const n of names) {
      const m = this.meshes.get(n);
      if (m) b.union(one.copy(m.geometry.boundingBox).applyMatrix4(m.matrixWorld));
    }
    return b;
  }
  fit(names, direction) {                                                              // direction: from the model to the camera; without it the angle stays
    let use = [...(names || [])];
    if (!use.length) use = [...this.meshes.keys()].filter((n) => !this.hidden.has(n));
    const b = this.bounds(use);
    if (b.isEmpty()) return;
    const c = b.getCenter(new THREE.Vector3()), r = b.getSize(new THREE.Vector3()).length();
    const d = direction ? new THREE.Vector3(...direction) : this.camera.position.clone().sub(this.controls.target);
    this.controls.target.copy(c);
    this.camera.position.copy(c).addScaledVector(d.normalize(), Math.max(r, 1));       // first the angle, then the distance that this angle needs
    this.camera.lookAt(c);
    const [right, up, back] = [0, 1, 2].map((i) => new THREE.Vector3().setFromMatrixColumn(new THREE.Matrix4().makeRotationFromQuaternion(this.camera.quaternion), i).toArray());
    const corners = [b.min, b.max].flatMap((x) => [b.min, b.max].flatMap((y) => [b.min, b.max].map((z) => [x.x, y.y, z.z])));
    const far = fitDistance(corners, c.toArray(), { right, up, back }, Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2)), this.camera.aspect);
    this.camera.position.copy(c).addScaledVector(d, far);
    const all = this.bounds(this.meshes.keys()).getSize(new THREE.Vector3()).length();
    this.camera.near = Math.max(all / 1000, 0.05); this.camera.far = all * 30;
    this.camera.updateProjectionMatrix();
    this.controls.update();
    this.draw();
  }

  // ---------------------------------------------------------------- pointing
  pick(event) {                                                                        // -> {solid, part, body, point, normal} in mm of the posed model, or null. See-through solids only if nothing else is hit
    const r = this.canvas.getBoundingClientRect(), ray = new THREE.Raycaster();
    this.scene.updateMatrixWorld();
    ray.setFromCamera(new THREE.Vector2(((event.clientX - r.left) / r.width) * 2 - 1, 1 - ((event.clientY - r.top) / r.height) * 2), this.camera);
    const cut = (h) => [...this.renderer.clippingPlanes, ...(h.object.material.clippingPlanes || [])].some((p) => p.distanceToPoint(h.point) < 0);
    const hits = ray.intersectObjects([...this.meshes.values()].filter((m) => m.visible), false).filter((h) => !cut(h));
    const h = hits.find((x) => !this.ghosts.has(x.object.name)) || hits[0];
    if (!h) return null;
    const { solid, part, body } = h.object.userData;
    const normal = h.face.normal.clone().applyNormalMatrix(new THREE.Matrix3().getNormalMatrix(h.object.matrixWorld));
    return { solid, part, body, point: h.point.toArray(), normal: normal.toArray() };
  }
}
