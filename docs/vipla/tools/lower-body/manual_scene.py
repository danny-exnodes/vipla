"""Cảnh của từng bước trong sách lắp (make_manual.py): mảnh nào đi, đi đường nào, nhìn từ đâu, khung hình rộng bao nhiêu.
Đường đi lấy của build-order.json và check_assembly.py; ở đây chỉ chọn hình, không đặt thêm đường nào ngoài MADE (việc ghép sẵn mà build-order.json gộp vào bước sau)."""
import numpy as np
import trimesh
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

import parts as P

P.low()
import check_assembly as CA  # noqa: E402
import flat  # noqa: E402
import manual_draw as D  # noqa: E402
import pose as K  # noqa: E402
import upper  # noqa: E402
from view_prep import TWIN  # noqa: E402

T, FIXED, BODY, ORDER = P.texts(), K.fixed(), K.BODY, K.ORDER
_pose, _poses = CA.pose, {}


def _kept(**q):
    """CA.pose giải khớp bằng số và bị gọi hàng trăm lần cho cùng một tư thế: nhớ kết quả."""
    k = tuple(sorted(q.items()))
    if k not in _poses:
        _poses[k] = _pose(**q)
    return {b: M.copy() for b, M in _poses[k].items()}


CA.pose = _kept
PLUG = K.N + 4
MOUNT = {}                                                             # {khối: công đoạn đầu tiên nó nằm chung với khung chậu}; Step ghi vào, nên phải dựng các bước theo thứ tự
U = np.array([-0.98, -0.14, 0.17]) / np.linalg.norm([-0.98, -0.14, 0.17])      # trục gập hông, như bước 114
BENT, BACK = {}, {}                                                    # {khối: tư thế khớp nó đang bị gập}, {bước: tư thế vừa thôi giữ, phải đưa về 0°}; Step ghi vào theo thứ tự như MOUNT
MADE = {"287a": (sorted(set(P.MAN) - {"stand_tube", "stand_plug"}), [["stand_tube"]], np.array([0, -1.0, 0])),
        "83a": (["thigh_shell_outer", "arch_side_out", "thigh_slot"], [["hip_well"]], np.array([0.98, -0.12, -0.14])),
        "105a": (["roll_servo"], [["roll_horn"], ["roll_crank_pin"], ["roll_link"]], np.array([0.0, -1, 0])),
        "117a": (["pitch_servo"], [["pitch_horn"], ["pitch_crank_pin"], ["pitch_link"]], U)}      # (cụm nhận, các nhóm theo thứ tự lắp, hướng rút ra)
SPLIT = {142: ["t_shoulder_horn", "t_shoulder_wires"], 147: ["t_crunch_horn", "t_crunch_wires"], 164: ["waist_horn", "t_waist_wires"], 197: ["a_roll_horn", "a_roll_wires"]}      # tay quay vào trước, chốt xuyên sau
MOVE = {**T.MOVE, 103: ["waist_servo"], 127: ["buttock_rim"]}
PULL = {"287a": [("stand_tube", np.array([0, -1.0, 0]), "ra")]}         # bước rút mảnh ra
UNIT = T.MOVE[45]
PIN, PEEK = "a_cap_groove_pin", 3.6                                   # từ bước 242 đến 246 đầu chốt này giữ con lăn: chốt còn ló ra trước 3,6 mm
HOLDS = range(242, 247)
SOLE = {64: 1, 65: -1, 66: -1}                                        # chiều đẩy ngang của ba chốt đế: SOLE_WAY trong docs/R&D/leg-snap/build/snap_lower.py
_up, _lo = (np.array(ORDER[i - 1]["way_out_world"], float) for i in (47, 49))      # chén rời bi về phía này
_X = np.array(K.KIN["frames"]["knee"])[:3, 0]
Z_ = np.array([0, 0, 1.0])
# bước chỉ nhích vài mm hoặc chỉ xoay: vẽ ở tư thế lúc bắt đầu, mũi tên đẩy vào mảnh; "ra" = gạt mảnh ra, mũi tên đi từ mảnh ra ngoài. (các mảnh đang làm, [(mảnh hoặc điểm, hướng[, "ra"])])
PUSH = {46: (UNIT + [f"ankle_{a}_{s}{b}" for s in ("upper", "lower") for a, b in (("rod", ""), ("cup", "_horn"), ("cup", "_foot"))], [("ankle_cup_upper_foot", _up, "ra"), ("ankle_cup_lower_foot", _lo, "ra"), ("foot_riser", Z_)]),
        47: (["ankle_rod_upper", "ankle_cup_upper_horn", "ankle_cup_upper_foot"], [("ankle_cup_upper_foot", -_up)]), 49: (["ankle_rod_lower", "ankle_cup_lower_horn", "ankle_cup_lower_foot"], [("ankle_cup_lower_foot", -_lo)]),
        51: (UNIT, [("foot_riser", Z_)]), 70: (["slide_wire"], [(np.array(K.KIN["sliders"]["front_slide"]["pin_on_slider"]), -_X)]), 124: (None, [])}
