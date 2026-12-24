from sheets import *
from kit import CAM, ROOT
from collections import OrderedDict
MIR = PH.MIR; I4 = np.eye(4)
def cmp_job(hi):
    PH.HI = hi; x0, y0, x1, y1 = PH.CROP["back"]; c = CAM["views"]["back"]; sc = 1.8
    return dict(width=1104, height=1472, K=c["K"], Rt=np.c_[c["R"], c["t"]].tolist(), crop=PH.CROP["back"], scale=sc, hide=["stand_tube"], place=PH.place(Z0, Z0, (I4, MIR @ MIR), I4), hi=hi)
def compare(ks):
    if "old" in ks: PH.shoot(cmp_job(OLDHI), "s_old", s)
    if "new" in ks: PH.shoot(cmp_job(HI), "s_new", s)
    b, c_ = (Image.open(S / f"render/s_{k}.png").convert("RGB") for k in ("old", "new")); a = Image.open(ROOT / CAM["views"]["back"]["image"]).convert("RGB").crop(PH.CROP["back"]).resize(b.size, Image.LANCZOS)
    G, T, C = 16, 116, 84; w, h = b.size; o = Image.new("RGB", (3 * w + 4 * G, T + h + C + G), BGc); d = ImageDraw.Draw(o); d.text((G + 20, 24), "So với concept, nhìn từ phía sau, cùng một máy ảnh", font=PIC.font(54), fill=FG)
    for i, (q, t) in enumerate(((a, "Concept"), (b, "Mẫu hiện tại"), (c_, "Đề xuất"))):
        x = G + i * (w + G); o.paste(q, (x, T)); d.rectangle([x, T + h, x + w - 1, T + h + C - 1], fill=(44, 49, 56)); d.text((x + w / 2, T + h + C / 2), t, font=PIC.font(38), fill=FG, anchor="mm")
    o.save(S / "compare-back.png", optimize=True); print(o.size)
R3 = F[:3, :3]; mv = lambda v: (lambda M: (M.__setitem__((slice(0, 3), 3), v), M.tolist())[1])(np.eye(4))
def ex_thigh():
    d = R3 @ np.array([.12706, -.99189, 0]); x = R3 @ np.array([1., 0, 0]); z = np.array([0, 0, 1.])
    P = {n: [] for n in PH.BODY}; P["abdomen"] = []
    for n, v in dict(thigh_bone=0 * x, knee_servo=0 * x, thigh_carbon_rear=0 * x + 0, arch_side_out=30 * x, thigh_shell_outer=30 * x, thigh_shell_inner=-16 * x + 14 * d, arch_side_in=-16 * x + 14 * d, thigh_spear=78 * d + 24 * x).items(): P[n] = [mv(v)]
    return P, [("thigh_spear", "Mũi kim loại (mới), ba chốt xẻ"), ("thigh_shell_outer", "Vỏ trắng ngoài: thêm ô lõm và lỗ chốt"), ("thigh_shell_inner", "Vỏ trắng trong: thêm ô lõm và lỗ chốt"), ("thigh_carbon_rear", "Carbon đùi sau: giữ nguyên"), ("thigh_bone", "Khung đùi: giữ nguyên")]
def ex_hip():
    P = {n: [] for n in PH.BODY}; P["abdomen"] = []; y = np.array([0, -1., 0])
    for n, v in dict(pelvis_frame=0 * y, belt_liner=0 * y, belt_white=0 * y, belt_gold=0 * y, waist_servo=0 * y, rear_plate=34 * y, stand_plug=72 * y).items():
        P[n] = [mv(v)] + ([(MIR @ np.array(mv(v))).tolist()] if n.startswith("belt") else [])
    return P, [("stand_plug", "Nắp hình thang (thay nắp vuông)"), ("rear_plate", "Tấm lưng hông: thêm ô lõm hình thang"), ("pelvis_frame", "Khung hông và ổ cắm chân đế: giữ nguyên")]
def exploded(ks):
    W, H = 1750, 1500; L = [("ex_thigh", ex_thigh, 206, 12), ("ex_hip", ex_hip, 222, 16)]; G, T, C = 16, 120, 330; o = Image.new("RGB", (2 * W + 3 * G, T + H + C + G), BGc); d = ImageDraw.Draw(o)
    d.text((G + 20, 24), "Tách rời: mảnh mới và các mảnh bên cạnh", font=PIC.font(56), fill=FG)
    for i, (k, fn, az, el) in enumerate(L):
        P, names = fn(); jb = job(az, el, (W, H), P, (), 130); cam_ = {q: jb[q] for q in ("K", "Rt", "width", "height") if q in jb}
        if k in ks: PH.shoot(jb, "s_" + k, s)
        im = Image.open(S / f"render/s_{k}.png").convert("RGB"); q = ImageDraw.Draw(im); px = {n: np.array([PIC.to_px(jb, p) for p in verts(n) @ np.array(P[n][0])[:3, :3].T + np.array(P[n][0])[:3, 3]]) for n, _ in names}
        for j, (n, t) in enumerate(names):
            u = np.array({"L": (-1, 0), "R": (1, 0), "T": (0, -1), "B": (0, 1)}[MARK[n]], float); b = px[n][(px[n] @ u).argmax()]; a = b + u * (74 if n == 'stand_plug' else 96)
            if n == 'pelvis_frame': b, a = np.array([902., 1003.]), np.array([1057., 1127.])      # by hand: corner of the stand socket
            q.line([tuple(a), tuple(b)], fill=(255, 196, 84), width=4)
            q.ellipse([a[0] - 34, a[1] - 34, a[0] + 34, a[1] + 34], fill=(255, 196, 84)); q.text(tuple(a), str(j + 1), font=PIC.font(44), fill=(30, 33, 38), anchor="mm")
        x = G + i * (W + G); o.paste(im, (x, T)); d.rectangle([x, T + H, x + W - 1, T + H + C - 1], fill=(44, 49, 56))
        for j, (n, t) in enumerate(names): yy = T + H + 36 + j * 58; d.ellipse([x + 30, yy - 22, x + 74, yy + 22], fill=(255, 196, 84)); d.text((x + 52, yy), str(j + 1), font=PIC.font(30), fill=(30, 33, 38), anchor="mm"); d.text((x + 92, yy), t, font=PIC.font(36), fill=FG, anchor="lm")
    o.save(S / "exploded.png", optimize=True); print(o.size)
MARK = dict(thigh_spear='L', thigh_shell_outer='L', thigh_shell_inner='R', thigh_carbon_rear='R', thigh_bone='T', stand_plug='L', rear_plate='L', pelvis_frame='R')
if __name__ == "__main__":
    a = sys.argv[1:]
    if "compare" in a: compare(a)
    if "exploded" in a: exploded(a)
