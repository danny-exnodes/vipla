# Cảnh 0 kiểu "bullet time": giáp nổ văng ra rồi treo giữa không trung, bộ xương đứng yên, máy quay tới từng servo, bảng điện tử bung ra.
# Được build_cine.py gọi khi chạy `build_blend.py -- bullet`; thay cho 118 khung đầu của đoạn bom tấn, phần sau giữ nguyên.
from mathutils.bvhtree import BVHTree

CORE = (["thigh_bone", "shin_bone", "knee_servo", "knee_horn", "knee_link", "link_sleeve", "hip_strut", "knee_block", "knee_barrel", "knee_barrel_gap", "knee_link_bar", "knee_pin_upper", "knee_pin_lower", "link_dowel",
         "ankle_column", "ankle_cross", "ball_stud_up", "ball_stud_lo", "ankle_pin_roll", "ankle_pin_pitch", "foot_riser", "foot_core"] + [n for n, *_ in FRAME])
BOOM, FREEZE, HOLD, GO = 26, 46, 112, 30                                # nổ, đóng băng, thời gian dừng ở mỗi servo, thời gian bay sang servo sau
ARC0, H1 = 54, 126                                                      # máy bắt đầu lượn vòng; tới servo đầu tiên
DS, SIDE, PW, PH = 268.0, 27.0, 50.0, 56.0                              # cự ly máy, servo lệch khỏi tâm, bảng rộng × cao (mm)
CY, CYD, GLD, WHT = (0.16, 0.72, 1.0), (0.05, 0.30, 0.48), (1.0, 0.62, 0.20), (0.78, 0.95, 1.0)
PANEL = json.loads((ROOT / "docs/vipla/armors/Tusker/legs4/video/servo-panels.json").read_text(encoding="utf-8"))["panels"]
smooth = lambda x: x * x * x * (x * (6 * x - 15) + 10)


