"""Chuẩn bị cho bản vẽ và tệp Blender: STL → npz (nhãn vùng sơn, toạ độ carbon), số liệu từng khối, vị trí tách rời, danh sách hình cần dựng.

    "$VIPLA_PY" docs/vipla/tools/lower-body/view_prep.py        → env/cache/<bộ>/drawings/ (không vào git), hai đến năm phút

Đọc mẫu ở LB. Chỉ hai thứ lấy thêm từ docs/R&D (chỉ đọc): hàm trải carbon, và ba chi tiết nổi cần sơn riêng của hông mà STL gộp vào một vùng."""
import json
import re
import sys

import parts as P

P.low()
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

import buy_list  # noqa: E402
import flat  # noqa: E402
import pose as K  # noqa: E402
import upper  # noqa: E402

T = P.texts()

sys.dont_write_bytecode = True
CACHE = P.CACHE
ARMOUR = P.ROOT / "docs/R&D/hip-pelvis/out-armour/stl"
REC = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
RELIEF = {"hip_drum": ("light", ["hip_drum", "hip_rod_front"]), "front_cover": ("gunmetal", ["hip_hose", "hip_piston"]), "belt_liner": ("gunmetal", ["belt_rail"])}      # như pictures_hip.py của researcher: phần nổi, còn lại đen
KIN, ORDER, N_ORDER, BODY, FIXED = K.KIN, K.ORDER, K.N, K.BODY, K.fixed()
PLUG = [N_ORDER + 4]                                                 # nút che: chỉ khi robot rời giá đỡ
FRAME = {"thigh": "knee", "servo_knee": "knee", "horn_knee": "knee", "rod_knee": "knee", "front_slide": "knee", "slide_wire": "knee", "knee_block": "knee", "shin": "leg", "ankle_cross": "ankle", "foot": "foot",
         "yoke": "hip", "pitch_horn": "hip", "pitch_link": "hip", "flange": "hip"}
VIEWS = {"trước, phía ngoài": (40, 18), "trước, phía trong": (-40, 18), "sau, phía ngoài": (140, 18), "sau, phía trong": (-140, 18), "phía ngoài": (82, 12), "phía trong": (-82, 12), "trước, từ dưới": (35, -28)}
MAIN = "trước, phía ngoài"


def module(n):
    if P.WHOLE and (m := upper.module(n, BODY[n], P.MAN[n]["kind"])):
        return m
    return "Hông" if n in T.HIP_ON_PELVIS else T.BODY_MODULE[BODY[n]]


def layer(n):
    g = P.group(n)
    return {"G": "1 Giáp", "H": "1 Giáp", "A": "2 Khung", "S": "3 Servo và cơ khí", "CK": "3 Servo và cơ khí"}[g]


def read(n):
    """(đỉnh, tam giác, nhãn vùng sơn, vùng sơn)"""
    r = np.frombuffer((P.LB / f"stl/{n}.stl").read_bytes(), REC, offset=84)
    V, i = np.unique(r["v"].reshape(-1, 3), axis=0, return_inverse=True)
    t = i.reshape(-1, 3)
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    t, lab, paint = t[ok].astype(np.int32), r["a"][ok].astype(np.int32), {k: v[0] for k, v in P.MAN[n]["paint"].items()}
    if n in RELIEF:
        colour, names = RELIEF[n]
        key = lambda v: np.c_[v.mean(1), 2 * np.nan_to_num((c := np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])) / np.maximum(np.linalg.norm(c, axis=1), 1e-12)[:, None])]
        paint = {n: "black", n + "_noi": colour}
        for a in names:
            m = trimesh.load(ARMOUR / f"{a}.stl")
            lab[cKDTree(key(np.asarray(m.triangles))).query(key(V[t]))[0] < 0.45] = 1
    return V, t, lab, paint


