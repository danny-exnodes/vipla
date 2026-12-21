"""Hướng dẫn lắp GIÁP lên khung VPI (A4, hình nổ theo từng chi, nhãn số runner G1, H3…).
Hai giai đoạn (chạy được tách rời nếu Python thường không có bpy):
  1) render  : blender -b --python armor_assembly.py -- --stage render --frame <frames/VPI> --armor <thư mục STL lắp ráp> --map armor_map.json --spec runner_spec.json --out <thư mục>
  2) trang   : python armor_assembly.py --stage pages --frame ... --armor ... --map ... --spec ... --out <thư mục> --pdf armor_assembly.pdf --project "..."
STL giáp ở đây phải ở TOẠ ĐỘ LẮP RÁP (cùng hệ với frames/VPI/links/*.stl), không phải hướng in."""
import argparse, json, math, os, sys
if os.environ.get("VIPLA_BLENDER_SITE"):                       # trimesh cho Python của Blender (env/blender-site)
    sys.path.insert(0, os.environ["VIPLA_BLENDER_SITE"])

ORDER = [("Chân PHẢI", ["foot_R", "ankle_R", "shin_R", "thigh_R", "hipyoke_R"]),
         ("Chân TRÁI", ["foot_L", "ankle_L", "shin_L", "thigh_L", "hipyoke_L"]),
         ("Hông · váy giáp", ["pelvis"]),
         ("Thân", ["abdomen", "chest"]),
         ("Đầu · mũ trụ", ["neck", "head"]),
         ("Tay PHẢI", ["shyoke_R", "uarm_R", "uarm2_R", "farm_R", "hand_R"]),
         ("Tay TRÁI", ["shyoke_L", "uarm_L", "uarm2_L", "farm_L", "hand_L"])]
# yaw: 0 = camera phía -Y (sau lưng robot), 180 = trước mặt robot (robot nhìn +Y)
CAM = {"Chân PHẢI": (140, 12), "Chân TRÁI": (220, 12), "Hông · váy giáp": (200, 18), "Thân": (205, 15),
       "Đầu · mũ trụ": (210, 12), "Tay PHẢI": (125, 12), "Tay TRÁI": (235, 12)}
MAXP = 10          # quá số mảnh này thì tách bước theo từng khâu
EXPLODE = 28.0     # mm


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["render", "pages", "all"], default="all")
    ap.add_argument("--frame", required=True); ap.add_argument("--armor", required=True)
    ap.add_argument("--map", required=True); ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--pdf", default="")
    ap.add_argument("--project", default="VPI · Giáp")
    return ap.parse_args(argv)


def plan(a):
    amap = json.load(open(a.map))
    spec = json.load(open(a.spec))
    f2id, f2col = {}, {}
    for L, sp in spec.items():
        for p in sp["parts"]:
            f2id[os.path.basename(p[2])] = p[0]; f2col[os.path.basename(p[2])] = sp.get("color", "#d4a73a")
    steps = []
    for sec, links in ORDER:
        pcs = [(f, l) for f, l in amap.items() if l in links]
        if not pcs:
            continue
        groups = [links] if len(pcs) <= MAXP else [[l] for l in links if any(x[1] == l for x in pcs)]
        for g in groups:
            steps.append(dict(sec=sec, links=links, focus=g, pieces=[f for f, l in pcs if l in g], cam=CAM[sec]))
    return steps, amap, f2id, f2col


