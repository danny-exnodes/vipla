"""Sinh vỏ giáp tạo dáng cho một khung Vipla từ dữ liệu khung và một file kiểu dáng (style JSON).

    python make_shell.py --frame <frames/VPI> --style <style.json> --keepout <thư mục vùng cấm> --out <thư mục giáp>

Mỗi khâu có giáp: một khối vỏ (loft các mặt cắt siêu elip dọc trục khâu, thông số trong style), rỗng thành vỏ dày
`wall`, khoét theo bao của khâu (nới khe hở) và theo vùng cấm (keepout.py: mọi chỗ khâu khác quét qua ở mọi tư thế),
rồi chia thành mảnh theo mặt phẳng tách và theo dải màu. Mỗi mảnh gắn vào khung bằng chốt rời Ø3 × 9 in nằm: trên
mảnh là trụ đỡ có lỗ lục giác sâu 4,5 tại các lỗ D3.1x5 của khung cùng hướng lắp với mảnh. Lỗ mồi M2 (Ø1,8) dùng
chốt sợi nhựa Ø1,75 nếu style cho phép. Mảnh của các khâu khác nhau được khoét theo vùng quét của nhau.

Mọi số liệu trong báo cáo (shell_report.json) đo trên lưới thật. Không sửa file nào của khung."""
import argparse, collections, concurrent.futures as cf, hashlib, importlib.util, json, math, os, time
import numpy as np
import trimesh
import manifold3d as m3

GAP = 0.4            # khe giữa mặt khung và đầu trụ đỡ
SEAM = 0.1           # khe giữa hai mảnh ghép cạnh nhau
GAP_LONG = 2.9       # khi bao của khâu nhô quá mặt lỗ tới ~2,3 mm: trụ đỡ đứng xa hơn, dùng chốt dài 11
SKIN = 0.8           # da tối thiểu giữa đáy lỗ chốt và mặt ngoài vỏ
BOSS_R = 3.5         # trụ đỡ Ø7
PIN = {"D3.1x5": dict(d=3.0, hex_af=3.0, depth=4.0, length=8.5, name="Chốt Ø3 × 8,5"),
       "D3.1x5-long": dict(d=3.0, hex_af=3.0, depth=4.0, length=11.0, name="Chốt Ø3 × 11"),
       "seam": dict(d=3.0, hex_af=3.0, depth=3.5, length=6.5, name="Chốt nối Ø3 × 6,5"),
       "seam-s": dict(d=3.0, hex_af=3.0, depth=2.5, length=4.5, name="Chốt nối Ø3 × 4,5"),
       "seam-2": dict(d=2.0, hex_af=2.0, depth=2.5, length=4.5, name="Chốt nối Ø2 × 4,5"),
       "M2-pilot-D1.8x5": dict(d=1.75, hex_af=1.8, depth=4.0, length=8.5, name="Chốt sợi nhựa Ø1,75 × 8,5")}
GLUE = False         # style allow_glue: mảnh chưa có chốt vẫn giữ, đánh dấu cần keo (để đo trần và chờ duyệt)
HEX_LOCK = False     # style pins.frame_hole = "hex": lỗ trên khung là lục giác, một chốt đủ khoá xoay
DENSITY = 1.24       # PLA, g/cm3 (vỏ mỏng in gần như đặc); style "density" ghi đè (nhựa resin ~1,15)
DIRS = {"+X": (0, 1), "-X": (0, -1), "+Y": (1, 1), "-Y": (1, -1), "+Z": (2, 1), "-Z": (2, -1)}
BUDGET = [("Vai phải", ["shyoke_R"], 40), ("Vai trái", ["shyoke_L"], 40),
          ("Tay phải", ["uarm_R", "uarm2_R", "farm_R", "hand_R"], 60), ("Tay trái", ["uarm_L", "uarm2_L", "farm_L", "hand_L"], 60),
          ("Ngực, lưng, đầu", ["chest", "neck", "head"], 120),
          ("Chân phải", ["thigh_R", "shin_R", "ankle_R", "foot_R"], 45), ("Chân trái", ["thigh_L", "shin_L", "ankle_L", "foot_L"], 45),
          ("Hông", ["pelvis"], 150), ("Bụng (ngoài bảng ngân sách)", ["abdomen"], None)]


# ---------------------------------------------------------------- hình học cơ bản
def to_man(tm):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def to_tm(man):
    me = man.to_mesh()                                            # lưới của manifold đã dùng chung đỉnh: không gộp lại
    return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=False)


def xf(m, M):
    return m.transform([list(map(float, M[i, :4])) for i in range(3)])


def mirror_x(m):
    return m.mirror((1.0, 0.0, 0.0))


def grow(m, g):
    out = m
    for ax in range(3):
        for s in (-g, g):
            t = [0.0, 0.0, 0.0]; t[ax] = s
            out = out + m.translate(t)
    return out


