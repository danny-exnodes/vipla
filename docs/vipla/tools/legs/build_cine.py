# Kiểu "bom tấn": mọi mảnh hiện ra lơ lửng quanh khung, rồi bay vào ráp từng mảnh, có tia lửa, loé viền, rung máy. Chạy bởi build_blend.py -- cine.
# Cả chân được vẽ sẵn bằng nét bản vẽ (blueprint_lines.py); máy quay đứng yên, ráp ở đâu thì tiến vào chỗ đó, kể cả mặt sau.
# Mảnh bay tự do trong không gian, nhưng đoạn cuối luôn đi theo HƯỚNG LẮP THẬT của mảnh đó (assembly-path.json). Bỏ vít và chỗ trám.
import random
import types

FPS, LEAD = 30, 270
# (khối, bước lấy hướng lắp, giãn tới mảnh sau) — khung → servo → thanh → vỏ → gối → cổ chân → bàn chân → đùi → ghép gối → giáp ngoài
FRAME = [("ankle_servo_lower", 17, 14), ("ankle_servo_upper", 19, 14), ("ankle_horn_lower", 22, 7), ("ankle_rod_lower", 20, 9), ("ankle_horn_upper", 25, 7), ("ankle_rod_upper", 21, 9), ("servo_clamp_mid", 25, 9), ("servo_clamp_top", 29, 0)]
SHELL = [("shin_shell", None, 0), ("calf_strip", 32, 12), ("ankle_core", 33, 0)]
LOWER = [("cup_liner_out", 39, 6), ("cup_liner_inn", 40, 7), ("knee_post_frame", 43, 6), ("knee_post_insert", 44, 9),
         ("knee_block", 49, 9), ("knee_barrel_gap", 45, 5), ("knee_barrel", 46, 5), ("knee_link_bar", 47, 5), ("knee_drum_out", 48, 6), ("knee_pin_lower", 50, 6), ("knee_skirt", 51, 14),
         ("ankle_cross", 55, 6), ("ball_stud_up", 55, 0), ("ball_stud_lo", 55, 5), ("foot_riser", 52, 6), ("ankle_pin_roll", 53, 5), ("ankle_column", 54, 6), ("ankle_pin_pitch", 62, 5), ("ankle_hub_out", 63, 4), ("ankle_hub_in", 66, 4), ("ankle_disc_out", 65, 5), ("ankle_disc_in", 68, 10),
         ("foot_core", 79, 7), ("foot_base", 69, 6), ("foot_disc_out", 70, 4), ("foot_disc_in", 71, 5), ("foot_strap", 72, 6), ("heel_shell", 75, 6), ("heel_tab", 76, 5), ("instep_plate", 74, 7), ("sole_welt", 77, 5), ("sole_outsole", 78, 8), ("toe_cap", 73, 0)]
THIGH = [("knee_servo", 0, 14), ("knee_horn", 2, 8), ("knee_link", 3, 0), ("link_sleeve", 3, 9), ("thigh_inner_black", 5, 12), ("front_plate", 6, 7), ("slide_rod_1", 7, 4), ("slide_rod_2", 8, 7), ("thigh_gap", 9, 6), ("thigh_carbon_rear", 10, 10), ("thigh_carbon_front", 12, 10),
         ("hip_strut", 14, 8), ("thigh_shell_inner", 15, 0), ("arch_side_in", 15, 12), ("thigh_gold", 16, 0)]
OUTER = [("knee_pin_upper", 82, 7), ("link_dowel", 83, 6), ("slide_wire", 84, 6), ("wire_stop", 85, 9), ("thigh_shell_outer", 86, 0), ("arch_side_out", 86, 0), ("hip_well", 86, 0), ("thigh_slot", 86, 16), ("knee_hub_out", 87, 5), ("knee_hub_in", 88, 5), ("carrier_out", 89, 5), ("carrier_in", 90, 5), ("knee_drum_in", 90, 6),
         ("knee_disc_out", 92, 7), ("knee_disc_in", 94, 9), ("hip_disc", 97, 12), ("knee_cap", 95, 0)]
FOLLOW = {"calf_strip": "thigh", "arch_side_in": "thigh_shell_inner", "arch_side_out": "thigh_shell_outer", "hip_well": "thigh_shell_outer", "thigh_slot": "thigh_shell_outer", "link_sleeve": "knee_link", "ball_stud_up": "ankle_cross", "ball_stud_lo": "ankle_cross"}
FOLLOW.pop("calf_strip")                                               # dải carbon bay riêng; các mảnh còn lại dính sẵn trên mảnh chủ, bay cùng
FLY, SLAM = 18, 5                                                       # khung bay, khung đóng
rnd = random.Random(7)
IDX = {n: i for g in (FRAME, SHELL, LOWER, THIGH, OUTER) for n, i, _ in g}