STATE = {47: 48, 49: 50}                                              # đường của hai bước này ghi ở bước kiểm kế sau
POSE = {77: None}                                                     # công đoạn đang gập gối, riêng bước này duỗi
AZ, EL = {40: 0, -40: 0.05, 82: 0.1, -82: 0.12, 140: 0.1, -140: 0.12, 0: 0.18, 180: 0.2}, {18: 0, 45: 0.1, -28: 0.22}
VIEWS = [(a, e) for a in AZ for e in EL]
VIEW = {a: [b] for a, b in {15: (40, 18), 25: (82, 18), 26: (-82, 18), 36: (140, 18), 53: (-40, 18), 72: (-40, 18), 78: (-40, 18), 93: (-40, 18), "105a": (125, 25), 114: (20, 30), 118: (30, 5), 123: (140, 18), 124: (180, 18), 135: (140, -28), 141: (82, -28), 149: (40, -28), 163: (140, 45), 183: (180, 45), 192: (40, 30), 193: (40, 30), 222: (0, 18), 233: (180, 18), 236: (140, 18), 242: (-140, 18), 244: (-82, -28), 245: (-82, -28), 247: (40, -20), 249: (140, 18), 250: (140, 18), 272: (140, 18), 273: (-40, 18)}.items()}      # {bước: [hướng nhìn]}: chọn bằng mắt ở bước máy chấm không ra
VIEW |= {145: [(0, 18), (0, 45), (180, 18)], 190: [(0, 45), (40, 45), (40, 18)]} | dict.fromkeys((173, 174, 175, 180), [(0, 18), (0, 45), (40, 45)])
TIGHT = {149: 24, 242: 18, 244: 16, 245: 16, 247: 18}                                                            # {bước: khung hẹp nhất, mm thật}: mảnh rất nhỏ thì phóng to hơn mức thường (32)
WIDE = {135: 16}                                                      # {bước: bề rộng chốt, mm}: chốt to hơn 9 mm mà vẫn muốn chấm đỏ nằm ở miệng lỗ
GLASS = {192: ("t_belly_1",), 193: ("t_belly_1",), 242: ("a_cap",), 249: ("a_cap", "a_cap_lid"), 250: ("a_cap", "a_cap_lid")}                                                            # {bước: khối che chỗ lắp, vẽ nhìn xuyên qua}
HOLD_TO = {69: [("slide_wire", np.array(K.KIN["sliders"]["front_slide"]["pin_on_slider"]), _X)]}      # {bước: [(khối, điểm trên khối ở chỗ cuối, chiều dùng tay gạt)]}: mũi tên thêm
BOTH = {145}                                                          # hai bên đi chung một chỗ ở giữa nhưng vẫn vẽ cả hai mũi tên
LAST = {250}                                                          # đoạn cuối rất ngắn nhưng là động tác bấm: vẫn vẽ thành mũi tên riêng
FAR = {15: [110], 114: [22], 123: [20], 136: [38], 233: [30], 242: [9]}                                                     # {bước: [kéo ra xa chỗ gãy bao nhiêu mm]}: để gần cho thấy đoạn cuối ngắn
shift = lambda v: np.block([[np.eye(3), np.array(v, float)[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]])
at = lambda M, p: M[:3, :3] @ p + M[:3, 3]


class Step:
    """Một hình: base = {khối: chỗ đặt} đứng yên; groups = các nhóm đi vào, theo thứ tự; place(s) = chỗ của mảnh đang đi khi còn cách chỗ cuối s mm đường đi."""
    def __init__(s, key, stage):
        name, _, pose, _ = T.STEPS[stage]
        s.key, s.stage, s.push, s.turn, s._anchors = key, stage, [], None, None
        i = int(str(key).rstrip("a"))
        s.src = {} if key in MADE else ORDER[i - 1]
        s.pose = POSE.get(key, pose) or {}
        X = K.place(s.pose, [i])
        s.dirs = {}
        if i in HOLDS and P.WHOLE:
            Y = K.pose({"shoulder_roll": 55.0})
            X[PIN] = K.pose(s.pose)["cap"] @ np.linalg.inv(Y["cap"]) @ shift([0, PEEK, 0]) @ Y[BODY[PIN]]
        s.home = lambda n: X[n]
        show = upper.SHOW.get(name) if P.WHOLE else None
        if key in MADE:
            fix, s.groups, d = MADE[key]
            fix = set(fix)
        else:
            j = next(j for j, q in enumerate(ORDER, 1) if q["parts"] == ["stand_tube"]) + 1 if i == PLUG else i
            fix = {n for n in FIXED[j] if not show or BODY[n] in show and ("upper_arm" in show or not n.startswith("a_"))}
            if i == PLUG:                                            # lắp trên robot đã xong, không phải trên khung chậu rời
                fix = set(P.MAN) - {"stand_tube"}
            q = MOVE.get(i, s.src["parts"])
            q = [n for n in q if n in s.src["parts"]]
            if i in PUSH:
                q = PUSH[i][0] or s.src["parts"]
            fix |= set(s.src["parts"]) - {"waist_horn"} if i == 103 else set(s.src["parts"])
            fix -= set(q)
            s.groups = [[n] for n in SPLIT[i]] if i in SPLIT else [q]
            if i == 242:
                s.groups, s.dirs = [q, [PIN]], {PIN: np.array([0, 1.0, 0])}
            elif i in HOLDS:
                s.groups, fix = ([[*q, PIN]], fix) if i == 246 else ([q], fix | {PIN})
            d = None if i in PUSH else T.WAY[i] if i in T.WAY else K.exit_dir(i)
            if i == 15:                                              # thanh dài luồn dọc theo chính nó, từ trên xuống
                q = P.mesh("ankle_rod_upper").vertices
                d = s.home("ankle_rod_upper")[:3, :3] @ np.linalg.svd(q - q.mean(0), full_matrices=False)[2][0]
                d = d * np.sign(d[2])
        s.live = [n for q in s.groups for n in q]
        s.states = None
        k = STATE.get(i, i) if key not in MADE else 0
        if key not in MADE and k - 1 in CA.PATH_SOURCE and k != 70:
            W = CA.path(k - 1)
            W = W[SOLE[k]] if isinstance(W, dict) else W
            s.states = [{n: s.home(n) for n in s.src["parts"]} if k not in (46, 48, 50, 51) else None] + [q for _, q in W]
            s.states = [q for q in s.states if q]
        elif "path" in s.src:
            s.states = [{n: np.array(M, float) @ s.home(n) for n in s.live} for M in s.src["path"]]
        s.base = {n: s.home(n) for n in fix}
        s.d = None if d is None else np.array(d, float) / np.linalg.norm(d)
        if s.states:
            c = [np.mean([at(q[n], CEN(n)) for n in (UNIT if k == 45 else s.live)], axis=0) for q in s.states]
            s.run = np.r_[0, np.linalg.norm(np.diff(c, axis=0), axis=1).cumsum()]
            s.cen = np.array(c)
            A = s.states[0][s.live[0]][:3, :3]
            ang = [np.degrees(np.arccos(np.clip((np.trace(q[s.live[0]][:3, :3] @ A.T) - 1) / 2, -1, 1))) for q in s.states]
            if k in (22, 35) or max(ang) > 80 and k not in (45, 46, 48, 50, 51, 123, 124):
                m = int(np.argmax(np.array(ang) > max(ang) - 0.5))
                s.turn = turning(s.states[m][s.live[0]] @ np.linalg.inv(s.states[0][s.live[0]]), s.live[0], s.home(s.live[0]))
        if key == 124:
            s.turn = turning(K.pose({"hip_roll": 26.0})["yoke"] @ np.linalg.inv(K.pose({})["yoke"]), "hip_yoke", K.pose({})["yoke"])
        if key in PULL or i in PUSH and key not in MADE:
            s.push = PULL[key] if key in PULL else PUSH[i][1]
        s.glass = GLASS.get(key, ())
        every = (*s.base, *s.live)
        if key not in BACK:
            X0 = K.pose({})
            if s.pose:
                BENT.update({n: s.pose for n in every if key != 124 and not np.allclose(K.pose(s.pose)[BODY[n]], X0[BODY[n]])})
                if key == 124:
                    BENT.clear()
            q = next((BENT[n] for n in every if n in BENT), None) if not s.pose else None
            BACK[key] = q if q and any(n not in BENT for n in every) else None
            if BACK[key]:
                for n in [n for n in BENT if BENT[n] == q]:
                    del BENT[n]
        twin = P.WHOLE and (set(s.base) | set(s.live)) & {"t_chest_core", "t_abdomen_core", "h_skull"}
        two = [n for n in (*s.base, *s.live) if P.WHOLE and P.MAN[n]["copies"] == 2]
        s.twin = {n for n in two if twin and BODY[n] in TWIN and not n.startswith("a_") or i == PLUG}
        if "pelvis_frame" in {*s.base, *s.live} and not s.twin:      # quanh khung chậu: công đoạn trước đã xong cả hai bên thì vẽ cả hai; công đoạn có mảnh giữa thì lắp hai bên cùng lúc
            for n in (*s.base, *s.live):
                MOUNT.setdefault(n, stage)
            both = any(P.MAN[n]["copies"] == 1 for q in T.STEPS[stage][1] for n in ORDER[q - 1]["parts"])
            s.twin = {n for n in two if both or MOUNT[n] < stage}

    def done(s):
        """Cụm khi xong bước này, mọi khớp đã về thẳng: [(khối, chỗ đặt, True, bên)]."""
        X = K.place({})
        o = {n: X[n] if s.pose else s.home(n) for n in (*s.base, *s.live)}
        return [(n, M, True, "L" if P.MAN[n]["copies"] == 2 else "M") for n, M in o.items()] + [(n, D.MIRROR @ o[n], True, "R") for n in o if n in s.twin]

    def anchors(s):
        """[(các mảnh rời nhau thành một cụm, thứ tự nhóm, chỗ chạm, [chỗ chạm phụ])]: mỗi cụm một mũi tên, đi theo chỗ nó chạm mảnh nhận chứ không theo tâm. Cụm có vài chốt thì mũi tên theo một chốt, các chốt kia là chỗ chạm phụ."""
        if s._anchors is None:
            s._anchors, s.core, s.con, have = [], [], [], list(s.base)
            for r, q in enumerate(s.groups):
                for c in clusters(q) if len(q) <= 6 else [q]:
                    w, q_ = touch(s, c, have)
                    out = s.leave()
                    q_ = [mouth(u, out, WIDE.get(s.key, 9)) for u in q_]                 # chốt: chấm đỏ nằm ở miệng lỗ, không nằm trong ruột mảnh
                    p, more = q_[0][0], [v[0] for v in q_[1:]]
                    if s.turn is not None:                           # mảnh còn xoay: theo một điểm của nó nằm trên trục xoay, để phần xoay không thành một đoạn đường
                        a, u = s.turn[:2]
                        c, p, more = sorted(c, key=lambda n: n != s.live[0]), a + u * (u @ (p - a)), []
                    put = lambda n: points(n)[::6] @ s.home(n)[:3, :3].T + s.home(n)[:3, 3]
                    v = np.concatenate([put(n) for n in c])
                    if np.ptp(v, axis=0).max() > 45 and s.key != 124:      # cụm lớn: chỉ cần thấy rõ quanh chỗ nối, cả cụm đã có ở ô nhỏ
                        v = v[((v > w.min(0) - 13) & (v < w.max(0) + 13)).all(1)]
                    s.core.append((c, r, v))
                    s.con.append((c, r, np.concatenate([v[1] for v in q_])))
                    if len(c) == 1 and c[0].endswith("_wires"):      # bốn đoạn chốt rời: mỗi đoạn một mũi tên
                        s._anchors += [(c, r, at(s.home(c[0]), b.vertices.mean(0)), []) for b in P.mesh(c[0]).split(only_watertight=False)]
                    else:
                        s._anchors.append((c, r, p, more))
                have += q
        return s._anchors

    def leave(s):
        """Hướng rời chỗ lắp (ngược chiều đưa vào ở những mm cuối)."""
        if s.d is not None or not s.states:
            return s.d if s.d is not None else Z_
        k = int(np.searchsorted(s.run, 0.8))
        v = s.cen[min(k, len(s.cen) - 1)] - s.cen[0]
        return v / max(np.linalg.norm(v), 1e-9)

    def region(s, xs, R):
        """Vùng phải thấy rõ, chiếu theo R: (góc của mảnh ở chỗ đang vẽ, góc của mảnh ở chỗ cuối)."""
        s.anchors()
        if s.push:                                                   # bước chỉ nhích: quanh các chỗ đặt mũi tên
            it = {n: M for n, M, _, sd in s.items([0.0] * len(s.groups)) if sd != "R"}
            q = np.array([at(it[w], CEN(w)) if isinstance(w, str) else w for w, *_ in s.push])
            q = np.concatenate([q + np.array(e) * 12 for e in np.ndindex(2, 2, 2)] + [q - np.array(e) * 12 for e in np.ndindex(2, 2, 2)]) @ R[:2].T
            return [(q.min(0), q.max(0))] * 2
        o = []
        for x in (xs, [0.0] * len(xs)):
            q = [v @ (M := s.place(x[r])[c[0]] @ np.linalg.inv(s.home(c[0])))[:3, :3].T + M[:3, 3] for c, r, v in s.core]
            q = np.concatenate([v * [f, 1, 1] for c, v in zip(s.core, q) for f in ((1, -1) if set(c[0]) & s.twin else (1,))]) @ R[:2].T
            o.append((q.min(0), q.max(0)))
        return o

    def track(s, c, p, x):
        """Điểm p (ở chỗ cuối, trên cụm c) khi còn x mm."""
        return at(s.place(x)[c[0]] @ np.linalg.inv(s.home(c[0])), p)

    def corner(s):
        """Quãng đường tới chỗ gãy cuối cùng (mm); 0 = đường thẳng."""
        if not s.states or s.push:
            return 0.0
        t = np.arange(0, s.run[-1], 1.0)
        c = np.stack([np.interp(t, s.run + np.arange(len(s.run)) * 1e-9, s.cen[:, k]) for k in range(3)], 1)
        v = np.diff(c, axis=0)
        v /= np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None]
        bad = np.flatnonzero(v @ v[-1] < 0.93)
        return float(t[bad[-1]] + 1) if len(bad) else 0.0

    def place(s, x, r=0):
        """Chỗ của mảnh đang đi (và của mảnh nền nào bị kéo theo) khi còn x mm; r: thứ tự nhóm trong một bước ghép nhiều lớp."""
        if s.push or s.key == 124:
            return dict(s.states[-1]) if s.states else {n: s.home(n) for n in s.live}
        if s.states:
            j = int(np.searchsorted(s.run, x))
            if j >= len(s.run):
                v = s.cen[-1] - s.cen[min(np.searchsorted(s.run, s.run[-1] - 2), len(s.run) - 2)]
                return {n: shift(v / np.linalg.norm(v) * (x - s.run[-1])) @ M for n, M in s.states[-1].items()}
            if j == 0:
                return s.states[0]
            f = (x - s.run[j - 1]) / max(s.run[j] - s.run[j - 1], 1e-9)
            return {n: s.states[j - 1][n] * (1 - f) + s.states[j][n] * f for n in s.states[j]}
        return {n: shift(s.dirs.get(n, s.d) * x) @ s.home(n) for n in s.live}

    def items(s, xs):
        """[(khối, chỗ đặt, đang lắp?, bên)] khi nhóm thứ r còn cách xs[r] mm."""
        o = dict(s.base)
        for r, q in enumerate(s.groups):
            p = s.place(xs[r])
            o.update({n: M for n, M in p.items() if n in q or r == 0 and n not in s.live})
        live = set(s.live)
        L = [(n, M, n in live, "L" if P.MAN[n]["copies"] == 2 else "M") for n, M in o.items()]
        return L + [(n, D.MIRROR @ o[n], n in live, "R") for n in o if n in s.twin]