def frame(n):
    """Trục của khớp gần khối nhất, giữ chiều x ≈ phải robot, y ≈ trước, z ≈ lên; hàng của ma trận là trục."""
    arm = {"arm_lower": ("arm_twist", 1), "forearm": ("wrist", -1), "hand": ("wrist", -1)}.get(BODY[n])
    if arm:                                                          # tay buông xiên: z dọc theo tay (lên), x theo trục khuỷu
        z, x = arm[1] * np.array(KIN["joints"][arm[0]]["axis"]), np.array(KIN["joints"]["elbow"]["axis"])
        z = z / np.linalg.norm(z)
        x = x - (x @ z) * z
        x /= np.linalg.norm(x)
        return np.stack([x, np.cross(z, x), z])
    f = FRAME.get(BODY[n])
    if f is None:
        return np.eye(3)
    R = np.array(KIN["frames"][f])[:3, :3].T
    R[0] *= -1                                                       # x cục bộ hướng ra ngoài (−x của thế giới)
    return R


def way(i):
    """Hướng rút của bước i (đếm từ 1) và các mảnh rút ra; (None, []) = không tách trên hình."""
    s = ORDER[i - 1]
    d = T.WAY[i] if i in T.WAY else K.exit_dir(i)
    return (None, []) if d is None else (np.array(d, float) / np.linalg.norm(d), T.MOVE.get(i, s["parts"]))


def exit_of():
    """Hướng rút của từng khối: lấy bước đầu tiên đưa đúng khối đó đi (nhóm nhỏ nhất)."""
    o = {}
    for i in (*range(1, N_ORDER + 1), *PLUG):
        d, q = way(i)
        for n in q if d is not None else []:
            if n not in ORDER[i - 1]["parts"]:
                continue
            if n not in o or len(q) < o[n][0]:
                o[n] = (len(q), d)
    return {n: v[1] for n, v in o.items()}


AHEAD = {"Chụp vai (làm trên bàn)": {"a_cap_groove_pin"}}             # chốt mượn làm đồ gá, lắp thật ở công đoạn sau


def check_texts():
    """Mẫu đổi số bước thì lời lắp lệch hình: dừng nếu sót bước, lặp bước, có khối mới mà chưa lời nào nhắc, hay lời nhắc khối chưa có mặt."""
    bad, here, told = [], set(), set()
    if [i for s in T.STEPS if s[1] for i in s[1]] != [*range(1, N_ORDER + 1), *PLUG] or len(ORDER) != PLUG[0]:
        bad.append(f"số bước trong texts.STEPS phải là 1..{N_ORDER} rồi {PLUG[0]}, đúng thứ tự, mỗi bước một lần")
    for name, idx, _, say in T.STEPS:
        if idx:
            now, said = {n for i in idx for n in ORDER[i - 1]["parts"]}, set(re.findall(r"\{(\w+)\}", " ".join(say)))
            here |= now.union(*(FIXED[i] for i in idx))
            told |= said
            bad += [f"'{name}': {t} {sorted(q)}" for t, q in (("lời không nhắc khối mới", now - told), ("lời nhắc khối chưa có mặt", said - here - AHEAD.get(name, set()))) if q]
    bad += [f"thiếu cách giữ: {n}" for n in P.MAN if n not in T.HELD]
    if bad:
        raise SystemExit("DỪNG: sửa texts.py\n  " + "\n  ".join(bad))


_SIL = {}


def shade(n, v, R, X, pts):
    """Bóng của khối n nhìn từ hướng v khi khâu của nó ở tư thế X; nhiều công đoạn dùng chung nên giữ lại."""
    key = (n, v, X.round(6).tobytes())
    if key not in _SIL:
        _SIL[key] = flat.mask(*pts, R, 1.0)
    return _SIL[key]


TWIN = ("pelvis", "abdomen", "chest", "shoulder", "neck", "head")     # có thân hoặc đầu trong hình: vẽ thêm mảnh bên phải của các khâu này, để ngực không bị khuyết nửa. Tay chỉ vẽ bên trái


