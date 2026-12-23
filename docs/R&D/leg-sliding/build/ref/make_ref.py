"""Merge the three concept maps into one part list and paint the reference images.

    "$VIPLA_PY" make_ref.py            (from any folder; reads ../../map-*.json and ../../mask-*.png)

Writes, next to this file:
  parts-ref.json                 the part list (polygons, grooves, zones, classes, painter's order)
  class-<view>.png               palette image: 0 background, 1..7 classes, 255 ignore
  part-<view>.png                8-bit image: 0 background, index of the part in parts-ref.json, 255 ignore
Pixel convention: integer = CENTRE of a pixel (map-knee.json uses corners; it is shifted by -0.5 here)."""
import json
import pathlib

import numpy as np
import scipy.ndimage as nd
from PIL import Image
from skimage.draw import polygon as fillpoly

HERE = pathlib.Path(__file__).resolve().parent
LS = HERE.parents[1]
CLASSES = ["background", "white", "carbon", "mesh", "black", "gunmetal", "light", "gold"]
VIEWS = {"full_R": ("full", "R"), "full_L": ("full", "L"), "side2": ("side2", "L"), "side2_far": ("side2", "R"),
         "back_L": ("back", "L"), "back_R": ("back", "R"), "close_R": ("e8001", "R"), "close_L": ("e8001", "L")}
PAL = [(70, 74, 82), (236, 238, 240), (40, 60, 110), (40, 130, 120), (18, 18, 20), (150, 120, 90), (190, 200, 120), (230, 165, 30)]
T, K, S = "thigh", "knee", "shin-foot"
B2 = ("back_L", "back_R")

