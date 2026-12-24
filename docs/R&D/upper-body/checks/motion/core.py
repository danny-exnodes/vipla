"""Independent pose code and contact test (checker 'motion'). Nothing from the repository checker is used.
Meshes -> own triangle tree in numba (smallest distance) -> manifold3d volume for pairs that touch."""
import os, sys, json, math
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("NUMBA_NUM_THREADS", "1"); os.environ.setdefault("TBB_NUM_THREADS", "1")
import numpy as np, numba as nb
ROOT = "D:/Projects/Danny/en-gunpla/"
ROBOT = os.environ.get("ROBOT", "snapshots/2-armour")                # which robot, folder below docs/R&D/upper-body
SNAP = ROOT + "docs/R&D/upper-body/" + ROBOT + "/"
CACHE = ROOT + "env/cache/upper-body/motion/" + ("" if ROBOT == "snapshots/2-armour" else ROBOT.replace("/", "-") + "/"); os.makedirs(CACHE, exist_ok=True)
os.environ["NUMBA_CACHE_DIR"] = CACHE + "numba"
KIN = json.load(open(SNAP + "kinematics.json", encoding="utf8"))
MAN = json.load(open(SNAP + "manifest.json", encoding="utf8"))
MID = set(KIN["sides"]["middle"])
J = KIN["joints"]
LIM = {k: v["range"] for k, v in KIN["limits_deg"].items() if isinstance(v, dict)}
ONCE = ["waist_yaw", "crunch", "neck_yaw", "neck_pitch"]
SIDED = ["hip_roll", "hip_pitch", "knee", "ankle_pitch", "ankle_roll", "shoulder_pitch", "shoulder_roll", "arm_twist", "elbow", "wrist"]
ALLJ = ONCE + [s + "." + j for s in "LR" for j in SIDED]
CENTRE = {"pelvis", "abdomen", "chest", "neck", "head"}
MIR = np.diag([-1.0, 1, 1, 1])

# ---------- pose ----------
def rot(p, a, deg):
    a = np.asarray(a, float); a = a / np.linalg.norm(a); t = math.radians(deg); p = np.asarray(p, float)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    R = np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = p - R @ p; return M
def jt(name, deg): return rot(J[name]["point"], J[name]["axis"], deg)
def ap(M, p): return M[:3, :3] @ np.asarray(p, float) + M[:3, 3]
def link(p0, q0, p1, q1):
    """rigid motion that carries the rod p0-q0 to p1-q1 with the least turn"""
    u = np.subtract(q0, p0); v = np.subtract(q1, p1); u = u / np.linalg.norm(u); v = v / np.linalg.norm(v)
    w = np.cross(u, v); s = np.linalg.norm(w)
    M = np.eye(4)
    if s > 1e-12:
        M = rot([0, 0, 0], w / s, math.degrees(math.atan2(s, float(u @ v))))
    M[:3, 3] = np.asarray(p1) - M[:3, :3] @ np.asarray(p0); return M
def crank(shaft, pin, other0, other1):
    """angle of the crank so that the rod keeps its length; same branch as at rest"""
    c = np.asarray(J[shaft]["point"], float); a = np.asarray(J[shaft]["axis"], float); a = a / np.linalg.norm(a)
    r = np.asarray(pin, float) - c; ax = (r @ a) * a; u = r - ax; v = np.cross(a, u); L2 = float(np.sum((np.asarray(pin) - other0) ** 2))
    def sol(q):
        d = np.asarray(q, float) - c - ax; C = (u @ u + d @ d - L2) / 2; A = u @ d; B = v @ d; h = math.hypot(A, B)
        if abs(C) > h: raise ValueError("rod does not reach: " + shaft)
        f = math.atan2(B, A); g = math.acos(C / h); return f - g, f + g
    wrap = lambda x: (x + math.pi) % (2 * math.pi) - math.pi
    s0 = [abs(wrap(x)) for x in sol(other0)]; k = int(s0[1] < s0[0])
    return math.degrees(wrap(sol(other1)[k]))