def step_scene(k, M, seen):
    """Hình một công đoạn: mảnh nào hiện, đặt đâu, nhìn từ đâu. Mỗi nhóm rút ra theo hướng tháo đến khi bóng của nó rời khỏi phần còn lại."""
    name, idx, pose, _ = T.STEPS[k]
    X = K.place(pose or {}, idx)
    show = upper.SHOW.get(name) if P.WHOLE else None
    base, moves = set(), []
    for i in idx:
        d, q = way(i)
        at = next(j for j, s in enumerate(ORDER) if s["parts"] == ["stand_tube"]) if [i] == PLUG else i - 1      # nút che: vẽ trên cụm chậu của bước cắm giá đỡ, không vẽ cả chân
        base |= {n for n in FIXED[at + 1] if not show or BODY[n] in show and ("upper_arm" in show or not n.startswith("a_"))} | set(ORDER[i - 1]["parts"])
        if d is not None:
            moves.append((q, d))
    # mỗi nhóm chỉ so với phần đã hiện: cụm nhận và các nhóm vào trước
    moves = [([n for n in q if n in base], d) for q, d in moves]
    moving = {n for q, _ in moves for n in q}
    twin = sorted(n for n in base if P.MAN[n]["copies"] == 2 and BODY[n] in TWIN and not n.startswith("a_")) if P.WHOLE and base & {"t_chest_core", "t_abdomen_core", "h_skull"} else []
    pts = {n: (M[n][0] @ X[n][:3, :3].T + X[n][:3, 3], M[n][1]) for n in base}
    best = None
    for v, (az, el) in VIEWS.items() if name not in LOOK else [(LOOK[name], VIEWS[LOOK[name]])]:
        if twin and az < 0 and name not in LOOK:
            continue                                                 # nhìn từ phía phải thì mảnh bên phải che mất mảnh đang nói tới
        R, px, off, bad, far = flat.view(az, el), 1.0, {n: np.zeros(3) for n in base}, 0.0, 0.0
        if name in APART:
            for n, a in APART[name].items():
                off[n] = off[n] + np.array(a, float)
        there = base - moving
        sil = {n: shade(n, v, R, X[n], pts[n]) for n in base}
        cen = np.round((R @ np.mean([(pts[n][0].min(0) + pts[n][0].max(0)) / 2 for n in base], axis=0))[:2])

        def union(names, grow=0):
            U = np.zeros((900, 900), bool)
            for n in names:
                m, lo = sil[n]
                p = (R @ off[n])[:2] + lo - cen
                r, c = int(round(450 - p[1])) - m.shape[0], int(round(p[0])) + 450
                U[r:r + m.shape[0], c:c + m.shape[1]] |= m
            return flat.nd.binary_dilation(U, iterations=grow) if grow else U
        gone = []                                                    # (nhóm, hướng, quãng đã dời) của các bước trước trong công đoạn
        for q, d in moves:
            rest = there - set(q)
            if rest:
                mine = np.concatenate([pts[n][0] for n in q])
                least = max([g for p, e, g in gone if not set(p) & set(q) and flat.same_way(np.concatenate([pts[n][0] for n in p]), mine, e, d)], default=0) + 8
                A, B = union(q), union(rest, 3)
                s2 = (R @ d)[:2]
                over = []
                for D in range(least, least + 77, 4):
                    dx, dy = (int(round(x)) for x in s2 * D)
                    over.append((np.roll(A, (-dy, dx), (0, 1)) & B).sum() / A.sum())
                over = np.array(over)
                j = int(np.flatnonzero(over <= over.min() + 0.02)[0])
                for n in q:
                    off[n] = off[n] + (least + 4 * j) * d
                gone.append((q, d, least + 4 * j))
                bad += over[j]
                far += least + 4 * j
            there |= set(q)
        score = 150 * bad + far + (0 if v == MAIN else 6)
        if best is None or score < best[0]:
            best = (score, v, off)
    _, v, off = best
    place = {}
    for n in sorted(base):
        W = X[n].copy()
        W[:3, 3] += off[n]
        place[n] = dict(M=W.tolist(), new=n not in seen, moved=bool(np.linalg.norm(off[n]) > 0))
    return dict(name=name, view=v, az_el=VIEWS[v], place=place, twin=twin, moves=[dict(parts=q, d=d.tolist()) for q, d in moves])


AZ, EL = 25, 5                                                       # hướng của hình tách lớp cả thân dưới
LIFT = {"Đùi": (165, 45), "Gối": (165, 0), "Ống chân": (165, -45), "Cổ chân và bàn chân": (165, -95), "Hông": (75, 95), "Khung chậu": (0, 150)}      # dời cả cụm: ra ngoài, lên
CORE = ("pelvis_frame", "thigh_bone", "knee_block", "shin_bone", "ankle_cross", "foot_base", "hip_yoke")


