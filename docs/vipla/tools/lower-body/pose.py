"""Tư thế và hướng rút của mọi bước lắp, cho cả hai bộ. Nửa dưới dùng lại check_assembly.py (tay quay, thanh đẩy); nửa trên là chuỗi khớp quay thường.
Số bước đếm từ 1 theo build-order.json."""
import json

import numpy as np

import check_assembly as CA
import parts as P
import upper

KIN = json.loads((P.LB / "kinematics.json").read_text(encoding="utf-8"))
_BO = json.loads((P.LB / "build-order.json").read_text(encoding="utf-8"))
ORDER = [*_BO["order"], *_BO["ankle_servo_service"], *_BO["stand_plug_when_off_the_stand"]]      # các bước lắp, ba bước tháo servo cổ chân, nút che
N = len(_BO["order"])
LOW = len(CA.ORDER)                                                  # số bước của nửa dưới
BODY = {n: b for b, q in KIN["bodies"].items() for n in q["parts"]}
CHAIN = {"abdomen": ("pelvis", "waist_yaw"), "chest": ("abdomen", "crunch"), "neck": ("chest", "neck_yaw"), "head": ("neck", "neck_pitch"), "shoulder": ("chest", "shoulder_pitch"), "upper_arm": ("shoulder", "shoulder_roll"), "cap": ("shoulder", "cap_lift"),
         "arm_lower": ("upper_arm", "arm_twist"), "forearm": ("arm_lower", "elbow"), "hand": ("forearm", "wrist")}
if [(s["step"], s["parts"]) for s in ORDER[:LOW]] != [(s["step"], s["parts"]) for s in CA.ORDER]:
    raise SystemExit("DỪNG: các bước nửa dưới của bộ này khác bộ lower-body: pose.py không dùng lại check_assembly.py được")


def joint(j, deg):
    k = KIN["joints"][j]
    return CA.turn(k["point"], k["axis"], deg)


def pose(q):
    """{khâu: 4x4} so với chỗ lắp ở góc 0."""
    low = {k: v for k, v in q.items() if k in ("knee", "ankle_pitch", "ankle_roll", "hip_roll")}
    up = {k: v for k, v in q.items() if k not in low}
    X = CA.pose(**low)
    if P.WHOLE:
        up = {**up, "cap_lift": KIN["limits_deg"]["shoulder_roll"]["drives"]["cap_lift"] * up.get("shoulder_roll", 0.0)}
        for b, (a, j) in CHAIN.items():
            X[b] = X.get(a, np.eye(4)) @ (joint(j, up[j]) if up.get(j) else np.eye(4))
    return X


ROLLER = next(({i, i + 1, i + 2, i + 3} for i, s in enumerate(ORDER, 1) if s["parts"] == ["a_cap_roller"]), set())      # bốn bước lắp chụp vai trên bàn


def place(q, steps=()):
    """{khối: 4x4} ở tư thế q. Khi chụp vai còn trên bàn thì con lăn và chốt của nó nằm ở cửa sổ của chụp (chỗ của nó lúc tay nâng 55°), không nằm ở chỗ lúc tay thẳng."""
    X = pose(q)
    o = {n: X[b] for n, b in BODY.items()}
    if ROLLER & set(steps):
        Y = pose(next(s["pose_deg"] for s in ORDER if s["parts"] == ["a_cap_roller"]))
        o |= {n: X["cap"] @ np.linalg.inv(Y["cap"]) @ Y[BODY[n]] for n in ("a_cap_roller", "a_cap_groove_pin")}
    return o


def exit_dir(i):
    """Hướng rút ra của bước i trong hệ thế giới; None nếu bước không ghi. Đường gãy: đoạn đầu tiên rời chỗ, bỏ phần chỉ xoay."""
    s = ORDER[i - 1]
    if "way_out_world" in s:
        d = np.array(s["way_out_world"], float)
        return d / np.linalg.norm(d)
    if "path" not in s:
        return None
    X = pose(s.get("pose_deg", {}))
    c = np.mean([P.mesh(n).vertices.mean(0) for n in s["parts"]], axis=0)
    c = X[BODY[s["parts"][0]]][:3, :3] @ c + X[BODY[s["parts"][0]]][:3, 3]
    for M in np.array(s["path"], float):
        d = M[:3, :3] @ c + M[:3, 3] - c
        if np.linalg.norm(d) > 0.75:
            return d / np.linalg.norm(d)
    raise SystemExit(f"DỪNG: bước {i} có path mà không rời chỗ")


def fixed():
    """Cụm nhận của từng bước: {số bước: tập khối đã nằm sẵn}. Nửa dưới lấy của check_assembly.py; nửa trên theo upper.BASE."""
    F = {i + 1: set(q) for i, q in enumerate(CA.FIXED[:LOW])}
    service = {N + 1 + k: set(q) for k, q in enumerate(CA.FIXED[LOW:])}
    if not P.WHOLE:
        return F | service
    for q in F.values():
        q.discard("waist_horn")                                      # tay quay eo chỉ gắn thật ở bước lắp mặt bích eo
    unit = {n: {n} for n in P.MAN}
    low = set(CA.UNITS["pelvis_frame"]) - {"waist_horn"}
    for n in low:
        unit[n] = low
    for i in range(LOW + 1, N + 1):
        q = set(ORDER[i - 1]["parts"])
        base = unit[upper.BASE[i]]
        F[i] = base - q
        if not F[i]:
            raise SystemExit(f"DỪNG: bước {i} không có cụm nhận: sửa upper.BASE")
        new = base | q | set().union(*(unit[n] for n in q))
        for n in new:
            unit[n] = new
    if lost := set(P.MAN) - unit["pelvis_frame"] - {"stand_plug"}:
        raise SystemExit(f"DỪNG: lắp xong mà còn khối rời: {sorted(lost)}")
    return F | service