def side_leg(q):
    """transforms of the leg bodies of the LEFT side relative to the pelvis; q = own angles"""
    T = {}; R = KIN["rods"]
    T["yoke"] = jt("hip_roll", q["hip_roll"])
    T["thigh"] = T["flange"] = T["servo_knee"] = T["yoke"] @ jt("hip_pitch", -q["hip_pitch"])
    b = jt("knee_upper", q["knee"] / 2)
    T["knee_block"] = T["thigh"] @ b
    T["shin"] = T["servo_ankle_upper"] = T["servo_ankle_lower"] = T["knee_block"] @ jt("knee_lower", q["knee"] / 2)
    c = jt("ankle_pitch", -q["ankle_pitch"]); f = c @ jt("ankle_roll", q["ankle_roll"])
    T["ankle_cross"] = T["shin"] @ c; T["foot"] = T["shin"] @ f
    def rod(parent, shaft, horn_body, rod_body, on, off, move):
        off1 = ap(move, off); h = jt(shaft, crank(shaft, on, np.asarray(off, float), off1))
        T[horn_body] = parent @ h; T[rod_body] = parent @ link(on, off, ap(h, on), off1)
    r = R["knee_link"]; rod(T["thigh"], "knee_servo_shaft", "horn_knee", "rod_knee", r["on_horn"], r["on_block"], b)
    r = R["ankle_rod_upper"]; rod(T["shin"], "ankle_servo_upper_shaft", "horn_ankle_upper", "rod_ankle_upper", r["ball_on_horn"], r["ball_on_foot"], f)
    r = R["ankle_rod_lower"]; rod(T["shin"], "ankle_servo_lower_shaft", "horn_ankle_lower", "rod_ankle_lower", r["ball_on_horn"], r["ball_on_foot"], f)
    r = R["pitch_link"]; rod(T["yoke"], "pitch_servo_shaft", "pitch_horn", "pitch_link", r["on_horn"], r["on_flange"], jt("hip_pitch", -q["hip_pitch"]))
    r = R["roll_link"]; rod(np.eye(4), "roll_servo_shaft", "roll_horn", "roll_link", r["on_horn"], r["on_yoke"], T["yoke"])
    s = KIN["sliders"]["front_slide"]; d = np.asarray(s["direction"]); d = d / np.linalg.norm(d); p0 = np.asarray(s["pin_on_block"]); q0 = np.asarray(s["pin_on_slider"]); L = np.linalg.norm(p0 - q0)
    p1 = ap(b, p0); w = q0 - p1; B = w @ d; disc = B * B - (w @ w - L * L)
    if disc < 0: raise ValueError("wire")
    ss = [-B - math.sqrt(disc), -B + math.sqrt(disc)]; w0 = q0 - p0; B0 = w0 @ d; k = 0 if abs(-B0 - abs(B0)) < abs(-B0 + abs(B0)) else 1; x = ss[k]
    S = np.eye(4); S[:3, 3] = d * x; T["front_slide"] = T["thigh"] @ S; T["slide_wire"] = T["thigh"] @ link(p0, q0, p1, q0 + d * x)
    return T
K_CAP = 0.68
def side_arm(q):
    T = {}; T["shoulder"] = jt("shoulder_pitch", q["shoulder_pitch"]); T["upper_arm"] = T["shoulder"] @ jt("shoulder_roll", q["shoulder_roll"])
    if "cap_lift" in J: T["cap"] = T["shoulder"] @ jt("cap_lift", K_CAP * q["shoulder_roll"] + q.get("lag", 0.0))
    T["arm_lower"] = T["upper_arm"] @ jt("arm_twist", q["arm_twist"]); T["forearm"] = T["arm_lower"] @ jt("elbow", q["elbow"]); T["hand"] = T["forearm"] @ jt("wrist", q["wrist"]); return T
def pose(q):
    """{body: 4x4}; right bodies as R_<body>; q in degrees, missing = 0"""
    T = {"pelvis": np.eye(4)}
    T["abdomen"] = jt("waist_yaw", q.get("waist_yaw", 0)); T["chest"] = T["abdomen"] @ jt("crunch", q.get("crunch", 0))
    T["neck"] = T["chest"] @ jt("neck_yaw", q.get("neck_yaw", 0)); T["head"] = T["neck"] @ jt("neck_pitch", q.get("neck_pitch", 0))
    for s in "LR":
        o = {j: q.get(s + "." + j, 0.0) for j in SIDED + ["lag"]}
        for parent, part in ((np.eye(4), side_leg(o)), (T["chest"], side_arm(o))):
            for b, M in part.items(): T[("R_" if s == "R" else "") + b] = parent @ (MIR @ M @ MIR if s == "R" else M)
    return T