def explode_all(M, PT):
    """Chỗ tách rời của cả thân dưới: {khối: [x, y, z] mm} cho bên trái và khối giữa; bên phải đảo dấu x. Dời chỉ theo x và z.
    Bóng của mỗi khối gộp từ bên trái và ảnh gương của bên phải, nên nhìn từ AZ, EL thì không mảnh nào che mảnh nào."""
    g, w, h = 2.0, 1300.0, 900.0
    S, o = flat.Sheet(w, h, g), {}
    A, B = flat.view(AZ, EL), flat.view(-AZ, EL)
    ca, ce = np.cos(np.radians(AZ)), np.cos(np.radians(EL))
    mid = {n for n in PT if PT[n]["copies"] == 1}

    def shadow(n):
        V, t = M[n]
        (a, p), (b, q) = flat.mask(V, t, A, 1 / g, 3.0), flat.mask(V, t, B, 1 / g, 3.0)
        lo = np.minimum(p, q)
        k = [np.round((x - lo) / g).astype(int) for x in (p, q)]
        H, W = max(a.shape[0] + k[0][1], b.shape[0] + k[1][1]), max(a.shape[1] + k[0][0], b.shape[1] + k[1][0])
        m = np.zeros((H, W), bool)
        for x, (c, r) in zip((a, b), k):
            m[H - r - x.shape[0]:H - r, c:c + x.shape[1]] |= x
        return m, lo
    rank = lambda n: (n not in mid, n not in CORE, -int(PT[n]["layer"][0]), -PT[n]["volume"])
    half = False
    for n in sorted(PT, key=rank):
        m, lo = shadow(n)
        if n not in mid and not half:
            S.block(0, 0, w / 2 + 2, h)                              # nửa trái của robot nằm bên phải hình
            half = True
        L = np.array(LIFT[PT[n]["module"]]) * [ca, ce]
        d = PT[n]["out"]
        d = np.array([-d[0], d[2]]) if d else None
        home = lo + [w / 2, 300] + L
        if n in mid:                                                 # khối giữa chỉ lên xuống
            d = np.array([0, 1.0 if n in ("pelvis_frame", "waist_servo", "waist_horn", "waist_key", "rear_plate", "stand_tube", "stand_plug") else -1.0])
        at = S.place(m, home, d, side=1000 if n in mid else 1.5)
        if at is None:
            raise SystemExit(f"DỪNG: hết chỗ tách cho {n}")
        e = at - home + L
        o[n] = [0.0 if n in mid else round(-e[0] / ca, 1), 0.0, round(e[1] / ce, 1)]
    return o


# chỉnh tay theo tên công đoạn trong texts.STEPS: dời hẳn một mảnh (mm); hướng nhìn
APART = {"Cụm cổ chân (làm trên bàn)": {n: (0, 0, -16) for n in ("ball_stud_up", "ball_stud_lo")},      # hai chốt bi ép vào trụ bàn chân, nên hạ theo trụ
         "Chuẩn bị vỏ đùi (làm trên bàn)": {n: (81, 20, -17) for n in ("thigh_shell_inner", "arch_side_in")}, "Vòng đen vào nửa vỏ (làm trên bàn)": {n: (81, 20, -17) for n in ("shin_half_inn", "collar_half_inn")},      # tách hai nửa vỏ, để thấy mảnh nhỏ nào vào nửa nào
         "Mặt bích và trục gập hông (làm trên bàn)": {n: (-4.2, -0.6, -23.6) for n in ("flange_pin_3", "flange_pin_2")}}      # hai chốt ép vào mặt bích, nên hạ theo mặt bích
LOOK = {"Mũi giáo sau đùi": "sau, phía ngoài", "Khi robot rời giá đỡ: nút che": "sau, phía ngoài",      # mảnh vào từ phía sau: nhìn từ trước thì khuất
        "Servo nghiêng hông": "trước, phía ngoài"}                    # nhìn từ phía trong thì mũi tên chỉ nhầm vào tay quay servo eo