def box(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return m3.Manifold.cube(tuple(hi - lo)).translate(tuple(lo))


def cyl(p0, p1, r, n=32):
    return to_man(trimesh.creation.cylinder(radius=r, segment=[p0, p1], sections=n))


def hex_prism(p0, p1, af):
    """Lăng trụ lục giác (khoảng cách hai cạnh đối = af) từ p0 tới p1."""
    return to_man(trimesh.creation.cylinder(radius=af / math.sqrt(3), segment=[p0, p1], sections=6))


def halfspace(center, normal):
    """Nửa không gian {x: (x - center) . normal >= 0} (khối lập phương lớn)."""
    n = np.asarray(normal, float); n /= np.linalg.norm(n)
    hs = m3.Manifold.cube((4000.0, 4000.0, 2000.0)).translate((-2000.0, -2000.0, 0.0))
    R = trimesh.geometry.align_vectors([0, 0, 1], n)
    R[:3, 3] = center
    return xf(hs, R)


def superellipse(a, b, n, k=72):
    t = np.linspace(0, 2 * np.pi, k, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    return np.c_[a * np.sign(c) * np.abs(c) ** (2 / n), b * np.sign(s) * np.abs(s) ** (2 / n)]


def loft(rings, ws, perm):
    """Khối kín từ các vòng 2D (cùng số điểm) đặt ở toạ độ trục ws. perm: (u, v, w) -> chỉ số trục x/y/z."""
    k = len(rings[0]); V, F = [], []
    for r, w in zip(rings, ws):
        for p in r:
            q = [0.0, 0.0, 0.0]; q[perm[0]] = p[0]; q[perm[1]] = p[1]; q[perm[2]] = w; V.append(q)
    for i in range(len(rings) - 1):
        for j in range(k):
            a, b = i * k + j, i * k + (j + 1) % k
            c, d = a + k, b + k
            F += [[a, b, d], [a, d, c]]
    c0 = len(V); V.append(list(np.mean(V[:k], 0))); c1 = len(V); V.append(list(np.mean(V[-k - 1:-1], 0)))
    last = (len(rings) - 1) * k
    for j in range(k):
        F.append([c0, (j + 1) % k, j]); F.append([c1, last + j, last + (j + 1) % k])
    tm = trimesh.Trimesh(np.array(V), np.array(F), process=True)
    if tm.volume < 0:
        tm.invert()
    return to_man(tm)


# ---------------------------------------------------------------- dữ liệu khung
def load_frame(frame):
    spec = importlib.util.spec_from_file_location("kin_check", os.path.join(frame, "kin_check.py"))
    kc = importlib.util.module_from_spec(spec); spec.loader.exec_module(kc)
    H = json.load(open(f"{frame}/hardpoints.json", encoding="utf-8"))
    env = {os.path.splitext(f)[0]: trimesh.load(f"{frame}/envelopes/{f}", force="mesh") for f in os.listdir(f"{frame}/envelopes")}
    poses = json.load(open(f"{frame}/poses.json", encoding="utf-8"))
    return kc.Rig(), H, env, poses


def side(link):
    return "R" if link.endswith("_R") else "L" if link.endswith("_L") else ""


def resolve_dir(d, link):
    """'out'/'in' theo bên của khâu; 'front'/'back'/'up'/'down' cố định."""
    s = side(link)
    if d == "out":
        return "+X" if s == "R" else "-X"
    if d == "in":
        return "-X" if s == "R" else "+X"
    return {"front": "+Y", "back": "-Y", "up": "+Z", "down": "-Z", "right": "+X", "left": "-X"}.get(d, d)


# ---------------------------------------------------------------- dựng khối vỏ của một khâu
def core_box(link, st, H, env):
    """Hộp lõi của khâu = hộp bao của bao khâu; style có thể ghi đè từng mặt ("box": {"y0": -20})."""
    eb = env[link].bounds
    lo, hi = eb[0].copy(), eb[1].copy()
    for k, v in st.get("box", {}).items():
        (lo if k[1] == "0" else hi)["xyz".index(k[0])] = v
    if not side(link):                                            # khâu giữa thân: đối xứng qua x = 0
        m = max(abs(lo[0]), abs(hi[0])); lo[0], hi[0] = -m, m
    return lo, hi


def outer_solid(link, st, lo, hi, inner=0.0):
    """Khối ngoài (inner=0) hoặc khối trong (inner = độ dày vỏ) theo style."""
    axis = "xyz".index(st.get("axis", "z")); u, v = [i for i in range(3) if i != axis]
    perm = (u, v, axis)
    so = st.get("standoff", [6.0, 6.0])
    c = (lo + hi) / 2
    a0, b0 = (hi[u] - lo[u]) / 2 + so[0], (hi[v] - lo[v]) / 2 + so[1]
    off = st.get("offset", [0.0, 0.0])                            # dịch tâm mặt cắt (vd. ngực nhô ra trước)
    ext = st.get("ext", [0.0, 0.0])
    w0, w1 = lo[axis] - ext[0], hi[axis] + ext[1]
    open_ = st.get("open", [True, True])
    rings, ws = [], []
    for t, sa, sb, *rest in st.get("stations", [[0, 1, 1], [1, 1, 1]]):
        n = rest[0] if rest else st.get("n", 3.0)
        a, b = a0 * sa, b0 * sb
        sgn = -1 if side(link) == "L" else 1                     # dịch ngang theo bên (hướng ra ngoài)
        r = superellipse(a, b, n)
        if inner:                                                 # offset vào trong đúng `inner` mm theo pháp tuyến 2D
            tg = np.roll(r, -1, 0) - np.roll(r, 1, 0)
            nr = np.c_[tg[:, 1], -tg[:, 0]]; nr /= np.linalg.norm(nr, axis=1)[:, None]
            if (nr * r).sum(1).mean() < 0:
                nr = -nr
            r = r - nr * inner
        r = r + [c[u] + off[0] * (sgn if u == 0 else 1), c[v] + off[1]]
        w = w0 + (w1 - w0) * t
        if inner and t == 0:
            w += -3.0 if open_[0] else inner                    # đầu hở: khối trong thò ra để mở đầu vỏ
        if inner and t == 1:
            w += 3.0 if open_[1] else -inner
        rings.append(r); ws.append(w)
    return loft(rings, ws, perm)


def erode(m, d, pitch=0.25):
    """Khối m co vào d mm (khoảng cách thật, trên lưới voxel), dựng lại mặt bằng marching cubes."""
    import scipy.ndimage as nd
    from skimage import measure
    M, lo, pitch = voxels(m, pitch)
    D = nd.distance_transform_edt(M) * pitch > d
    if not D.any():
        return m3.Manifold()
    v, f, _, _ = measure.marching_cubes(np.pad(D, 1).astype(np.float32), 0.5)
    v = (v - 1) * pitch + lo + pitch / 2
    tm = trimesh.Trimesh(v, f[:, ::-1], process=True)
    trimesh.smoothing.filter_taubin(tm, lamb=0.5, nu=-0.53, iterations=8)
    out = to_man(tm)
    return out if out.status() == m3.Error.NoError else m3.Manifold()


def dilate(m, d, pitch=0.3):
    """Khối m nở ra d mm (khoảng cách thật, mép tròn), dựng mặt bằng marching cubes."""
    import scipy.ndimage as nd
    from skimage import measure
    M, lo, pitch = voxels(m, pitch)
    k = int(math.ceil(d / pitch)) + 2
    M = np.pad(M, k); lo = lo - k * pitch
    D = nd.distance_transform_edt(~M) * pitch <= d
    v, f, _, _ = measure.marching_cubes(np.pad(D, 1).astype(np.float32), 0.5)
    v = (v - 1) * pitch + lo + pitch / 2
    tm = trimesh.Trimesh(v, f[:, ::-1], process=True)
    trimesh.smoothing.filter_taubin(tm, lamb=0.5, nu=-0.53, iterations=8)
    out = to_man(tm)
    return out if out.status() == m3.Error.NoError else m3.Manifold()


CONCEPT = None       # khối concept cả thân (setup nạp), cho cover_bulge


def cover_bulge(outer, env, wall, gap):
    """Phần bao khâu (khung) không nằm gọn dưới vỏ dày `wall` + khe `gap` của concept cả thân (lộ ra ngoài hoặc sát mặt):
    trả về khối nở bọc nó (dày wall + gap), để vỏ phồng lên che khung thay vì để lộ (mục tiêu che phủ khung, 2026-12-21).
    Phần khung nằm dưới đoạn concept của khâu khác thì giáp khâu đó che ở tư thế đứng: không phồng."""
    b = np.array(env.bounding_box()); pad = wall + gap + 6.0
    local = (CONCEPT if CONCEPT is not None else outer) ^ box(b[:3] - pad, b[3:] + pad)
    room = erode(local, wall + gap, pitch=0.3)
    out_part = env - room
    out_part = m3.Manifold.batch_boolean([c for c in out_part.decompose() if c.volume() > 2.0] or [m3.Manifold()], m3.OpType.Add)
    if out_part.is_empty() or out_part.volume() < 2.0:
        return m3.Manifold(), 0.0
    bulge = dilate(out_part, wall + gap + 0.15)
    return bulge, out_part.volume()


def build_link(link, st, H, env_m, envtm, keep, usable, pins_out, base_dir="."):
    lo, hi = core_box(link, st, H, envtm)
    wall = st.get("wall", 1.6)
    if st.get("outer_mesh"):                                      # mặt ngoài lấy từ khối concept đã nắn lên khung
        path = os.path.join(base_dir, st["outer_mesh"].format(link=link))
        if os.path.exists(path):
            outer = to_man(trimesh.load(path, force="mesh"))
        elif st.get("cover_frame"):                               # khâu không có đoạn concept (vd. cổ chân): vỏ chỉ là phần bọc
            outer = m3.Manifold()
        else:
            return [], (lo, hi)
        if st.get("cover_frame"):                                 # vỏ phồng lên bọc chỗ khung lộ ra ngoài concept
            bulge, vout = cover_bulge(outer, env_m[link], wall, st.get("gap", 0.6))
            if vout > 0:
                outer = outer + bulge
            if outer.is_empty() or outer.volume() < 1:
                return [], (lo, hi)
                print(f"   {link}: bọc khung lộ {vout:.0f} mm³ → vỏ phồng thêm {(outer.volume()):.0f} mm³ tổng", flush=True)
        inner = erode(outer, wall)
        outer_b = erode(outer, 0.25)
    else:
        outer = outer_solid(link, st, lo, hi)
        inner = outer_solid(link, st, lo, hi, wall)
        outer_b = outer_solid(link, st, lo, hi, 0.25)             # giới hạn trụ đỡ: thấp hơn mặt ngoài 0,25 mm, không lồi lên vỏ
    shell = outer - inner
    if "clip" in st:                                              # vd. {"z0": 0.3}: không thò xuống dưới sàn
        big = np.array([[-1e3] * 3, [1e3] * 3])
        for k, v in st["clip"].items():
            big[0 if k[1] == "0" else 1]["xyz".index(k[0])] = v
        shell = shell ^ box(*big)
    clear = grow(env_m[link], st.get("gap", 0.6))
    shell = shell - clear - keep
    pulls, thin_total = {}, {}
    c = (lo + hi) / 2
    pieces = []
    split = st.get("split", "y")
    if split in ("x", "y"):
        ax = "xyz".index(split); lo_b, hi_b = np.full(3, -1e3), np.full(3, 1e3)
        plane = c[ax] if split == "y" or side(link) else 0.0
        a_hi, a_lo = lo_b.copy(), hi_b.copy(); a_hi[ax] = plane + SEAM / 2; a_lo[ax] = plane - SEAM / 2
        sides = [("+" + split.upper(), box(a_hi, hi_b)), ("-" + split.upper(), box(lo_b, a_lo))]
    elif split == "quad":                                         # 4 mảnh: trước, sau, phải, trái (mặt phẳng chéo)
        cc = c.copy()
        if not side(link):
            cc[0] = 0.0
        so = st.get("standoff", [6.0, 6.0])
        r = ((hi[1] - lo[1]) / 2 + so[1]) / ((hi[0] - lo[0]) / 2 + so[0])
        d1, d2 = np.array([-r, 1.0, 0.0]), np.array([r, 1.0, 0.0])   # pháp tuyến hai mặt phẳng chéo
        hs = lambda n: halfspace(cc + n / np.linalg.norm(n) * SEAM / 2, n)
        sides = [("+Y", hs(d1) ^ hs(d2)), ("-Y", hs(-d1) ^ hs(-d2)), ("+X", hs(-d1) ^ hs(d2)), ("-X", hs(d1) ^ hs(-d2))]
    else:
        sides = [(resolve_dir(split, link), None)]
    drop = [resolve_dir(d, link) for d in st.get("drop", [])]
    regions = {}
    for d, region in sides:
        part = shell if region is None else shell ^ region
        regions[d] = region
        if d in drop or part.volume() < 1:
            continue
        pulls[d] = pull_clear(clear, d)
        part, thin = remesh_open(part - pulls[d])
        part = part - keep - clear                                  # dựng lại mặt có thể lấn ra ~0,05 mm: cắt lại cho đúng
        if region is not None:
            part = part ^ region                                     # mặt tách phẳng, khe 0,1 mm giữa hai mảnh
        thin_total[d] = thin
        # dải màu: cắt theo toạ độ trục; phần còn lại giữ màu chính
        bands = st.get("bands", [])
        rest = part
        chunks = []
        for bd in bands:
            axb = "xyz".index(bd.get("axis", st.get("axis", "z")))
            l2, h2 = np.full(3, -1e3), np.full(3, 1e3); l2[axb], h2[axb] = bd["range"]
            sl = box(l2, h2)
            chunks.append((bd.get("name", "dải"), bd["color"], rest ^ sl, bd["range"], axb)); rest = rest - sl
        chunks.insert(0, ("", st.get("color", "T"), rest, None, None))
        for nm, col, solid, rng, axb in chunks:
            if solid.volume() < 1:
                continue
            pieces.append(dict(link=link, dir=d, name=nm, color=col, solid=solid, range=rng, axb=axb, region=regions.get(d),
                               cut=keep + clear,
                               thin_removed_mm3=round(thin_total.get(d, 0.0), 1)))
    # chốt: mỗi mảnh nhận các lỗ cùng hướng lắp nằm trong vùng của mảnh
    out = []
    for pc in pieces:
        ax, sg = DIRS[pc["dir"]]
        holes = []
        for h in H:
            if h["link"] != link or h["id"] not in usable:
                continue
            n = np.array(h["normal"], float)
            if int(np.argmax(np.abs(n))) != ax or np.sign(n[ax]) != sg:
                continue
            if h["hole"] not in st.get("pin_types", ["D3.1x5"]):
                continue
            p = np.array(h["pos"], float)
            if pc["range"] is not None and not (pc["range"][0] <= p[pc["axb"]] <= pc["range"][1]):
                continue
            if pc["range"] is None and any(b["range"][0] <= p["xyz".index(b.get("axis", st.get("axis", "z")))] <= b["range"][1] for b in st.get("bands", [])):
                continue
            holes.append((h, p, n))
        solid, used, lost = pc["solid"], [], []
        for h, p, n in holes:
            pin = PIN[h["hole"]]
            for br, g in ((BOSS_R, GAP), (2.6, GAP), (BOSS_R, GAP_LONG), (2.6, GAP_LONG)):   # trụ Ø7; chỗ chật Ø5,2
                res_ = try_boss(h, p, n, pin, br, pc, outer, clear, keep, pulls, g, outer_b)
                if res_[0] is not None:
                    break
            boss, sock, why = res_
            if boss is None:
                lost.append(dict(id=h["id"], why=why))
                continue
            solid = (solid + boss) - sock
            kind = h["hole"] + ("-long" if g > GAP and h["hole"] == "D3.1x5" else "")
            used.append(dict(id=h["id"], pos=p.tolist(), normal=n.tolist(), hole=h["hole"], boss_d=2 * br, pin=kind))
            pc.setdefault("zones", []).append((cyl(p + n * 0.2, p + n * (g + pin["depth"] + SKIN + 0.5), br + 0.6), sock))
            pins_out[kind] += 1
        pc.update(solid=solid, pins=used, lost=lost)
        out.append(pc)
    if st.get("seam_pins") and len(out) == 2:
        clam = bool(st.get("clamshell"))
        for r_, dep, d_ in ((3.5, 3.5, 3.0), (2.8, 2.5, 3.0), (2.2, 2.5, 2.0)):   # chốt nối Ø3 rồi Ø2 khi chật
            for q in out:
                q["lost"] = [x for x in q.get("lost", []) if x.get("id") != "seam"]
            if seam(out, st, link, c, outer, clear, keep, pins_out, r=r_, depth=dep, pin_d=d_, outer_b=outer_b, clam=clam):
                break
    return out, (lo, hi)


def seam(out, st, link, c, outer, clear, keep, pins_out, r=3.5, depth=3.5, pin_d=3.0, outer_b=None, clam=False):
    """Nối hai nửa vỏ của cùng khâu bằng chốt rời đi ngang qua mặt phẳng tách.
    Thường: nửa thiếu chốt bắt khung gắn vào nửa có chốt. clam=True (vỏ ôm khâu): hai nửa cùng thiếu chốt vẫn được nối,
    rồi phép thử kẹp (captured) quyết định có giữ được không. Trả về True nếu đã nối."""
    outer_b = outer if outer_b is None else outer_b
    A, B = sorted(out, key=lambda p: -len(p["pins"]))
    if len(B["pins"]) >= 2:
        return True
    if not clam and (len(A["pins"]) + len(B["pins"]) < 2 or not A["pins"]):
        return True
    ax, sg = DIRS[A["dir"]]
    plane = float(c[ax]) if side(link) or ax != 0 else 0.0
    bb = np.array((A["solid"] + B["solid"]).bounding_box())
    other = [i for i in range(3) if i != ax]
    half_vol = math.pi * r * r * (depth + 1.2)
    cands = []
    for u in np.linspace(bb[other[0]], bb[3 + other[0]], 25):
        for w in np.linspace(bb[other[1]], bb[3 + other[1]], 25):
            p = np.zeros(3); p[ax] = plane; p[other[0]] = u; p[other[1]] = w
            n = np.zeros(3); n[ax] = 1.0
            blk = cyl(p - n * (depth + 1.2), p + n * (depth + 1.2), r)
            if (blk - outer_b).volume() > 0.5 or (blk ^ clear).volume() > 0.05 or (blk ^ keep).volume() > 0.05:
                continue
            ta = (blk ^ A["solid"]).volume(); tb = (blk ^ B["solid"]).volume()
            if ta > 0.15 * half_vol and tb > 0.15 * half_vol:          # cả hai mảnh đều có thành ở đây
                cands.append((p, n))
    picked = []
    if cands:                                                       # chọn tham lam: xa nhau nhất có thể
        picked.append(cands[0])
        while len(picked) < 4:
            best = max(cands, key=lambda c_: min(np.linalg.norm(c_[0] - q) for q, _ in picked))
            if min(np.linalg.norm(best[0] - q) for q, _ in picked) < 15:
                break
            picked.append(best)
    if len(picked) < 2:
        B.setdefault("lost", []).append(dict(id="seam", why=f"không đủ chỗ cho chốt nối hai mảnh ({len(cands)} vị trí thử đạt)"))
        return False
    kind = "seam" if (pin_d >= 3 and depth >= 3.5) else "seam-s" if pin_d >= 3 else "seam-2"
    for p, n in picked:
        blk = cyl(p - n * (depth + 1.2), p + n * (depth + 1.2), r)
        sock = hex_prism(p - n * depth, p + n * depth, pin_d + 0.1)
        half_a = blk ^ halfspace(p + n * sg * SEAM / 2, n * sg); half_b = blk ^ halfspace(p - n * sg * SEAM / 2, -n * sg)
        A["solid"] = (A["solid"] + half_a) - sock
        B["solid"] = (B["solid"] + half_b) - sock
        z = cyl(p - n * (depth + 1.8), p + n * (depth + 1.8), r + 0.6)
        A.setdefault("zones", []).append((z, sock)); B.setdefault("zones", []).append((z, sock))
        pins_out[kind] += 1
    B["seam"] = dict(to=A["dir"], pins=len(picked), pos=[q.tolist() for q, _ in picked], pin=kind)
    if len(A["pins"]) + len(B["pins"]) < 2:                         # cả cặp chưa đủ chốt bắt khung: phải kẹp được quanh khâu
        A["clam"] = B["clam"] = True
    return True


def try_boss(h, p, n, pin, br, pc, outer, clear, keep, pulls, gap=GAP, outer_b=None):
    """Trụ đỡ chốt tại lỗ h, đầu trụ cách mặt khung `gap`: trả về (trụ, lỗ lục giác, '') hoặc (None, None, lý do)."""
    ray = cyl(p + n * gap, p + n * 40, br)
    ob = outer_b if outer_b is not None else outer
    boss = ray ^ (ob if not pc["range"] else ob ^ box(*_slab(pc)))
    boss = boss - clear - keep - pulls[pc["dir"]]
    sock_end = p + n * (gap + pin["depth"])
    sock = hex_prism(p + n * (gap - 0.2), sock_end, pin["hex_af"] + 0.1)
    skin_probe = cyl(sock_end, sock_end + n * SKIN, pin["hex_af"] / 2)
    full = cyl(p + n * (gap + 0.6), sock_end + n * SKIN, br)        # bỏ 0,6 mm đầu: phần khe hở với bao
    why = []
    if (full ^ clear).volume() > 0.5: why.append("bao của khâu che trụ đỡ")
    if (full ^ keep).volume() > 0.5: why.append("vùng cấm che trụ đỡ")
    if (full ^ pulls[pc["dir"]]).volume() > 0.5: why.append("trụ đỡ nằm sau một phần nhô của khâu theo hướng lắp")
    if (full - outer).volume() > 0.5 or (skin_probe - outer).volume() > 0.05: why.append("vỏ quá sát mặt khung: trụ đỡ không đủ dài")
    if why:
        return None, None, "; ".join(why)
    return boss, sock, ""


def pull_clear(clear, d, reach=60.0, step=1.0):
    """Phần không gian phía sau các phần nhô của khâu theo hướng lắp: vật liệu ở đó làm mảnh không rút ra được."""
    ax, sg = DIRS[d]; v = [0.0, 0.0, 0.0]
    copies = []
    for k in np.arange(step, reach + step, step):
        v[ax] = -sg * float(k); copies.append(clear.translate(tuple(v)))
    return m3.Manifold.batch_boolean(copies, m3.OpType.Add)


def voxels(m, pitch=0.2):
    """Lưới voxel đặc của khối m: cắt lát theo z bằng manifold, tô đa giác (quy tắc chẵn lẻ) bằng Pillow."""
    from PIL import Image, ImageDraw
    b = np.array(m.bounding_box()); lo = b[:3] - 2 * pitch
    n = np.ceil((b[3:] - lo) / pitch).astype(int) + 2
    M = np.zeros((n[0], n[1], n[2]), bool)
    for k in range(n[2]):
        z = lo[2] + (k + 0.5) * pitch
        polys = m.slice(float(z)).offset(-pitch / 4, m3.JoinType.Round).to_polygons()   # bù phần Pillow tô lấn ra ô biên
        if not polys:
            continue
        acc = np.zeros((n[1], n[0]), bool)
        for P in polys:
            P = np.asarray(P)
            if len(P) < 3:
                continue
            im = Image.new("1", (int(n[0]), int(n[1])), 0)
            ImageDraw.Draw(im).polygon([tuple(q) for q in ((P - lo[:2]) / pitch - 0.5)], fill=1)
            acc ^= np.asarray(im, bool)
        M[:, :, k] = acc.T
    return M, lo, pitch


def boxes_from_voxels(V, lo, pitch):
    """Ghép voxel thành hộp theo từng dải liên tiếp trên trục x rồi hợp lại."""
    out = []
    for j in range(V.shape[1]):
        for k in range(V.shape[2]):
            col = V[:, j, k]
            if not col.any():
                continue
            d = np.diff(np.r_[0, col.astype(int), 0]); st, en = np.where(d == 1)[0], np.where(d == -1)[0]
            for a0, a1 in zip(st, en):
                p0 = lo + np.array([a0, j, k]) * pitch; p1 = lo + np.array([a1, j + 1, k + 1]) * pitch
                out.append(box(p0, p1))
    return m3.Manifold.batch_boolean(out, m3.OpType.Add) if out else None


def swept_voxel(pieces, lo, hi, pitch=0.4, chunk=60, g=0.5):
    """Hợp rất nhiều bản sao (vùng quét) bằng lưới voxel trong hộp [lo, hi], nở thêm g mm, dựng mặt bằng marching cubes."""
    import scipy.ndimage as nd
    from skimage import measure
    glo = np.asarray(lo, float) - 1.0; ghi = np.asarray(hi, float) + 1.0
    n = np.ceil((ghi - glo) / pitch).astype(int) + 2
    G = np.zeros(n, bool)
    clip = box(glo, ghi)
    for i in range(0, len(pieces), chunk):
        u = m3.Manifold.batch_boolean(pieces[i:i + chunk], m3.OpType.Add) ^ clip
        if u.volume() < 1e-3:
            continue
        V, lo3, _ = voxels(u, pitch)
        o = np.rint((lo3 - glo) / pitch).astype(int)
        a0 = np.maximum(o, 0); b0 = np.minimum(o + np.array(V.shape), n)
        if (b0 <= a0).any():
            continue
        G[a0[0]:b0[0], a0[1]:b0[1], a0[2]:b0[2]] |= V[a0[0] - o[0]:b0[0] - o[0], a0[1] - o[1]:b0[1] - o[1], a0[2] - o[2]:b0[2] - o[2]]
    r = max(1, int(np.ceil(g / pitch)))
    z, y, x = np.ogrid[-r:r + 1, -r:r + 1, -r:r + 1]
    G = nd.binary_dilation(G, (x * x + y * y + z * z) <= r * r)
    v, f, _, _ = measure.marching_cubes(np.pad(G, 1).astype(np.float32), 0.5)
    v = (v - 1) * pitch + glo + pitch / 2
    return to_man(trimesh.Trimesh(v, f[:, ::-1], process=True))


def remesh_open(m, t=1.0, pitch=0.15, keep_ratio=0.05):
    """Làm sạch một mảnh vỏ: voxel hoá, mở hình thái bằng quả cầu đường kính t (bỏ mọi chỗ mỏng hơn t, như mép lưỡi dao
    sau các phép khoét), dựng lại mặt bằng marching cubes rồi giản lược lưới. Sai lệch so với hình gốc ~0,1 mm.
    Trả về (khối mới, thể tích đã bỏ mm³)."""
    import scipy.ndimage as nd
    from skimage import measure
    import fast_simplification as fsimp
    if m.volume() < 1:
        return m, 0.0
    M, lo, pitch = voxels(m, pitch)
    r = max(1, int(round(t / 2 / pitch)))
    z, y, x = np.ogrid[-r:r + 1, -r:r + 1, -r:r + 1]
    O = nd.binary_opening(M, (x * x + y * y + z * z) <= r * r)
    lab, n = nd.label(O)
    if n > 1:                                                      # bỏ vụn rời nhỏ hơn 0,05 cm³
        sizes = nd.sum(O, lab, range(1, n + 1)) * pitch ** 3
        O = np.isin(lab, [i + 1 for i, v in enumerate(sizes) if v >= 50])
    if not O.any():
        return m3.Manifold(), float(m.volume())
    v, f, _, _ = measure.marching_cubes(np.pad(O, 1).astype(np.float32), 0.5)
    v = (v - 1) * pitch + lo + pitch / 2; f = f[:, ::-1]
    tm = trimesh.Trimesh(v, f, process=True)
    trimesh.smoothing.filter_taubin(tm, lamb=0.5, nu=-0.53, iterations=12)   # xoá bậc thang voxel, giữ thể tích
    out = None
    for kr in (keep_ratio, keep_ratio * 2, keep_ratio * 4, 1.0):    # giản lược đôi khi làm hỏng tính đa tạp: nới dần
        if kr >= 1.0:
            cand = to_man(tm)
        else:
            v2, f2 = fsimp.simplify(tm.vertices.astype(np.float32), tm.faces.astype(np.int32), target_reduction=1 - kr)
            cand = to_man(trimesh.Trimesh(v2, f2, process=True))
        if cand.status() == m3.Error.NoError and cand.volume() > 0.5 * float(O.sum()) * pitch ** 3:
            out = cand
            break
    if out is None:
        return m, 0.0
    return out, float(max(0.0, m.volume() - out.volume()))


def thickness(m, pitch=0.2):
    """Độ dày thành: 2 × khoảng cách tới mặt ở các điểm trên trục giữa (ridge) của khối voxel. Trả về (p1, p5, p50)."""
    import scipy.ndimage as nd
    M, lo, pitch = voxels(m, pitch)
    dt = nd.distance_transform_edt(M) * pitch
    ridge = dt[(dt > 0) & (dt >= nd.maximum_filter(dt, 3))]
    return [round(float(v) * 2, 2) for v in np.percentile(ridge, [1, 5, 50])] if len(ridge) else None


def _slab(pc):
    l2, h2 = np.full(3, -1e3), np.full(3, 1e3); l2[pc["axb"]], h2[pc["axb"]] = pc["range"]
    return l2, h2


def build_blade(link, st, H, env_m, keep, usable, pins_out):
    """Ngà Tusker: khối đế ở mặt ngoài cẳng tay (2 chốt rời) và lưỡi cong dài chạy dọc cánh tay lên quá vai."""
    out_dir = resolve_dir("out", link); ax, sg = DIRS[out_dir]
    holes = [h for h in H if h["link"] == link and h["id"] in usable and h["hole"] == "D3.1x5"
             and np.sign(h["normal"][ax]) == sg and abs(h["normal"][ax]) > 0.9]
    pts = np.array([h["pos"] for h in holes], float)
    if len(pts) < 2:
        return None
    s = float(sg); face = (pts[:, 0] * s).max() * s
    yc, zc = pts[:, 1].mean(), pts[:, 2].mean()
    T = st.get("mount", 6.4)
    blk = box([min(face + s * GAP, face + s * T), yc - 7, zc - 14], [max(face + s * GAP, face + s * T), yc + 7, zc + 14])
    L, W, th, lift = st.get("length", 165.0), st.get("width", 13.0), st.get("thick", 3.0), st.get("lift", 11.0)
    t = np.linspace(0, 1, 48)
    zz = zc - 28 + L * t
    back = yc - 4 - st.get("sweep", 22.0) * t ** 2
    width = W * (1 - t) ** 0.8 + 0.8
    poly = np.r_[np.c_[back + width, zz], np.c_[back, zz][::-1]]
    from shapely.geometry import Polygon
    bl = trimesh.creation.extrude_polygon(Polygon(poly), th)
    M = np.eye(4); M[:3, :3] = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]]); bl.apply_transform(M)
    x_in = face + s * lift
    bl.apply_translation([x_in if s > 0 else x_in - th, 0, 0])
    arm = box([min(face + s * (T - 0.5), x_in + s * 0.5), yc - 6, zc - 12], [max(face + s * (T - 0.5), x_in + s * 0.5), yc + 6, zc + 12])
    clear = grow(env_m[link], 0.6)
    solid, thin = remesh_open((blk + arm + to_man(bl)) - clear - keep)
    used, zones = [], []
    for h in holes:
        p, n = np.array(h["pos"], float), np.array(h["normal"], float)
        solid = solid - hex_prism(p + n * (GAP - 0.2), p + n * (GAP + 4.5), 3.1)
        used.append(dict(id=h["id"], pos=p.tolist(), normal=n.tolist(), hole=h["hole"])); pins_out[h["hole"]] += 1
    return dict(link=link, dir=out_dir, name="Ngà", color=st.get("color", "T"), solid=solid, pins=used, lost=[], range=None, axb=None,
                thin_removed_mm3=round(thin, 1), zones=zones)