_C = {}


def CEN(n):
    if n not in _C:
        v = P.mesh(n).vertices
        _C[n] = (v.min(0) + v.max(0)) / 2
    return _C[n]


_S = {}


def points(n):
    """Điểm rải đều trên mặt khối, để biết hai khối chạm nhau ở đâu."""
    if n not in _S:
        m = P.mesh(n)
        _S[n] = np.asarray(trimesh.sample.sample_surface(m, int(np.clip(m.area / 0.4, 500, 9000)), seed=0)[0])
    return _S[n]


def clusters(q):
    """Các mảnh rời nhau trong một nhóm. Hai mảnh có hộp bao chạm nhau thì cùng cụm."""
    b = {n: (lambda v: (v.min(0) - 0.15, v.max(0) + 0.15))(P.mesh(n).vertices) for n in q}
    o = []
    for n in q:
        hit = [c for c in o if any((b[n][0] < b[m][1]).all() and (b[m][0] < b[n][1]).all() for m in c)]
        o = [c for c in o if c not in hit] + [[n] + [m for c in hit for m in c]]
    return o


def touch(s, c, have):
    """Chỗ cụm c chạm các khối have khi đã nằm đúng chỗ: (mọi điểm chạm, [điểm chạm của từng chỗ]). Có hai đến bốn chốt nhỏ nằm rời nhau thì mỗi chốt một chỗ, chốt lớn đứng trước."""
    put = lambda n: points(n) @ s.home(n)[:3, :3].T + s.home(n)[:3, 3]
    v = np.concatenate([put(n) for n in c])
    lo, hi = v.min(0) - 1.5, v.max(0) + 1.5
    w = [u[((u > lo) & (u < hi)).all(1)] for n in have if n not in c for u in [put(n)]]
    w = np.concatenate([u for u in w if len(u)] or [np.zeros((0, 3))])
    if not len(w):
        return v, [v]
    d = cKDTree(w).query(v)[0]
    v = v[d <= max(0.45, np.quantile(d, 0.04))]
    g, k = connected_components(cKDTree(v).sparse_distance_matrix(cKDTree(v), 1.6) > 0, directed=False)
    q = sorted((v[k == j] for j in range(g) if (k == j).sum() >= max(8, 0.04 * len(v))), key=lambda u: -len(u))
    m = [u.mean(0) for u in q]
    if 2 <= len(q) <= 4 and all(np.ptp(u, axis=0).max() < 9 for u in q) and min(np.linalg.norm(a - b) for i, a in enumerate(m) for b in m[:i]) > 5:
        return v, q
    return v, [v]