def holo(name, k, fres=False):
    """Vật liệu ảnh nổi: phát sáng, trong suốt theo alpha của màu vật."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.cycles.emission_sampling = "NONE"
    N, L = m.node_tree.nodes, m.node_tree.links
    N.clear()
    o, e, i, t, x = (N.new("ShaderNode" + q) for q in ("OutputMaterial", "Emission", "ObjectInfo", "BsdfTransparent", "MixShader"))
    e.inputs["Strength"].default_value = k
    L.new(i.outputs["Color"], e.inputs["Color"])
    L.new(t.outputs[0], x.inputs[1])
    L.new(e.outputs[0], x.inputs[2])
    if fres:
        w, u = N.new("ShaderNodeLayerWeight"), N.new("ShaderNodeMath")
        w.inputs["Blend"].default_value = 0.4
        u.operation = "MULTIPLY"
        L.new(w.outputs["Facing"], u.inputs[0])
        L.new(i.outputs["Alpha"], u.inputs[1])
        L.new(u.outputs[0], x.inputs[0])
    else:
        L.new(i.outputs["Alpha"], x.inputs[0])
    L.new(x.outputs[0], o.inputs["Surface"])
    return m


def flat(name, polys, mat, par, col_):
    """Lưới phẳng trong mặt bảng (mm). polys: danh sách đa giác 2D."""
    V, F = [], []
    for p in polys:
        F.append(tuple(range(len(V), len(V) + len(p))))
        V += [(float(x), float(y), 0.0) for x, y in p]
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], F)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    HUDC.objects.link(o)
    o.parent, o.color = par, (*col_, 1)
    return o


def line(P, w):
    """Nét gãy khúc bề dày w thành các hình thang nhỏ."""
    out = []
    for a, b in zip(P[:-1], P[1:]):
        a, b = np.array(a, float), np.array(b, float)
        n = np.array([-(b - a)[1], (b - a)[0]])
        n = n / max(np.linalg.norm(n), 1e-9) * w / 2
        out.append([a - n, b - n, b + n, a + n])
    return out


arc = lambda r, a, b, k=48: [(r * math.cos(math.radians(q)), r * math.sin(math.radians(q))) for q in np.linspace(a, b, max(2, int(abs(b - a) / 360 * k * 2)))]


def words(name, s, x, y, size, mat, par, col_, align="LEFT"):
    c = bpy.data.curves.new(name, "FONT")
    c.body, c.font, c.size, c.align_x, c.align_y = s, HFONT, size, align, "CENTER"
    c.space_character = 1.06
    c.resolution_u = 3
    c.materials.append(mat)
    o = bpy.data.objects.new(name, c)
    HUDC.objects.link(o)
    o.parent, o.location, o.color = par, (x, y, 0.15), (*col_, 1)
    return o


def bullet(c):
    """c: các biến và hàm con của cine(). Trả về khung cuối."""
    I, K = np.eye(4), c.K
    lift = np.array([0, 0, c.LIFT])
    at0 = {s: c.orbits([n for n in c.ALL if n not in FOLLOW], c.axL, 14, 236, 74, seed=(s == "R")) for s in "LR"}      # cùng thứ tự ngẫu nhiên với bản không bullet
    W0 = [corners(n, at0[s](n, 0.6 * f)) * (1 if s == "L" else c.mir) for s in "LR" for n in c.ALL for f in (60, 118)]
    wide = np.concatenate([c.full, c.full * c.mir, *W0]) + lift
    Tw, Dw = fit(wide, [(z, e) for z in np.linspace(-28, 6, 5) for e in (5, 8)], lens=60.0)

    # --- góc nhìn từng servo: bắn tia tới bộ xương hai chân, chọn góc thấy servo và chỗ trống cho bảng
    def tri(n, s):
        me = OBJ["L", n].data
        V = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", V)
        V = (V.reshape(-1, 3) / U + MID[n] + lift) * (1 if s == "L" else c.mir)
        me.calc_loop_triangles()
        T = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", T)
        return V, T.reshape(-1, 3)

    def bvh(keys):
        VV, TT, q = [], [], 0
        for n, s in keys:
            V, T = tri(n, s)
            VV.append(V)
            TT.append(T + q)
            q += len(V)
        return BVHTree.FromPolygons(np.concatenate(VV).tolist(), np.concatenate(TT).tolist())

    names = [p["khoi"] for p in PANEL]
    cand = []
    for n in names:
        B = bvh([(m, s) for m in CORE for s in "LR" if (m, s) != (n, "L")])
        V, T = tri(n, "L")
        cen, nor = V[T].mean(1), np.cross(V[T][:, 1] - V[T][:, 0], V[T][:, 2] - V[T][:, 0])
        A = np.linalg.norm(nor, axis=1)
        pick = np.random.default_rng(1).choice(len(T), 160, p=A / A.sum())
        cen, nor = cen[pick], nor[pick] / A[pick][:, None]
        # hướng pháp tuyến ra ngoài
        nor *= np.sign(((cen - cen.mean(0)) * nor).sum(1))[:, None] if ((cen - cen.mean(0)) * nor).sum() < 0 else 1
        cs, L = MID[n] + lift, []
        hn = next(p["day_chuyen"][0] for p in PANEL if p["khoi"] == n)  # tay quay: thấy được thì người xem hiểu servo kéo cái gì
        Bh = bvh([(m, s) for m in CORE for s in "LR" if (m, s) != (hn, "L")])
        Vh = tri(hn, "L")[0]
        Vh = Vh[np.random.default_rng(2).choice(len(Vh), 40)]
        for az in range(-180, 180, 10):
            for el in (-3, 6, 15, 26):
                R = view(az, el)
                C0 = cs + R[2] * DS
                if C0[2] < 14:
                    continue
                face = nor @ R[2] > 0.15
                if face.sum() < 10:
                    continue

                def clear(P, B=B):
                    h = 0
                    for p in P:
                        d = p - C
                        q = np.linalg.norm(d)
                        r = B.ray_cast(Vector(C.tolist()), Vector((d / q).tolist()), q - 0.4)
                        h += r[0] is None
                    return h / len(P)
                for sd in (1, -1):
                    C = C0 + sd * SIDE * R[0]
                    G = [cs + sd * x * R[0] + y * R[1] for x in np.linspace(26, 26 + PW, 5) for y in np.linspace(-PH / 2, PH / 2, 5)]
                    near = np.mean([B.find_nearest(Vector(p.tolist()), 5.0)[0] is not None for p in G])
                    L.append((clear(cen[face]) + 0.45 * clear(Vh, Bh), clear(G) - 0.6 * near, az, el, sd))
        cand.append(L)
    best = None
    for a in sorted(cand[0], key=lambda q: -(q[0] + 0.7 * q[1]))[:40]:   # ba góc liền nhau, bớt quay vòng thừa
        tot, seq, prev = a[0] + 0.7 * a[1], [a], a
        for L in cand[1:]:
            q = max(L, key=lambda q: q[0] + 0.7 * q[1] - 0.0026 * abs((q[2] - prev[2] + 180) % 360 - 180) - 0.05 * (q[4] != prev[4]))
            tot += q[0] + 0.7 * q[1] - 0.0026 * abs((q[2] - prev[2] + 180) % 360 - 180)
            seq.append(q)
            prev = q
        if best is None or tot > best[0]:
            best = (tot, seq)
    print("GOC", [(n, dict(thay=round(q[0], 2), bang=round(q[1], 2), az=q[2], el=q[3], ben=q[4])) for n, q in zip(names, best[1])], flush=True)

    # --- đường máy quay
    H = []
    for k, (n, q) in enumerate(zip(names, best[1])):
        cs, R = MID[n] + lift, view(q[2], q[3])
        h0 = H1 + k * (HOLD + GO)
        H.append(dict(n=n, h0=h0, h1=h0 + HOLD, cs=cs, az=q[2], el=q[3], sd=q[4], T=cs + q[4] * SIDE * R[0]))
    BACK = H[-1]["h1"]
    RES = BACK + 40                                                     # thời gian chạy lại
    END = RES + 66
    a = -28 + 34 / 117 * (ARC0 - 1)
    dz = (H[0]["az"] - 4 - a) % 360
    dz = min((dz, dz - 360, dz + 360), key=lambda x: abs(abs(x) - 230))  # lượn khoảng 230 độ quanh cảnh đóng băng
    off = a + dz - (H[0]["az"] - 4)
    for i, h in enumerate(H):
        if i:
            off += -360 * round((h["az"] + off - (H[i - 1]["a1"])) / 360)
        h["a0"], h["a1"] = h["az"] + off - 4, h["az"] + off + 4
    ae = 6 + 360 * round((H[-1]["a1"] - 6) / 360)
    path = {}
    for f in range(1, END + 1):
        if f <= ARC0:
            path[f] = (Tw, Dw, -28 + 34 / 117 * (f - 1), 5.0)
        elif f < H[0]["h0"]:
            u = (f - ARC0) / (H[0]["h0"] - ARC0)
            v, w = smooth(u), smooth(max(0, (u - 0.35) / 0.65))          # lượn trước, lao vào sau
            path[f] = (Tw + (H[0]["T"] - Tw) * w, Dw * (DS / Dw) ** w, a + dz * v, 5 + (H[0]["el"] - 5) * v)
        elif f >= BACK:
            u = smooth(min(1, (f - BACK) / (RES - BACK + 6)))
            path[f] = (H[-1]["T"] + (Tw - H[-1]["T"]) * u, DS * (Dw / DS) ** u, H[-1]["a1"] + (ae - H[-1]["a1"]) * u, H[-1]["el"] + (7 - H[-1]["el"]) * u)
        else:
            i = max(j for j, h in enumerate(H) if f >= h["h0"])
            h = H[i]
            if f <= h["h1"]:
                path[f] = (h["T"], DS, h["a0"] + (h["a1"] - h["a0"]) * (f - h["h0"]) / HOLD, h["el"])
            else:
                g = H[i + 1]
                u = smooth((f - h["h1"]) / GO)
                path[f] = (h["T"] + (g["T"] - h["T"]) * u, DS * (1 + 0.28 * math.sin(math.pi * u)), h["a1"] + (g["a0"] - h["a1"]) * u, h["el"] + (g["el"] - h["el"]) * u)
    for f, q in path.items():
        c.cam_keys.append((f, *q))

    # --- chỗ treo của từng mảnh giáp: không che servo, không che bảng, không nằm trên đường máy
    U0, U1 = 0.66, 0.74                                                 # phần đường văng lúc bắt đầu và cuối đoạn chậm
    cams = np.array([q[0] + view(q[2], q[3])[2] * q[1] for f, q in path.items() if ARC0 <= f <= RES and f % 3 == 0])
    VW = []
    for h in H:
        for az in (h["a0"], (h["a0"] + h["a1"]) / 2, h["a1"]):
            R = view(az, h["el"])
            VW.append((h["T"] + R[2] * DS, R, (-SIDE * h["sd"] - 26, -SIDE * h["sd"] + 26 + PW + 6) if h["sd"] > 0 else (SIDE - 26 - PW - 6, SIDE + 26)))
    Z, moved, stuck = {}, 0, []
    for s in "LR":
        sg = 1 if s == "L" else c.mir
        for n in c.ALL:
            if n in CORE or n in FOLLOW:
                continue
            M = at0[s](n, 30)
            grp = [n] + [q for q, v in FOLLOW.items() if v == n and q in c.ALL]
            ok = None
            for dr, dth, dzz in sorted(((r_, t_, z_) for r_ in (0, 14, 28) for t_ in range(-180, 180, 15) for z_ in (0, -45, 45, 90, -90)), key=lambda q: q[0] * 1.2 + abs(q[1]) * 0.35 + abs(q[2]) * 0.4):
                p = (M @ np.r_[MID[n], 1])[:3]
                d = p[:2] - c.axL
                r = np.linalg.norm(d) + dr
                t = math.atan2(d[1], d[0]) + math.radians(dth)
                q = np.array([c.axL[0] + r * math.cos(t), c.axL[1] + r * math.sin(t), p[2] + dzz])
                N = M.copy()
                N[:3, 3] = q - N[:3, :3] @ MID[n]
                good = True
                for u in (U0, U1):
                    P = np.concatenate([corners(m, lerp(I, N, u)) for m in grp]) * sg + lift
                    if P[:, 2].min() < 5 or P[:, 2].max() > 268:
                        good = False
                        break
                    ce, rr = (P.max(0) + P.min(0)) / 2, np.linalg.norm(np.ptp(P, axis=0)) / 2
                    if (np.linalg.norm(cams - ce, axis=1) < rr + 16).any():
                        good = False
                        break
                    for C, R, (x0, x1) in VW:
                        e = (P - C) @ R.T
                        dep = -e[:, 2]
                        if dep.min() > DS + 14 or dep.max() < 1:
                            continue
                        dd = np.maximum(dep, 8)
                        X, Y = e[:, 0] / dd * DS, e[:, 1] / dd * DS
                        if X.max() > x0 and X.min() < x1 and Y.max() > -PH / 2 - 3 and Y.min() < PH / 2 + 3:
                            good = False
                            break
                    if not good:
                        break
                if good:
                    ok = N
                    moved += dr > 0 or dth != 0 or dzz != 0
                    break
            if ok is None:
                stuck.append((s, n))
                ok = M
            Z[s, n] = ok
    print("MANH treo", len(Z), "dời", moved, "không tìm được chỗ", stuck, flush=True)

    # --- chuyển động của mảnh
    for (s, n), tk in K.items():
        m = FOLLOW.get(n, n)
        c.show((s, n), 1, True)
        tk.key(1, I)
        fin = lambda f: at0[s](n, 0.6 * (60 + (f - RES)))
        if n in CORE or m in CORE:
            tk.key(RES, I)
            for j in range(1, 17):
                f = RES + (END - RES) * j / 16
                tk.key(f, lerp(I, fin(f), 1 - (1 - j / 16) ** 3))
        else:
            tk.key(BOOM, I)
            for j in range(1, 11):                                      # văng nhanh rồi khựng lại
                tk.key(BOOM + (FREEZE + 10 - BOOM) * j / 10, lerp(I, Z[s, m], U0 * (1 - (1 - j / 10) ** 3)))
            A = lerp(I, Z[s, m], U1)
            tk.key(RES, A)
            for j in range(1, 17):
                f = RES + (END - RES) * j / 16
                tk.key(f, lerp(A, fin(f), 1 - (1 - j / 16) ** 3))
        c.col((s, n), 1, c.ICE, 1.0)
    c.pulse(K, 22, 0.35)
    for h in H:                                                         # servo sáng xanh, rồi tay quay và thanh đẩy của nó sáng vàng
        chain = next(p["day_chuyen"] for p in PANEL if p["khoi"] == h["n"])
        for s in "LR":
            for q, v in ((-7, 1.0), (0, 0.0), (9, 0.94), (HOLD - 6, 0.94), (HOLD + 6, 1.0)):
                c.col((s, h["n"]), h["h0"] + q, c.ICE, v)
            for i, n in enumerate(chain):
                for q, v in ((28 + 8 * i, 1.0), (32 + 8 * i, 0.15), (44 + 8 * i, 0.6), (HOLD - 6, 0.6), (HOLD + 6, 1.0)):
                    c.col((s, n), h["h0"] + q, GLD, v)
    c.pulse([k for k in K if k[1] in CORE], RES, 0.35)
    c.booms += [dict(f=BOOM, manh=1.0), dict(f=RES, manh=1.2, p=[0, c.axL[1], 130])]
    c.cuts.append(END)
    c.H, c.path, c.RES, c.BACK, c.DW = H, path, RES, BACK, Dw
    return END


def hud(c, piv, cam):
    """Bảng điện tử, vòng ngắm, tiêu cự, đèn: thêm sau khi đã có máy quay."""
    global HUDC, HFONT
    HUDC, HFONT = coll("Bảng điện tử"), bpy.data.fonts.load("C:/Windows/Fonts/bahnschrift.ttf")
    H_, HB, HF = holo("ảnh nổi", 1.35), holo("nền bảng", 0.5), holo("servo ảnh nổi", 1.6, True)

    def fade(o, keys):
        base = tuple(o.color)[:3]
        for f, a in keys:
            o.color = (*base, a)
            o.keyframe_insert("color", frame=f)
        for f, v in ((0, True), (keys[0][0], False), (keys[-1][0] + 1, True)):
            o.hide_render = v
            o.keyframe_insert("hide_render", frame=f)

    def anim(o, path_, keys, idx=-1):
        for f, v in keys:
            setattr(o, path_, v)
            o.keyframe_insert(path_, frame=f)
    for k, (h, p) in enumerate(zip(c.H, PANEL)):
        a, b, sd = h["h0"], h["h1"], h["sd"]
        R = view((h["a0"] + h["a1"]) / 2, h["el"])
        e = bpy.data.objects.new(f"HUD {k + 1}", None)
        HUDC.objects.link(e)
        M = np.eye(4)
        M[:3, :3] = R.T * U
        M[:3, 3] = h["cs"] * U
        e.matrix_world = Matrix(M.tolist())
        flick = lambda f0, on=1.0: [(f0 - 1, 0.0), (f0, on), (f0 + 2, 0.15 * on), (f0 + 4, on), (b - 9, on), (b - 6, 0.2 * on), (b - 4, 0.7 * on), (b, 0.0)]
        # vòng ngắm quanh servo
        ring = bpy.data.objects.new(f"ngắm {k + 1}", None)
        HUDC.objects.link(ring)
        ring.parent, ring.location = e, (0, 0, 15)
        g1 = flat("vòng trong", [q for s0 in (0, 120, 240) for q in line(arc(19.5, s0, s0 + 82), 0.45)], H_, ring, CY)
        g2 = flat("vòng vạch", [q for s0 in range(0, 360, 6) for q in line([(21.6 * math.cos(math.radians(s0)), 21.6 * math.sin(math.radians(s0))), ((23.4 if s0 % 30 else 24.6) * math.cos(math.radians(s0)), (23.4 if s0 % 30 else 24.6) * math.sin(math.radians(s0)))], 0.22)], H_, ring, CYD)
        g3 = flat("góc khoá", [q for x in (-1, 1) for y in (-1, 1) for q in line([(x * 17, y * 12.5), (x * 17, y * 17), (x * 12.5, y * 17)], 0.7)], H_, ring, WHT)
        for o, w0, w1 in ((g1, -140, 60), (g2, 60, -25)):
            anim(o, "rotation_euler", [(a - 12, (0, 0, math.radians(w0))), (a + 8, (0, 0, math.radians(w0 * 0.1))), (b, (0, 0, math.radians(w1)))])
            anim(o, "scale", [(a - 12, (2.2, 2.2, 1)), (a + 4, (0.94, 0.94, 1)), (a + 9, (1, 1, 1))])
            fade(o, [(a - 12, 0.0), (a - 2, 0.9), (b - 6, 0.8), (b, 0.0)])
        anim(g3, "scale", [(a - 14, (3.2, 3.2, 1)), (a, (0.9, 0.9, 1)), (a + 5, (1, 1, 1))])
        fade(g3, [(a - 14, 0.0), (a - 6, 1.0), (a, 1.0), (a + 2, 0.1), (a + 4, 1.0), (b - 6, 1.0), (b, 0.0)])
        # tia chiếu từ servo ra bảng, vẽ dần
        x0 = 26.0
        for i, seg in enumerate(([(17 * sd, 12), (21 * sd, 17)], [(21 * sd, 17), (x0 * sd, 17)])):
            ln = flat("dây dẫn", line([(0, 0), np.subtract(seg[1], seg[0])], 0.5), H_, e, CY)
            ln.location = (*seg[0], 1.0)
            anim(ln, "scale", [(a + 4 + 4 * i, (0.01, 0.01, 1)), (a + 8 + 4 * i, (1, 1, 1))])
            fade(ln, [(a + 4 + 4 * i, 1.0), (b - 5, 1.0), (b, 0.0)])
        fan = flat("chùm sáng", [[(8 * sd, 0), (x0 * sd, PH / 2 - 1), (x0 * sd, -PH / 2 + 1)]], HB, e, CY)
        fade(fan, [(a + 8, 0.0), (a + 12, 0.30), (a + 24, 0.07), (b - 8, 0.07), (b, 0.0)])
        # bảng: bung từ một vạch sáng
        pn = bpy.data.objects.new(f"bảng {k + 1}", None)
        HUDC.objects.link(pn)
        pn.parent, pn.location, pn.rotation_euler = e, (sd * (x0 + PW / 2), 0, 0), (0, math.radians(-11 * sd), 0)
        anim(pn, "scale", [(a + 9, (0.02, 0.012, 1)), (a + 14, (1.0, 0.02, 1)), (a + 20, (1.0, 1.06, 1)), (a + 23, (1, 1, 1)), (b - 9, (1, 1, 1)), (b - 4, (1.0, 0.02, 1)), (b, (0.02, 0.01, 1))])
        w2, h2, cc = PW / 2, PH / 2, 4.0
        out = [(-w2 + cc, h2), (w2, h2), (w2, -h2 + cc), (w2 - cc, -h2), (-w2, -h2), (-w2, h2 - cc)]
        bk = flat("nền", [out], HB, pn, (0.012, 0.07, 0.12))
        bk.location.z = -0.5
        fade(bk, [(a + 9, 0.0), (a + 14, 0.86), (b - 4, 0.86), (b, 0.0)])
        fr = flat("khung", line(out + [out[0]], 0.32) + line([(-w2, h2 - cc), (-w2, h2 - 15)], 1.2) + line([(w2, -h2 + cc), (w2, -h2 + 15)], 1.2), H_, pn, CY)
        fade(fr, [(a + 9, 1.0), (b - 1, 1.0), (b, 0.0)])
        gd = flat("lưới", [q for y in np.arange(-h2 + 4, h2 - 1, 4) for q in line([(-w2 + 1, y), (w2 - 1, y)], 0.08)], H_, pn, CYD)
        gd.location.z = -0.3
        fade(gd, flick(a + 16, 0.22))
        hd = [words("mã", p["so"], -w2 + 3, h2 - 4.2, 2.3, H_, pn, CY), words("tên", p["ten"], -w2 + 3, h2 - 9.2, 5.2, H_, pn, WHT), words("mẫu", p["mau"], -w2 + 3, h2 - 14.6, 2.9, H_, pn, GLD)]
        for i, o in enumerate(hd):
            fade(o, flick(a + 19 + 3 * i))
        dv = flat("vạch", line([(-w2 + 3, h2 - 17.6), (w2 - 3, h2 - 17.6)], 0.25), H_, pn, CY)
        fade(dv, flick(a + 24, 0.8))
        for i, (lb, vl) in enumerate(p["dong"]):
            y = h2 - 21.2 - 4.6 * i
            fade(words("nhãn", lb, -w2 + 3, y, 2.15, H_, pn, CY), flick(a + 27 + 5 * i, 0.85))
            fade(words("trị", vl, w2 - 3, y, 2.9, H_, pn, WHT, "RIGHT"), flick(a + 29 + 5 * i))
        # đồng hồ góc: kim quét đúng tầm của khớp
        gx, gy, gr = -w2 + 13, -h2 + 9.5, 8.0
        lo, hi = p["goc"]
        G = bpy.data.objects.new(f"đồng hồ {k + 1}", None)
        HUDC.objects.link(G)
        G.parent, G.location = pn, (gx, gy - (2.5 if lo < 0 else 4.5), 0.2)
        dg = (lambda q: 180 - q * 2) if lo == 0 else (lambda q: 90 - q * 4)   # phóng đại góc cho dễ đọc; chữ ghi số thật
        fade(flat("cung", line(arc(gr, dg(lo), dg(hi)), 0.9), H_, G, CYD), flick(a + 34, 0.9))
        fade(flat("vạch cung", [q for z in np.linspace(lo, hi, 7) for q in line([(math.cos(math.radians(dg(z))) * r_, math.sin(math.radians(dg(z))) * r_) for r_ in (gr + 1, gr + 2.3)], 0.3)], H_, G, CY), flick(a + 36))
        nd = flat("kim", [[(0.5, -0.45), (gr - 0.4, 0), (0.5, 0.45)]], H_, G, GLD)
        nd.location.z = 0.3
        r_ = lambda q: (0, 0, math.radians(dg(q)))
        sweep = [(a + 38, r_(0)), (a + 60, r_(hi)), (a + 82, r_(lo)), (a + 100, r_(0) if lo < 0 else r_(hi))]
        anim(nd, "rotation_euler", sweep)
        fade(nd, flick(a + 36))
        fade(words("tầm", p["tam"], gx + 13.5, -h2 + 5.6, 3.5, H_, pn, GLD), flick(a + 42))
        fade(words("nhãn tầm", p["tam_nhan"], gx + 13.5, -h2 + 9.6, 1.9, H_, pn, CY), flick(a + 40, 0.85))
        # servo ảnh nổi xoay trong góc bảng
        me = OBJ["L", h["n"]].data
        gh = bpy.data.objects.new(f"servo ảnh nổi {k + 1}", me)
        HUDC.objects.link(gh)
        for sl in gh.material_slots:
            sl.link, sl.material = "OBJECT", HF
        gh.parent, gh.location, gh.color = pn, (w2 - 8.5, h2 - 9.0, 3.5), (*CY, 1)
        s_ = 0.32 / U
        anim(gh, "scale", [(a + 22, (0.01, 0.01, 0.01)), (a + 32, (s_, s_, s_))])
        anim(gh, "rotation_euler", [(a + 22, (0.5, 0.2, 0)), (b, (0.5, 0.2 + 3.2, 0.5))])
        fade(gh, flick(a + 22, 0.9))
        # đèn rọi riêng servo
        L = bpy.data.lights.new(f"rọi servo {k + 1}", "AREA")
        L.size, L.color = 0.7, (1.0, 0.93, 0.86)
        lo_ = bpy.data.objects.new(f"rọi servo {k + 1}", L)
        SC.collection.objects.link(lo_)
        q = h["cs"] + R[2] * 150 + R[1] * 90 - sd * R[0] * 90
        lo_.location = q * U
        lo_.rotation_euler = Vector((q - h["cs"]).tolist()).to_track_quat("Z", "Y").to_euler()
        for f, v in ((a - 14, 0), (a, 6), (b - 4, 6), (b + 10, 0)):
            L.energy = v
            L.keyframe_insert("energy", frame=f)
    for o in HUDC.objects:
        if o.type in ("MESH", "FONT"):
            o.visible_shadow = o.visible_glossy = o.visible_diffuse = False
    # tiêu cự: nét ở servo, mảnh trước và sau nhoè đi
    d = cam.data.dof
    d.use_dof = True
    for f, (T, D, az, el) in c.path.items():
        z = min(1.0, max(0.0, (c.DW - D) / (c.DW - DS)))
        d.focus_distance = D * U
        d.aperture_fstop = 40.0 * (1.25 / 40.0) ** z
        d.keyframe_insert("focus_distance", frame=f)
        d.keyframe_insert("aperture_fstop", frame=f)
    # thời gian chậm: ánh sáng trầm xuống, ngả lạnh
    for n, q in (("top", 0.34), ("key", 0.30), ("fill", 0.55), ("front", 0.22), ("rimL", 0.8), ("rimR", 0.35)):
        L = bpy.data.lights["đèn " + n]
        e0 = L.energy
        for f, v in ((FREEZE, 1), (FREEZE + 40, (1 + q) / 2), (H1 - 6, q), (c.BACK, q), (c.RES, 1)):
            L.energy = e0 * v
            L.keyframe_insert("energy", frame=f)
