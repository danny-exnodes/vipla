// The studio of the showcase: the whole robot in a few draw calls, dark room, soft light, floor. Units mm, z up, the robot looks along +y, its lowest point stands on z = 0.
//
// All shapes lie in one buffer, left and right copies too. A small texture holds four numbers rows per solid: three rows of its matrix, and (visible 0-1, gold 0-1, bare 0-1: black turned to graphite so that the frame is seen, free).
// So a frame costs one draw per material, whatever moves. Light, reflections and the room turn with the camera (as if the robot stood on a turntable): it is lit in the same good way from everywhere.
import * as THREE from "three";

const PER_ROW = 16;                                                                    // solids in a row of the texture
const BIG = 16, LOW = 175;                                                             // mm: smaller solids cast no shadow; only what begins below this height is mirrored in the floor
const GOLD = new THREE.Color("#e8a62c"), GRAPHITE = new THREE.Color("#8b959e");

// colour of the module file -> look
const LOOKS = {
  white: { color: "#d9dddf", roughness: 0.28, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.07 },
  black: { color: "#17191c", roughness: 0.42, metalness: 0.15 },
  mesh: { color: "#0e1012", roughness: 0.62, metalness: 0.2 },
  carbon: { color: "#1b1f24", roughness: 0.34, metalness: 0.25, clearcoat: 1, clearcoatRoughness: 0.1, weave: true },
  gunmetal: { color: "#77736c", roughness: 0.36, metalness: 0.95 },
  light: { color: "#b4b9bd", roughness: 0.34, metalness: 0.85 },
  steel: { color: "#cfd3d6", roughness: 0.22, metalness: 1 },
  gold: { color: "#cf9f50", roughness: 0.33, metalness: 1 },
};
const lookOf = (name) => LOOKS[name] || { color: /^#[0-9a-f]{6}$/i.test(name) ? name : "#8d959b", roughness: 0.5, metalness: 0 };

const PLACE = /* glsl */`
attribute float part;
uniform highp sampler2D partRows;
uniform float lift;
varying vec4 vLook; varying vec3 vAt; varying vec3 vFace; varying float vHigh;
mat4 placed() {
  int i = int(part + 0.5);
  ivec2 p = ivec2((i % ${PER_ROW}) * 4, i / ${PER_ROW});
  vLook = texelFetch(partRows, p + ivec2(3, 0), 0);
  if (vLook.x < 0.004) return mat4(0.0);
  return transpose(mat4(texelFetch(partRows, p, 0), texelFetch(partRows, p + ivec2(1, 0), 0), texelFetch(partRows, p + ivec2(2, 0), 0), vec4(0.0, 0.0, 0.0, 1.0)));
}
`;
const SEEN = /* glsl */`
uniform float mirror; uniform vec3 glow, graphite;
varying vec4 vLook; varying vec3 vAt; varying vec3 vFace; varying float vHigh;
`;
const WEAVE = /* glsl */`
{ // twill of carbon fibre, laid on along the axis the face looks to; gone where it would be finer than the screen
  vec3 f = abs(vFace);
  vec2 u = (f.x > f.y && f.x > f.z ? vAt.yz : f.y > f.z ? vAt.xz : vAt.xy) / 1.5;
  vec2 c = floor(u), r = fract(u) - 0.5;
  bool up = mod(c.x + c.y, 4.0) < 1.5;
  float k = 1.0 - smoothstep(0.3, 0.8, length(fwidth(u))), t = up ? r.x : r.y;
  float tow = (up ? 1.75 : 0.5) * (1.0 - 2.2 * t * t);
  diffuseColor.rgb *= mix(1.0, tow, k);
}`;

export class Studio {
  constructor(canvas, { phone = false } = {}) {
    this.canvas = canvas; this.phone = phone;
    const R = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" });
    R.setClearColor(0, 0);
    R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1;
    R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.shadowMap.autoUpdate = false;
    R.info.autoReset = false;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(28, 1, 50, 6000);
    this.camera.matrixAutoUpdate = false;
    this.robot = new THREE.Group();
    this.scene.add(this.robot);
    this.shared = { partRows: { value: null }, lift: { value: 0 }, mirror: { value: 0 }, glow: { value: GOLD }, graphite: { value: GRAPHITE } };
    this.meshes = []; this.solids = []; this.index = new Map();
    this.light(); this.ground();
  }

  // ---------------------------------------------------------------- light: a big soft box above, a tall one beside the camera, two strips behind for the edges
  light() {
    const room = new THREE.Scene(), box = (x, y, z, w, h, power, tint = "#ffffff") => {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(tint).multiplyScalar(power), side: THREE.DoubleSide }));
      m.position.set(x, y, z); m.up.set(0, 0, 1); m.lookAt(0, 0, 0);
      room.add(m);
    };
    room.background = new THREE.Color("#07090c");
    // the camera stands at +y here, its left hand is +x
    box(3.5, 5, 6.5, 6, 4, 7);                                                          // key, high on the left
    box(7.5, 1.5, 1.5, 1.6, 8, 6);                                                      // tall strip on the left
    box(-7, 3, 1, 1.2, 8, 2.6, "#cfe0ff");                                              // weaker, cooler one on the right
    box(-5, -6, 3, 2, 8, 9, "#dfe9ff"); box(5.5, -6, 3, 1.4, 8, 7, "#fff1dd");          // behind: rims
    box(0, 0, 9, 7, 7, 1.6);                                                            // ceiling
    box(0, 0, -5, 14, 14, 0.05);                                                        // floor
    const p = new THREE.PMREMGenerator(this.renderer);
    this.scene.environment = p.fromScene(room, 0.02, 0.1, 40, { size: 256 }).texture;
    this.scene.environmentIntensity = 0.6;
    p.dispose();
    this.rig = new THREE.Group();
    const key = this.key = new THREE.DirectionalLight("#fff8ee", 1.75), rim = new THREE.DirectionalLight("#cfe0ff", 1.7);
    key.position.set(330, 520, 760); key.target.position.set(0, 0, 230);
    rim.position.set(-420, -620, 520); rim.target.position.set(0, 0, 230);
    this.rig.add(key, key.target, rim, rim.target);
    this.scene.add(this.rig);
    key.castShadow = true;
    key.shadow.mapSize.setScalar(this.phone ? 1024 : 2048);
    Object.assign(key.shadow.camera, { left: -300, right: 300, top: 330, bottom: -330, near: 200, far: 1700 });
    key.shadow.bias = -0.0006; key.shadow.normalBias = 1.1; key.shadow.radius = 3;
  }

  // ---------------------------------------------------------------- floor: pool of light, the robot faintly mirrored, soft dark where it stands
  ground() {
    const near = this.near = new THREE.WebGLRenderTarget(512, 512, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, depthBuffer: true });
    this.under = new THREE.OrthographicCamera(-SPAN, SPAN, SPAN, -SPAN, 0, 700);
    this.under.position.set(0, 0, 0); this.under.up.set(0, 1, 0); this.under.lookAt(0, 0, 1);
    this.dark = new THREE.ShaderMaterial({
      uniforms: { ...this.shared }, side: THREE.DoubleSide,
      vertexShader: `${PLACE}void main() { vec4 p = placed() * vec4(position, 1.0); vHigh = p.z + lift; vAt = vFace = vec3(0.0); gl_Position = projectionMatrix * modelViewMatrix * p; }`,
      fragmentShader: `varying vec4 vLook; varying float vHigh; void main() { gl_FragColor = vec4(exp(-vHigh / 16.0) * vLook.x, exp(-vHigh / 90.0) * vLook.x, 0.0, 1.0); }`,
    });
    this.glass = new THREE.WebGLRenderTarget(4, 4, { samples: this.phone ? 0 : 4, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    const f = this.floor = new THREE.Mesh(new THREE.CircleGeometry(1500, 64), new THREE.ShaderMaterial({
      transparent: true, depthWrite: false,
      uniforms: { near: { value: near.texture }, glass: { value: this.glass.texture }, size: { value: new THREE.Vector2(1, 1) }, shine: { value: 1 }, turn: { value: new THREE.Vector2(1, 0) } },
      vertexShader: `varying vec3 w; void main() { w = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: /* glsl */`
        varying vec3 w; uniform sampler2D near, glass; uniform vec2 size, turn; uniform float shine;
        float noise(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
        void main() {
          vec2 q = gl_FragCoord.xy / size, m = w.xy / ${(2 * SPAN).toFixed(1)} * vec2(-1.0, 1.0) + 0.5;
          float r = length(w.xy);
          vec2 front = vec2(turn.x * w.x + turn.y * w.y, turn.x * w.y - turn.y * w.x);   // y towards the camera
          vec2 pool = (front - vec2(0.0, -120.0)) / vec2(560.0, front.y > -120.0 ? 330.0 : 700.0);        // a pool of light under and behind the robot; towards the camera, where the words stand, it goes out
          vec3 c = vec3(0.004, 0.005, 0.007) + vec3(0.024, 0.030, 0.038) * exp(-dot(pool, pool));
          vec4 g = vec4(0.0);
          for (int i = 0; i < 6; i++) { float a = 1.05 * float(i) + 6.28 * noise(gl_FragCoord.xy), l = 0.003 + 0.0022 * float(i); g += textureLod(glass, q + l * vec2(cos(a), sin(a)), 1.5); }
          c += g.rgb / 6.0 * 0.4 * shine;
          vec2 dark = 0.45 * textureLod(near, m, 2.5).rg + 0.35 * textureLod(near, m, 4.0).rg + 0.2 * textureLod(near, m, 5.0).rg;
          c *= 1.0 - clamp(0.9 * dark.r + 0.75 * dark.g, 0.0, 0.96);
          float edge = 1.0 - smoothstep(420.0, 1450.0, r);
          gl_FragColor = vec4(c, edge);
          #include <colorspace_fragment>
          gl_FragColor.rgb += (noise(gl_FragCoord.xy + 7.0) - 0.5) / 160.0;
          gl_FragColor.rgb = max(gl_FragColor.rgb, 0.0) * 1.0;
        }`,
    }));
    f.renderOrder = -1;
    this.scene.add(f);
  }

  // ---------------------------------------------------------------- robot
  material(look) {
    const { weave, ...more } = look, rich = !this.phone && (more.clearcoat || 0) > 0;
    if (!rich) { if (more.clearcoat) more.roughness = Math.max(0.16, more.roughness * 0.62); delete more.clearcoat; delete more.clearcoatRoughness; }
    const m = new THREE[rich ? "MeshPhysicalMaterial" : "MeshStandardMaterial"](more);
    m.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, this.shared);
      s.vertexShader = s.vertexShader.replace("#include <common>", `#include <common>\n${PLACE}`)
        .replace("#include <beginnormal_vertex>", "mat4 P = placed();\nvec3 objectNormal = mat3(P) * normal;\nvFace = normal; vAt = position;")
        .replace("#include <begin_vertex>", "vec3 transformed = (P * vec4(position, 1.0)).xyz;\nvHigh = transformed.z + lift;");
      s.fragmentShader = s.fragmentShader.replace("#include <common>", `#include <common>\n${SEEN}`)
        .replace("#include <color_fragment>", `#include <color_fragment>\ndiffuseColor.a *= vLook.x;\n${weave ? WEAVE : ""}\ndiffuseColor.rgb = mix(mix(diffuseColor.rgb, max(diffuseColor.rgb, graphite), vLook.z), glow, vLook.y);`)
        .replace("#include <emissivemap_fragment>", "#include <emissivemap_fragment>\ntotalEmissiveRadiance += glow * vLook.y * 0.16;")
        .replace("#include <dithering_fragment>", "#include <dithering_fragment>\nif (mirror > 0.0) gl_FragColor *= exp(-max(vHigh, 0.0) / 42.0);");
    };
    m.customProgramCacheKey = () => `studio${weave ? "-weave" : ""}`;
    return m;
  }

  // model: answer of /api/model; shapes: Map hash -> {position, normal, index}; keep(solid, part): is it shown at all?
  build(model, shapes, keep = () => true) {
    const parts = new Map(model.parts.map((p) => [p.name, p]));
    this.solids = []; let V = 0;
    for (const s of model.solids) {
      const p = parts.get(s.part), g = shapes.get(p.sha);
      if (!g || !keep(s, p)) continue;
      const b = box(g.position, s.mirrored);
      this.solids.push({ name: s.name, part: p, body: s.body, mirrored: s.mirrored, shape: g, first: V, box: b, big: Math.hypot(b[3] - b[0], b[4] - b[1], b[5] - b[2]) > BIG, low: b[2] < LOW, shell: p.kind === "shell" });
      V += g.position.length / 3;
    }
    const position = new Float32Array(3 * V), more = new Int16Array(4 * V), groups = new Map();
    this.solids.forEach((s, i) => {
      const { position: P, normal: N } = s.shape, k = s.mirrored ? -1 : 1, n = P.length / 3;
      for (let j = 0, a = 3 * s.first, b = 4 * s.first; j < n; j++, a += 3, b += 4) {
        position[a] = k * P[3 * j]; position[a + 1] = P[3 * j + 1]; position[a + 2] = P[3 * j + 2];
        more[b] = k * N[4 * j]; more[b + 1] = N[4 * j + 1]; more[b + 2] = N[4 * j + 2]; more[b + 3] = i;
      }
      const key = `${s.part.colour}|${s.shell}`;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(s);
    });
    const at = new THREE.BufferAttribute(position, 3), rows = new THREE.InterleavedBuffer(more, 4);
    const normal = new THREE.InterleavedBufferAttribute(rows, 3, 0, true), part = new THREE.InterleavedBufferAttribute(rows, 1, 3, false);
    for (const [key, list] of groups) {                                                // in the order: big and low, big, small. Shadows need the first two, the mirror only the first
      const rank = (s) => (s.big ? (s.low ? 0 : 1) : 2), G = new THREE.BufferGeometry(), total = list.reduce((n, s) => n + s.shape.index.length, 0), index = new Uint32Array(total), cut = [0, 0, 0];
      let i = 0;
      for (const s of [...list].sort((a, b) => rank(a) - rank(b))) {
        const T = s.shape.index;
        for (let j = 0; j < T.length; j += 3) { index[i++] = s.first + T[j]; index[i++] = s.first + T[j + (s.mirrored ? 2 : 1)]; index[i++] = s.first + T[j + (s.mirrored ? 1 : 2)]; }
        for (let r = rank(s); r < 3; r++) cut[r] = i;
      }
      G.setAttribute("position", at); G.setAttribute("normal", normal); G.setAttribute("part", part);
      G.setIndex(new THREE.BufferAttribute(index, 1));
      G.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, 234), 900);
      const [colour, shell] = key.split("|"), m = new THREE.Mesh(G, this.material(lookOf(colour)));
      Object.assign(m.userData, { colour, shell: shell === "true", cut, rows: list.map((s) => this.solids.indexOf(s)) });
      m.castShadow = m.receiveShadow = true; m.frustumCulled = false;
      m.customDepthMaterial = this.depth ??= this.shade();
      m.onBeforeShadow = () => G.setDrawRange(0, cut[1]); m.onAfterShadow = () => G.setDrawRange(0, Infinity);
      m.renderOrder = shell === "true" ? 2 : 1;                                        // armour that fades is laid over the frame
      this.meshes.push(m); this.robot.add(m);
    }
    this.index = new Map(this.solids.map((s, i) => [s.name, i]));
    const high = Math.ceil(this.solids.length / PER_ROW);
    this.rows = new Float32Array(PER_ROW * 4 * 4 * high);
    for (let i = 0; i < this.solids.length; i++) this.rows.set([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0], 16 * i);
    this.shared.partRows.value = Object.assign(new THREE.DataTexture(this.rows, PER_ROW * 4, high, THREE.RGBAFormat, THREE.FloatType), { needsUpdate: true });
    this.moved = true;
  }
  shade() {
    const m = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking });
    m.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, this.shared);
      s.vertexShader = s.vertexShader.replace("#include <common>", `#include <common>\n${PLACE}`).replace("#include <begin_vertex>", "vec3 transformed = (placed() * vec4(position, 1.0)).xyz;");
    };
    return m;
  }

  // ---------------------------------------------------------------- a frame
  changed(lift = 0) {                                                                  // the rows were written
    for (const m of this.meshes) {                                                     // what fades must be blended, the rest is faster without
      const clear = m.userData.rows.some((i) => { const v = this.rows[16 * i + 12]; return v > 0.004 && v < 0.996; });
      if (m.material.transparent !== clear) { m.material.transparent = clear; m.material.needsUpdate = true; }
    }
    this.shared.partRows.value.needsUpdate = true; this.shared.lift.value = lift; this.lift = lift; this.moved = true;
  }
  resize(w, h, ratio) {
    this.renderer.setPixelRatio(ratio); this.renderer.setSize(w, h, false);
    const k = this.phone ? 0.4 : 0.5;
    this.glass.setSize(Math.max(4, Math.round(w * ratio * k)), Math.max(4, Math.round(h * ratio * k)));
    this.floor.material.uniforms.size.value.set(w * ratio, h * ratio);
  }
  // eye: {position: Vector3, turn: Quaternion, lens: [a, b, x, y] = the four numbers of the projection, around: angle of the light}
  look({ position, turn, lens: [a, b, x, y], around }) {
    const c = this.camera, n = c.near, f = c.far;
    c.position.copy(position); c.quaternion.copy(turn); c.updateMatrix(); c.updateMatrixWorld(true);
    c.projectionMatrix.set(a, 0, x, 0, 0, b, y, 0, 0, 0, -(f + n) / (f - n), (-2 * f * n) / (f - n), 0, 0, -1, 0);
    c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    if (around !== this.around) {
      this.around = around;
      this.rig.rotation.z = around; this.scene.environmentRotation.set(0, 0, around);
      this.floor.material.uniforms.turn.value.set(Math.cos(around), Math.sin(around));
      this.stale = true;
    }
  }
  render(final = true) {                                                               // final: no other frame follows this one
    const R = this.renderer, U = this.shared;
    R.info.reset();
    if (this.moved || this.stale) this.owed = (this.owed || 0) + 1;
    if (this.owed && (final || !this.phone || this.owed > 1)) { R.shadowMap.needsUpdate = true; this.owed = 0; }      // a phone draws the shadows of every second frame
    this.robot.position.z = this.lift || 0; this.robot.scale.z = 1;
    this.floor.visible = false;
    if (this.moved) {                                                                  // the dark on the floor, seen from below
      for (const m of this.meshes) m.geometry.setDrawRange(0, m.userData.cut[0]);
      const keep = R.shadowMap.needsUpdate; R.shadowMap.needsUpdate = false;
      this.scene.overrideMaterial = this.dark;
      R.setRenderTarget(this.near); R.clear(); R.render(this.scene, this.under);
      this.scene.overrideMaterial = null;
      R.shadowMap.needsUpdate = keep;
      for (const m of this.meshes) m.geometry.setDrawRange(0, Infinity);
    }
    this.moved = this.stale = false;
    if (this.mirrored !== false) {
      this.robot.position.z = -(this.lift || 0); this.robot.scale.z = -1; U.mirror.value = 1;
      const keep = R.shadowMap.needsUpdate; R.shadowMap.needsUpdate = false;
      for (const m of this.meshes) m.geometry.setDrawRange(0, m.userData.cut[0]);
      R.setRenderTarget(this.glass); R.clear(); R.render(this.scene, this.camera);
      for (const m of this.meshes) m.geometry.setDrawRange(0, Infinity);
      R.shadowMap.needsUpdate = keep;
      this.robot.position.z = this.lift || 0; this.robot.scale.z = 1; U.mirror.value = 0;
    }
    R.setRenderTarget(null);
    this.floor.visible = true;
    R.render(this.scene, this.camera);
  }
}
const SPAN = 330;                                                                      // mm, half the side of the dark patch

function box(P, mirrored) {                                                            // [x0, y0, z0, x1, y1, z1]
  const b = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
  for (let i = 0; i < P.length; i++) { const a = i % 3; if (P[i] < b[a]) b[a] = P[i]; if (P[i] > b[a + 3]) b[a + 3] = P[i]; }
  return mirrored ? [-b[3], b[1], b[2], -b[0], b[4], b[5]] : b;
}