def mouth(u, out, most):
    """Chỗ chạm u của một chốt nhỏ, rút ra theo hướng out: (tâm miệng lỗ, các điểm quanh miệng lỗ). Chỗ chạm rộng thì (tâm, mọi điểm)."""
    h = u @ out
    m = u.mean(0)
    if np.ptp(u - h[:, None] * out, axis=0).max() > most:
        return m, u
    top = np.quantile(h, 0.97)
    return m + out * (top - m @ out), u[h > top - 1.5]


def turning(M, n, home):
    """Phép xoay khi LẮP (ngược chiều tháo M): (điểm trên trục, trục, góc độ, bán kính, dọc trục)."""
    R = M[:3, :3]
    th = np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)))
    u = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    u /= np.linalg.norm(u)
    V = (P.mesh(n).vertices @ home[:3, :3].T) + home[:3, 3]
    c = V.mean(0)
    t = M[:3, 3] - u * (u @ M[:3, 3])
    p = c + np.linalg.lstsq(np.eye(3) - R + np.outer(u, u), R @ c + t - c, rcond=None)[0]      # điểm đứng yên gần tâm mảnh nhất
    w = V - p
    r = np.linalg.norm(w - np.outer(w @ u, u), axis=1).max()
    return p, u, -th, r


def box(ME, items, R):
    q = []
    for n, M, *_ in items:
        z, lo, _ = ME.map(n, np.asarray(M, float), R, PX)
        q.append([lo, lo + np.array(z.shape[::-1]) / PX])
    q = np.array(q)
    return q[:, 0].min(0), q[:, 1].max(0)