# joints that a body depends on
_leg = {"yoke": ["hip_roll"], "roll_horn": ["hip_roll"], "roll_link": ["hip_roll"], "thigh": ["hip_roll", "hip_pitch"]}
for b in ("flange", "servo_knee"): _leg[b] = _leg["thigh"]
for b in ("pitch_horn", "pitch_link"): _leg[b] = ["hip_roll", "hip_pitch"]
for b in ("knee_block", "shin", "servo_ankle_upper", "servo_ankle_lower", "horn_knee", "rod_knee", "front_slide", "slide_wire"): _leg[b] = ["hip_roll", "hip_pitch", "knee"]
_leg["ankle_cross"] = _leg["shin"] + ["ankle_pitch"]
for b in ("foot", "horn_ankle_upper", "horn_ankle_lower", "rod_ankle_upper", "rod_ankle_lower"): _leg[b] = _leg["shin"] + ["ankle_pitch", "ankle_roll"]
_arm = {}; _c = []
for b, j in (("shoulder", "shoulder_pitch"), ("upper_arm", "shoulder_roll"), ("arm_lower", "arm_twist"), ("forearm", "elbow"), ("hand", "wrist")): _c = _c + [j]; _arm[b] = _c
if "cap" in KIN["bodies"]: _arm["cap"] = ["shoulder_pitch", "shoulder_roll"]
DEP = {"pelvis": [], "abdomen": ["waist_yaw"], "chest": ["waist_yaw", "crunch"], "neck": ["waist_yaw", "crunch", "neck_yaw"], "head": ["waist_yaw", "crunch", "neck_yaw", "neck_pitch"]}
for s, pre in (("L", ""), ("R", "R_")):
    for b, l in _leg.items(): DEP[pre + b] = [s + "." + j for j in l]
    for b, l in _arm.items(): DEP[pre + b] = ["waist_yaw", "crunch"] + [s + "." + j for j in l]
_rigid = {"flange": "thigh", "servo_knee": "thigh", "servo_ankle_upper": "shin", "servo_ankle_lower": "shin"}
def between(a, b):
    """joints whose angle changes how body a stands to body b"""
    x, y = DEP[a], DEP[b]; n = 0
    if (a.endswith("cap") or b.endswith("cap")) and a != b:
        r = set(x) ^ set(y); c = a if a.endswith("cap") else b; o = b if c == a else a
        if c.startswith("R_") == o.startswith("R_") and (o.replace("R_", "") in _arm): r.add(("R." if c.startswith("R_") else "L.") + "shoulder_roll")
        return r
    while n < min(len(x), len(y)) and x[n] == y[n]: n += 1
    # linkage bodies: same chain but another motion
    r = set(x[n:]) | set(y[n:])
    if not r:
        A, B = a.replace("R_", ""), b.replace("R_", ""); A, B = _rigid.get(A, A), _rigid.get(B, B)
        if A != B: r = {x[-1]} if x else set()
        if A != B and {A, B} & {"foot", "horn_ankle_upper", "horn_ankle_lower", "rod_ankle_upper", "rod_ankle_lower"}: r = set(x[-2:])
    return r

# ---------- rules ----------
def interp(table, k, h):
    hp = table["hip_pitch"]; ks = sorted(int(x) for x in table["smallest_roll"]); k = min(max(k, 0), 90); h = min(max(h, hp[0]), hp[-1])
    row = [np.interp(h, hp, table["smallest_roll"][str(x)]) for x in ks]; return float(np.interp(k, ks, row))
def step_least(at, least, x):
    """between two entries the larger value"""
    x = min(max(x, at[0]), at[-1])
    for i in range(len(at) - 1):
        if at[i] <= x <= at[i + 1]:
            if x == at[i]: return least[i]
            if x == at[i + 1]: return least[i + 1]
            return max(least[i], least[i + 1])
    return least[0]
