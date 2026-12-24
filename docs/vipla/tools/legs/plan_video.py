"""Dòng thời gian video lắp ráp chân: cảnh, bước, khung hình, chú thích. Nguồn duy nhất cho Blender (build_blend.py) và kịch bản của content-creator.

    "$VIPLA_PY" docs/vipla/tools/legs/plan_video.py      → docs/vipla/armors/Tusker/legs4/video/timeline.json"""
import json

import parts as P

FPS = 30
S = json.loads((P.OUT / "assembly-path.json").read_text(encoding="utf-8"))["steps"]
# (cảnh, tên, tiếng Anh, [(bước gốc, chú thích Việt, chú thích Anh, số khung)])
N, V, B = 26, 16, 54
SCENES = [
    ("S03", "Khung ống chân: servo và thanh đẩy", "Shin frame: servos and push rods", [
        (17, "Servo cổ chân dưới vào xương ống chân", "Lower ankle servo into the shin bone", N), (18, "Vít tai servo", "Servo ear screw", V), (19, "Servo cổ chân trên", "Upper ankle servo", N),
        (20, "Bấm thanh đẩy dưới vào bi của tay quay", "Lower rod snaps onto its horn", N), (22, "Lồng cụm tay quay dưới, xoay về đúng góc", "Lower horn slides on, then turns back", B), (23, "Vít tay quay dưới", "Lower horn screw", V),
        (21, "Bấm thanh đẩy trên vào tay quay", "Upper rod snaps onto its horn", N), (25, "Kẹp giữa, tay quay và thanh trên vào cùng lúc", "Yoke, upper horn and rod go on together", 34), (26, "Vít tay quay trên", "Upper horn screw", V),
        (27, "Hai vít kẹp phía ngoài", "Yoke screws, outer side", V), (28, "Hai vít kẹp phía trong", "Yoke screws, inner side", V), (29, "Kẹp trên", "Top clamp", N), (30, "Vít kẹp ngoài", "Clamp screw, outer", V), (31, "Vít kẹp trong", "Clamp screw, inner", V)]),
    ("S04", "Luồn khung vào vỏ ống chân", "Frame into the one-piece shin shell", [
        (32, "Dải carbon vào vỏ ống chân từ phía trên", "Calf strip into the empty shell", B), (33, "Vòng đen cổ chân vào từ phía dưới", "Ankle collar from below, tilting", B), (34, "Cả khung luồn vào vỏ liền một mảnh từ phía trên", "The whole frame threads into the shell", 150),
        (35, "Vít chìm 1", "Set screw 1", V), (36, "Vít chìm 2", "Set screw 2", V), (37, "Vít chìm 3", "Set screw 3", V), (38, "Vít chìm 4", "Set screw 4", V), (39, "Lót miệng ống chân, nửa ngoài", "Outer cup", N), (40, "Lót miệng ống chân, nửa trong", "Inner cup", N),
        (41, "Vít lót ngoài", "Cup screw, outer", V), (42, "Vít lót trong", "Cup screw, inner", V), (43, "Cột sau gối", "Centre post", N), (44, "Lõi cột", "Post inlay", N)]),
    ("S05", "Khối gối hai trục", "Two-axis knee block", [
        (45, "Đế trống lên khối gối", "Barrel carrier", N), (46, "Trống sau gối", "Barrel", 20), (47, "Thanh ngang", "Link bar", 20), (48, "Ống tròn sau, phía ngoài", "Outer rear sleeve", 20),
        (49, "Khối gối trượt nghiêng vào càng ống chân", "Knee block slides into the shin fork", 40), (50, "Trục gối dưới", "Lower knee pin", N), (51, "Viền đen quanh gối", "Knee skirt", N)]),
    ("S06", "Cổ chân: gập và nghiêng", "Ankle: pitch and roll", [
        (52, "Trụ bàn chân vào chữ thập cổ chân", "Riser onto the ankle cross", N), (53, "Trục nghiêng", "Roll pin", V), (54, "Trụ che cổ chân", "Ankle column", N), (55, "Cụm cổ chân đi lên từ phía dưới", "Ankle unit comes up from below", 44), (56, "Hai thanh đẩy lách sang bên", "Both rods move aside", 24),
        (58, "Bấm chén bi thanh trên", "Upper rod snaps onto its ball", 24), (60, "Bấm chén bi thanh dưới", "Lower rod snaps onto its ball", 24), (61, "Nâng cụm về đúng chỗ, tay quay xoay về", "Unit lifts into place, cranks turn back", 30), (62, "Trục gập", "Pitch pin", N),
        (63, "Moay-ơ ngoài", "Outer hub", V), (64, "Vít moay-ơ ngoài", "Outer hub screw", V), (65, "Đĩa cổ chân ngoài", "Outer ankle disc", N), (66, "Moay-ơ trong", "Inner hub", V), (67, "Vít moay-ơ trong", "Inner hub screw", V), (68, "Đĩa cổ chân trong", "Inner ankle disc", N)]),
    ("S07", "Bàn chân", "The foot", [
        (69, "Khung bàn chân vào lõi", "Foot base into the core", N), (70, "Đĩa nhỏ ngoài", "Small disc, outer", V), (71, "Đĩa nhỏ trong", "Small disc, inner", V), (72, "Dải đen", "Strap", 20), (73, "Mũi giày", "Toe cap", N), (74, "Mu bàn chân", "Instep plate", N), (75, "Gót", "Heel", N), (76, "Nẹp gót", "Heel tab", V),
        (77, "Viền đế", "Welt", 20), (78, "Đế", "Sole", 20), (79, "Cả bàn chân lên khớp cổ chân", "The finished foot goes on", 36), (80, "Ba vít đế", "Three sole screws", N)]),
    ("S08", "Đùi: khung, servo gối, lớp đen, giáp trong", "Thigh: frame, knee servo, under-layer, inner armour", [
        (0, "Servo gối vào xương đùi", "Knee servo into the thigh bone", N), (1, "Bốn vít tai servo", "Four ear screws", N), (2, "Tay quay servo gối", "Knee servo horn", N), (3, "Thanh kéo gối", "Knee link", N), (4, "Vít thanh kéo", "Link screw", V), (5, "Lớp lót đen", "Black under-layer", N),
        (6, "Tấm trượt trước đùi", "Sliding front plate", N), (7, "Ray trượt 1", "Slide rod 1", 20), (8, "Ray trượt 2", "Slide rod 2", 20), (9, "Nẹp khe carbon", "Joint strip", 20), (10, "Mảng carbon sau", "Rear carbon", N), (11, "Hạ tấm trượt 12 mm", "Front plate slides down 12 mm", 16),
        (12, "Mảng carbon trước", "Front carbon", 34), (13, "Tấm trượt về chỗ", "Front plate back up", 16), (14, "Thanh chống hông", "Hip strut", N), (15, "Vỏ trong", "Inner shell", N), (16, "Tấm vàng", "Gold panel", N)]),
    ("S09", "Ghép cẳng chân vào đùi", "Lower leg meets the thigh", [
        (81, "Cẳng chân vào đùi", "Lower leg into the thigh", 60), (82, "Trục gối trên", "Upper knee pin", N), (83, "Chốt thanh kéo", "Link dowel", 20), (84, "Dây kéo tấm trượt", "Pull wire of the front plate", 40), (85, "Gập gối 90°, lồng vòng chặn dây", "Knee at 90 degrees: wire collar", 110)]),
    ("S10", "Giáp ngoài và các đĩa khớp", "Outer armour and joint discs", [
        (86, "Vỏ đùi ngoài", "Outer thigh shell", 40), (87, "Moay-ơ gối ngoài", "Outer knee hub", V), (88, "Moay-ơ gối trong", "Inner knee hub", V), (89, "Vành giữ đĩa ngoài", "Outer disc carrier", 20), (90, "Vành giữ đĩa trong", "Inner disc carrier", 20), (91, "Vít vành ngoài", "Carrier screws, outer", V), (92, "Đĩa gối ngoài", "Outer knee disc", N),
        (93, "Vít vành trong", "Carrier screws, inner", V), (94, "Đĩa gối trong", "Inner knee disc", N), (95, "Chụp gối", "Knee cap", 34), (96, "Bốn vít hông", "Four hip screws", 20), (97, "Đĩa hông", "Hip disc", 30), (98, "Trám lỗ vít", "Screw holes filled", 10), (99, "", "", 6), (100, "", "", 6), (101, "", "", 6)]),
]
HOLD = 36                                                              # khung đứng yên cuối mỗi cảnh
FIXED = {"S01": ("Hai chân hoàn chỉnh", "Both legs, complete", 180), "S02": ("Tách lớp: giáp, lớp đen, khung, servo", "Layers: armour, under-layer, frame, servos", 270),
         "S11": ("Chuyển động", "Motion", 480), "S12": ("Kết", "Closing shot", 300)}


