from pics import *
from PIL import Image, ImageDraw
from concurrent.futures import ThreadPoolExecutor as TP
PH = setup(); PIC = PH.PIC; Z0 = (0, 0, 0); OLDHI = S / "hi_old"; (S / "render").mkdir(exist_ok=True)
STUDIO = dict(floor=False, backdrop=(.030, .034, .040), ambient=.20)
FOOT = [n for n, b in BODY.items() if b in ("foot", "ankle_cross") or "ankle" in b or b.startswith("servo_ankle")]
HIPB = ("pelvis", "roll_horn", "roll_link", "yoke", "flange", "pitch_horn", "pitch_link")
PART = {**BODY, "thigh_spear": "thigh"}
def verts(n, hi=HI): return np.load(hi / f"{n}.npz")["v"][::23]
def job(az, el, size, place, hide=(), margin=60, fit=None, zoom=1.):
    """camera moved and scaled so that everything drawn stands inside the picture"""
    pts = [v for n, T in place.items() if T and n not in hide and n != "abdomen" for q in T for v in [verts(n) @ np.array(q)[:3, :3].T + np.array(q)[:3, 3]] if (HI / f"{n}.npz").exists()]
    P = np.concatenate(pts); c = PIC.look(az, el, (0, 0, 0), 2000, 9000, size); R = np.array(c["Rt"])[:3, :3]; q = P @ R.T; mid = R.T @ ((q.min(0) + q.max(0)) / 2)
    f = 9000
    for _ in range(3):
        c = PIC.look(az, el, mid, 2000, f, size); px = np.array([PIC.to_px(c, p) for p in P[::7]]); w = px.max(0) - px.min(0); f *= min((size[0] - 2 * margin) / w[0], (size[1] - 2 * margin) / w[1]); mid = mid + R.T @ np.array([*((px.max(0) + px.min(0)) / 2 - np.array(size) / 2) * [1, 1] * 2000 / c["K"][0][0], 0]) * 1.
    c = PIC.look(az, el, mid, 2000, f, size); px = np.array([PIC.to_px(c, p) for p in P[::7]]); print("range", px.min(0).round(), px.max(0).round(), size)
    return {**c, **STUDIO, "place": place, "hide": list(hide)}
def only(pl, keep, sides=2): return {n: (T[:sides] if keep(n) else []) for n, T in pl.items()}
s = int(os.environ.get("SMP", 64))
def jobs():
    A = PH.place(Z0, Z0); K = PH.place((0, 0, 90), (0, 0, 90)); H = ["stand_tube"]; one = lambda p, k: only(p, k, 1)
    W, T = 1000, 1960; h = 960
    leg_ = lambda n: PART.get(n) not in HIPB
    J = dict(all=lambda: job(180, 4, (W, T), A, H, 50), leg=lambda: job(184, 3, (W, T), one(A, lambda n: leg_(n) and n not in FOOT), H, 60),
             knee=lambda: job(203, 20, (W, h), one(K, lambda n: leg_(n) and n not in FOOT), H, 50),
             hip=lambda: job(180, 6, (W, h), only(A, lambda n: not leg_(n)), H, 50), hipoff=lambda: job(205, 12, (W, h), only(A, lambda n: not leg_(n)), H + ["stand_plug"], 50), stand=lambda: job(205, 12, (W, h), only(A, lambda n: not leg_(n)), ["stand_plug"], 50))
    return J
def shot(k): return PH.shoot(jobs()[k](), "s_" + k, s)
BGc, FG, DIM = (30, 33, 38), (238, 241, 244), (170, 178, 187)
def proposal(ks):
    if ks:
        with TP(2) as ex: list(ex.map(shot, ks))
    im = lambda k: Image.open(S / f"render/s_{k}.png").convert("RGB"); f = PIC.font; G, T, C = 16, 130, 92; W, H, h = 1000, 1960, 960
    o = Image.new("RGB", (4 * W + 5 * G, T + H + 0 + C + G), BGc); d = ImageDraw.Draw(o); d.text((G + 24, 26), "Hai mảnh giáp che đường ghép: sau đùi và lưng hông", font=f(62), fill=FG); d.text((o.width - G - 24, 52), "Mô hình trên máy, chưa in. Ảnh cận chỉ vẽ cụm liên quan.", font=f(38), fill=DIM, anchor="ra")
    x = lambda i: G + i * (W + G)
    def put(k, i, y, hh, t): q = im(k); o.paste(q.crop((0, 0, W, hh)), (x(i), y)); d.rectangle([x(i), y + hh, x(i) + W - 1, y + hh + C - 1], fill=(44, 49, 56)); d.text((x(i) + W / 2, y + hh + C / 2), t, font=f(38), fill=FG, anchor="mm")
    put("all", 0, T, H, "Cả thân dưới, nhìn từ phía sau"); put("leg", 1, T, H, "Đùi và bắp chân: hai mũi kim loại nối thành một nét")
    hh = (H + C - G) // 2 - C
    for k, i, r, t in (("hip", 2, 0, "Nắp hình thang ở lưng hông"), ("knee", 3, 0, "Gối gập 90 độ, nhìn từ phía sau"), ("hipoff", 2, 1, "Tháo nắp: ô lắp vẫn gọn"), ("stand", 3, 1, "Cắm ống chân đế vào đúng lỗ cũ")): put(k, i, T + r * (hh + C + G), hh, t)
    o.save(S / "proposal.png", optimize=True); print(o.size)
if __name__ == "__main__":
    prep(); proposal(sys.argv[1:] if sys.argv[1:] != ["none"] else [])