def main():
    if lost := {*APART, *LOOK} - {s[0] for s in T.STEPS}:
        raise SystemExit(f"DỪNG: APART, LOOK có tên công đoạn không còn: {lost}")
    from importlib import import_module
    sys.path[:0] = [str(P.ROOT / "docs/R&D/leg-sliding/build"), str(P.ROOT / "docs/vipla/tools/armor-modules")]
    carbon_uv = import_module("assemble").carbon_uv                  # chỉ dùng hàm; không ghi gì trong docs/R&D
    check_texts()
    (CACHE / "mesh").mkdir(parents=True, exist_ok=True)
    C, M, D, out = P.codes(), {}, exit_of(), {}
    for n in P.MAN:
        V, t, lab, paint = read(n)
        M[n] = (V.astype(float), t)
        np.savez(CACHE / f"mesh/{n}.npz", v=V, t=t, lab=lab, **(dict(uv=carbon_uv(V)) if "carbon" in paint.values() else {}))
        F, g, p = frame(n), P.group(n), P.MAN[n]
        q = V @ F.T
        a = V[t]
        o = dict(code=C[n], vn=P.VN[n], group=g, module=module(n), layer=layer(n), body=BODY[n], paint=paint, copies=p["copies"], frame=F.tolist(), size=np.ptp(q, axis=0).round(2).tolist(),
                 volume=float(np.einsum("ij,ij->i", a[:, 0], np.cross(a[:, 1], a[:, 2])).sum() / 6), held=T.HELD[n], out=D[n].tolist() if n in D else None, step=next((k for k, s in enumerate(T.STEPS) if s[1] and any(n in ORDER[i - 1]["parts"] for i in s[1])), None))
        if g in ("S", "CK"):
            kind, size, mat, work, _ = buy_list.spec(n)              # work: việc phải làm trước khi lắp (cắt tai servo, khoan lỗ, uốn dây)
            o["material"] = f"mua: {size}" if g == "S" else f"mua: {kind}, {mat}, {size}".replace("ổ bi, thép, ", "ổ bi ").replace("chốt thép, thép tôi cứng", "chốt thép tôi cứng").replace("chốt thép, thép", "chốt thép")
            o["finish"] = work or "để nguyên"
            o["size"] = buy_list.Solid(n).box.round(2).tolist()      # món mua: dài × rộng × dày của hộp nhỏ nhất, vì nhiều món nằm chéo
        else:
            o["material"] = f"resin {P.RESIN(n)}, {P.resin_kind(n)}"
            o["finish"] = FINISH[p["colour"]] if n not in RELIEF else FINISH["black"]
            extra = [FINISH[c] for c in dict.fromkeys(paint.values()) if FINISH[c] != o["finish"]]
            if n in P.GLASS:
                o["finish"] = "đen bóng như kính"
            o["finish"] += f"; vùng {', '.join(extra)}" if extra else ""
        out[n] = o
    (CACHE / "parts.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(out), "khối; module:", {m: sum(o["module"] == m for o in out.values()) for m in T.MODULE}, flush=True)
    if P.WHOLE:                                                      # cả robot: bản đồ các cụm lớn thay cho hình tách từng khối
        unit = {b: u for u, (_, q, _) in enumerate(upper.UNITS) for b in q}
        (CACHE / "map.json").write_text(json.dumps(dict(units=[dict(name=a, move=d, parts=[n for n in P.MAN if unit[BODY[n]] == u and n != "stand_tube"]) for u, (a, _, d) in enumerate(upper.UNITS)]), ensure_ascii=False), encoding="utf-8")
    else:
        X = explode_all(M, out)
        (CACHE / "explode.json").write_text(json.dumps(dict(az=AZ, el=EL, move=X)), encoding="utf-8")
        print("tách lớp: xa nhất", max(np.hypot(v[0], v[2]) for v in X.values()).round(), "mm", flush=True)
    seen, scenes = set(), []
    for k, s in enumerate(T.STEPS):
        if not s[1]:
            continue
        q = step_scene(k, M, seen)
        seen |= set(q["place"])
        scenes.append(dict(k=k, **q))
        print(k, s[0], "|", q["view"], "|", len(q["place"]), "mảnh, mới", sum(v["new"] for v in q["place"].values()), flush=True)
    (CACHE / "steps.json").write_text(json.dumps(scenes, ensure_ascii=False), encoding="utf-8")


FINISH = {"white": "trắng bóng", "gold": "vàng ánh kim", "carbon": "carbon", "black": "đen mờ", "mesh": "đen hạt mịn", "gunmetal": "kim loại tối", "light": "kim loại sáng", "steel": "màu thép"}

if __name__ == "__main__":
    main()