# ---------------------------------------------------------------- kiểm tra
def locked_by_geometry(pc, env_m):
    """Mảnh 1 chốt: xoay ±2° quanh trục chốt có chạm bao khâu không (chạm = bị khoá, không tự xoay được)."""
    p = np.array(pc["pins"][0]["pos"]); n = np.array(pc["pins"][0]["normal"])
    for ang in (2.0, -2.0):
        R = trimesh.transformations.rotation_matrix(math.radians(ang), n, p)
        if (xf(pc["solid"], R) ^ env_m[pc["link"]]).volume() < 0.5:
            return False
    return True


def captured(solid, env, step=1.0, ang=2.0):
    """Vỏ ôm khâu: dịch ±step mm theo 3 trục và xoay ±ang° quanh 3 trục qua tâm khâu, mỗi lần đều phải chạm bao khâu.
    Trả về danh sách các chuyển động còn tự do (rỗng = bị kẹp chặt)."""
    free = []
    ctr = np.array(env.bounding_box()).reshape(2, 3).mean(0)
    for ax in range(3):
        for sg in (1, -1):
            t = [0.0, 0.0, 0.0]; t[ax] = sg * step
            if (solid.translate(tuple(t)) ^ env).volume() < 0.3:
                free.append(f"dịch {'+' if sg > 0 else '-'}{'XYZ'[ax]}")
            R = trimesh.transformations.rotation_matrix(math.radians(sg * ang), np.eye(3)[ax], ctr)
            if (xf(solid, R) ^ env).volume() < 0.3:
                free.append(f"xoay {'+' if sg > 0 else '-'}{'XYZ'[ax]}")
    return free