# id, name_vi, class, zone, [(map, id, views or None)] ; bottom of the painter's order first
DEF = [
    ("thigh_inner_black", "Lớp đen trong cùng ở háng, trên tấm carbon", "black", "thigh", [(T, "lop_den_trong")]),
    ("hip_strut", "Thanh chống và chốt xoay trước hông", "gunmetal", "thigh", [(T, "thanh_chong"), (T, "chot_xoay", ("full_L", "close_L")), (T, "chot_xoay_mat")]),
    ("thigh_gap", "Khe đen dọc giữa hai tấm carbon", "black", "thigh", [(T, "khe_doc")]),
    ("thigh_carbon_rear", "Tấm carbon trong–sau đùi", "carbon", "thigh", [(T, "carbon_trong")]),
    ("thigh_carbon_front", "Tấm carbon trước–trong đùi, kèm gờ ôm sau vỏ hông", "carbon", "thigh", [(T, "carbon_truoc"), (K, "thigh_carbon")]),
    ("knee_arch", "Vòm đen quanh gối (lòng vòm khoeo)", "black", "knee", [(T, "lot_goi"), (K, "thigh_arch_black")]),
    ("cup_liner", "Lót đen lòng cốc trên ống chân (hốc, gioăng)", "black", "knee", [(S, "cup_liner"), (K, "socket_cavity_inner"), (K, "socket_cavity_outer"), (K, "socket_gasket_inner"), (K, "socket_gasket_outer")]),
    ("cup_strut", "Thanh giằng sáng trong cốc", "light", "knee", [(S, "cup_struts"), (K, "post_side")]),
    ("cup_rim", "Vành kim loại sáng lót miệng cốc", "light", "knee", [(S, "cup_rim"), (K, "socket_bezel_inner"), (K, "socket_bezel_outer"), (K, "socket_rear_rim")]),
    ("knee_barrel", "Trục gối ngang và vòng đệm", "gunmetal", "knee", [(K, "barrel"), (K, "washer_inner"), (K, "washer_outer")]),
    ("knee_link_bar", "Thanh ngang mảnh trên trục gối", "gunmetal", "knee", [(K, "link_bar")]),
    ("knee_drum_out", "Bích trống, phía ngoài", "gunmetal", "knee", [(K, "drum_outer")]),
    ("knee_drum_in", "Bích trống, phía trong", "gunmetal", "knee", [(K, "drum_inner")]),
    ("knee_post_frame", "Trụ đỡ giữa, khung hình thang", "gunmetal", "knee", [(S, "notch_frame"), (K, "post_frame")]),
    ("knee_barrel_gap", "Khe tối giữa trục và đầu trụ", "black", "knee", [(K, "barrel_shadow_gap")]),
    ("knee_post_insert", "Tấm sáng giữa trụ đỡ", "light", "knee", [(S, "notch_plate"), (K, "post_insert")]),
    ("knee_hub_out", "Cổ đen quanh đĩa, phía ngoài", "black", "knee", [(K, "hub_outer")]),
    ("knee_hub_in", "Cổ đen quanh đĩa, phía trong", "black", "knee", [(K, "hub_inner")]),
    ("knee_skirt", "Váy vân mịn trước gối (mang đỡ chụp gối và tấm chữ V)", "mesh", "knee", [(S, "knee_skirt"), (K, "v_liner"), (K, "cap_carrier")]),
    ("knee_cap_slot", "Hốc đen trên chụp gối", "black", "knee", [(K, "cap_slot")]),
    ("knee_cap_bracket", "Tai giữ chụp gối trong hốc", "gunmetal", "knee", [(K, "slot_bracket"), (K, "slot_lip")]),
    ("knee_cap_seat", "Khe tối dưới chụp gối", "black", "knee", [(K, "cap_seat_gap")]),
    ("ankle_core", "Lõi cổ chân vân mịn", "mesh", "foot", [(S, "ankle_core")]),
    ("ankle_fork", "Ngàm / thanh đứng trên lõi cổ chân", "gunmetal", "foot", [(S, "ankle_fork")]),
    ("ankle_rear_plate", "Tấm phẳng sau cổ chân", "gunmetal", "foot", [(S, "ankle_rear_plate")]),
    ("calf_strip", "Dải carbon sau bắp chân", "carbon", "shin", [(S, "calf_strip")]),
    ("foot_core", "Thân bàn chân vân mịn", "mesh", "foot", [(S, "foot_core")]),
    ("foot_strap", "Dải quai giữa mu và mũi", "mesh", "foot", [(S, "strap_band"), (S, "strap_chrome")]),
    ("foot_disc_out", "Đĩa nhỏ dưới cổ chân, phía ngoài", "gunmetal", "foot", [(S, "ankle_disc2", ("side2",)), (S, "ankle_disc2_center", ("side2",))]),
    ("foot_disc_in", "Đĩa nhỏ dưới cổ chân, phía trong", "gunmetal", "foot", [(S, "ankle_disc2", ("side2_far", "full_L")), (S, "ankle_disc2_center", ("full_L",))]),
    ("sole_outsole", "Đế dưới, gót cao", "black", "foot", [(S, "sole_outsole")]),
    ("sole_welt", "Viền đế trên", "black", "foot", [(S, "sole_welt"), (S, "sole_tick")]),
    ("toe_cap", "Chụp mũi trắng", "white", "foot", [(S, "toe_cap")]),
    ("instep_plate", "Tấm mu trắng", "white", "foot", [(S, "instep_plate")]),
    ("heel_shell", "Vỏ gót trắng", "white", "foot", [(S, "heel_shell")]),
    ("heel_liner", "Gờ lót trong mép trước gót", "gunmetal", "foot", [(S, "heel_liner")]),
    ("heel_tab", "Ô đen sau gót", "black", "foot", [(S, "heel_slot"), (S, "heel_slot_roller")]),
    ("shin_shell", "Vỏ ống chân trắng", "white", "shin", [(S, "shin_shell"), (S, "screw_low"), (S, "screw_high")]),
    ("ankle_disc_out", "Đĩa cổ chân, phía ngoài", "gunmetal", "foot", [(S, q, ("side2", "full_R") + B2) for q in ("ankle_disc", "ankle_disc_step2", "ankle_disc_face")]),
    ("ankle_disc_in", "Đĩa cổ chân, phía trong", "gunmetal", "foot", [(S, q, ("side2_far", "full_L")) for q in ("ankle_disc", "ankle_disc_step2", "ankle_disc_face")] + [(S, "ankle_disc_medial")]),
    ("knee_disc_out", "Đĩa khớp gối, phía ngoài", "gunmetal", "knee", [(K, "disc_outer"), (K, "disc_outer_core")]),
    ("knee_disc_in", "Đĩa khớp gối, phía trong", "gunmetal", "knee", [(K, "disc_inner"), (K, "disc_inner_core")]),
    ("hip_shell_u", "Vỏ hông chữ U (chụp trên và tấm chữ U)", "white", "thigh", [(T, "vo_hong_u")]),
    ("thigh_shell_outer", "Vỏ đùi ngoài, ôm vòng ra sau", "white", "thigh", [(T, "vo_dui_ngoai")]),
    ("thigh_shell_inner", "Vỏ đùi trong dưới", "white", "thigh", [(T, "vo_trong_duoi")]),
    ("thigh_gold", "Mảnh vàng mép trong–trước đùi", "gold", "thigh", [(T, "manh_vang")]),
    ("thigh_slot", "Hốc khe đen trên tấm chữ U", "black", "thigh", [(T, "khe_den_hoc")]),
    ("thigh_slot_insert", "Ruột khe, vân mịn", "mesh", "thigh", [(T, "khe_den_ruot")]),
    ("hip_well", "Hốc tròn quanh đĩa hông", "black", "thigh", [(T, "dia_hong_hoc", ("full_R", "close_R", "side2"))]),
    ("hip_disc", "Đĩa hông nhiều bậc", "gunmetal", "thigh", [(T, "dia_hong_vong"), (T, "dia_hong_long"), (T, "dia_hong_loi"), (T, "dia_hong_hoc", B2)]),
    ("knee_cap", "Chụp gối trắng", "white", "knee", [(K, "knee_cap")]),
]
NOTES = {
    "hip_strut": "Seen on the left leg only (full_L, close_L); on the right leg the concept draws another mechanism, ignored there.",
    "thigh_gold": "The right leg shows a grey band in the same place (127 px in full_R); painted gold because the left leg is clear and the design is mirrored.",
    "foot_disc_out": "Clear in side2; no ring visible in full_R.",
    "foot_strap": "The bright glint on the strap changes from view to view, so it is merged into the strap.",
    "heel_tab": "The bright band at its top (heel_slot_roller) reads as a reflection on glossy black and is merged.",
    "shin_shell": "Two dimples of about 1.5 mm (screw_low, screw_high) are listed in points.",
    "cup_rim": "Includes the bright crescent behind the disc in side2 (socket_rear_rim): the inner rear peak of the white shin shell projects 28 px further back, so the crescent is not that peak.",
    "knee_skirt": "v_liner_step_edge in lines is the visible step between the cap carrier (above) and the V plate (below).",
    "thigh_slot": "In side2 and in the back views the recess and its insert cannot be told apart; all of it is black there.",
}
# mechanics of the pelvis side and shadows: painted as ignore
UNSCORED = [(T, "chot_xoay", ("full_R", "close_R")), (T, "tay_don"), (T, "thanh_dung"), (T, "thanh_dung_duoi"), (T, "chop_hong"), (T, "chi_tiet_nho"), (T, "kep_sang"), (S, "sole_arch_void")]
KNEE_LINES = {"thigh_shell_lower_edge": "thigh_shell_outer", "thigh_shell_lower_edge_inner": "thigh_shell_inner", "thigh_gold_tip": "thigh_gold", "thigh_shell_edge_outer": "thigh_shell_outer",
              "shin_shell_top_edge": "shin_shell", "calf_shell_top_edge": "shin_shell", "far_shin_top_seam": "shin_shell", "cap_seat_lip_highlight": "knee_cap_seat", "v_liner_step_edge": "knee_skirt"}