PX = 1.5


def frame(lo, hi, LO, HI, size, least=32.0):
    """Khung hình (góc dưới trái, tỉ lệ, cắt cận?) cho vùng đang làm [lo, hi] trong cả cụm [LO, HI]; chừa lề cho nhãn. least: khung không hẹp hơn chừng này mm thật."""
    size = np.array(size, float)
    room = size - [26, 12]
    whole = min(*(room / (HI - LO)), 5.0)
    m = np.maximum(7.0, 0.16 * (hi - lo))
    near = min(*(room / np.maximum(hi - lo + 2 * (m if least >= 32 else np.minimum(m, 0.2 * least)), least)), 144 / least)
    if whole > 0.75 * near:
        c = (LO + HI) / 2
        return c - size / whole / 2, whole, False
    w = size / near
    c = (lo + hi) / 2 - w / 2
    a, b = LO - 12 / near, HI + 12 / near                             # kéo khung về phía cụm cho đỡ trống, nhưng vùng đang làm không ra khỏi khung
    c = np.where(b - a > w, np.clip(c, a, np.maximum(b - w, a)), (a + b - w) / 2)
    c = np.clip(c, hi + 7 / near - w, lo - 7 / near)
    return c, near, True


def options(ME, s, size):
    """Chấm mọi hướng nhìn: [(điểm phạt, hướng, xs)]; phạt khi mũi tên ngắn vì đi về phía mắt, mảnh hoặc chỗ lắp bị che, mảnh quá nhỏ."""
    o, best = [], 0.0
    c0 = s.corner()
    big_ = max(np.ptp(np.concatenate([S_ @ s.home(n)[:3, :3].T + s.home(n)[:3, 3] for n in s.live for S_ in [P.mesh(n).bounds]]), axis=0))
    far = [c0 + e for e in FAR[s.key]] if s.key in FAR else [0.0] if s.push or s.key == 124 else [c0 + e for e in ((8, 14, 22, 32, 45, 62) if not c0 else (12, 20, 30, 45, 62)) + ((85, 115) if big_ > 40 else ())]
    s.anchors()
    con = np.concatenate([v for c, r, v in s.con]) if s.con else None
    for v in VIEW.get(s.key, VIEWS):
        R = flat.view(*v)
        still = [q for q in s.items([0.0] * len(s.groups)) if not q[2] and q[0] not in s.glass]
        LO, HI = box(ME, s.items([0.0] * len(s.groups)), R)
        LO, HI = LO - 90, HI + 90
        W, H = np.ceil((HI - LO) * PX).astype(int)
        Z0, _, _ = D.low(ME, [(n, M, -2) for n, M, *_ in still], R, PX, LO, W, H)
        Zr = Z0.copy()
        for n, M, *_ in still:
            z, p, dz = ME.map(n, M, R, PX)
            D.lay(Zr, np.zeros_like(Zr, np.int32), z, dz, int(round(H - (p[1] - LO[1]) * PX)) - z.shape[0], int(round((p[0] - LO[0]) * PX)), 1)
        seat = [(n, M, -1) for n, M, a, _ in s.items([0.0] * len(s.groups)) if a]
        cnt = np.array(D.low(ME, seat, R, PX, LO, W, H, Zr)[2]).sum(0)
        seen = cnt[1] / max(cnt[0], 1)
        if con is not None and not s.push:                           # chỗ chạm trên mảnh nhận có nhìn thấy không, khi mảnh chưa vào
            u = con @ R.T
            j, i = ((u[:, 0] - LO[0]) * PX).astype(int), (H - (u[:, 1] - LO[1]) * PX).astype(int)
            seen = 0.35 * seen + 0.65 * (Z0[np.clip(i, 0, H - 1), np.clip(j, 0, W - 1)] < u[:, 2] + 1.2).mean()
        best = max(best, seen)
        for x in far:
            if s.push:
                xs, p, d = [0.0] * len(s.groups), None, s.push[0][1] / np.linalg.norm(s.push[0][1])
            elif s.key == 124:
                xs, d = [0.0], np.array([-1.0, 0, 0])
            else:
                gap = max(9.0, 0.5 * x)
                xs = [x]
                for r in range(1, len(s.groups)):                     # nhóm sau xa hơn nhóm trước một khoảng bằng bề dày của nó
                    xs.append(xs[-1] + gap + thick(s.groups[r - 1], s) + 0.5 * thick(s.groups[r], s))
                a = np.mean([M[:3, 3] + M[:3, :3] @ CEN(n) for n, M in s.place(x).items() if n in s.groups[0]], axis=0)
                b = np.mean([M[:3, 3] + M[:3, :3] @ CEN(n) for n, M in s.place(max(c0, 0)).items() if n in s.groups[0]], axis=0)
                d = b - a
                d /= max(np.linalg.norm(d), 1e-9)
                e = np.mean([M[:3, 3] + M[:3, :3] @ CEN(n) for n, M in s.place(0.0).items() if n in s.groups[0]], axis=0) - b
            it = s.items(xs)
            mov = [(n, M, -1) for n, M, a, _ in it if a]
            cnt = np.array(D.low(ME, mov, R, PX, LO, W, H, Zr)[2]).sum(0)
            vis = cnt[1] / max(cnt[0], 1)
            (lo, hi), (l2, h2) = s.region(xs, R) if s.core else (box(ME, mov, R), box(ME, seat, R))
            A, B = box(ME, it, R)
            _, k, crop = frame(np.minimum(lo, l2), np.maximum(hi, h2), A, B, size, TIGHT.get(s.key, 32.0))
            p = np.hypot(*(R @ d)[:2])
            arrow = p * (x if not s.push else 12) * k if s.key != 124 else 9
            big = max(hi - lo) * k
            over = np.prod(np.maximum(np.minimum(hi, h2) - np.maximum(lo, l2), 0)) / np.prod(hi - lo)
            z = abs(float((R @ d)[2]))
            more = 0.25 * (z < 0.2)                                   # nhìn vuông góc quá thì hình phẳng như bản vẽ, khó nhận mặt
            if c0 and not s.push and s.key != 124 and np.linalg.norm(e) > 1.0:      # đoạn cuối của đường gãy cũng phải thấy được, và khác hướng đoạn trước
                u2, u1 = (R @ e)[:2] / np.linalg.norm(e), (R @ d)[:2]
                p2 = np.hypot(*u2)
                more += 2.4 * max(0, 0.7 - p2) + 2.0 * max(0, abs(u1 @ u2) / max(p * p2, 1e-6) - 0.8) / 0.2
            if s.turn is not None:
                more += 2.5 * max(0, 0.38 - abs(float(R[2] @ s.turn[1])))      # vòng xoay nhìn cạnh thì mũi tên cong thành đoạn thẳng
            if c0 and not s.push:                                     # đoạn đầu của đường gãy phải ló ra khỏi mảnh
                half = 0.5 * np.abs((hi - lo) @ np.abs((R @ d)[:2])) * k
                more += 2.0 * max(0, half + 7 - arrow) / (half + 7)
            elif not s.push and s.key != 124:                         # kéo xa cho mũi tên nằm giữa mảnh và chỗ lắp
                half = 0.5 * np.abs((hi - lo) @ np.abs((R @ d)[:2])) * k
                more += 2.0 * max(0, half + 11 - arrow) / (half + 11)
            if not s.push and abs(d[2]) < 0.35:                       # đi ngang mà vẽ thành thẳng đứng thì người xem tưởng nhấc lên hay hạ xuống
                more += 1.3 * max(0, abs((R @ d)[1]) / max(p, 1e-6) - 0.8) / 0.2
            if not s.push and s.key != 124 and len(A_ := s.anchors()) > 1:      # hai mảnh rời không nối đuôi nhau trên cùng một đường
                Q = [((R @ s.track(c, q, xs[r_]))[:2] * k, (R @ q)[:2] * k, r_) for c, r_, q, _ in A_]
                for i_, (a0, a1, ra) in enumerate(Q):
                    for j_, (b0, _, rb) in enumerate(Q):
                        if i_ != j_ and ra == rb:
                            t_ = np.clip((b0 - a0) @ (a1 - a0) / max((a1 - a0) @ (a1 - a0), 1e-9), 0, 1)
                            more += 0.25 * max(0, 5 - np.linalg.norm(a0 + t_ * (a1 - a0) - b0))
            f = more + 2.6 * max(0, 0.85 - p) + (3 if p < 0.3 else 0) + 3.0 * (1 - vis) + 1.2 * max(0, 10 - arrow) / 10 + 1.4 * max(0, 14 - big) / 14 + 0.8 * over + 1.1 * max(0, (R @ d)[2]) + 0.006 * (x - c0) * min(1, 50 / big_) + AZ.get(v[0], 0) + EL.get(v[1], 0) + 0.12 * crop
            o.append([f, v, xs, seen])
    for q in o:
        q[0] += 2.0 * (1 - q[3] / max(best, 1e-6))
    return o


