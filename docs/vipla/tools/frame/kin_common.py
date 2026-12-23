"""Biến đổi một khớp của Vipla (dùng chung cho kin_check, build_frame, make_shell qua kin_check, ảnh dựng, đo che phủ).

Ba kiểu khớp trong joints.json:
  - khớp quay thường: góc = ang[name] (độ), quay quanh `axis` qua `pivot`;
  - khớp theo ("follow"): góc = ang[follow] × ratio (mảnh nửa góc ở gối);
  - khớp trượt ("slide"): tịnh tiến dọc `axis` một đoạn t = clip((|θ| − deg0) × mm_per_deg, 0, max_mm), θ = góc khớp
    dẫn `slide.driver` (dùng |θ| khi slide.abs, mặc định có; không thì θ × slide.sign). Lớp trượt tịnh tiến đẩy bằng tiếp
    xúc, hồi bằng lò xo (docs/R&D/04 §3.2 phương án A): vị trí coi như hàm của góc khớp dẫn, cận trên của hành trình.
"""
import math

import numpy as np


def rmat(a, deg):
    a = np.asarray(a, float); a = a / np.linalg.norm(a); t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def slide_mm(j, ang):
    s = j["slide"]
    th = ang.get(s["driver"], 0.0)
    v = abs(th) if s.get("abs", True) else th * s.get("sign", 1.0)
    return min(max((v - s.get("deg0", 0.0)) * s["mm_per_deg"], 0.0), s["max_mm"])


def joint_matrix(j, ang):
    """Ma trận 4×4 của khớp j ở bộ góc ang (khâu con so với khâu cha, toạ độ thế giới lúc nghỉ)."""
    M = np.eye(4)
    if j.get("slide"):
        a = np.asarray(j["axis"], float)
        M[:3, 3] = a / np.linalg.norm(a) * slide_mm(j, ang)
        return M
    th = ang.get(j["name"], ang.get(j["follow"], 0.0) * j.get("ratio", 0.0) if j.get("follow") else 0.0)
    R = rmat(j["axis"], th); c = np.asarray(j["pivot"], float)
    M[:3, :3] = R; M[:3, 3] = c - R @ c
    return M