def glow_nodes():
    """Mọi vật liệu: viền loé cam khi alpha của màu vật < 1 (đóng khớp), xanh khi mới hiện (kênh đỏ thấp)."""
    for m in {m for o in OBJ.values() for m in o.data.materials}:
        m.cycles.emission_sampling = "NONE"                            # không coi hàng triệu tam giác là đèn: dựng cây đèn mất hàng phút CPU
        N, K = m.node_tree.nodes, m.node_tree.links
        out = next(n for n in N if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
        base = out.inputs["Surface"].links[0].from_socket
        oi, lw, em, ad = (N.new("ShaderNode" + k) for k in ("ObjectInfo", "LayerWeight", "Emission", "AddShader"))
        lw.inputs["Blend"].default_value = 0.35
        a, b = N.new("ShaderNodeMath"), N.new("ShaderNodeMath")
        a.operation, b.operation = "SUBTRACT", "MULTIPLY"
        a.inputs[0].default_value = 1.0
        K.new(oi.outputs["Alpha"], a.inputs[1])
        K.new(a.outputs[0], b.inputs[0])
        c = N.new("ShaderNodeMath")
        c.operation = "MULTIPLY_ADD"                                   # viền mạnh, giữa mặt yếu
        c.inputs[1].default_value, c.inputs[2].default_value = 7.0, 0.35
        K.new(lw.outputs["Facing"], c.inputs[0])
        K.new(c.outputs[0], b.inputs[1])
        K.new(oi.outputs["Color"], em.inputs["Color"])
        K.new(b.outputs[0], em.inputs["Strength"])
        K.new(base, ad.inputs[0])
        K.new(em.outputs[0], ad.inputs[1])
        K.new(ad.outputs[0], out.inputs["Surface"])


def emissive(name, k):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.cycles.emission_sampling = "NONE"
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    o, e, i, u = (N.new("ShaderNode" + q) for q in ("OutputMaterial", "Emission", "ObjectInfo", "Math"))
    u.operation, u.inputs[1].default_value = "MULTIPLY", k
    L.new(i.outputs["Color"], e.inputs["Color"])
    L.new(i.outputs["Alpha"], u.inputs[0])
    L.new(u.outputs[0], e.inputs["Strength"])
    L.new(e.outputs[0], o.inputs["Surface"])
    return m


def spark_mesh(seed, n):
    """n tia mảnh toả từ gốc; phóng to vật = tia bắn ra."""
    r = random.Random(seed)
    V, F = [], []
    for _ in range(n):
        d = np.array([r.gauss(0, 1), r.gauss(0, 1), r.gauss(0.25, 0.9)])
        d /= np.linalg.norm(d)
        a = np.cross(d, [0.3, 0.5, 0.8])
        a /= np.linalg.norm(a)
        b = np.cross(d, a)
        s, l, w = r.uniform(0.45, 1.0), r.uniform(0.05, 0.2), r.uniform(0.006, 0.014)
        k = len(V)
        V += [d * s + a * w, d * s - a * w * 0.5 + b * w * 0.87, d * s - a * w * 0.5 - b * w * 0.87, d * (s + l)]
        F += [(k, k + 1, k + 3), (k + 1, k + 2, k + 3), (k + 2, k, k + 3), (k, k + 2, k + 1)]
    me = bpy.data.meshes.new(f"tia_{seed}")
    me.from_pydata([v.tolist() for v in V], [], F)
    return me


def tubes(name, seg, r):
    """Mỗi đoạn thẳng thành một ống ba cạnh mảnh. Không dùng hair curves: Cycles OptiX treo khi máy quay chuyển động (Blender 5.3)."""
    A, d = seg[:, 0].astype(float), (seg[:, 1] - seg[:, 0]).astype(float)
    d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    x = np.cross(d, np.where(np.abs(d[:, 2:3]) < 0.8, [[0, 0, 1.0]], [[1.0, 0, 0]]))
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    y = np.cross(d, x)
    w = [(math.cos(t) * x + math.sin(t) * y) * r[:, None] for t in (0.5, 0.5 + 2.0944, 0.5 + 4.18879)]
    V = np.stack([seg[:, e] + q for e in (0, 1) for q in w], 1).reshape(-1, 3) * U
    T = np.array([(0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4), (2, 0, 3), (2, 3, 5)])
    T = (np.arange(len(seg))[:, None, None] * 6 + T).reshape(-1, 3)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(T.size)
    me.loops.foreach_set("vertex_index", T.astype(np.int32).ravel())
    me.polygons.add(len(T))
    me.polygons.foreach_set("loop_start", np.arange(0, T.size, 3, dtype=np.int32))
    me.update(calc_edges=True)
    return me


def keycol(o, F, C):
    for f, c in zip(F, C):
        o.color = c
        o.keyframe_insert("color", frame=f)


def cine():
    I = np.eye(4)
    glow_nodes()
    LEG = ["shin_bone", "thigh_bone"] + [n for g in (FRAME, SHELL, LOWER, THIGH, OUTER) for n, *_ in g]
    assert len(set(LEG)) == len(LEG)
    left_out = [n for n in PT if n not in LEG and PT[n]["group"] != "V"]
    show_plug = [n for n in left_out if PT[n]["group"] == "B"]          # chỗ lấp trên vỏ ống chân: gắn liền vỏ để không thấy lỗ
    assert set(left_out) == set(show_plug), set(left_out) - set(show_plug)
    for n in show_plug:
        FOLLOW[n] = "shin_shell"
    ALL = LEG + show_plug
    for (s, n), o in OBJ.items():
        if n not in ALL:
            o.hide_render = o.hide_viewport = True
    LIFT = 6.0                                                          # đế cách sàn bóng một chút để thấy phản chiếu
    for s in "LR":
        TOP[s].location.z = LIFT * U
    HANG = 112.0                                                        # treo chân trái lên khi ráp: vỏ ống chân luồn vào khung từ bên dưới; ráp xong thì dậm xuống sàn
    HR = 46.0                                                           # chân phải ráp nhanh, treo thấp hơn
    zs = {s: {1: LIFT} for s in "LR"}
    K = {k: Track(o) for k, o in OBJ.items() if k[1] in ALL}
    COL = {k: {} for k in K}
    ev, booms, cam_keys, cuts = [], [], [], []
    ICE, HOT = (0.10, 0.55, 1.0), (1.0, 0.42, 0.08)

    def show(k, f, on):
        K[k].vis[int(f)] = 0 if on else 1

    def col(k, f, c, a):
        COL[k][int(round(f))] = (*c, a)

    def birth(k, f, pop=True):
        show(k, 1, False) if 1 not in K[k].vis else None
        show(k, f, True)
        if pop:
            K[k].sc.update({f - 1: 0.02, f: 0.02, f + 7: 1.08, f + 11: 1.0})
        col(k, f - 1, ICE, 1.0)
        col(k, f, ICE, 0.0)
        col(k, f + 16, ICE, 1.0)

    def orbits(names, ax, z0, z1, r0, seed=0):
        """Đám mảnh quay quanh trục ax: khung, servo vòng trong, giáp vòng ngoài; rải theo góc vàng, không mảnh nào chạm sàn."""
        o = {}
        for i, n in enumerate(names):
            size = np.ptp(BOX[n], axis=0).max()
            r = r0 * {"A": 0.78, "S": 0.72, "CK": 0.86}.get(PT[n]["group"], 1.0) + 0.30 * size
            z = max(z0 + (z1 - z0) * ((i * 0.7549 + 0.13) % 1.0), size * 0.55 + 6)
            o[n] = (r, math.radians(137.508 * i + 20 + 50 * seed), z, np.array([rnd.gauss(0, 1) for _ in range(3)]), rnd.uniform(35, 80), rnd.uniform(-0.5, 0.5))

        def at(n, f, w=0.42):
            if n in FOLLOW:
                return at(FOLLOW[n], f, w)
            r, a, z, v, tilt, k = o[n]
            a += math.radians(w * f)
            p = np.array([ax[0] + r * math.cos(a), ax[1] + r * math.sin(a), z + 2.0 * math.sin(f / 17 + 9 * k)])
            M = np.array(Matrix.Rotation(math.radians(tilt * 0.35 + 0.35 * f * k), 4, Vector(v.tolist()).normalized()))
            M[:3, 3] = p - M[:3, :3] @ MID[n]
            return M
        return at

    # điểm bao của từng khối (cực trị theo 90 hướng): đo hình chiếu sát hơn hộp bao
    g_ = np.arange(90) + 0.5
    DIR = np.stack([np.cos(np.pi * (1 + 5 ** 0.5) * g_) * np.sqrt(1 - (1 - 2 * g_ / 90) ** 2), np.sin(np.pi * (1 + 5 ** 0.5) * g_) * np.sqrt(1 - (1 - 2 * g_ / 90) ** 2), 1 - 2 * g_ / 90], 1)
    SUP = {}
    for n in ALL:
        v = np.empty(len(ME[n].vertices) * 3)
        ME[n].vertices.foreach_get("co", v)
        v = v.reshape(-1, 3) / U + MID[n]
        SUP[n] = v[np.unique((v @ DIR.T).argmax(0))]
    sup = lambda n, M: SUP[n] @ M[:3, :3].T + M[:3, 3]
    MIR = np.diag([-1.0, 1, 1, 1])

    def leave(names, t):
        """Khung mà từng mảnh rời chỗ chờ, đúng nhịp của run()."""
        o = {}
        for n, _, gap in names:
            o[n] = t
            t += gap
        return o

    def spread(f0, az, el, c3, out, core, floor, side="L", near=6.0, clear=8.0, depth=(8, 24), zc=0.0, xc=0.0, aspect=1.26):
        """Chỗ chờ của các mảnh trên mặt phẳng hình của một góc máy cố định: không che cụm đang ráp, không che nhau, luôn ở phía sau.
        out: {mảnh: khung rời đi}; core: [(từ khung, tới khung, điểm)] là vật cần chừa ra; c3: tâm vùng đang ráp; floor: cao độ sàn trong hệ chân."""
        q = 2.0                                                         # ô lưới, mm
        X0, Z0, NX, NZ = -400.0, -300.0, 401, 301
        sg = MIR if side == "R" else I
        R = view(az, el)
        C = np.stack([R[0], -R[2], R[1]], 1)                            # cột: phải, ra xa máy, lên
        XX, ZZ = np.meshgrid(X0 + q * np.arange(NX), Z0 + q * np.arange(NZ), indexing="ij")
        base = ZZ * R[1][2] + c3[2] < floor + 3                         # dưới sàn
        used, slot = np.zeros((NX, NZ), bool), {}

        def busy(t):
            g = base.copy()
            for a, b, P in core:
                if a - 26 <= t <= b:
                    x, z = (P - c3) @ R[0], (P - c3) @ R[1]
                    g |= (XX > x.min() - q) & (XX < x.max() + q) & (ZZ > z.min() - q) & (ZZ < z.max() + q)
            return g

        def hits(G, w, h):
            """Số ô bận trong hình chữ nhật w × h tâm tại mỗi ô."""
            A = np.pad(G.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
            a, c = int(math.ceil(w / 2 / q)), int(math.ceil(h / 2 / q))
            i, k = np.arange(NX), np.arange(NZ)
            i0, i1, k0, k1 = np.clip(i - a, 0, NX), np.clip(i + a + 1, 0, NX), np.clip(k - c, 0, NZ), np.clip(k + c + 1, 0, NZ)
            r = A[np.ix_(i1, k1)] - A[np.ix_(i0, k1)] - A[np.ix_(i1, k0)] + A[np.ix_(i0, k0)]
            r[:a], r[NX - a:], r[:, :c], r[:, NZ - c:] = 1, 1, 1, 1
            return r
        r_ = random.Random(len(out) + int(f0))
        acc = busy(f0)
        for t in range(int(f0), int(max(out.values())) + 9, 8):         # cụm chính choán chỗ nào trong lúc mảnh còn chờ thì chừa chỗ đó
            acc |= busy(t)
        for n in sorted(out, key=lambda n: -np.prod(np.ptp(np.concatenate([SUP[m] for m in ALL if m == n or FOLLOW.get(m) == n]) @ sg[:3, :3] @ R[:2].T, axis=0))):   # mảnh lớn chọn chỗ trước
            tilt = [math.radians(r_.choice((-1, 1)) * r_.uniform(5, 14)) for _ in range(3)]
            ph = r_.uniform(0, 6)
            m0 = (sg @ np.r_[MID[n], 1])[:3]
            Pn = np.concatenate([SUP[m] for m in ALL if m == n or FOLLOW.get(m) == n]) @ sg[:3, :3] - m0
            Q = lambda f, tilt=tilt, ph=ph: np.array(Matrix.Rotation(tilt[0] + 0.10 * math.sin(f / 23 + ph), 3, "X") @ Matrix.Rotation(tilt[1] + 0.12 * math.sin(f / 31 + 2 * ph), 3, "Y") @ Matrix.Rotation(tilt[2] + 0.12 * math.sin(f / 27 + 3 * ph), 3, "Z"))
            E = np.concatenate([Pn @ C @ Q(f).T for f in range(0, 200, 14)])
            w, h, ox, oz = np.ptp(E[:, 0]) + 2, np.ptp(E[:, 2]) + 3, (E[:, 0].max() + E[:, 0].min()) / 2, (E[:, 2].max() + E[:, 2].min()) / 2
            bad = hits(acc, w + 2 * clear, h + 2 * clear) + hits(used, w + 2 * near, h + 2 * near)
            v = (sg[:3, :3] @ spear(n, IDX[n])) if IDX.get(n) is not None else np.zeros(3)
            tx, tz = float((m0 + 30 * v - c3) @ R[0]), float((m0 + 30 * v - c3) @ R[1])          # chờ ở phía miệng lắp
            cost = ((np.abs(XX - xc) / aspect) ** 5 + np.abs(ZZ - zc) ** 5) ** 0.2 + 0.25 * np.hypot(XX - tx, ZZ - tz) + 1e6 * (bad > 0)
            i, k = np.unravel_index(cost.argmin(), cost.shape)
            assert cost[i, k] < 1e6, ("hết chỗ", n)
            x, z = XX[i, k], ZZ[i, k]
            used |= (np.abs(XX - x) <= w / 2) & (np.abs(ZZ - z) <= h / 2)
            slot[n] = (x - ox, z - oz, r_.uniform(*depth), Q, ph, m0)

        def at(n, f):
            if n in FOLLOW:
                return at(FOLLOW[n], f)
            x, z, y, Q, ph, m0 = slot[n]
            M = np.eye(4)
            M[:3, :3] = C @ Q(f) @ C.T
            M[:3, 3] = c3 + C @ np.array([x, y, z + 0.8 * math.sin(f / 19 + ph)]) - M[:3, :3] @ m0
            return sg @ M @ sg
        at.back = lambda f: -(sg[:3, :3] @ R[2])                        # hướng ra xa máy quay
        return at

    def spear(n, i):
        """Hướng rút ra thật ở cuối đường lắp của mảnh, độ dài 1."""
        n = FOLLOW.get(n, n)
        if i is None:
            return np.array([0, -0.5, 0.87])
        c = MID[n]
        e = lambda M: M[:3, :3] @ c + M[:3, 3]
        P = [m4(q[n]) for q in STEPS[i]["path"]]
        v = next((e(M) - e(P[-1]) for M in reversed(P) if np.linalg.norm(e(M) - e(P[-1])) > 3.0), e(P[0]) - e(P[-1]))
        return v / np.linalg.norm(v)

    def log(s, n, i, t0, t2, G, loud):
        """Ghi một cú đóng cho tia lửa, tiếng động và bảng mốc."""
        d = spear(n, i)
        big = np.ptp(BOX[n], axis=0).max()
        p = MID[n] + d * 0.25 * np.abs(np.ptp(BOX[n], axis=0) @ np.abs(d))
        p = (G @ np.r_[p, 1])[:3] * [1 if s == "L" else -1, 1, 1] + [0, 0, LIFT]
        ev.append(dict(so_manh=1 + sum(v == n and q in LEG for q, v in FOLLOW.items()), ten=n, ma=PT[n]["code"][s], vn=PT[n]["vn"], chan=s, bay=int(t0), dong=int(t2), co_mm=round(float(big), 1), manh=loud, vat={"G": "giap", "H": "giap", "S": "servo", "A": "khung"}.get(PT[n]["group"], "thep"), p=p.tolist(), d=(d * [1 if s == "L" else -1, 1, 1]).tolist()))

    def dock(s, n, i, at, f0, t0, ax, fly=FLY, slam=SLAM, G=I, loud=1.0, reach=None):
        """Mảnh rời quỹ đạo ở khung t0, bay vòng tới miệng lắp, rồi đập vào chỗ theo hướng lắp thật. G: chỗ đứng tạm của cụm đang ráp."""
        k = (s, n)
        big = np.ptp(BOX[n], axis=0).max()
        m = FOLLOW.get(n, n)
        t1, t2 = t0 + fly, t0 + fly + slam
        for f in [*range(int(f0), int(t0), 3), t0]:
            K[k].key(f, at(n, f - f0))
        A, d = at(n, t0 - f0), spear(n, i)
        B = tr(d * (reach or 16 + 0.25 * np.ptp(BOX[m], axis=0).max()))
        c = MID[m]
        ca, cb = (A @ np.r_[c, 1])[:3], (G @ B @ np.r_[c, 1])[:3]
        out = np.r_[cb[:2] - ax, 0]
        out = out / max(np.linalg.norm(out), 1e-6)
        bk = at.back(t1) if hasattr(at, "back") else np.zeros(3)
        z_ = min(1.0, np.linalg.norm(ca - cb) / 130)                    # cảnh gần, quãng bay ngắn thì vòng nhỏ lại
        mid = (ca + cb) / 2 + z_ * (out * (26 if out @ bk > -0.2 else 6) + np.array([0, 0, 12.0]) + bk * (34 if d @ bk > -0.3 else 0))   # bay vòng phía sau, trừ mảnh phải lắp từ phía trước
        for j in range(1, 11):
            u = ease(j / 10)
            M = lerp(A, G, u)
            M[:3, 3] = (1 - u) ** 2 * ca + 2 * u * (1 - u) * mid + u * u * cb - M[:3, :3] @ c
            K[k].key(t0 + fly * j / 10, M)
        for j in range(1, slam + 1):                                   # nhanh dần rồi đập
            K[k].key(t1 + j, G @ tr(B[:3, 3] * (1 - (j / slam) ** 2.4)))
        col(k, t2 - 1, HOT, 1.0)
        col(k, t2, HOT, 0.0 if s == "R" else 0.80 if n == "knee_cap" else 0.55)                      # máy ở gần: loé vừa phải, không cháy trắng mặt giáp
        col(k, t2 + 11, HOT, 1.0)
        if n not in FOLLOW:
            log(s, n, i, t0, t2, G, loud)
        return t2

    def run(names, at, f0, t, ax, s="L", **kw):
        last = t
        for n, i, gap in names:
            last = max(last, dock(s, n, i, at, f0, t, ax, **kw))
            t += gap
        return last

    def pulse(keys, f, a=0.45):
        for k in keys:
            col(k, f - 1, (0.15, 0.6, 1), 1.0)
            col(k, f + 1, (0.15, 0.6, 1), a)
            col(k, f + 20, (0.15, 0.6, 1), 1.0)

    def chapter(f0, f1, wide, tight, az, el, fw=0.0, ft=1.0, slack=1.04):
        """Máy quay của một chương: khung rộng ôm trọn đám mảnh, tiến dần tới khung hẹp ôm trọn cụm đã ráp."""
        V = lambda a, b: [(z, e) for z in np.linspace(a, b, 5) for e in sorted(set(el))]
        zf = lambda u: az[0] + (az[1] - az[0]) * u
        Tw, Dw = fit(np.concatenate(wide) + [0, 0, LIFT], V(zf(0), zf(max(ft, 0.5))), lens=60.0)
        Tt, Dt = fit(np.concatenate(tight) + [0, 0, LIFT], V(zf(ft * 0.8), zf(1)), lens=60.0)
        Dt = min(Dt * slack, max(Dw, Dt))
        for f in range(f0, f1 + 1):
            x = (f - f0) / (f1 - f0)
            u = ease(min(1, max(0, (x - fw) / (ft - fw))))
            cam_keys.append((f, Tw + (Tt - Tw) * u, Dw + (Dt - Dw) * u, zf(x), el[0] + (el[1] - el[0]) * x))
        cuts.append(f1)
        SC.timeline_markers.new(f"cảnh {len(cuts)}", frame=f0)

    mir = np.array([-1, 1, 1])
    axS, axT = MID["shin_bone"][:2], MID["thigh_bone"][:2]
    axL = (axS + axT) / 2
    full = np.concatenate([corners(n, I) for n in ALL])

    BT = MODE == "bullet"
    if BT:
        ctx = types.SimpleNamespace(**locals())
        END = bullet(ctx)
    else:
        # === 0. hai chân nguyên vẹn nổ tung thành từng mảnh
        C0, C0E = 1, 118
        at0 = {s: orbits([n for n in ALL if n not in FOLLOW], axL, 14, 236, 74, seed=(s == "R")) for s in "LR"}
        for (s, n), tk in K.items():
            tk.key(1, I)
            show((s, n), 1, True)
            tk.key(26, I)
            for j in range(1, 24):
                u = 1 - (1 - j / 23) ** 3.2
                f = 26 + (C0E - 26) * j / 23
                tk.key(f, lerp(I, at0[s](n, 0.6 * f), u))
            show((s, n), C0E + 1, False)
            tk.sc.update({1: 1.0, C0E: 1.0})                               # không có hai khoá này thì mảnh bị thu nhỏ sẵn từ khung 1
            col((s, n), 1, ICE, 1.0)
        pulse(K, 22, 0.35)
        booms.append(dict(f=26, manh=1.0))
        W0 = [corners(n, at0[s](n, 0.6 * f)) * (1 if s == "L" else mir) for s in "LR" for n in ALL for f in (60, 118)]
        chapter(C0, C0E, [full, full * mir, *W0], [full, full * mir, *W0], (-28, 6), (5, 8), slack=1.0)

        # dẫn vào: 9 giây trước cú nổ (khung −269 … 0), máy vòng chậm rồi nhanh dần cho khớp tốc độ của cảnh 0
        w0 = 34 / 117                                                       # tốc độ xoay của cảnh 0, độ mỗi khung
        az_ = lambda f: -28 - w0 * 150 * (1 - math.exp((f - 1) / 150))
        Tl, Dl = fit(np.concatenate([full, full * mir]) + [0, 0, LIFT], [(z, 5) for z in np.linspace(az_(1 - LEAD), -28, 7)], lens=60.0)
        T1, D1_ = cam_keys[0][1:3]
        for f in range(1 - LEAD, 1):
            u = ease((f + LEAD - 1) / LEAD)
            cam_keys.append((f, Tl + (T1 - Tl) * u, Dl + (D1_ - Dl) * u, az_(f), 5.0))
        cam_keys.sort(key=lambda q: q[0])

        # === bản vẽ nét của cả chân: hiện ra trước, mảnh nào ráp xong thì nét của mảnh đó tắt
        A0 = C0E + 1
        HOME = (35.0, 7.0)                                                 # góc nhà: trước, chếch ra ngoài chân trái
        INK = (0.10, 0.50, 1.0)
        bl = np.load(CACHE / "blueprint.npz")
        ink = emissive("net_ban_ve", 1.0)
        N_, L_ = ink.node_tree.nodes, ink.node_tree.links                   # nét cộng sáng vào hình phía sau, không bao giờ thành vạch đen
        ad, tp = N_.new("ShaderNodeAddShader"), N_.new("ShaderNodeBsdfTransparent")
        o_ = next(q for q in N_ if q.type == "OUTPUT_MATERIAL")
        L_.new(next(q for q in N_ if q.type == "EMISSION").outputs[0], ad.inputs[0])
        L_.new(tp.outputs[0], ad.inputs[1])
        L_.new(ad.outputs[0], o_.inputs["Surface"])
        bpc = coll("Bản vẽ")
        BP, BPK, BPZ, BPV = {}, {}, {}, {}
        outer = lambda n: PT[n]["group"] in "GH"
        dim_ = lambda n: 0.55 if outer(n) else 0.20                        # độ sáng nét khi chờ
        for n in LEG:
            E_, G_ = bl[n + "_e"], bl[n + "_g"]
            c = tubes("nét " + n, np.concatenate([E_, G_]), np.r_[np.full(len(E_), 0.13 if outer(n) else 0.09), np.full(len(G_), 0.06)])
            c.materials.append(ink)
            for q in "LR":
                o = BP[q, n] = bpy.data.objects.new(f"nét {n} ({q})", c)
                bpc.objects.link(o)
                o.parent = TOP[q]
                BPK[q, n], BPV[q, n], BPZ[q, n] = {1: 0.0}, {1: 1}, {}

        def draw(q, f, dur, names=LEG):
            """Nét hiện dần từ dưới lên, loé sáng rồi dịu xuống."""
            lo, hi = min(MID[n][2] for n in names), max(MID[n][2] for n in names)
            for n in names:
                t = int(f + dur * (MID[n][2] - lo) / (hi - lo))
                BPV[q, n].update({t: 0})
                BPK[q, n].update({t: 0.0, t + 3: 2.2, t + 16: dim_(n)})

        def ink_to(q, n, f, v, d=10):
            """Đổi độ sáng nét của một mảnh trong d khung."""
            k = BPK[q, n]
            last = k[max(x for x in k if x <= f)]
            k[f], k[f + d] = last, v

        def ink_off(q, n, f):
            for x in [x for x in BPK[q, n] if x > f - 4]:
                del BPK[q, n][x]
            BPK[q, n].update({f - 4: 0.6, f: 1.1, f + 9: 0.0})
            BPV[q, n][f + 10] = 1

        # nét kích thước, nhìn thẳng ở góc nhà; mọi số lấy từ mẫu
        Rh = view(*HOME)
        box_ = np.concatenate([sup(n, I) for n in LEG])
        ztop, zlow = box_[:, 2].max(), box_[:, 2].min()
        base = np.r_[axL, 0.0]
        pt = lambda x, z: base + Rh[0] * x + np.array([0, 0, z])
        BFONT = bpy.data.fonts.load("C:/Windows/Fonts/bahnschrift.ttf")
        seg, lab = [], []
        w_ = (box_ - base) @ Rh[0]
        xl, xr = w_.min() - 26, w_.max() + 22
        seg += [(pt(xl, zlow), pt(xl, ztop)), *((pt(xl - 5, z), pt(w_.min() - 4, z)) for z in (zlow, ztop))]
        lab.append((f"{ztop - zlow:.0f} mm", pt(xl - 6, (ztop + zlow) / 2 - 5), 17, "RIGHT"))
        for n, a, b in (("knee_block", "KNEE", ("0\u201390\u00b0",)), ("ankle_pin_pitch", "ANKLE", ("PITCH \u00b118\u00b0", "ROLL \u00b19\u00b0"))):
            c = MID[n]
            x0 = (c - base) @ Rh[0]
            C_ = [c + Rh[0] * 13 * math.cos(t) + Rh[1] * 13 * math.sin(t) for t in np.linspace(0, 2 * math.pi, 49)]
            seg += [*zip(C_, C_[1:]), (c + Rh[0] * 13, pt(xr + 14, c[2]))]
            lab += [(a, pt(xr + 18, c[2] - 4), 17, "LEFT"), *((q, pt(xr + 18, c[2] - 19 - 14 * i), 12, "LEFT") for i, q in enumerate(b))]
        DIMS = [bpy.data.objects.new("kích thước", tubes("kích thước", np.array(seg), np.full(len(seg), 0.28)))]
        DIMS[0].data.materials.append(ink)
        for t, p_, h, al in lab:
            c = bpy.data.curves.new("chữ " + t, "FONT")
            c.body, c.font, c.size, c.align_x = t, BFONT, h * U, al
            c.materials.append(ink)
            o = bpy.data.objects.new("chữ " + t, c)
            M = np.eye(4)
            M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = Rh[0], Rh[1], Rh[2], p_ * U
            o.matrix_local = Matrix(M.tolist())
            DIMS.append(o)
        DW = np.concatenate([[p_ + Rh[0] * (-66 if al == "RIGHT" else 84) for _, p_, _, al in lab], np.array(seg).reshape(-1, 3)])   # điểm bao cho máy quay
        for o in DIMS:
            bpc.objects.link(o)
            o.parent = TOP["L"]

        def dims(spans):
            for o in DIMS:
                K_ = {1: 0.0}
                H_ = {1: 1}
                for a, b in spans:
                    K_ |= {a: 0.0, a + 10: 1.1, b - 8: 1.1, b: 0.0}
                    H_ |= {a: 0, b + 1: 1}
                keycol(o, sorted(K_), [(0.45, 0.80, 1.0, K_[x]) for x in sorted(K_)])
                for x, v in H_.items():
                    o.hide_render = bool(v)
                    o.keyframe_insert("hide_render", frame=x)

        # === kịch bản máy quay: mỗi cú máy đứng yên một góc, đi tới chỗ sắp ráp trong lúc các mảnh của cú đó hiện ra
        SHOT = []                                                          # (bắt đầu đi, tới nơi, tâm, cự ly, az, el, tên)
        done = []                                                          # [(khung, mảnh, tư thế)] đã nằm trong cụm bên trái

        def near_az(az):
            """Cùng một góc nhìn, chọn cách viết gần góc trước nhất: máy luôn đi đường ngắn, không quay trọn vòng."""
            return az - 360 * round((az - SHOT[-1][4]) / 360)

        def move(f, P, az, el, name, dur=None, slack=1.05, body=None):
            """body: cả chân; phần chân lọt vào khung theo chiều cao thì bề ngang cũng phải nằm trọn trong vùng hình, không lấn cột chữ."""
            az = near_az(az)
            T, D = fit(P, [(az, el)], lens=60.0)
            R = view(az, el)
            for _ in range(8 if body is not None else 0):
                q = (body - T) @ R.T
                z = D * slack - q[:, 2]
                on = (z > 20) & (np.abs(60 / 36 * 1920 * q[:, 1] / z) < 0.5 * 1080)
                u = 60 / 36 * q[on, 0] / z[on]                              # phần của bề ngang khung hình
                lo, hi = u.min(), u.max()
                w = max((hi - lo) / 2 / WIN["hw"], 1.0)
                p = (P - T) @ R.T
                up = 60 / 36 * p[:, 0] / (D * slack - p[:, 2])
                lo, hi = min(lo, up.min()), max(hi, up.max())               # mảnh chờ và chân cùng nằm trong vùng hình
                w = max((hi - lo) / 2 / WIN["hw"], 1.0)
                T = T + R[0] * (hi + lo) / 2 * D * slack / (60 / 36)
                D *= w
            dur = dur or 20 + int(abs(az - SHOT[-1][4]) * 0.12)
            SHOT.append((f, f + dur, T, D * slack, az, el, name))
            return f + dur

        def shot(f, names, az, el, name, G=I, zs_=LIFT, floor=0.0, first=-6, **kw):
            """Một cú máy: máy đi tới, mảnh hiện ra hai bên, rồi bay vào lần lượt. Trả về khung kết thúc."""
            az = near_az(az)
            mine = [n for n, *_ in names]
            lead_ = [n for n in mine if n not in FOLLOW]
            tgt = np.concatenate([sup(n, G) for n in mine])
            c3 = (tgt.min(0) + tgt.max(0)) / 2
            dur = 20 + int(abs(az - SHOT[-1][4]) * 0.12)
            t = f + dur + first
            out = leave(names, t)
            core = [(0, 9e9, sup(n, M)) for _, n, M in done] + [(out[n], 9e9, sup(n, G)) for n in mine]
            at = spread(f, az, el, c3, {n: out[n] for n in lead_}, core, floor, **kw)
            P = np.concatenate([tgt] + [sup(n, at(n, x)) for n in mine for x in (0, 40, 80, 120)] + [sup(n, G @ tr(12 * spear(n, i))) for n, i, _ in names]) + [0, 0, zs_]
            leg = np.concatenate([sup(n, G if G is not I and n not in G1 else I) for n in ALL]) + [0, 0, zs_]
            move(f, P, az, el, name, dur, body=leg)
            for j, n in enumerate(mine):
                birth(("L", n), f + 3 + 2 * j)
                ink_to("L", n, f + 4, 0.75 if np.ptp(BOX[n], axis=0).max() > 30 else 0.5)
            for n in LEG:                                                  # nét của giáp chưa tới lượt mờ đi để không rối chỗ đang ráp
                if n not in mine and not any(q == n for _, q, _ in done):
                    ink_to("L", n, f + 4, 0.10 if outer(n) else 0.05)
            e = run(names, at, f, t, c3[:2], G=G)
            for n in mine:
                t2 = out[n] + FLY + SLAM
                ink_off("L", n, t2)
                done.append((t2, n, G))
            return e + 6

        def wide(f, P, name, az=HOME[0], el=HOME[1], dur=None):
            """Về góc nhà, thấy trọn cả chân; nét chưa ráp sáng lại."""
            for n in LEG:
                if not any(q == n for _, q, _ in done):
                    ink_to("L", n, f + 6, dim_(n), 14)
            return move(f, P, az, el, name, dur)

        pick = lambda g, *w: [next((n, i, x[2]) for x in g for n, i in [(x[0], x[1])] if n == k) if isinstance(k, str) else (k[0], next(x[1] for x in g if x[0] == k[0]), k[1]) for k in w]
        whole = np.concatenate([sup(n, I) for n in ALL])
        hz = np.array([0, 0, LIFT + HANG])

        # === 1. ống chân, gối, cổ chân, bàn chân
        zs["L"].update({A0 - 1: LIFT, A0: LIFT + HANG})
        SHOT.append((A0, A0, *(lambda q: (q[0], q[1] * 1.06))(fit(np.concatenate([whole + hz, DW + hz]), [HOME], lens=60.0)), *HOME, "Bản vẽ"))
        draw("L", A0 + 2, 34)
        birth(("L", "shin_bone"), A0 + 74, pop=False)
        K["L", "shin_bone"].key(A0, I)
        ink_off("L", "shin_bone", A0 + 78)
        done.append((A0 + 74, "shin_bone", I))
        f = shot(A0 + 92, FRAME, 45, 6, "Khung ống chân", zs_=LIFT + HANG, floor=-HANG)
        # vỏ ống chân là một khối liền. Khung đứng yên, giáp ghép thẳng lên khung: vỏ luồn từ dưới lên theo đúng đường lắp thật (bước 34, nhìn từ khung),
        # rồi vòng cổ chân ghép vào dưới vỏ. Dải carbon kẹt phía trong cửa sổ của vỏ, chỉ vào được khi vỏ còn rỗng (đã thử), nên nằm sẵn trong vỏ.
        P34 = [{n: np.linalg.inv(m4(q["shin_bone"])) @ m4(q[n]) for n in q} | {"vo": np.linalg.inv(m4(q["shin_bone"]))} for q in STEPS[34]["path"]]
        inn = [n for n in P34[0] if n in ALL]
        H0 = f
        for n in inn:                                                  # thanh kéo cổ chân đung đưa theo đường luồn
            K["L", n].key(H0, I)
            K["L", n].key(H0 + 24, P34[0][n])
        AZ, EL = 140, 8
        ride = ["shin_shell", "calf_strip", *show_plug]
        trio = ["shin_shell", "calf_strip", "ankle_core"]
        Dv = P34[0]["vo"]
        tgt = np.concatenate([sup(n, I) for n in trio + show_plug + inn])
        low = np.concatenate([sup(n, Dv) for n in ride])
        c3 = (tgt.min(0) + tgt.max(0)) / 2
        turn = 20 + int(abs(near_az(AZ) - SHOT[-1][4]) * 0.12)
        P0, UP = H0 + turn + 8, 48
        HIT = P0 + UP
        s1 = HIT + 6
        at1 = spread(H0, AZ, EL, c3, {"ankle_core": s1}, [(0, 9e9, np.concatenate([tgt, low]))], -HANG)
        move(H0, np.concatenate([tgt, low] + [sup("ankle_core", at1("ankle_core", x)) for x in (0, 50, 100)]) + hz, AZ, EL, "Vỏ ống chân")
        move(P0 + 8, np.concatenate([tgt, sup("shin_shell", P34[84]["vo"]), sup("ankle_core", tr(26 * spear("ankle_core", 33)))] + [sup("ankle_core", at1("ankle_core", x)) for x in (0, 50, 100)]) + hz, AZ, EL, "Vỏ vào khung", dur=UP - 12)   # tiến sát theo vỏ, thấy rõ vỏ ôm lấy khung
        for j, n in enumerate(ride + ["ankle_core"]):
            birth(("L", n), H0 + 3 + 3 * min(j, 2))
        for n in LEG:                                                  # nét vẽ gần như tắt để thấy rõ giáp vào khung thật
            if not any(q == n for _, q, _ in done):
                ink_to("L", n, H0 + 4, 0.10 if n in trio else 0.04)
        for n in ride:
            K["L", n].key(H0, Dv)
        for n in inn + ride:
            for j in range(UP + 1):
                x = (j / UP) ** 1.4 * (len(P34) - 1)
                c = min(int(x), len(P34) - 2)
                q = n if n in inn else "vo"
                K["L", n].key(P0 + j, lerp(P34[c][q], P34[c + 1][q], x - c))
        log("L", "shin_shell", None, P0, HIT, I, 1.0)
        log("L", "calf_strip", 32, P0, HIT, I, 0.4)
        booms.append(dict(f=HIT, manh=0.9))
        pulse([("L", n) for n in inn + ride], HIT, 0.65)
        e2 = dock("L", "ankle_core", 33, at1, H0, s1, c3[:2], fly=22)
        ink_off("L", "shin_shell", HIT)
        ink_off("L", "calf_strip", HIT)
        ink_off("L", "ankle_core", e2)
        done += [(HIT, n, I) for n in ride] + [(e2, "ankle_core", I)]
        kw = dict(zs_=LIFT + HANG, floor=-HANG)
        f = shot(e2 + 10, pick(LOWER, ("cup_liner_out", 12), ("cup_liner_inn", 0)), 380, 32, "Khoá vỏ vào khung", **kw)   # hai miếng lót miệng ống chân giữ vỏ với khung: nhìn từ trước, hơi cao, thấy cả hai
        f = shot(f, pick(LOWER, "knee_post_frame", "knee_post_insert", "knee_block", "knee_barrel_gap", "knee_barrel", "knee_link_bar", "knee_drum_out", "knee_pin_lower"), 170, 20, "Gối", **kw)
        f = shot(f, pick(LOWER, "ankle_cross", ("ball_stud_up", 0), ("ball_stud_lo", 6), "foot_riser", "ankle_pin_roll", "ankle_column", "ankle_pin_pitch", ("ankle_hub_in", 13), ("ankle_disc_in", 0)), 265, 8, "Cổ chân", **kw)
        f = shot(f, pick(LOWER, "foot_core", ("foot_base", 7), ("foot_disc_in", 0)), 265, 16, "Bàn chân", **kw)
        f = shot(f, pick(LOWER, "foot_strap", "instep_plate", "toe_cap"), 340, 16, "Mu bàn chân", **kw)
        f = shot(f, pick(LOWER, ("ankle_hub_out", 6), ("ankle_disc_out", 8), ("foot_disc_out", 8), ("heel_shell", 8), ("heel_tab", 7), ("sole_welt", 8), ("sole_outsole", 0)), 470, 16, "Mặt ngoài, gót và đế", **kw)
        f = shot(f, pick(LOWER, ("knee_skirt", 0)), 400, 8, "Vạt gối", **kw)
        LAND = f + 22
        wide(f, np.concatenate([whole + hz, whole + [0, 0, LIFT]]), "Dậm sàn", dur=20)
        booms.append(dict(f=LAND, manh=1.0))
        G1 = [n for _, n, _ in done]
        pulse([("L", n) for n in G1], LAND)
        zs["L"].update({LAND - 10 + j: LIFT + HANG * (1 - (j / 10) ** 2) for j in range(11)})
        for e in ev:
            e["p"][2] += HANG
        A1 = LAND + 22

        # === 2. đùi, ráp ở vị trí tách lên trên khớp gối; nét đùi cũng tách lên theo
        B0 = A1 + 1
        ga = tr(-m4(STEPS[81]["path"][0]["shin_bone"])[:3, 3] * 0.62)
        G2 = ["thigh_bone"] + [n for n, *_ in THIGH]
        for n in LEG:
            if n not in G1:
                BPZ["L", n].update({1: np.zeros(3), B0: np.zeros(3), B0 + 18: ga[:3, 3]})
        birth(("L", "thigh_bone"), B0 + 14, pop=False)
        K["L", "thigh_bone"].key(B0, ga)
        ink_off("L", "thigh_bone", B0 + 20)
        done.append((B0 + 14, "thigh_bone", ga))
        kw = dict(G=ga)
        f = shot(B0 + 6, pick(THIGH, ("knee_servo", 0)), 435, 6, "Servo gối", first=2, **kw)
        f = shot(f, pick(THIGH, "knee_horn", "knee_link", "link_sleeve", ("thigh_inner_black", 0)), 280, 8, "Tay quay gối", **kw)
        f = shot(f, pick(THIGH, "front_plate", "slide_rod_1", "slide_rod_2", "thigh_gap", ("thigh_carbon_front", 0)), 325, 8, "Mặt trước đùi", **kw)
        f = shot(f, pick(THIGH, "thigh_carbon_rear", "hip_strut", "thigh_shell_inner", "arch_side_in", ("thigh_gold", 0)), 262, 8, "Mặt trong đùi", **kw)
        pulse([("L", n) for n in G2], f + 14)
        B1 = f + 4

        # === 3. đùi lao xuống khớp gối, rồi giáp ngoài
        D0 = B1 + 1
        up_ = np.concatenate([sup(n, ga) for n in G2])
        wide(D0, np.concatenate([whole, up_]) + [0, 0, LIFT], "Ghép gối")
        J = D0 + 56
        for n in G2:
            K["L", n].key(J - 10, ga)
            for j in range(1, 11):
                K["L", n].key(J - 10 + j, tr(ga[:3, 3] * (1 - (j / 10) ** 2.2)))
        for n in LEG:
            if n not in G1:
                BPZ["L", n].update({J - 10: ga[:3, 3], J: np.zeros(3)})
        done = [(t, n, I) for t, n, _ in done]
        booms.append(dict(f=J, manh=1.0))
        pulse([("L", n) for n in G1 + G2], J, 0.35)
        f = shot(J + 18, pick(OUTER, "knee_pin_upper", "slide_wire", ("wire_stop", 0)), 440, 8, "Chốt gối")
        f = shot(f, pick(OUTER, "thigh_shell_outer", "arch_side_out", "hip_well", ("thigh_slot", 18), ("hip_disc", 0)), 435, 6, "Giáp đùi ngoài")
        f = shot(f, pick(OUTER, ("knee_hub_out", 8), ("carrier_out", 8), ("knee_disc_out", 0)), 440, 6, "Đĩa gối ngoài")
        f = shot(f, pick(OUTER, ("link_dowel", 7), ("knee_hub_in", 7), ("carrier_in", 7), ("knee_drum_in", 7), ("knee_disc_in", 0)), 265, 6, "Đĩa gối trong")
        f = shot(f, pick(OUTER, ("knee_cap", 0)), 375, 6, "Nắp gối")
        e5 = f - 6
        booms.append(dict(f=e5 + 1, manh=0.9))
        wide(e5 + 8, np.concatenate([whole, DW]) + [0, 0, LIFT], "Chân trái xong", dur=26)
        pulse([("L", n) for n in ALL], e5 + 36)
        D1 = e5 + 84
        dims([(A0 + 30, A0 + 90), (e5 + 32, D1)])

        # === 4. chân phải: cơn bão mảnh quanh nét vẽ, ráp xong trong ba giây, máy đứng yên
        E0 = D1 + 1
        seq = [("shin_bone", None), ("thigh_bone", None)] + [(n, i) for g in (FRAME, SHELL, LOWER, THIGH, OUTER) for n, i, _ in g]
        side = {n: i for n, i in seq}
        order4 = [n for n, _ in seq] + show_plug
        lead = {}
        for j, n in enumerate(order4):
            lead.setdefault(FOLLOW.get(n, n), len(lead))
        hg, hr = np.array([0, 0, HR]), np.array([0, 0, LIFT + HR])
        T4_ = {n: E0 + 48 + int(1.35 * k) for n, k in lead.items()}
        c4 = np.array([0.25 * abs(axL[0]), axL[1], 125.0])
        A4 = (380.0, 7.0)
        at4 = spread(E0, *A4, c4, T4_, [(0, 9e9, whole - hg)] + [(0, 9e9, whole * mir)], -HR, side="R", near=6.0, clear=11.0, depth=(28, 62))
        P4 = np.concatenate([whole + [0, 0, LIFT], whole * mir + hr, whole * mir + [0, 0, LIFT]] + [sup(n, at4(n, x)) * mir + hr for n in ALL for x in (0, 60, 110)])
        move(E0 - 6, P4, *A4, "Chân phải", 34)
        draw("R", E0 + 2, 20)
        for n in order4:
            t = T4_[FOLLOW.get(n, n)]
            birth(("R", n), E0 + 12 + lead[FOLLOW.get(n, n)] // 3)
            e6 = dock("R", n, side.get(FOLLOW.get(n, n), side.get(n)), at4, E0, t, axL, fly=16, slam=4, loud=0.45)
            if n in LEG:
                ink_off("R", n, e6)
        e6 = max(e["dong"] for e in ev)
        LAND = e6 + 12
        booms.append(dict(f=LAND, manh=1.3))
        pulse(list(K), LAND, 0.3)
        zs["R"].update({E0 - 1: LIFT, E0: LIFT + HR, LAND - 7: LIFT + HR, LAND - 5: LIFT + HR * 0.93, LAND - 3: LIFT + HR * 0.66, LAND - 1: LIFT + HR * 0.22, LAND: LIFT})
        for e in ev:
            if e["chan"] == "R":
                e["p"][2] += HR
        move(LAND - 30, np.concatenate([whole, whole * mir]) + [0, 0, LIFT], 360.0, 5.0, "Hai chân", 44)
        END = LAND + 74
        cuts.append(END)
        CH = [("Nổ tung", 1, C0E), ("Ống chân, gối, cổ chân, bàn chân", A0, A1), ("Đùi", B0, B1), ("Ghép gối và giáp ngoài", D0, D1), ("Chân phải", E0, END)]
        for n, a, _ in CH[1:]:
            SC.timeline_markers.new(n, frame=a)

        # --- máy quay: đứng yên trong lúc ráp, đi êm giữa hai chỗ; quay góc rộng thì lùi ra một chút
        smooth = lambda u: u * u * u * (u * (6 * u - 15) + 10)
        for f in range(A0, END + 1):
            i = max(j for j, q in enumerate(SHOT) if q[0] <= f)
            a, b, T, D, az, el, _ = SHOT[i]
            if f < b and i:
                p = SHOT[i - 1]
                u = smooth((f - a) / (b - a))
                D = math.exp(math.log(p[3]) * (1 - u) + math.log(D) * u) * (1 + 0.48 * min(1, abs(az - p[4]) / 120) * math.sin(math.pi * u) ** 2)
                T, az, el = p[2] + (T - p[2]) * u, p[4] + (az - p[4]) * u, p[5] + (el - p[5]) * u
                T = T - view(az, el)[0] * 0.05 * D * min(1, abs(SHOT[i][4] - p[4]) / 120) * math.sin(math.pi * u) ** 2      # giữa đường quay, chân dạt sang phải, chừa cột chữ
            cam_keys.append((f, T, D, az, el))
        for i in range(1, len(SHOT)):
            assert SHOT[i][0] >= SHOT[i - 1][1], ("máy chưa tới nơi đã phải đi", SHOT[i - 1][-1], SHOT[i][-1])

        # --- ghi khoá của nét vẽ
        for k, o in BP.items():
            F = sorted(BPK[k])
            keycol(o, F, [(*INK, BPK[k][x]) for x in F])
            for x, v in sorted(BPV[k].items()):
                o.hide_render = o.hide_viewport = bool(v)
                o.keyframe_insert("hide_render", frame=x)
                o.keyframe_insert("hide_viewport", frame=x)
            for x, v in sorted(BPZ[k].items()):
                o.location = v * U
                o.keyframe_insert("location", frame=x)

    for s in "LR":
        for f, z in zs[s].items():
            TOP[s].location.z = z * U
            TOP[s].keyframe_insert("location", index=2, frame=f)
        for l in TOP[s].animation_data.action.layers:
            for c in l.strips[0].channelbags[0].fcurves:
                for q in c.keyframe_points:
                    q.interpolation = "LINEAR"
    for k, tk in K.items():
        tk.write()
        F = sorted(COL[k])
        a = OBJ[k].animation_data.action
        from bpy_extras import anim_utils
        bag = anim_utils.action_ensure_channelbag_for_slot(a, OBJ[k].animation_data.action_slot)
        for c in range(4):
            q = bag.fcurves.new("color", index=c)
            q.keyframe_points.add(len(F))
            q.keyframe_points.foreach_set("co", np.c_[F, [COL[k][f][c] for f in F]].astype(np.float32).ravel())
            for p in q.keyframe_points:
                p.interpolation = "LINEAR"
        OBJ[k].color = COL[k][F[0]]

    # --- tia lửa và vòng sáng ở mỗi cú đóng
    fx = coll("Hiệu ứng")
    sp, ringm = emissive("tia_lua", 26.0), emissive("vong_sang", 9.0)
    SM = [spark_mesh(k, 34) for k in range(4)]
    for me in SM:
        me.materials.append(sp)
    bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.012, major_segments=96, minor_segments=6)
    RG = bpy.context.object
    rm = RG.data
    rm.materials.clear()
    rm.materials.append(ringm)
    bpy.data.objects.remove(RG)
    amp = np.zeros(END + 80)
    A0_, CLOSE = (END + 1, END + 1) if BT else (A0, E0)
    cut_after = lambda f: min([c for c in cuts if c >= f] + [END])

    def spark(name, P, d, f, b, ring=True):
        P, end = np.array(P), cut_after(f)
        o = bpy.data.objects.new(f"tia {name}", SM[len(fx.objects) % 4])
        fx.objects.link(o)
        o.rotation_euler = (rnd.uniform(0, 6), rnd.uniform(0, 6), rnd.uniform(0, 6))
        for q, s, z in ((f - 1, 0.01, 0), (f, 5, 0), (f + 3, 20, 0.6), (f + 8, 32, -2), (f + 14, 38, -8)):
            o.scale = [s * b * U] * 3
            o.location = (P + [0, 0, z]) * U
            o.keyframe_insert("scale", frame=q)
            o.keyframe_insert("location", frame=q)
        keycol(o, [f - 1, f, f + 6, f + 14], [(1, 0.62, 0.22, 0), (1, 0.75, 0.40, 1), (1, 0.45, 0.10, 0.55), (0.9, 0.2, 0.02, 0)])
        L = [o]
        if ring:
            r = bpy.data.objects.new(f"vòng {name}", rm)
            fx.objects.link(r)
            r.rotation_mode = "QUATERNION"
            r.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(np.asarray(d, float).tolist()))
            r.location = P * U
            for q, s in ((f - 1, 0.01), (f, 4), (f + 9, 10 + 26 * b)):
                r.scale = (s * U, s * U, s * U * 0.6)
                r.keyframe_insert("scale", frame=q)
            keycol(r, [f - 1, f, f + 9], [(0.4, 0.75, 1, 0), (0.4, 0.75, 1, 0.8 * min(b, 1)), (0.2, 0.5, 1, 0)])
            L.append(r)
        for q in L:
            for h, v in ((0, True), (f - 1, False), (min(f + 15, end + 1), True)):
                q.hide_render = v
                q.keyframe_insert("hide_render", frame=h)

    for j, e in enumerate(ev):
        b = min(1.0, 0.35 + e["co_mm"] / 90) * (0.6 if e["chan"] == "R" else 1)
        if e["chan"] == "L" or j % 2 == 0:
            spark(e["ten"] + e["chan"], e["p"], e["d"], e["dong"], b, ring=e["chan"] == "L")
        for k in range(12):
            amp[e["dong"] + k] += (0.25 + 1.3 * b * b) * math.exp(-k / 3.2) * e["manh"]
    foot_p = [*MID["foot_base"][:2].tolist(), 10.0]
    knee_p = (MID["knee_block"] + [0, 0, LIFT]).tolist()
    for bm, P in zip(booms, ([0, axL[1], 130], (MID["shin_shell"] + [0, 0, 60 + HANG]).tolist(), foot_p, knee_p, knee_p, (np.array(foot_p) * mir).tolist())):
        P = bm["p"] = bm.get("p", P)
        for q in range(3):
            spark(f"nổ {bm['f']}.{q}", np.array(P) + [0, 0, 8 * (q - 1)], [0, 0, 1], bm["f"], 1.5 * bm["manh"] * (0.45 if not BT and bm["f"] == e5 + 1 else 1), ring=q == 1)   # nắp gối: máy đang ở sát
        for k in range(26):
            amp[bm["f"] + k] += 3.2 * bm["manh"] * math.exp(-k / 6.0)

    piv, cam = rig(lens=60.0)
    dark([OBJ[k] for k in K])
    pl = bpy.data.lights.new("loé va chạm", "POINT")
    pl.color, pl.shadow_soft_size = (1, 0.55, 0.2), 0.12
    po = bpy.data.objects.new("loé va chạm", pl)
    SC.collection.objects.link(po)
    src_ = sorted([(e["dong"], e["p"], 0) for e in ev] + [(b["f"], b["p"], 1) for b in booms], key=lambda q: q[0])
    for f in range(1, END + 1):
        near = [q for q in src_ if q[0] <= f < q[0] + (22 if q[2] else 9)]
        close = 1.0 if f < A0_ or f > CLOSE else 0.35                   # cảnh gần: đèn va chạm nhẹ hơn
        pl.energy = 46 * close * min(3.4, amp[f]) if near else 0
        if near:
            v = np.array(max(near, key=lambda q: (q[2], q[0]))[1])
            c = np.array([axL[0] * (1 if v[0] < 0 else -1), axL[1]])
            po.location = np.array([*(c + (v[:2] - c) * 2.4), v[2] + 14]) * U
            po.keyframe_insert("location", frame=f)
        pl.keyframe_insert("energy", frame=f)

    # --- máy quay: từng khung một, rung theo lực va; cắt cứng giữa các cảnh
    cam.data.shift_x = -(WIN["cx"] - 0.5)
    piv.rotation_mode = "XYZ"
    prev = None
    for f, T, D, az, el in cam_keys:
        k = min(3.0, amp[max(f, 0)]) * D / 900
        place(piv, cam, T + np.array([math.sin(f * 2.9), math.sin(f * 3.7 + 1), math.sin(f * 4.3 + 2)]) * 0.9 * k, D, az, el)
        e = piv.matrix_basis.to_euler("XYZ", prev) if prev else piv.matrix_basis.to_euler("XYZ")
        piv.rotation_euler = prev = e                                  # góc liên tục: nhảy từ 180 sang -180 độ thì nhoè chuyển động vẽ ra cả vòng tròn
        for o, p in ((piv, "location"), (piv, "rotation_euler"), (cam, "location"), (cam, "rotation_euler")):
            o.keyframe_insert(p, frame=f)
    for o in (piv, cam):
        for l in o.animation_data.action.layers:
            for st in l.strips:
                for bag in st.channelbags:
                    for c in bag.fcurves:
                        for q in c.keyframe_points:
                            q.interpolation = "CONSTANT" if round(q.co[0]) in cuts else "LINEAR"
    if BT:
        hud(ctx, piv, cam)
    SC.frame_start, SC.frame_end = 1, END
    engine(64)
    SC.cycles.max_bounces = 5
    SC.cycles.transparent_max_bounces = 48                              # nhiều nét vẽ chồng nhau trên một tia nhìn
    for o in [*TOP.values(), *(OBJ[k] for k in K)]:                    # không nội suy vắt qua điểm cắt cảnh
        for l in o.animation_data.action.layers:
            for bag in l.strips[0].channelbags:
                for c in bag.fcurves:
                    if c.data_path != "color":
                        for q in c.keyframe_points:
                            if round(q.co[0]) in cuts:
                                q.interpolation = "CONSTANT"
    SC.render.motion_blur_position = "START"
    SC.render.use_motion_blur, SC.render.motion_blur_shutter = True, 0.5      # lần đầu trên máy mới, OptiX biên dịch nhân mất 2–3 phút rồi nhớ lại
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.cycles.use_deform_motion = False
    if BT:
        d = dict(fps=FPS, frames=END, thay=118, dong_bang=FREEZE, chay_lai=ctx.RES, booms=booms, servo=[dict(khoi=h["n"], toi=h["h0"], roi=h["h1"]) for h in ctx.H])
        (OUT / "video/bullet-events.json").write_text(json.dumps(d, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
        print(END, "khung", round(END / FPS, 1), "s", d["servo"], flush=True)
        save("VPII-Tusker-legs-bullet-time.blend", "Cảnh nổ tung có đoạn thời gian chậm, giới thiệu ba servo mỗi chân; thay 118 khung đầu của đoạn bom tấn. Số trên bảng: legs4/video/servo-panels.json.")
        return
    ds = [dict(ten=n, start=a, end=b) for n, a, b in CH]
    (OUT / "video/cine-events.json").write_text(json.dumps(dict(fps=FPS, lead=LEAD, frames=END, so_manh=2 * len(LEG), canh=ds, may_quay=[dict(ten=n, di=a, toi=b, az=round(z - 360 * round(z / 360))) for a, b, *_, z, _, n in SHOT], booms=booms, su_kien=ev), ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    print(END, "khung", round(END / FPS, 1), "s;", len(ev), "cú đóng;", [(d["ten"], d["start"], d["end"]) for d in ds], "boom", [b["f"] for b in booms], flush=True)
    save("VPII-Tusker-legs-bom-tan.blend", "Đoạn lắp ráp kiểu bom tấn, hai chân, 30 hình/giây. Mốc từng cú đóng: legs4/video/cine-events.json (tiếng động và lời đọc bám theo tệp này). Vít không hiện trên hình.")
