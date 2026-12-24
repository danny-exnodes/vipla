"""Blender side of pictures.py: loads the painted meshes, builds materials, studio and the calibrated camera, renders one picture.

    "$FILM_BLENDER" -b --factory-startup -P render_blender.py -- job.json
job: dict(hi=<folder with npz + manifest.json>, out=png, width, height, K, Rt, crop=[x0, y0, x1, y1] in concept pixels, scale=output px per concept px,
     legs=[4x4 build world -> scene world], mode='beauty' | 'xray', samples, move={solid: [x, y, z] in build world}, floor=true)"""
import json
import math
import pathlib
import sys

import bpy
import numpy as np
from mathutils import Matrix

J = json.loads(pathlib.Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
HI = pathlib.Path(J["hi"])
U = 0.01                                                     # scene units per mm
SC = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


# ------------------------------------------------------------------ textures
def image(name, a, data=False):
    """a: (h, w) or (h, w, 3) floats 0-1 (sRGB values unless data)."""
    a = np.repeat(a[..., None], 3, 2) if a.ndim == 2 else a
    h, w = a.shape[:2]
    im = bpy.data.images.new(name, w, h, float_buffer=True, is_data=data)
    im.colorspace_settings.name = "Non-Color" if data else "Linear Rec.709"
    q = a if data else np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    im.pixels.foreach_set(np.concatenate([q, np.ones((h, w, 1))], 2).astype(np.float32).ravel())
    im.pack()
    return im


def twill(n=64, k=4):
    """2/2 twill, k x k yarns: (brightness, height)."""
    y, x = (np.mgrid[:n * k, :n * k] + 0.5) / n
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    warp = ((i + j) % 4) < 2
    across = np.where(warp, x % 1, y % 1)
    ridge = 0.5 - 0.5 * np.cos(np.pi / 2 * ((x + y) % 4 + 0.5 - 0.5))        # the diagonal ridge that the concept shows most
    h = 0.55 * np.roll(ridge, 0) + 0.45 * np.sin(np.pi * across) ** 0.6 * np.where(warp, 1, 0.75)
    return 0.55 * np.where(warp, 1.0, 0.0) + 0.45 * ridge, h


def beads(n=48):
    """Fine plain weave, 2 x 2 yarns."""
    y, x = (np.mgrid[:n * 2, :n * 2] + 0.5) / n
    warp = (np.floor(x) + np.floor(y)) % 2 < 1
    u, v = x % 1, y % 1
    return np.where(warp, 1.0, 0.0), np.sin(np.pi * u) ** 0.7 * np.sin(np.pi * v) ** 0.7


# ------------------------------------------------------------------ materials
def material(name, base, metallic=0.0, rough=0.4, coat=0.0, coat_rough=0.05, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = coat_rough
    b.inputs["Specular IOR Level"].default_value = spec
    return m, m.node_tree, b


def woven(m, nt, b, tex, pitch_mm, lo, hi, bump, uv):
    """Weave as colour and bump. pitch: size of the picture tile in mm; uv: unrolled coordinates or box projection of the object."""
    N, L = nt.nodes, nt.links
    co = N.new("ShaderNodeUVMap") if uv else N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    s = 1 / pitch_mm if uv else 1 / pitch_mm / U
    mp.inputs["Scale"].default_value = (s, s, s)
    L.new(co.outputs["UV" if uv else "Object"], mp.inputs["Vector"])
    T = []
    for im in tex:
        t = N.new("ShaderNodeTexImage")
        t.image = im
        t.interpolation = "Smart"
        if not uv:
            t.projection, t.projection_blend = "BOX", 0.25
        L.new(mp.outputs["Vector"], t.inputs["Vector"])
        T.append(t)
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value, mix.inputs["B"].default_value = (*lo, 1), (*hi, 1)
    L.new(T[0].outputs["Color"], mix.inputs["Factor"])
    L.new(mix.outputs["Result"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.1 * U
    L.new(T[1].outputs["Color"], bp.inputs["Height"])
    L.new(bp.outputs["Normal"], b.inputs["Normal"])


def materials():
    a, h = twill()
    c, g = beads()
    tw, be = (image("twill", a, True), image("twill_h", h, True)), (image("beads", c, True), image("beads_h", g, True))
    D = {}
    D["white"], nt, b = material("white", (0.675, 0.735, 0.722), rough=0.42, coat=1.0, coat_rough=0.045)
    N, L = nt.nodes, nt.links                                # soft grey wash in the engraved lines: finish.md 2.3, 8-33 % darker than the white
    ao, mr, mx = (N.new("ShaderNode" + k) for k in ("AmbientOcclusion", "MapRange", "Mix"))
    ao.only_local, ao.samples = True, 12
    ao.inputs["Distance"].default_value = 0.7 * U
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.45, 0.93
    mx.data_type = "RGBA"
    mx.inputs["A"].default_value, mx.inputs["B"].default_value = (0.13, 0.142, 0.14, 1), (0.675, 0.735, 0.722, 1)
    L.new(ao.outputs["AO"], mr.inputs["Value"])
    L.new(mr.outputs["Result"], mx.inputs["Factor"])
    L.new(mx.outputs["Result"], b.inputs["Base Color"])
    q = material("carbon", (0.02, 0.02, 0.02), rough=0.45, coat=0.22, coat_rough=0.2, spec=0.3)
    woven(*q, tw, 2.4, (0.0008, 0.001, 0.0013), (0.021, 0.024, 0.027), 0.6, True)
    D["carbon"] = q[0]
    q = material("mesh", (0.02, 0.02, 0.02), rough=0.55, spec=0.22)
    woven(*q, be, 1.0, (0.0012, 0.0014, 0.0015), (0.0105, 0.0115, 0.0115), 0.8, False)
    D["mesh"] = q[0]
    q = material("strap", (0.02, 0.02, 0.02), rough=0.42, coat=0.35, coat_rough=0.22, spec=0.35)
    woven(*q, be, 1.0, (0.004, 0.0043, 0.0045), (0.024, 0.025, 0.026), 0.6, False)
    D["strap"] = q[0]
    q = material("centre", (0.1, 0.1, 0.1), metallic=0.85, rough=0.42)
    woven(*q, be, 0.9, (0.014, 0.0138, 0.0125), (0.085, 0.083, 0.075), 0.6, False)
    D["centre"] = q[0]
    D["black"] = material("black", (0.0045, 0.0046, 0.0055), rough=0.42, spec=0.28)[0]
    D["gunmetal"] = material("gunmetal", (0.27, 0.262, 0.24), metallic=1, rough=0.3)[0]
    D["valley"] = material("valley", (0.045, 0.0445, 0.041), metallic=1, rough=0.42)[0]
    D["dark_metal"] = material("dark_metal", (0.085, 0.083, 0.077), metallic=1, rough=0.4)[0]
    D["light"] = material("light", (0.40, 0.405, 0.40), metallic=1, rough=0.42)[0]
    D["satin"] = material("satin", (0.0055, 0.006, 0.007), rough=0.3, spec=0.45)[0]
    D["glint"], nt, b = material("glint", (0.42, 0.42, 0.41), metallic=0.9, rough=0.3)                                       # crumpled silver
    no, bp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    no.inputs["Scale"].default_value, bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 130.0, 0.9, 0.4 * U
    nt.links.new(tc.outputs["Object"], no.inputs["Vector"])
    nt.links.new(no.outputs[0], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    D["gold"] = material("gold", (0.56, 0.275, 0.05), metallic=0.6, rough=0.38, coat=0.3, coat_rough=0.12)[0]
    return D


TINT = {"thigh_bone": (0.05, 0.19, 0.55), "shin_bone": (0.05, 0.19, 0.55), "knee_block": (0.85, 0.24, 0.03), "carrier": (0.75, 0.33, 0.08), "ankle_cross": (0.85, 0.24, 0.03), "foot_riser": (0.10, 0.42, 0.14),
        "foot_base": (0.03, 0.33, 0.30), "servo_clamp": (0.05, 0.45, 0.55), "knee_servo": (0.62, 0.02, 0.03), "ankle_servo": (0.62, 0.02, 0.03), "knee_link": (0.85, 0.65, 0.03), "ankle_rod": (0.85, 0.65, 0.03),
        "knee_horn": (0.8, 0.8, 0.8), "ankle_horn": (0.8, 0.8, 0.8), "ghost_hip_servo": (0.30, 0.05, 0.42)}


def xray_materials():
    """Frame in signal colours, shells as a thin tinted skin that only shows near its outline."""
    D = {}
    TINT.update({k: tuple(c) for k, c in J.get("tint", {}).items()})
    for k, c in TINT.items():
        D[k] = material("x_" + k, c, rough=0.4, coat=0.3, coat_rough=0.2)[0]
    D["metal"] = material("x_metal", (0.6, 0.6, 0.6), metallic=1, rough=0.35)[0]
    m, nt, b = material("x_shell", (0.75, 0.8, 0.85), rough=0.3)
    N, L = nt.nodes, nt.links
    tr, em, mx, lw, mr = (N.new("ShaderNode" + k) for k in ("BsdfTransparent", "Emission", "MixShader", "LayerWeight", "MapRange"))
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0.62, 0.72, 0.8, 1), 0.55
    lw.inputs["Blend"].default_value = 0.35
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.15, 1.0
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.012, 0.30
    L.new(lw.outputs["Facing"], mr.inputs["Value"])
    L.new(mr.outputs["Result"], mx.inputs["Fac"])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(em.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs["Surface"])
    D["shell"] = m
    return D


FINISH = {"foot_strap": "strap", "ankle_fork": "dark_metal", "ankle_fork_in": "dark_metal", "ankle_rear_plate": "dark_metal", "knee_post_frame": "dark_metal",
          "foot_strap_glint": "glint", "sole_welt_line": "dark_metal", "foot_disc_out": "dark_metal", "foot_disc_in": "dark_metal", "heel_liner": "black", "sole_outsole": "satin"}      # finishes finer than the colour classes


# ------------------------------------------------------------------ meshes
def mesh(name, p, D):
    d = np.load(HI / f"{name}.npz")
    v, t, lab = d["v"] * U, d["t"], d["lab"].astype(np.int32)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    me.loops.add(3 * len(t))
    me.loops.foreach_set("vertex_index", t.ravel())
    me.polygons.add(len(t))
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(t), 3, dtype=np.int32))
    if p["kind"] != "shell" and "metal" in D or "shell" in D:
        k = "shell" if p["kind"] == "shell" else next((q for q in TINT if name.startswith(q)), "metal")
        me.materials.append(D[k])
    else:
        for a, (c, _) in p["paint"].items():
            me.materials.append(D[FINISH.get(a) or next((k for k in ("centre", "valley") if a.endswith("_" + k)), c)])
        me.polygons.foreach_set("material_index", lab)
    if "uv" in d:
        uv = me.uv_layers.new(name="UVMap")
        uv.data.foreach_set("uv", d["uv"][t.ravel()].astype(np.float32).ravel())
    me.update(calc_edges=True)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(38))
    return me


# ------------------------------------------------------------------ studio
HORIZON = (0.0026, 0.0034, 0.0045)


def area(name, loc, target, size, power, colour=(1, 1, 1)):
    L = bpy.data.lights.new(name, "AREA")
    L.shape, L.size, L.size_y, L.energy, L.color = "RECTANGLE", size[0] * U, size[1] * U, power, colour
    o = bpy.data.objects.new(name, L)
    SC.collection.objects.link(o)
    a, b = np.array(loc, float), np.array(target, float)
    z = (a - b) / np.linalg.norm(a - b)
    x = np.cross([0, 0, 1.0], z)
    x /= np.linalg.norm(x)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, np.cross(z, x), z, a * U
    o.matrix_world = Matrix(M.tolist())
    return o


def floor_end():
    """Radius of the floor round the camera foot (scene units), and the height component of the sight line that meets its edge."""
    Rt = np.array(J["Rt"])
    c = -(Rt[:3, :3].T @ Rt[:3, 3]) * U
    D = float(np.hypot(*c[:2])) + 14.0
    return D, -float(c[2]) / math.hypot(D, c[2]), c


def studio(Rt, bright=1.0):
    """Lights are placed relative to the camera, as in a turntable studio: high softbox in front, tall strips at both sides, rim strips behind."""
    R = np.array(Rt)[:3, :3]
    f = R[2] * [1, 1, 0]
    f /= np.linalg.norm(f)                                   # viewing direction, level
    r = np.cross(f, [0, 0, 1.0])
    c = np.array([0, 0, 120.0])
    P = lambda side, back, up: c + r * side + f * back + np.array([0, 0, up])
    for n, p, s, e in J.get("lights", []):
        area(n, P(*p), c, s, e * bright)
    w = bpy.data.worlds.new("w")
    SC.world = w
    w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    bg = N["Background"]
    lp, tc, sx, cr, mx = (N.new("ShaderNode" + k) for k in ("LightPath", "TexCoord", "SeparateXYZ", "ValToRGB", "Mix"))
    mx.data_type = "RGBA"
    L.new(tc.outputs["Generated"], sx.inputs[0])
    mr = N.new("ShaderNodeMapRange")
    e0 = floor_end()[1] if J.get("floor", True) else 0.0       # the backdrop starts where the floor ends
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = e0, e0 + 0.16
    L.new(sx.outputs["Z"], mr.inputs["Value"])
    L.new(mr.outputs["Result"], cr.inputs[0])
    e = cr.color_ramp.elements
    e[0].color, e[1].color = (*HORIZON, 1), (0.0150, 0.0190, 0.0225, 1)
    m = cr.color_ramp.elements.new(0.4)
    m.color = (0.0125, 0.0165, 0.0200, 1)
    if J.get("backdrop"):
        for q in cr.color_ramp.elements:
            q.color = (*J["backdrop"], 1)
    amb = J.get("ambient", 0.05)
    mx.inputs["A"].default_value = (amb, amb * 1.03, amb * 1.06, 1)
    L.new(lp.outputs["Is Camera Ray"], mx.inputs["Factor"])
    L.new(cr.outputs["Color"], mx.inputs["B"])
    L.new(mx.outputs["Result"], bg.inputs["Color"])


def floor():
    me = bpy.data.meshes.new("floor")
    s, _, at = floor_end()
    me.from_pydata([(at[0] + s * math.cos(a), at[1] + s * math.sin(a), 0) for a in np.linspace(0, 2 * math.pi, 256, endpoint=False)], [], [tuple(range(256))])
    m, nt, b = material("floor", (0.0062, 0.0105, 0.0140), rough=0.33, spec=0.4)
    b.inputs["Specular Tint"].default_value = (0.45, 0.78, 1.0, 1)
    N, L = nt.nodes, nt.links
    cd, fr, mx, em = (N.new("ShaderNode" + k) for k in ("CameraData", "MapRange", "MixShader", "Emission"))      # far away the floor fades into the horizon
    d0 = -(np.array(J["Rt"])[:3, :3].T @ np.array(J["Rt"])[:3, 3])
    d0 = float(np.hypot(*d0[:2])) * U
    fr.interpolation_type = "SMOOTHERSTEP"
    fr.inputs["From Min"].default_value, fr.inputs["From Max"].default_value = d0 * 0.95, d0 + 14.0
    em.inputs["Color"].default_value = (*HORIZON, 1)
    L.new(cd.outputs["View Distance"], fr.inputs["Value"])
    L.new(fr.outputs["Result"], mx.inputs["Fac"])
    L.new(b.outputs[0], mx.inputs[1])
    L.new(em.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs["Surface"])
    tc, mp, no, mr = (N.new("ShaderNode" + k) for k in ("TexCoord", "Mapping", "TexNoise", "MapRange"))
    ang = math.atan2(J["Rt"][0][1], J["Rt"][0][0])
    mp.vector_type = "TEXTURE"
    mp.inputs["Rotation"].default_value = (0, 0, ang)
    mp.inputs["Scale"].default_value = (6.0, 0.35, 1)
    no.inputs["Scale"].default_value = 4
    no.inputs["Detail"].default_value = 6
    L.new(tc.outputs["Object"], mp.inputs[0])
    L.new(mp.outputs[0], no.inputs["Vector"])
    L.new(no.outputs[0], mr.inputs["Value"])
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.26, 0.42
    L.new(mr.outputs[0], b.inputs["Roughness"])
    me.materials.append(m)
    SC.collection.objects.link(bpy.data.objects.new("floor", me))


# ------------------------------------------------------------------ camera: K [R|t] exactly
def camera():
    W, H, K, Rt = J["width"], J["height"], np.array(J["K"]), np.array(J["Rt"])
    c = bpy.data.cameras.new("c")
    o = bpy.data.objects.new("c", c)
    SC.collection.objects.link(o)
    SC.camera = o
    x0, y0, x1, y1 = J["crop"]
    w, h, S = x1 - x0, y1 - y0, J["scale"]
    SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = round(w * S), round(h * S), 100
    # the picture is the crop: principal point relative to its middle. Pixel (0, 0) is the CENTRE of the first pixel, hence + 0.5
    c.sensor_fit, c.sensor_width = "HORIZONTAL", 36.0
    c.lens = K[0, 0] * 36.0 / w
    c.shift_x = (x0 + w / 2 - (K[0, 2] + 0.5)) / w
    c.shift_y = -(y0 + h / 2 - (K[1, 2] + 0.5)) / w
    SC.render.pixel_aspect_y = K[0, 0] / K[1, 1] if K[0, 0] >= K[1, 1] else 1.0
    c.clip_start, c.clip_end = 1.0, 500.0
    R, t = Rt[:3, :3], Rt[:3, 3]
    M = np.eye(4)
    M[:3, :3] = R.T @ np.diag([1, -1, -1])
    M[:3, 3] = -R.T @ t * U
    o.matrix_world = Matrix(M.tolist())


def main():
    doc = {p["name"]: p for p in json.loads((HI / "manifest.json").read_text(encoding="utf-8"))["parts"]}
    D = {"beauty": materials, "xray": xray_materials, "exploded": lambda: {**materials(), **{k: m for k, m in xray_materials().items() if k != "shell"}}}[J["mode"]]()
    for n, p in doc.items():
        if p["kind"] == "ghost" and J["mode"] != "xray" or n in J.get("hide", []) or (J.get("only") and n not in J["only"]):
            continue
        me = mesh(n, p, D)
        mv = np.array(J.get("move", {}).get(n, [0, 0, 0]), float)
        for i, A in enumerate(J.get("place", {}).get(n, J["legs"])):
            A = np.array(A, float)
            B = A.copy()
            B[:3, 3] = (A[:3, 3] + A[:3, :3] @ mv) * U
            o = bpy.data.objects.new(f"{n}_{i}", me)
            SC.collection.objects.link(o)
            o.matrix_world = Matrix(B.tolist())
    camera()
    studio(J["Rt"], J.get("bright", 1.0))
    if J.get("floor", True):
        floor()
    r = SC.render
    r.engine = "CYCLES"
    r.film_transparent = J.get("transparent", False)
    p = bpy.context.preferences.addons["cycles"].preferences
    if J.get("cpu"):
        r.threads_mode, r.threads = "FIXED", J["cpu"]
    for k in () if J.get("cpu") else ("OPTIX", "CUDA"):
        try:
            p.compute_device_type = k
            p.get_devices()
            for q in p.devices:
                q.use = q.type == k
            SC.cycles.device = "GPU"
            break
        except TypeError:
            pass
    SC.cycles.samples = J.get("samples", 256)
    SC.cycles.use_denoising = True
    SC.cycles.transparent_max_bounces = 64
    SC.cycles.max_bounces = 10
    SC.view_settings.view_transform = "Standard"
    SC.view_settings.look = "None"
    SC.view_settings.exposure = J.get("exposure", 0.0)
    r.image_settings.file_format = "PNG"
    r.filepath = J["out"]
    bpy.ops.render.render(write_still=True)


main()
