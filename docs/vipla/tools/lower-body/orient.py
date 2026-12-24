"""Hướng in của từng khối: không đặt giá đỡ lên mặt ngoài và mặt ghép, không dựng đứng chốt chẻ theo lớp in.

    "$VIPLA_PY" docs/vipla/tools/lower-body/orient.py      → env/cache/<bộ>/drawings/orient.json (đo lại khi STL, thứ tự lắp hay mã này đổi)

Đo gì trên mỗi khối, ở vị trí đã lắp:
  mặt ghép   điểm có mặt của khối khác nằm đối diện, cách không quá 0,2 mm (chốt, lỗ, gờ tựa);
  mặt ngoài  chỉ giáp: điểm quay ra xa trục của cụm;
  trục chốt  hướng rút của bước lắp có chốt hoặc lưỡi bấm.
Rồi thử khoảng 170 hướng. Chốt phải nghiêng ít nhất 45° so với phương dựng: bẻ ngang một chốt dựng đứng là bẻ đúng giữa hai lớp in."""
import hashlib
import json
import sys

import parts as P

P.low()
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

import pose  # noqa: E402

FILE = P.CACHE / "orient.json"
DENS, NEAR = 5.0, 0.2                                                # điểm mẫu trên mm², khe lớn nhất còn gọi là mặt ghép
LEAN = 0.7071                                                        # cos 45°: chốt nghiêng ít nhất chừng này so với phương dựng
AXIS = {"thigh": (-47, 8), "arm": None}
UPRIGHT = {"ankle_horn_upper": "ankle_servo_upper_shaft", "ankle_horn_lower": "ankle_servo_lower_shaft", "t_neck_flange": "neck_yaw", "a_elbow_flange": "elbow", "a_wrist_post": "wrist", "h_pitch_flange": "neck_pitch"}      # lỗ có răng 0,14 mm: trục lỗ phải đứng, nếu không bậc lớp in 0,05 mm phá hình răng


def key():
    h = hashlib.sha256()
    for f in sorted((P.LB / "stl").glob("*.stl")) + [P.LB / "build-order.json", P.LB / "kinematics.json"]:
        h.update(f.read_bytes())
    for f in (__file__, pose.__file__):
        h.update(open(f, "rb").read())
    return h.hexdigest()[:16]


def samples(m, rng):
    n = max(300, int(m.area * DENS))
    a = np.cumsum(m.area_faces)
    f = np.minimum(np.searchsorted(a, (np.arange(n) + rng.random()) / n * a[-1]), len(a) - 1)
    r1, r2 = np.sqrt(rng.random(n)), rng.random(n)
    t = m.triangles[f]
    return (t[:, 0] * (1 - r1)[:, None] + t[:, 1] * (r1 * (1 - r2))[:, None] + t[:, 2] * (r1 * r2)[:, None]).astype(np.float32), m.face_normals[f].astype(np.float32)


def pegs():
    """{khối: [hướng rút trong hệ của khối]}: các bước mà khối đó mang chốt hoặc lưỡi bấm, và mọi mảnh giáp cắm bằng chốt."""
    o = {}
    for i, s in enumerate(pose.ORDER[:pose.N], 1):
        d = pose.exit_dir(i)
        if d is None:
            continue
        q = {h["part"] for h in s.get("snap", [])} | {n for n in s["parts"] if len(s["parts"]) <= 6 and P.MAN[n]["kind"] == "shell" and "peg" in P.MAN[n]["what"]}
        X = pose.pose(s.get("pose_deg", {}))
        for n in q & set(s["parts"]):
            o.setdefault(n, []).append((X[pose.BODY[n]][:3, :3].T @ d).tolist())
    return o


def inner_axis(n, c):
    """Điểm ở giữa cụm, ngang tầm tâm c của khối: mặt ngoài của giáp quay ra xa điểm này."""
    b = pose.BODY[n]
    if b in ("arm_lower", "forearm", "hand"):
        j = pose.KIN["joints"]["wrist" if b != "arm_lower" else "arm_twist"]
        p, a = np.array(j["point"]), np.array(j["axis"])
        return p + a * ((c - p) @ a / (a @ a)), a
    if b in ("shoulder", "cap", "upper_arm"):
        return np.array([-62.0, 0.0, c[2]]), np.array([0, 0, 1.0])
    if b in ("abdomen", "chest", "neck", "head", "pelvis"):
        return np.array([0.0, 0.0, c[2]]), np.array([0, 0, 1.0])
    k = np.clip((c[2] - 30) / 200, 0, 1)
    return np.array([-55 + 8 * k, 2 + 6 * k, c[2]]), np.array([0, 0, 1.0])