def broken(q, eps=1e-6, cross=False):
    """names of all rules this pose breaks"""
    out = []
    for j in ALLJ:
        lo, hi = LIM[j.split(".")[-1]]; v = q.get(j, 0.0)
        if v < lo - eps or v > hi + eps: out.append("limit " + j)
    get = lambda s, j: q.get(j, 0.0) if j in ONCE else q.get(s + "." + j, 0.0)
    for s in "LR":
        need = interp(KIN["own_side_smallest_roll"]["any_ankle"], get(s, "knee"), get(s, "hip_pitch"))
        if get(s, "hip_roll") < need - eps: out.append(f"{s} own_side_roll")
        for i, r in enumerate(KIN["least_angle"]):
            if get(s, r["joint"]) < step_least(r["at"], r["least"], get(s, r["against"])) - eps: out.append(f"{'' if r['joint'] in ONCE else s} least {i} {r['joint']}/{r['against']}".strip())
        for i, r in enumerate(KIN["avoid"]):
            if all(a <= get(s, j) <= b for j, (a, b) in r["pose"].items()): out.append(f"{s} avoid {i}")
    return sorted(set(out))

# ---------- meshes ----------
def parts():
    """[(name, body, file, mirrored)] with the right copies"""
    f = {p["name"]: p["file"] for p in MAN["parts"]}; out = []
    for b, v in KIN["bodies"].items():
        for p in v["parts"]:
            out.append((p, b, f[p], False))
            if p not in MID: out.append(("R_" + p, b if b in CENTRE else "R_" + b, f[p], True))
    return out
PARTS = parts(); NAME = [p[0] for p in PARTS]; IDX = {n: i for i, n in enumerate(NAME)}

def read_stl(path):
    d = np.fromfile(path, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), offset=84); return d["v"]
def solid(file, tol):
    import manifold3d as m3
    v = read_stl(SNAP + "stl/" + file).reshape(-1, 3); u, inv = np.unique(v, axis=0, return_inverse=True); f = inv.reshape(-1, 3)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    m = m3.Manifold(m3.Mesh(u.astype(np.float32), f.astype(np.uint32)))
    if tol: m = m.simplify(tol)
    return m

@nb.njit(cache=True)
def build(tri):
    n = len(tri); cen = (tri[:, 0] + tri[:, 1] + tri[:, 2]) / 3; order = np.arange(n)
    N = 2 * n + 1; lo = np.empty((N, 3)); hi = np.empty((N, 3)); ch = np.full((N, 2), -1); rg = np.zeros((N, 2), np.int64)
    st = [(0, 0, n)]; cnt = 1
    while len(st):
        k, a, b = st.pop(); l = np.full(3, 1e30); h = np.full(3, -1e30); cl = np.full(3, 1e30); chh = np.full(3, -1e30)
        for i in range(a, b):
            t = order[i]
            for d in range(3):
                for c in range(3):
                    x = tri[t, c, d]
                    if x < l[d]: l[d] = x
                    if x > h[d]: h[d] = x
                y = cen[t, d]
                if y < cl[d]: cl[d] = y
                if y > chh[d]: chh[d] = y
        lo[k] = l; hi[k] = h; rg[k, 0] = a; rg[k, 1] = b
        if b - a <= 3: continue
        d = int(np.argmax(chh - cl)); sub = order[a:b]; srt = np.argsort(cen[sub, d]); order[a:b] = sub[srt]; m = (a + b) // 2
        ch[k, 0] = cnt; ch[k, 1] = cnt + 1; st.append((cnt, a, m)); st.append((cnt + 1, m, b)); cnt += 2
    return tri[order], lo[:cnt], hi[:cnt], ch[:cnt], rg[:cnt]