# ------------------------------------------------------------------ render (bpy)
def stage_render(a, steps, amap, f2id, f2col):
    import numpy as np, trimesh, bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import render
    os.makedirs(f"{a.out}/img", exist_ok=True)
    frame = lambda l: f"{a.frame}/envelopes/{l}.stl" if os.path.exists(f"{a.frame}/envelopes/{l}.stl") else f"{a.frame}/links/{l}.stl"
    cen = {l: trimesh.load(frame(l), force="mesh").bounding_box.centroid for l in set(amap.values())}
    hp = json.load(open(f"{a.frame}/hardpoints.json"))
    out = []
    for i, s in enumerate(steps, 1):
        sc = render._reset()
        items = [(frame(l), (0.32, 0.33, 0.36), "K_" + l) for l in s["links"]]
        done = [f for st in steps[:i - 1] for f in st["pieces"] if amap[f] in s["links"]]
        items += [(f"{a.armor}/{f}", tuple(int(f2col.get(f, '#d4a73a').lstrip('#')[j:j + 2], 16) / 255 * 0.55 + 0.35 for j in (0, 2, 4)), f) for f in done]
        items += [(f"{a.armor}/{f}", tuple(int(f2col.get(f, '#d4a73a').lstrip('#')[j:j + 2], 16) / 255 for j in (0, 2, 4)), f) for f in s["pieces"]]
        objs = render.load(items)
        offs = {}
        for f in s["pieces"]:
            tm = trimesh.load(f"{a.armor}/{f}", force="mesh"); c = tm.bounding_box.centroid
            l = amap[f]
            ns = [np.array(h["normal"]) for h in hp if h["link"] == l and np.linalg.norm(np.array(h["pos"]) - c) < 40]
            d = np.mean(ns, 0) if ns else (c - cen[l])
            d = d / (np.linalg.norm(d) + 1e-9)
            offs[f] = (c, d * EXPLODE)
        for o in objs:
            if o.name in offs:
                o.location = tuple(float(v) for v in offs[o.name][1])
        bpy.context.view_layer.update()
        fit = [o for o in objs if o.name in s["pieces"] or o.name in ["K_" + l for l in s["focus"]]]
        cam = render.camera(sc, fit, s["cam"][0], s["cam"][1], res=(1400, 1100), margin=1.25)
        fn = f"{a.out}/img/armor_{i:02d}.png"; sc.render.filepath = fn; bpy.ops.render.render(write_still=True)
        anc = []
        for f, (c, d) in offs.items():
            p1 = world_to_camera_view(sc, cam, Vector(tuple(c + d))); p0 = world_to_camera_view(sc, cam, Vector(tuple(c)))
            anc.append(dict(k=f, code=f2id.get(f, f[:-4]), p=[p1.x, p1.y], p0=[p0.x, p0.y], moved=True))
        out.append(dict(img=fn, anc=anc))
    # ảnh bìa: lắp hoàn chỉnh
    sc = render._reset()
    objs = render.load([(frame(l), (0.32, 0.33, 0.36), l) for l in sorted(set(sum([x[1] for x in ORDER], [])))] +
                       [(f"{a.armor}/{f}", tuple(int(f2col.get(f, '#d4a73a').lstrip('#')[j:j + 2], 16) / 255 for j in (0, 2, 4)), f) for f in amap])
    render.camera(sc, objs, 210, 12, res=(900, 1300), margin=1.08)
    sc.render.filepath = f"{a.out}/img/armor_cover.png"; bpy.ops.render.render(write_still=True)
    json.dump(out, open(f"{a.out}/armor_steps.json", "w"), indent=1, ensure_ascii=False)