GROOVES = {"groove_front", "groove_bot", "groove_rear", "groove_low", "shin_groove", "shin_seam_rear", "instep_U_groove", "toe_seam", "seam", "notch_side_line_lateral", "notch_side_line_medial"}


def kind(n):
    return "groove" if n in GROOVES else "ring" if "ring" in n or n.startswith(("disc_r", "d2_r")) else "crease" if "crease" in n or "bevel" in n else "edge"


def load_maps():
    M = {}
    for k in (T, K, S):
        d = json.loads((LS / f"map-{k}.json").read_text(encoding="utf-8"))
        s = -0.5 if k == K else 0.0
        P = {}
        for p in d["parts"]:
            q = dict(views={}, lines={}, names={})
            for v, pts in p["views"].items():
                q["views"].setdefault(v.split("#")[0], []).append(np.round(np.array(pts, float) + s, 2))
            if k != K:
                q["lines"] = {v: [np.array(l, float) for l in L] for v, L in (p.get("lines") or {}).items()}
                q["names"] = p.get("line_names") or {}
            P[p["id"]] = q
        M[k] = P
        if k == K:
            M["knee_lines"] = {v: [(n, np.round(np.array(l, float) + s, 2)) for n, l in zip(d["line_names"][v], L)] for v, L in d["lines"].items()}
        if k == S:
            x = next(p for p in d["parts"] if p["id"] == "toe_cap")["views_extra"]["back_R_b"]
            P["toe_cap"]["views"]["back_R"].append(np.array(x, float))
        if k == T:
            M["affine"] = {a: np.array(v["matrix"]) for a, v in d["meta"]["close_to_full_affine"].items()}
    return M