@nb.njit(cache=True)
def _dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
@nb.njit(cache=True)
def segseg(p1, q1, p2, q2):
    d1 = q1 - p1; d2 = q2 - p2; r = p1 - p2; a = _dot(d1, d1); e = _dot(d2, d2); f = _dot(d2, r)
    if a <= 1e-14 and e <= 1e-14: return _dot(r, r)
    if a <= 1e-14: s = 0.0; t = min(max(f / e, 0.0), 1.0)
    else:
        c = _dot(d1, r)
        if e <= 1e-14: t = 0.0; s = min(max(-c / a, 0.0), 1.0)
        else:
            b = _dot(d1, d2); den = a * e - b * b
            s = min(max((b * f - c * e) / den, 0.0), 1.0) if den > 1e-12 else 0.0
            t = (b * s + f) / e
            if t < 0: t = 0.0; s = min(max(-c / a, 0.0), 1.0)
            elif t > 1: t = 1.0; s = min(max((b - c) / a, 0.0), 1.0)
    w = r + d1 * s - d2 * t; return _dot(w, w)
@nb.njit(cache=True)
def cross(a, b): return np.array([a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]])
@nb.njit(cache=True)
def ptface(p, A):
    """squared distance to the inside of the face, 1e30 if the foot lies outside"""
    e0 = A[1] - A[0]; e1 = A[2] - A[0]; n = cross(e0, e1); nn = _dot(n, n)
    if nn < 1e-18: return 1e30
    w = p - A[0]; g = _dot(cross(e0, w), n) / nn; b = _dot(cross(w, e1), n) / nn
    if g < 0 or b < 0 or g + b > 1: return 1e30
    d = _dot(w, n); return d * d / nn
@nb.njit(cache=True)
def segtri(p, q, A):
    e0 = A[1] - A[0]; e1 = A[2] - A[0]; n = cross(e0, e1); a = _dot(p - A[0], n); b = _dot(q - A[0], n)
    if (a > 0) == (b > 0) or a == b: return False
    x = p + (q - p) * (a / (a - b)); nn = _dot(n, n)
    if nn < 1e-18: return False
    w = x - A[0]; g = _dot(cross(e0, w), n) / nn; c = _dot(cross(w, e1), n) / nn
    return g >= 0 and c >= 0 and g + c <= 1
@nb.njit(cache=True)
def tritri(A, B, best):
    for i in range(3):
        if segtri(A[i], A[(i + 1) % 3], B) or segtri(B[i], B[(i + 1) % 3], A): return 0.0
    for i in range(3):
        best = min(best, ptface(A[i], B), ptface(B[i], A))
        for j in range(3): best = min(best, segseg(A[i], A[(i + 1) % 3], B[j], B[(j + 1) % 3]))
    return best
@nb.njit(cache=True)
def mindist(ta, la, ha, ca, ra, tb, lb, hb, cb, rb, R, t, cut):
    """smallest distance of A (moved by R, t into the frame of B) and B, at most cut; 0 = surfaces cross"""
    best = cut * cut; aR = np.abs(R); st = [(0, 0)]
    while len(st):
        i, j = st.pop(); c = R @ ((la[i] + ha[i]) / 2) + t; h = aR @ ((ha[i] - la[i]) / 2); s = 0.0
        for d in range(3):
            g = max(lb[j, d] - c[d] - h[d], c[d] - h[d] - hb[j, d])
            if g > 0: s += g * g
        if s >= best: continue
        # the same test in the frame of A
        w = (lb[j] + hb[j]) / 2 - t; cc = R.T @ w; hh = aR.T @ ((hb[j] - lb[j]) / 2); s = 0.0
        for d in range(3):
            g = max(la[i, d] - cc[d] - hh[d], cc[d] - hh[d] - ha[i, d])
            if g > 0: s += g * g
        if s >= best: continue
        A = ca[i, 0] < 0; B = cb[j, 0] < 0
        if A and B:
            for x in range(ra[i, 0], ra[i, 1]):
                X = np.empty((3, 3))
                for k in range(3): X[k] = R @ ta[x, k] + t
                for y in range(rb[j, 0], rb[j, 1]):
                    best = min(best, tritri(X, tb[y], best))
                    if best == 0.0: return 0.0
        elif B or (not A and np.max(ha[i] - la[i]) > np.max(hb[j] - lb[j])): st.append((ca[i, 0], j)); st.append((ca[i, 1], j))
        else: st.append((i, cb[j, 0])); st.append((i, cb[j, 1]))
    return math.sqrt(best)