def measure(names):
    rng = np.random.default_rng(1)
    M = {n: P.mesh(n) for n in P.MAN}
    S = {n: samples(m, rng) for n, m in M.items()}
    ids = {n: i for i, n in enumerate(S)}
    X, N, I = [np.concatenate([s[k] for s in S.values()]) for k in (0, 1)] + [np.concatenate([np.full(len(S[n][0]), i) for n, i in ids.items()])]
    near = X[:, 0] > -40                                             # khối giữa thân còn chạm mảnh bên phải: thêm ảnh gương của phần gần giữa
    pair = np.array([P.MAN[n]["copies"] == 2 for n in S])[I]
    g = near & pair
    X, N, I = np.concatenate([X, X[g] * [-1, 1, 1]]), np.concatenate([N, N[g] * [-1, 1, 1]]), np.concatenate([I, I[g] + 1000])
    tree = cKDTree(X)
    A, out = pegs(), {}
    D = trimesh.creation.icosphere(subdivisions=2).vertices
    for n in names:
        p, q = S[n]
        d, j = tree.query(p, 24, distance_upper_bound=0.75, workers=2)
        ok = np.isfinite(d)
        j = np.where(ok, j, 0)
        gap = ((X[j] - p[:, None]) * q[:, None]).sum(-1)
        mate = (ok & (I[j] != ids[n]) & (np.abs(gap) < NEAR) & ((N[j] * q[:, None]).sum(-1) < -0.6)).any(1)
        servo = {list(S)[int(i)] for i in np.unique(I[j][ok & (I[j] < 1000) & (np.abs(gap) < 0.35) & ((N[j] * q[:, None]).sum(-1) < -0.6)]) if "_servo" in list(S)[int(i)] or P.MAN[list(S)[int(i)]]["what"].startswith(("alumin", "metal horn")) or list(S)[int(i)].endswith("_horn") and P.group(list(S)[int(i)]) == "CK"} - {n}
        seen = np.zeros(len(p), bool)
        if P.group(n) in "GH":
            c0, a = inner_axis(n, p.mean(0))
            v = p - c0
            v = v - np.outer(v @ a, a) / (a @ a)
            seen = ((q * v).sum(1) > 0.25 * np.linalg.norm(v, axis=1)) & ~mate
        w = M[n].area / len(p)
        ax = [np.array(k) / np.linalg.norm(k) for k in A.get(n, [])]
        C = D
        if n in UPRIGHT:
            k = np.array(pose.KIN["joints"][UPRIGHT[n]]["axis"])
            C, ax = np.array([k, -k]) / np.linalg.norm(k), []
        best = None
        for u in C:
            z = q @ u
            need = np.clip(-z - 0.35, 0, None) / 0.65                # mặt dốc hơn khoảng 45° so với phương đứng mới cần đỡ
            lean = max((abs(k @ u) for k in ax), default=0.0)
            s = w * need @ (1 + 4 * seen + 6 * mate) + 0.5 * w * (np.abs(z) > 0.98).sum() + 2.5 * np.ptp(M[n].vertices @ u) + (1e4 * (lean - LEAN) if lean > LEAN else 0)
            if best is None or s < best[0]:
                best = (s, u, lean, need)
        _, u, lean, need = best
        hot = need > 0.05
        out[n] = dict(up=u.round(6).tolist(), chot_nghieng=None if not ax else round(float(np.degrees(np.arccos(min(1, lean)))), 0), mat_ghep_mm2=round(float(w * mate.sum()), 1), mat_ghep_can_do_mm2=round(float(w * (mate & hot).sum()), 1),
                      mat_ngoai_can_do=round(float((seen & hot).sum() / max(seen.sum(), 1)), 3), cham_servo=sorted(servo))
    return out


def load():
    k = key()
    if FILE.exists() and (d := json.loads(FILE.read_text(encoding="utf-8")))["key"] == k:
        return d["parts"]
    o = measure(P.PRINT)
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(dict(key=k, parts=o), ensure_ascii=False, indent=0), encoding="utf-8")
    return o


if __name__ == "__main__":
    o = load()
    L = [n for n, v in o.items() if v["chot_nghieng"] is not None]
    print(len(o), "khối in;", len(L), "khối có chốt hoặc lưỡi bấm; nghiêng ít nhất", min(o[n]["chot_nghieng"] for n in L), "độ")
    print("chốt dựng đứng hơn 45°:", [(n, o[n]["chot_nghieng"]) for n in L if o[n]["chot_nghieng"] < 45])
    print("mặt ngoài phải đỡ hơn 25 %:", [(n, v["mat_ngoai_can_do"]) for n, v in o.items() if v["mat_ngoai_can_do"] > 0.25])
    print("mặt ghép phải đỡ hơn 30 %:", [(n, v["mat_ghep_can_do_mm2"], v["mat_ghep_mm2"]) for n, v in o.items() if v["mat_ghep_can_do_mm2"] > 0.3 * v["mat_ghep_mm2"] and v["mat_ghep_can_do_mm2"] > 5])
    sv = {n for n, v in o.items() if v["cham_servo"]}
    print("chạm servo hoặc tay quay mà chưa ghi HOLD:", {n: o[n]["cham_servo"] for n in sv - set(P.HOLD)}, "\nghi HOLD mà không chạm:", sorted(set(P.HOLD) - sv))