def pull_free(pc, env_m):
    """Rút mảnh ra theo hướng lắp (ngược pháp tuyến) từng 1 mm tới 25 mm: không được vướng bao của khâu."""
    ax, sg = DIRS[pc["dir"]]; d = np.zeros(3); d[ax] = sg
    for k in range(1, 26):
        if (pc["solid"].translate(tuple(d * k)) ^ env_m[pc["link"]]).volume() > 0.5:
            return k
    return 0


def wall_rays(tm, n=3000, seed=0):
    """Độ dày thành đo bằng tia: từ điểm ngẫu nhiên trên mặt, bắn vào trong theo pháp tuyến ngược tới mặt đối diện.
    Trả về [p1, p5, p50] (mm)."""
    pts, fi = trimesh.sample.sample_surface(tm, n, seed=seed)
    dirs = -tm.face_normals[fi]
    loc, ri, _ = tm.ray.intersects_location(pts + dirs * 1e-3, dirs, multiple_hits=False)
    if not len(ri):
        return None
    d = np.linalg.norm(loc - pts[ri], axis=1)
    return [round(float(v), 2) for v in np.percentile(d, [1, 5, 50])]


def wall_min(tm, n=600, seed=0):
    """Độ dày thành nhỏ nhất (mẫu): bắn tia từ mặt vào trong theo pháp tuyến ngược, đo tới mặt đối diện."""
    rng = np.random.default_rng(seed)
    pts, fi = trimesh.sample.sample_surface(tm, n, seed=seed)
    dirs = -tm.face_normals[fi]
    loc, ri, _ = tm.ray.intersects_location(pts + dirs * 1e-3, dirs, multiple_hits=False)
    if not len(ri):
        return None
    d = np.linalg.norm(loc - pts[ri], axis=1)
    return float(np.percentile(d, 2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True); ap.add_argument("--style", required=True)
    ap.add_argument("--keepout", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--no-cross", action="store_true", help="bỏ bước khoét giáp theo vùng quét của giáp khâu khác")
    ap.add_argument("--jobs", type=int, default=1, help="số tiến trình chạy song song theo khâu (mỗi tiến trình nạp riêng dữ liệu khung)")
    ap.add_argument("--cross-jobs", type=int, default=0, help="số tiến trình cho bước khoét chéo (mặc định = --jobs); bước này tốn RAM nhất")
    ap.add_argument("--mem-free", type=float, default=MEM_FREE_GB, help="chỉ giao thêm việc khoét chéo khi RAM trống trên mức này (GB)")
    a = ap.parse_args()
    t0 = time.time()
    global CTX
    CTX = setup(a)
    style, rig, H, poses, env_m = CTX["style"], CTX["rig"], CTX["H"], CTX["poses"], CTX["env_m"]
    usable, swept = CTX["usable"], CTX["swept"]
    print(f"   nạp khung, vùng cấm, lỗ dùng được: {time.time() - t0:6.1f} s", flush=True)
    ex = cf.ProcessPoolExecutor(a.jobs, initializer=_init, initargs=(a,)) if a.jobs > 1 else SyncExecutor()
    pins_out = collections.Counter()
    # dựng vỏ: mỗi khâu là một việc độc lập (các mảnh cùng khâu làm tuần tự trong một việc, mảnh sau chừa khe với mảnh trước)
    groups = collections.OrderedDict()
    for key, st in style["links"].items():
        base = st.get("link", key)
        for link in ([base] if base in env_m else [base + "_R", base + "_L"]):
            groups.setdefault(link, []).append((key, st))
    futs = [ex.submit(build_group, link, items) for link, items in groups.items()]
    built = {}
    for fu in cf.as_completed(futs):
        link, res, pins, log = fu.result()
        built[link] = dict(unpack(res)); pins_out.update(pins)
        for s_ in log:
            print(s_ + f"   (tổng {time.time() - t0:6.1f} s)", flush=True)
    ex.shutdown()                                                 # giải phóng bộ nhớ của các tiến trình dựng vỏ
    parts = []                                                    # giữ đúng thứ tự như khi chạy tuần tự
    for key, st in style["links"].items():
        base = st.get("link", key)
        for link in ([base] if base in env_m else [base + "_R", base + "_L"]):
            parts.extend(built[link][key])
    # khoét chéo theo thứ tự ưu tiên: khâu sau bị khoét theo vùng quét (mọi tư thế) của giáp các khâu đứng trước nó.
    # Song song: khâu L chỉ phải chờ các khâu đứng trước có thể chạm tới nó (hộp bao chưa khoét, nới 2 mm, ở mọi tư thế);
    # khâu không chạm tới thì đằng nào cũng bị bỏ qua khi lọc hộp bao, nên kết quả giống hệt chạy tuần tự.
    if not a.no_cross:
        Ts = [rig.world(ang) for ang in poses.values()]
        prio = style.get("priority", list(style["links"]))
        def rank(l):                                              # cùng loại khâu: bên phải đứng trước bên trái
            b = l[:-2] if side(l) else l
            return (prio.index(b) if b in prio else len(prio)) * 2 + (1 if side(l) == "L" else 0)
        by_link = collections.defaultdict(list)
        for pc in parts:
            by_link[pc["link"]].append(pc)
        for pc in parts:                                          # kiểm tính hợp lệ trước khi khoét chéo
            st_ = pc["solid"].status()
            if st_ != m3.Error.NoError:
                print("   CẢNH BÁO: khối không hợp lệ", pc["link"], pc["dir"], st_, flush=True)
        bbs = {}
        for L, ps in by_link.items():
            bb = np.array(m3.Manifold.batch_boolean([p["solid"] for p in ps], m3.OpType.Add).bounding_box())
            bbs[L] = (bb[:3] - 2, bb[3:] + 2)
        corners = lambda lo, hi: np.array([[x, y, z, 1.0] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        order = sorted(by_link, key=rank)
        deps = {}
        for L in order:
            lo, hi = bbs[L]; deps[L] = []
            for K in order:
                if rank(K) >= rank(L):
                    break
                ck = corners(*bbs[K])
                for T in Ts:
                    p = (np.linalg.inv(T[L]) @ T[K] @ ck.T).T[:, :3]
                    if not ((p.min(0) > hi).any() or (p.max(0) < lo).any()):
                        deps[L].append(K); break
        # khoét chéo cần ít dữ liệu (chỉ khung động học), nhưng mỗi việc có thể tốn hàng chục GB khi hợp vùng quét:
        # tiến trình con nạp nhẹ, và chỉ giao thêm việc khi RAM trống còn trên MEM_FREE_GB
        import psutil
        cj = a.cross_jobs or a.jobs
        ex = cf.ProcessPoolExecutor(cj, initializer=_init_light, initargs=(a,)) if cj > 1 else SyncExecutor()
        done, pend, run = {}, list(order), {}
        while pend or run:
            for L in list(pend):
                if len(run) >= max(cj, 1):
                    break
                if run and psutil.virtual_memory().available / 1e9 < a.mem_free:
                    break
                if all(K in done for K in deps[L]):
                    higher = [(K, done[K]) for K in deps[L]]
                    run[ex.submit(cross_link, L, pack(by_link[L]), pack(higher))] = L
                    pend.remove(L)
            fin, _ = cf.wait(list(run), timeout=20, return_when=cf.FIRST_COMPLETED)
            for fu in fin:
                L = run.pop(fu)
                ps_new, dn, log = fu.result()
                ps_new = unpack(ps_new)
                for pc, new in zip(by_link[L], ps_new):           # ghi đè tại chỗ để danh sách parts giữ thứ tự
                    pc.clear(); pc.update(new)
                done[L] = unpack(dn)
                for s_ in log:
                    print(s_, flush=True)
                print(f"   khoét chéo {L:10s}: " + ", ".join(f"{p.get('cross_removed_mm3', 0)} mm³" for p in by_link[L])
                      + f"   (chờ {len(deps[L])} khâu; tổng {time.time() - t0:6.1f} s)", flush=True)
    ex.shutdown()
    output(a, style, parts, pins_out, H, usable, swept, env_m, t0)


def setup(a):
    """Phần nạp dữ liệu dùng chung: chạy một lần ở tiến trình chính và một lần ở mỗi tiến trình con."""
    style = json.load(open(a.style, encoding="utf-8"))
    global DENSITY, GAP, SKIN
    DENSITY = style.get("density", DENSITY)
    pp = style.get("pins", {})                                    # hồ sơ chốt theo công nghệ in (resin chính xác hơn FDM)
    GAP = pp.get("gap", GAP); SKIN = pp.get("skin", SKIN)
    global HEX_LOCK
    HEX_LOCK = pp.get("frame_hole") == "hex"                      # khung có lỗ lục giác: chốt lục giác khoá xoay
    global GLUE
    GLUE = style.get("allow_glue", False)                         # giữ mảnh chưa có chốt, đánh dấu "CẦN KEO"
    for k in ("D3.1x5", "D3.1x5-long", "M2-pilot-D1.8x5"):
        if "depth" in pp:
            PIN[k]["depth"] = pp["depth"]
    eng = 4.3                                                      # phần chốt cắm vào lỗ khung (lỗ sâu 5)
    PIN["D3.1x5"]["length"] = round(eng + GAP + PIN["D3.1x5"]["depth"], 1)
    PIN["D3.1x5-long"]["length"] = round(eng + GAP_LONG + PIN["D3.1x5-long"]["depth"], 1)
    for k in ("D3.1x5", "D3.1x5-long"):
        PIN[k]["name"] = f"Chốt Ø3 × {str(PIN[k]['length']).replace('.', ',')}"
    rig, H, envtm, poses = load_frame(os.path.abspath(a.frame))
    env_m = {k: to_man(v) for k, v in envtm.items()}
    global CONCEPT
    cp = os.path.join(os.path.abspath(a.frame), "concept.stl")
    CONCEPT = to_man(trimesh.load(cp, force="mesh")) if os.path.exists(cp) else None
    # vùng cấm đối xứng: khâu bên phải dùng hợp của vùng cấm phải và ảnh gương vùng cấm trái (và ngược lại)
    ko = {}
    for f in os.listdir(a.keepout):
        ko[f[:-4]] = to_man(trimesh.load(f"{a.keepout}/{f}", force="mesh"))
    ks_cache = {}
    def keep_sym(l):
        if l not in ks_cache:
            s = side(l)
            o = l[:-1] + ("L" if s == "R" else "R") if s else l
            k = ko[l] + mirror_x(ko[o])
            b = np.array(env_m[l].bounding_box()); pad = 60.0              # cắt gọn quanh khâu cho phép trừ nhanh hơn
            ks_cache[l] = k ^ box(b[:3] - pad, b[3:] + pad)
        return ks_cache[l]
    # lỗ dùng được: đế thử Ø8 nhô 3 mm không chạm vùng cấm đối xứng của khâu
    usable, swept = set(), []
    for h in H:
        p, n = np.array(h["pos"], float), np.array(h["normal"], float)
        probe = cyl(p + n * 0.3, p + n * 3.0, 4.0, 24)
        if (probe ^ keep_sym(h["link"])).volume() < 0.05:
            usable.add(h["id"])
        else:
            swept.append(h["id"])
    return dict(style=style, rig=rig, H=H, envtm=envtm, poses=poses, env_m=env_m, keep_sym=keep_sym,
                usable=usable, swept=swept, base_dir=os.path.dirname(os.path.abspath(a.style)))


CTX = None
MEM_FREE_GB = 60.0   # chỉ giao thêm việc khoét chéo khi RAM trống còn trên mức này (lần chạy 21/12 với 45 GB: đỉnh 109 GB)


def _init(a):
    global CTX
    CTX = setup(a)


def _init_light(a):
    global CTX
    rig, H, envtm, poses = load_frame(os.path.abspath(a.frame))
    CTX = dict(rig=rig, poses=poses)


class SyncExecutor:
    """--jobs 1: chạy ngay trong tiến trình chính, cùng giao diện với ProcessPoolExecutor."""
    def submit(self, fn, *args):
        f = cf.Future()
        f.set_result(fn(*args))
        return f

    def shutdown(self):
        pass


def pack(o):
    """Manifold không gửi được giữa các tiến trình: đổi sang lưới (đỉnh, tam giác)."""
    if isinstance(o, m3.Manifold):
        me = o.to_mesh()
        return ("__M__", np.asarray(me.vert_properties, np.float32).reshape(len(me.vert_properties), -1)[:, :3].copy(),
                np.asarray(me.tri_verts, np.uint32).reshape(-1, 3).copy())
    if isinstance(o, dict):
        return {k: pack(v) for k, v in o.items()}
    if isinstance(o, list):
        return [pack(v) for v in o]
    if isinstance(o, tuple):
        return tuple(pack(v) for v in o)
    return o


def unpack(o):
    if isinstance(o, tuple) and len(o) == 3 and isinstance(o[0], str) and o[0] == "__M__":
        if len(o[2]) == 0:
            return m3.Manifold()
        return m3.Manifold(m3.Mesh(vert_properties=o[1], tri_verts=o[2]))
    if isinstance(o, dict):
        return {k: unpack(v) for k, v in o.items()}
    if isinstance(o, list):
        return [unpack(v) for v in o]
    if isinstance(o, tuple):
        return tuple(unpack(v) for v in o)
    return o


def build_group(link, items):
    """Dựng mọi mục style của một khâu (theo thứ tự style); mảnh làm sau chừa khe 0,3 mm với mảnh làm trước."""
    c, t = CTX, time.time()
    pins, made, out, log = collections.Counter(), [], [], []
    for key, st in items:
        kp = c["keep_sym"](link)
        if made:
            kp = kp + grow(m3.Manifold.batch_boolean(made, m3.OpType.Add), 0.3)
        if st.get("kind") == "blade":
            b = build_blade(link, st, c["H"], c["env_m"], kp, c["usable"], pins)
            ps = [b] if b else []
        else:
            ps, _ = build_link(link, st, c["H"], c["env_m"], c["envtm"], kp, c["usable"], pins, c["base_dir"])
        for pc in ps:
            pc["style"] = key
        log.append(f"   {link:10s} {len(ps)} mảnh  [{key}] {time.time() - t:6.1f} s")
        out.append((key, ps)); made += [pc["solid"] for pc in ps]
    return link, pack(out), pins, log


def coarse(m, pitch=0.4):
    """Bản thô để tính vùng quét: voxel hoá, nở 1 ô (bao ngoài thật), dựng mặt bằng marching cubes (luôn hợp lệ)."""
    import scipy.ndimage as nd
    from skimage import measure
    M, lo3, pitch = voxels(m, pitch)
    M = nd.binary_dilation(M)
    v, f, _, _ = measure.marching_cubes(np.pad(M, 1).astype(np.float32), 0.5)
    v = (v - 1) * pitch + lo3 + pitch / 2
    c = to_man(trimesh.Trimesh(v, f[:, ::-1], process=True))
    return c if c.status() == m3.Error.NoError and c.volume() > 0 else m


def cross_link(L, ps, higher):
    """Khoét các mảnh của khâu L theo vùng quét (mọi tư thế) của giáp các khâu đứng trước (higher: [(K, khối thô)])."""
    ps, higher, log = unpack(ps), unpack(higher), []
    if "Ts" not in CTX:
        CTX["Ts"] = [CTX["rig"].world(ang) for ang in CTX["poses"].values()]
    if higher:
        u = m3.Manifold.batch_boolean([p["solid"] for p in ps], m3.OpType.Add); bb = np.array(u.bounding_box())
        lo, hi = bb[:3] - 2, bb[3:] + 2
        pieces = []
        for T in CTX["Ts"]:
            inv = np.linalg.inv(T[L])
            for K, m in higher:
                mk = xf(m, inv @ T[K]); kb = np.array(mk.bounding_box())
                if (kb[:3] > hi).any() or (kb[3:] < lo).any():
                    continue
                pieces.append(mk)
        if pieces:
            if len(pieces) > 120:                                 # nhiều bản sao: hợp theo voxel từng lô (giữ bộ nhớ có giới hạn)
                sw = swept_voxel(pieces, lo, hi)
            else:
                sw = grow(m3.Manifold.batch_boolean(pieces, m3.OpType.Add), 0.5)
            log.append(f"   vùng quét cho {L}: {len(pieces)} bản sao, trạng thái {sw.status()}, {sw.volume() / 1000:.1f} cm³")
            for pc in ps:
                log.append(f"      mảnh {pc['dir']} {pc['name']}: {pc['solid'].status()} {pc['solid'].volume():.0f} mm³")
                before = pc["solid"].volume()
                cut = pc["solid"] - sw
                if before - cut.volume() > 1.0:
                    clean, th = remesh_open(cut)
                    clean = clean - sw - pc.get("cut", m3.Manifold())
                    if pc.get("region") is not None:
                        clean = clean ^ pc["region"]
                    for zone, sock in pc.get("zones", []):        # giữ nguyên hình học quanh lỗ chốt
                        clean = (clean - zone) + (cut ^ zone)
                    for zone, sock in pc.get("zones", []):
                        clean = clean - sock
                    pc["solid"] = clean
                    pc["cross_removed_mm3"] = round(before - clean.volume(), 1)
    dn = coarse(m3.Manifold.batch_boolean([p["solid"] for p in ps], m3.OpType.Add))
    return pack(ps), pack(dn), log


def output(a, style, parts, pins_out, H, usable, swept, env_m, t0):
    # tên, mặt cắt, kiểm tra
    os.makedirs(f"{a.out}/assembly", exist_ok=True)
    for f in os.listdir(f"{a.out}/assembly"):
        os.remove(f"{a.out}/assembly/{f}")
    VN = style.get("names", {})
    DN = {"+Y": "trước", "-Y": "sau", "+Z": "trên", "-Z": "dưới"}
    amap, report, kept = {}, [], []
    seen = collections.Counter()
    clam_cache = {}
    for pc in parts:
        tm = to_tm(pc["solid"])
        comps = pc["solid"].decompose()
        if len(comps) > 1:                                        # khối rời: chỉ giữ khối có chốt hoặc chốt nối, còn lại sẽ rơi ra
            anchors = [np.array(q["pos"]) for q in pc["pins"]] + [np.array(q) for q in pc.get("seam", {}).get("pos", [])]
            anchors += [np.array(q) for o in parts if o["link"] == pc["link"] and o is not pc for q in o.get("seam", {}).get("pos", [])]
            keep_c = [c_ for c_ in comps if any((c_ ^ cyl(a_ - [0, 0, 0.01], a_ + [0, 0, 0.01], 6.0)).volume() > 0.5
                                                 or (c_ ^ m3.Manifold.sphere(7.0, 24).translate(tuple(a_))).volume() > 0.5 for a_ in anchors)]
            if keep_c and len(keep_c) < len(comps):
                pc["dropped_bodies_mm3"] = round(sum(c_.volume() for c_ in comps if c_ not in keep_c), 1)
                pc["solid"] = m3.Manifold.batch_boolean(keep_c, m3.OpType.Add)
            tm = to_tm(pc["solid"])
        base = pc["link"][:-2] if side(pc["link"]) else pc["link"]
        s = side(pc["link"])
        dn = DN.get(pc["dir"]) or ("ngoài" if pc["dir"] == resolve_dir("out", pc["link"]) else "trong") if s else DN.get(pc["dir"], "phải" if pc["dir"] == "+X" else "trái")
        key = f"{pc['link']}_{pc['dir'].replace('+', 'p').replace('-', 'n').lower()}{('_' + pc['name'].replace(' ', '-')) if pc['name'] else ''}"
        seen[key] += 1
        fn = key + (f"_{seen[key]}" if seen[key] > 1 else "") + ".stl"
        name = pc["name"] if pc["name"] == "Ngà" else f"{VN.get(base, base)}{' phải' if s == 'R' else ' trái' if s == 'L' else ''} · {dn}{(' · ' + pc['name']) if pc['name'] else ''}"
        npin = len(pc["pins"])
        warn, fail = [], []
        if pc.get("seam"):
            warn.append(f"gắn vào mảnh {pc['seam']['to']} cùng khâu bằng {pc['seam']['pins']} chốt nối")
        if pc.get("clam"):                                        # vỏ ôm khâu: cả cặp phải bị kẹp quanh khâu
            pair = [q for q in parts if q["link"] == pc["link"] and q.get("clam")]
            key_c = pc["link"]
            if key_c not in clam_cache:
                clam_cache[key_c] = captured(m3.Manifold.batch_boolean([q["solid"] for q in pair], m3.OpType.Add), env_m[pc["link"]])
            fr = clam_cache[key_c]
            pair_pins = sum(len(q["pins"]) for q in parts if q["link"] == pc["link"] and q.get("clam"))
            if fr and HEX_LOCK and pair_pins >= 1:
                warn.append(f"vỏ ôm khâu: hai nửa nối nhau, {pair_pins} chốt lục giác vào lỗ lục giác của khung khoá cả dịch lẫn xoay")
                fr = []
            elif fr and GLUE:
                warn.append("CẦN KEO: vỏ ôm khâu chưa bị kẹp chặt, tạm dán hai nửa vào nhau/vào khung (chờ duyệt)")
            elif fr:
                fail.append("vỏ ôm khâu chưa bị kẹp chặt, còn " + ", ".join(fr) + ": đã bỏ")
            else:
                warn.append("vỏ ôm khâu: hai nửa nối nhau, bị kẹp quanh khâu (đã thử dịch ±1 mm, xoay ±2°)")
        elif pc.get("seam") or any(q.get("seam", {}).get("to") == pc["dir"] and q["link"] == pc["link"] for q in parts):
            pass
        elif npin == 0:
            if GLUE:
                warn.append("CẦN KEO: chưa có chốt bắt khung, tạm dán vào mảnh kề (chờ duyệt)")
            else:
                fail.append("không có chốt nào: mảnh không gắn được, đã bỏ")
        elif npin == 1:
            if HEX_LOCK:
                warn.append("1 chốt lục giác vào lỗ lục giác của khung: không xoay được")
            elif locked_by_geometry(pc, env_m):
                warn.append("1 chốt, xoay bị chặn bởi hình dạng khâu (đã kiểm ±2°)")
            else:
                fail.append("1 chốt và tự xoay được quanh chốt: mảnh không giữ chắc được, đã bỏ")
        if npin and not pc.get("seam") and pull_free(pc, env_m):
            fail.append(f"vướng khi rút ra theo hướng lắp ở {pull_free(pc, env_m)} mm")
        wm = wall_rays(tm)
        if not tm.is_watertight:
            fail.append("lưới không kín")
        if wm and wm[0] < 0.8:
            fail.append(f"còn thành mỏng {wm[0]} mm (dưới 0,8)")
        if len(pc["solid"].decompose()) > 1:
            warn.append(f"{len(pc['solid'].decompose())} khối rời")
        rec = dict(file=fn, name=name, link=pc["link"], dir=pc["dir"], color=pc["color"], pins=npin,
                   cross_removed_mm3=pc.get("cross_removed_mm3", 0.0),
                   seam_pins=pc.get("seam", {}).get("pins", 0),
                   pin_ids=[p["id"] for p in pc["pins"]], pins_lost=pc["lost"],
                   volume_cm3=round(pc["solid"].volume() / 1000, 2), mass_g=round(pc["solid"].volume() / 1000 * DENSITY, 1),
                   wall_mm_p1_p5_p50=wm, thin_removed_mm3=pc.get("thin_removed_mm3", 0.0), watertight=bool(tm.is_watertight),
                   sha256=hashlib.sha256(tm.export(file_type="stl")).hexdigest()[:16], warnings=warn, failures=fail)
        report.append(rec)
        if not any("đã bỏ" in f for f in fail):
            tm.export(f"{a.out}/assembly/{fn}"); amap[fn] = pc["link"]; kept.append(rec)
    json.dump(amap, open(f"{a.out}/armor_map.json", "w", encoding="utf-8"), indent=1)
    # khối lượng theo vùng ngân sách
    mass = []
    for nm, links, bud in BUDGET:
        m = sum(r["mass_g"] for r in kept if r["link"] in links)
        if style.get("mass_budget") == "advisory":                 # giả định servo đáp ứng: chỉ báo, không chặn
            bud = None
        mass.append(dict(region=nm, mass_g=round(m, 1), budget_g=bud, ok=None if bud is None else bool(m <= bud)))
    # trọng tâm giáp ngực + đầu so với trục gập ngực (y = 0, z = 322)
    chest = [p for p, r in zip(parts, report) if r["link"] in ("chest", "neck", "head") and r in kept]
    if chest:
        tot = sum(p["solid"].volume() for p in chest)
        cg = sum(np.array(to_tm(p["solid"]).center_mass) * p["solid"].volume() for p in chest) / tot
        cg_info = dict(y_mm=round(float(cg[1]), 1), z_mm=round(float(cg[2]), 1),
                       ok=True if style.get("mass_budget") == "advisory" else bool(abs(cg[1]) <= 15))
    else:
        cg_info = None
    # runner: theo màu; chốt rời trên runner riêng
    COL = style.get("colors", {"T": ["Trắng bóng", "#f2f2ee"], "C": ["Đen carbon", "#2b2d31"], "V": ["Vàng", "#c9a227"]})
    letters = style.get("runner_letters", {"T": "G", "C": "K", "V": "L"})
    spec = collections.OrderedDict()
    order = {"": 0, "R": 1, "L": 2}
    region_order = [st.get("link", k) for k, st in style["links"].items()]
    for col in ["T", "C", "V"]:
        rows = [r for r in kept if r["color"] == col]
        rows.sort(key=lambda r: (region_order.index(r["link"][:-2] if side(r["link"]) else r["link"]), order[side(r["link"])], r["file"]))
        if rows:
            L = letters[col]
            spec[L] = dict(title=f"Giáp Tusker · {COL[col][0].lower()}", color=COL[col][1],
                           parts=[[f"{L}{i}", r["name"], f"assembly/{r['file']}", f"chốt ×{r['pins']}"] for i, r in enumerate(rows, 1)])
    # chốt rời
    os.makedirs(f"{a.out}/pins", exist_ok=True)
    pin_rows = []
    for hole, cnt in sorted(pins_out.items()):
        if hole == "M2-pilot-D1.8x5" or cnt == 0:
            continue                                            # chốt sợi nhựa: cắt từ cuộn nhựa, không in
        pin = PIN[hole]
        p = trimesh.creation.cylinder(radius=pin["d"] / 2, height=pin["length"], sections=32)
        p = p.intersection(trimesh.creation.box(extents=[pin["d"] * 2, pin["d"] * 2, pin["length"] - 0.8]).union(
            trimesh.creation.cylinder(radius=pin["d"] / 2 - 0.4, height=pin["length"], sections=32)))
        p.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))   # nằm ngang
        cut = trimesh.creation.box(extents=[pin["length"] + 2, pin["d"] * 2, 0.6]); cut.apply_translation([0, 0, -pin["d"] / 2 + 0.3 - 0.3])
        p = p.difference(cut)                                     # mặt phẳng 0,3 mm để nằm yên trên bàn in
        fn = f"pin_{hole.replace('.', '').replace('-', '_')}.stl"; p.export(f"{a.out}/pins/{fn}")
        pin_rows.append((pin["name"], f"pins/{fn}", cnt))
    if pin_rows:
        # mỗi runner chốt chứa tối đa 40 chốt
        k = 0
        for nm, path, cnt in pin_rows:
            n_run = math.ceil(cnt * 1.1 / 40)                     # dư 10% chốt thay thế
            per = math.ceil(cnt * 1.1 / n_run)
            for r in range(n_run):
                k += 1
                spec[f"P{k}"] = dict(title=f"{nm} ({per} cái)", color=COL["T"][1],
                                     parts=[[f"P{k}{chr(64 + i) if i <= 26 else i}", nm, path, ""] for i in range(1, per + 1)])
    json.dump(spec, open(f"{a.out}/runner_spec.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    summary = dict(parts=len(kept), dropped=[r["file"] for r in report if r not in kept],
                   pins={k: v for k, v in pins_out.items()}, holes_total=len(H), holes_swept=swept,
                   holes_usable_unused=sorted(set(usable) - {pid for r in kept for pid in r["pin_ids"]}),
                   mass=mass, chest_cg=cg_info, seconds=round(time.time() - t0, 1))
    json.dump(dict(summary=summary, parts=report), open(f"{a.out}/shell_report.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"{len(kept)} mảnh giữ, {len(report) - len(kept)} bỏ; chốt {dict(pins_out)}; lỗ bị quét {len(swept)}; "
          f"{sum(1 for r in kept if r['failures'])} mảnh có lỗi; {summary['seconds']} s")
    for m in mass:
        print(f"   {m['region']:28s} {m['mass_g']:6.1f} g / {m['budget_g']}")
    print("   trọng tâm ngực+đầu:", cg_info)


if __name__ == "__main__":
    main()