# ------------------------------------------------------------------ trang (cairo)
def stage_pages(a, steps, amap, f2id, f2col):
    import cairocffi as cairo
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import drw as D
    R = json.load(open(f"{a.out}/armor_steps.json"))
    W4, H4 = 297, 210; NAVY = (0.1, 0.2, 0.55); GREY = (0.45, 0.47, 0.5); PT = 72 / 25.4
    pdf = cairo.PDFSurface(a.pdf, W4 * PT, H4 * PT); ctx = cairo.Context(pdf); ctx.scale(PT, PT)
    tot = len(steps) + 1
    # bìa
    ctx.rectangle(0, 0, W4, H4); ctx.set_source_rgb(0.07, 0.1, 0.2); ctx.fill()
    D.image(ctx, f"{a.out}/img/armor_cover.png", 150, 10, h=190)
    D.text(ctx, 16, 40, a.project, 9, True, color=(1, 1, 1))
    D.text(ctx, 16, 54, "HƯỚNG DẪN LẮP GIÁP", 7, True, color=(0.98, 0.78, 0.36))
    for j, l in enumerate(["Lắp xong khung (sách hướng dẫn khung) trước.", "Chốt Ø3 in liền ấn vào lỗ D3.1 trên khung; vấu M2 dùng vít M2×6 tự ren.",
                           "Đưa khớp về tư thế nghỉ (servo ở tâm) khi lắp giáp.", "Cắt mảnh khỏi runner ngay trước khi dùng, giũa phẳng vết cuống phun."]):
        D.text(ctx, 16, 72 + j * 6, l, 3.0, color=(0.9, 0.92, 0.96))
    ctx.show_page()
    for i, (s, r) in enumerate(zip(steps, R), 1):
        ctx.set_source_rgb(1, 1, 1); ctx.paint()
        ctx.rectangle(0, 0, W4, 18); ctx.set_source_rgb(*NAVY); ctx.fill()
        D.text(ctx, 10, 12.5, f"{i:02d}", 11, True, color=(1, 1, 1))
        D.text(ctx, 30, 8.5, s["sec"], 3.0, color=(0.8, 0.85, 1))
        D.text(ctx, 30, 14.0, "Giáp: " + ", ".join(s["focus"]), 5.0, True, color=(1, 1, 1))
        ix, iy = 8, 22
        w, h = D.image(ctx, r["img"], ix, iy, w=222)
        placed = []
        for an in r["anc"]:
            px, py = ix + an["p"][0] * w, iy + (1 - an["p"][1]) * h
            qx, qy = ix + an["p0"][0] * w, iy + (1 - an["p0"][1]) * h
            ctx.set_dash([1.4, 1.0]); D.line(ctx, (px, py), (qx, qy), 0.25, color=(0.85, 0.2, 0.1)); ctx.set_dash([])
            D.arrow(ctx, (qx, qy), (px, py), 2.2)
            lx, ly = px + 9, py - 7
            for _ in range(30):
                if all(abs(lx - x) > 13 or abs(ly - y) > 5.5 for x, y in placed):
                    break
                ly += 5.6
            placed.append((lx, ly))
            D.line(ctx, (px, py), (lx - 1, ly - 1.2), 0.18)
            ctx.rectangle(lx - 1, ly - 4, len(an["code"]) * 1.9 + 3, 5.4); ctx.set_source_rgb(1, 1, 1); ctx.fill_preserve()
            ctx.set_source_rgb(*D.INK); ctx.set_line_width(0.25); ctx.stroke()
            D.text(ctx, lx + 0.4, ly, an["code"], 3.0, True, color=NAVY)
        D.text(ctx, 236, 28, "Mảnh dùng ở bước này", 2.6, True)
        yy = 33
        for f in s["pieces"]:
            cd = f2id.get(f, f[:-4])
            col = f2col.get(f, "#d4a73a").lstrip("#"); c = tuple(0.35 + 0.65 * int(col[j:j + 2], 16) / 255 for j in (0, 2, 4))
            ctx.rectangle(236, yy - 3.4, 15, 4.6); ctx.set_source_rgb(*c); ctx.fill_preserve()
            ctx.set_source_rgb(*D.INK); ctx.set_line_width(0.15); ctx.stroke()
            D.text(ctx, 243.5, yy, cd, 2.6, True, align="center"); D.text(ctx, 253, yy, f"{amap[f]}", 2.2, color=GREY)
            yy += 5.4
        D.text(ctx, W4 - 10, 203, f"{i + 1} / {tot}", 2.6, align="right", color=GREY)
        ctx.show_page()
    pdf.finish(); print("ok", a.pdf)


if __name__ == "__main__":
    a = args()
    steps, amap, f2id, f2col = plan(a)
    os.makedirs(a.out, exist_ok=True)
    if a.stage in ("render", "all"):
        stage_render(a, steps, amap, f2id, f2col)
    if a.stage in ("pages", "all"):
        stage_pages(a, steps, amap, f2id, f2col)