def main():
    f, out = 1, []

    def fixed(k):
        nonlocal f
        t, e, n = FIXED[k]
        out.append(dict(id=k, ten=t, en=e, start=f, end=f + n - 1, steps=[]))
        f += n
    fixed("S01")
    fixed("S02")
    used = set()
    for k, t, e, L in SCENES:
        a = f
        f += 18                                                        # vào cảnh: khung nền đứng yên
        st = []
        for i, vn, en, n in L:
            used.add(i)
            st.append(dict(step=i, vn=vn, en=en, start=f, end=f + n - 1, parts=S[i]["parts"], knee=S[i]["knee"], src=S[i]["step"]))
            f += n
        f += HOLD
        out.append(dict(id=k, ten=t, en=e, start=a, end=f - 1, steps=st))
    fixed("S11")
    fixed("S12")
    skip = [i for i in range(len(S)) if i not in used]
    d = dict(fps=FPS, frames=f - 1, seconds=round((f - 1) / FPS, 1), scenes=out, bo_qua={i: S[i]["step"] for i in skip})
    (P.OUT / "video/timeline.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print(d["frames"], "khung,", d["seconds"], "s; bước không diễn:", skip)
    for s in out:
        print(s["id"], s["ten"], s["start"], s["end"], round((s["end"] - s["start"] + 1) / FPS, 1), "s", len(s["steps"]), "bước")
    seen = {p for s in out for x in s["steps"] for p in x["parts"]}
    print("khối không có bước:", sorted(set(P.MAN) - seen))


if __name__ == "__main__":
    main()