class World:
    def __init__(self, tol=0.01):
        import pickle; f = CACHE + f"mesh-{tol}.pkl"; self.tol = tol
        if not os.path.exists(f): self.make(tol, f)
        self.D = pickle.load(open(f, "rb")); self.sol = {}; self.full = {}; self.rest = {}
        self.body = [p[1] for p in PARTS]; self.lo = np.array([self.D[p[0]][1][0] for p in PARTS]); self.hi = np.array([self.D[p[0]][2][0] for p in PARTS])
        n = len(PARTS); bs = sorted(set(self.body)); self.btw = {(a, b): between(a, b) for a in bs for b in bs}
        self.I, self.K = np.triu_indices(n, 1)
        self.bw = [self.btw[self.body[i], self.body[k]] for i, k in zip(self.I, self.K)]
        self.moving = np.array([len(x) > 0 for x in self.bw])
        self.nb = np.array([len(x) for x in self.bw])
        self.legonly = np.array([all(j.split(".")[-1] in SIDED[:5] and j[0] == next(iter(x))[0] for j in x) if x else True for x in self.bw])
    @staticmethod
    def make(tol, f):
        import pickle; D = {}
        for n, b, file, mir in PARTS:
            if mir: continue
            m = solid(file, tol).to_mesh(); v = np.asarray(m.vert_properties)[:, :3].astype(float); t = np.asarray(m.tri_verts)
            D[n] = build(v[t])
            if n not in MID: w = v * [-1, 1, 1]; D["R_" + n] = build(w[t[:, ::-1]])
        pickle.dump(D, open(f, "wb"))
    def manifold(self, i, full=False):
        S = self.full if full else self.sol
        if i not in S:
            import manifold3d as m3; n, b, file, mir = PARTS[i]; m = solid(file, 0 if full else self.tol); S[i] = m.mirror((1, 0, 0)) if mir else m
        return S[i]
    def volume(self, i, k, T, full=False):
        M = np.linalg.inv(T[self.body[k]]) @ T[self.body[i]]
        return float((self.manifold(i, full).transform(M[:3]) ^ self.manifold(k, full)).volume())
    def restvol(self, i, k, full=False):
        if (i, k, full) not in self.rest: self.rest[i, k, full] = self.volume(i, k, pose({}), full)
        return self.rest[i, k, full]
    def dist(self, i, k, T, cut):
        M = np.linalg.inv(T[self.body[k]]) @ T[self.body[i]]; return mindist(*self.D[NAME[i]], *self.D[NAME[k]], np.ascontiguousarray(M[:3, :3]), M[:3, 3].copy(), cut)
    def near(self, T, cut, mask):
        c = (self.lo + self.hi) / 2; h = (self.hi - self.lo) / 2; R = np.array([T[b][:3, :3] for b in self.body]); t = np.array([T[b][:3, 3] for b in self.body])
        C = np.einsum("nij,nj->ni", R, c) + t; H = np.einsum("nij,nj->ni", np.abs(R), h)
        w = np.where(mask)[0]; g = np.abs(C[self.I[w]] - C[self.K[w]]) - H[self.I[w]] - H[self.K[w]]; return w[(g < cut).all(1)]
    def test(self, q, mask=None, cut=0.5, minvol=0.02, closest=False):
        """contacts beyond rest: [(a, b, mm3 more than at rest, mm3)]; with closest also the smallest distances of pairs that are farther apart at rest"""
        T = pose(q); mask = self.moving if mask is None else mask; out = []; gaps = []
        for w in self.near(T, cut, mask):
            i, k = int(self.I[w]), int(self.K[w]); d = self.dist(i, k, T, cut)
            if d <= 0:
                v = self.volume(i, k, T)
                if v > minvol:
                    r = self.restvol(i, k)
                    if v - r > minvol: out.append((NAME[i], NAME[k], round(v - r, 3), round(v, 3)))
                    d = -(v - r)
            if closest and d < cut: gaps.append((d, NAME[i], NAME[k]))
        return (out, sorted(gaps)) if closest else out
    def confirm(self, a, b, q):
        i, k = IDX[a], IDX[b]; return round(self.volume(i, k, pose(q), True) - self.restvol(i, k, True), 3)
def low_priority():
    import psutil; psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