def thick(q, s):
    v = np.concatenate([(P.mesh(n).vertices @ s.home(n)[:3, :3].T) @ s.d for n in q])
    return float(np.ptp(v))


def choose(costs, before=None):
    """Chọn hướng nhìn cho cả công đoạn: tổng phạt nhỏ nhất, đổi hướng giữa hai hình liền nhau thì phạt thêm."""
    turn = lambda a, b: 0.6 * min(abs((a[0] - b[0] + 180) % 360 - 180) / 90, 1.6) + 0.2 * (a[1] != b[1])
    tab, back = [], []
    for j, L in enumerate(costs):
        b = {}
        for q in L:
            if q[1] not in b or q[0] < b[q[1]][0]:
                b[q[1]] = q
        row = {}
        for v, q in b.items():
            if j == 0:
                row[v] = (q[0] + (0.4 * turn(v, before) if before else 0), None, q)
            else:
                u = min(tab[-1], key=lambda u: tab[-1][u][0] + turn(u, v))
                row[v] = (q[0] + tab[-1][u][0] + turn(u, v), u, q)
        tab.append(row)
    v = min(tab[-1], key=lambda v: tab[-1][v][0])
    o = []
    for row in tab[::-1]:
        o.append(row[v][2])
        v = row[v][1]
    return o[::-1]
