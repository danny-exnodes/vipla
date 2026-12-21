"""Bước 2 của khung VPII: mô-đun khớp tham số (manifold3d), dựng trong hệ toạ độ riêng của khớp.

Hệ riêng: trục khớp = +Z, tâm khớp ở gốc. Mặt horn (phía khâu con) nằm ở z ∈ [0, horn_t]; thân servo nằm phía z < 0,
trục ra cách một đầu thân `shaft_off` mm, thân kéo dài theo +X. Đầu bị động (ổ đỡ) đối diện horn, ở z < -C.

Kiểu mô-đun:
    direct  : servo đặt tại khớp, horn quay khâu con, khâu con ôm hai đầu (horn + ổ đỡ) như giá chữ U gọn.
    hinge   : khớp bị động (bản lề chốt Ø3) — dùng khi servo đặt ở chỗ khác và truyền bằng thanh đẩy.
    pod     : chỉ hộp servo (để đặt servo ở đoạn chi dày hơn khi dùng thanh đẩy).

Kích thước servo theo thông số người bán (chưa có bản vẽ gốc của Feetech; đo lại bằng thước cặp khi có hàng):
    STS3032 23,2 × 12,1 × 28,5 mm (https://rcdrone.top/products/feetech-sts3032-servo-motor)
    SCS0009 23,2 × 12,1 × 25,25 mm (https://www.seeedstudio.com/Feetech-SCS0009-Servo-p-6535.html)
Vị trí trục ra, đường kính horn, ổ đỡ: GIẢ ĐỊNH (đánh dấu "?"), sửa khi đo được."""
import numpy as np
import trimesh
import manifold3d as m3

SERVOS = {
    "STS3032": dict(A=23.2, B=12.1, C=28.5, shaft_off=5.8, horn_d=20.0, horn_t=3.0, assumed=["shaft_off", "horn_d", "horn_t"]),
    "SCS0009": dict(A=23.2, B=12.1, C=25.25, shaft_off=5.8, horn_d=16.0, horn_t=2.5, assumed=["shaft_off", "horn_d", "horn_t"]),
}
WALL = 1.5          # thành hộp servo
FIT = 0.15          # khe giữa thân servo và hộp (resin; chỉnh theo mẫu thử)
CLEVIS_T = 2.0      # bề dày mỗi càng của khâu con
IDLER_D, IDLER_T = 8.0, 3.0   # ổ đỡ đầu bị động: bạc/ổ bi nhỏ (?) Ø8 dày 3
PIN_D = 3.0         # chốt bản lề bị động


def box(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return m3.Manifold.cube(tuple(hi - lo)).translate(tuple(lo))


def disc(r, z0, z1, n=48):
    return m3.Manifold.cylinder(z1 - z0, r, r, n).translate((0.0, 0.0, z0))


def direct(servo):
    """Mô-đun servo tại khớp. Trả về dict các khối trong hệ riêng:
       pod    : hộp servo (thuộc khâu cha), đã khoét chỗ thân servo
       body   : thân servo (để kiểm chỗ, tính khối lượng)
       rotor  : phần quay theo khâu con quanh trục (horn + hai càng + ổ đỡ) — dạng đĩa tròn vì nó quay
       envelope: hợp tất cả, dùng để kiểm có nằm trong vùng được phép không"""
    s = SERVOS[servo]
    A, B, C = s["A"], s["B"], s["C"]
    x0, x1 = -s["shaft_off"], A - s["shaft_off"]
    body = box([x0, -B / 2, -C], [x1, B / 2, 0.0])
    pod_outer = box([x0 - WALL, -B / 2 - WALL, -C - WALL], [x1 + WALL, B / 2 + WALL, -0.5])
    pocket = box([x0 - FIT, -B / 2 - FIT, -C - FIT], [x1 + FIT, B / 2 + FIT, 1.0])
    pod = pod_outer - pocket
    r_rot = max(s["horn_d"] / 2 + 1.0, 8.0)
    zh = s["horn_t"]
    rotor = disc(r_rot, 0.0, zh + CLEVIS_T) + disc(r_rot, -C - WALL - IDLER_T - CLEVIS_T, -C - WALL)
    return dict(pod=pod, body=body, rotor=rotor, envelope=pod_outer + rotor,
                span_along_axis=round(zh + CLEVIS_T + C + WALL + IDLER_T + CLEVIS_T, 1), rotor_r=r_rot)


def hinge(width=14.0, r=5.0):
    """Khớp bị động: hai càng ôm một lõi, chốt Ø3 dọc trục."""
    env = disc(r, -width / 2, width / 2)
    pin = disc(PIN_D / 2, -width / 2 - 1, width / 2 + 1)
    return dict(envelope=env, pin=pin, span_along_axis=width, rotor_r=r)


def pod(servo):
    s = SERVOS[servo]
    A, B, C = s["A"], s["B"], s["C"]
    env = box([-A / 2 - WALL, -B / 2 - WALL, -C / 2 - WALL], [A / 2 + WALL, B / 2 + WALL, C / 2 + WALL])
    return dict(envelope=env)


def frame_to_world(pivot, axis, theta_deg, flip=False):
    """Ma trận 4×4 đưa hệ riêng (trục +Z) về toạ độ thật: Z → axis (đảo nếu flip), X xoay theta quanh trục."""
    a = np.asarray(axis, float); a = a / np.linalg.norm(a)
    if flip:
        a = -a
    R = trimesh.geometry.align_vectors([0, 0, 1], a)[:3, :3]
    Rz = trimesh.transformations.rotation_matrix(np.radians(theta_deg), [0, 0, 1])[:3, :3]
    M = np.eye(4); M[:3, :3] = R @ Rz; M[:3, 3] = pivot
    return M


if __name__ == "__main__":
    for sv in SERVOS:
        m = direct(sv)
        print(sv, "bề ngang dọc trục khớp:", m["span_along_axis"], "mm; bán kính phần quay:", m["rotor_r"],
              "; giả định:", SERVOS[sv]["assumed"])