def mask_of(polys, shape=(1472, 1104)):
    m = np.zeros(shape, bool)
    for p in polys:
        r, c = fillpoly(p[:, 1], p[:, 0], shape)
        m[r, c] = True
    return m


def main():
    M = load_maps()
    parts = []
    for i, (pid, name, cls, zone, src) in enumerate(DEF, 1):
        P = dict(index=i, id=pid, name_vi=name, colour=cls, zone=zone, order=i, merged_from=[], views={}, lines={})
        for mk, mid, *only in src:
            q = M[mk][mid]
            P["merged_from"].append(f"map-{mk}:{mid}" + (f" ({', '.join(only[0])})" if only else ""))
            for v, L in q["views"].items():
                if not only or v in only[0]:
                    P["views"].setdefault(v, []).extend(L)
            for v, L in q["lines"].items():
                if not only or v in only[0]:
                    P["lines"].setdefault(v, []).extend(dict(name=n, kind=kind(n), pts=l) for n, l in zip(q["names"][v], L))
        if pid == "shin_shell":
            P["points"] = {s: {v: np.round(L[0].mean(0), 1) for v, L in M[S][s]["views"].items()} for s in ("screw_low", "screw_high")}
        if pid == "ankle_rear_plate":     # two ribs beside the plate, lines only
            for v, L in M[S]["ankle_rails"]["lines"].items():
                P["lines"].setdefault(v, []).extend(dict(name=n, kind="edge", pts=l) for n, l in zip(M[S]["ankle_rails"]["names"][v], L))
        if pid in NOTES:
            P["note"] = NOTES[pid]
        parts.append(P)
    byid = {p["id"]: p for p in parts}
    for v, L in M["knee_lines"].items():
        for n, l in L:
            pid = KNEE_LINES.get(n) or ("knee_cap" if n.startswith("knee_cap") else "knee_disc_out" if n.startswith("disc_outer") else "knee_disc_in")
            vv = "side2_far" if n.startswith("far_") else v
            byid[pid]["lines"].setdefault(vv, []).append(dict(name=n, kind=kind(n), pts=l))

    # silhouettes; the close-up borrows the full one through the per-leg affine of map-thigh.json
    sil = {v: np.array(Image.open(LS / f"mask-{v}.png")) for v in ("full", "side2", "back")}
    yy, xx = np.mgrid[0:1472, 0:1104]
    for sd in "RL":
        A = M["affine"][f"full_{sd}"]
        u, w = (np.rint(A[k, 0] * xx + A[k, 1] * yy + A[k, 2]).astype(int).clip(0, n - 1) for k, n in ((0, 1104), (1, 1472)))
        sil[f"close_{sd}"] = sil["full"][w, u]
    report = {}
    far = nd.binary_dilation(mask_of([q for p in parts for q in p["views"].get("side2_far", [])]), iterations=9)
    cls_of = np.array([0] + [CLASSES.index(p["colour"]) for p in parts])
    for v, (img, sd) in VIEWS.items():
        lab = np.zeros((1472, 1104), np.uint8)
        over = {}
        for p in parts:
            m = mask_of(p["views"].get(v, []))
            for j in np.unique(lab[m]):
                if j:
                    over[f"{parts[j - 1]['id']} < {p['id']}"] = int((lab[m] == j).sum())
            lab[m] = p["index"]
        uns = mask_of([q for mk, mid, *o in UNSCORED for q in (M[mk][mid]["views"].get(v, []) if not o or v in o[0] else [])])
        lab[uns & (lab == 0)] = 255
        lab[mask_of(M[S]["sole_arch_void"]["views"].get(v, []))] = 255          # shadow under the arch: nothing can be read there
        close = v.startswith("close")
        s = sil[v if close else img]
        leg = (lab > 0) & (lab < 255)
        out = leg & (s == 0) & (not close)
        lab[out] = 0
        gap = (s > 0) & (lab == 0)
        core = nd.binary_opening(gap, np.ones((3, 3)), iterations=2)            # real foreign areas, wider than about 5 px
        core = nd.binary_dilation(core, iterations=2) & gap
        thin = gap & ~core
        d_leg, idx = nd.distance_transform_edt(~((lab > 0) & (lab < 255)), return_indices=True)
        d_bg = nd.distance_transform_edt(s > 0)
        near = lab[tuple(idx)]
        fill = thin & (d_leg <= 4) & ((d_bg > 4) if close else True)
        lab[fill] = near[fill]
        rest, n = nd.label(gap & (lab == 0), np.ones((3, 3)))                   # small holes inside the leg that no map covers: nearest part
        for j, sl in enumerate(nd.find_objects(rest), 1):
            sl = tuple(slice(max(0, a.start - 1), a.stop + 1) for a in sl)
            m = rest[sl] == j
            ring = nd.binary_dilation(m, np.ones((3, 3))) & ~m
            q = lab[sl]
            if m.sum() < 500 and ((q[ring] > 0) & (q[ring] < 255)).mean() > 0.7:
                q[m] = near[sl][m]
                fill[sl] |= m
        lab[gap & (lab == 0) & ~(thin & close)] = 255
        if v == "side2":        # the far leg stands behind the near one: a near part drawn over it is an error, not unknown
            lab[(lab == 255) & far] = 0
        isl, n = nd.label(lab == 0)                                             # small islands of background between hand, pelvis and leg
        sz = np.bincount(isl.ravel())
        for j in np.nonzero(sz < 400)[0]:
            if j:
                m = isl == j
                ring = nd.binary_dilation(m, iterations=1) & ~m
                if (lab[ring] == 255).mean() > 0.4:
                    lab[m] = 255
        img_c = Image.fromarray(np.where(lab == 255, 255, cls_of[np.minimum(lab, len(parts))]).astype(np.uint8), "P")
        pal = np.zeros((256, 3), np.uint8); pal[:8] = PAL; pal[255] = (150, 30, 90)
        img_c.putpalette(pal.tobytes()); img_c.save(HERE / f"class-{v}.png", optimize=True)
        Image.fromarray(lab).save(HERE / f"part-{v}.png", optimize=True)
        g = (lab > 0) & (lab < 255)
        ys, xs = np.nonzero(g)
        report[v] = dict(image=f"docs/vipla/armors/Tusker/concept/vipla_space_s7002_v07_e8001{'' if img == 'e8001' else '_' + img}.png", camera=img, leg=sd,
                         bbox=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1], leg_px=int(g.sum()), ignore_px=int((lab == 255).sum()),
                         polygon_px_outside_silhouette=int(out.sum()), gap_px_filled=int(fill.sum()))
        print(v, report[v], "\n   overlaps:", {k: n for k, n in sorted(over.items(), key=lambda t: -t[1]) if n > 15})
    for v in ("close_R", "close_L"):
        report[v]["full_from_close"] = M["affine"][f"full_{v[-1]}"].tolist()

    def js(o):
        if isinstance(o, np.ndarray):
            return o.tolist()
        raise TypeError(type(o))
    doc = dict(about="Merged part list of the concept leg. Painter's order = index (1 is lowest). Polygons are visible regions in pixels, integer = pixel centre. Suffix _out/_in = outer/inner side of the leg.",
               classes={c: i for i, c in enumerate(CLASSES) if i}, ignore=255, zones=["thigh", "knee", "shin", "foot"], views=report,
               line_kinds="groove = engraved line to model; ring = step edge of a disc; crease = soft bevel; edge = border traced again or a highlight, for reference",
               unscored=["map-%s:%s%s" % (a, b, f" ({', '.join(o[0])})" if o else "") for a, b, *o in UNSCORED],
               decisions=["knee_skirt, ankle_core, foot_core, strap and slot insert show the fine bead texture: class mesh. Thigh panels and the calf strip show coarse twill: class carbon.",
                          "In side2 the far leg counts as background for the near leg; hand, forearm, blade, pelvis and buttock shells are ignore in every view.",
                          "The outline of full, side2 and back is taken from mask-*.png; the outline of the close-up from the polygons."],
               parts=parts)
    txt = json.dumps(doc, ensure_ascii=False, default=js, separators=(",", ":")).replace('{"index"', '\n{"index"')
    (HERE / "parts-ref.json").write_text(txt, encoding="utf-8")
    print(len(parts), "parts;", {z: sum(p["zone"] == z for p in parts) for z in ("thigh", "knee", "shin", "foot")})


if __name__ == "__main__":
    main()
