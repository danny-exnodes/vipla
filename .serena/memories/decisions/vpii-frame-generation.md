# Quyết định: khung VPII sinh từ concept (2026-12-20)

- Khung sinh bằng mã từ khối concept (docs/vipla/tools/frame/*). Trần độ chính xác 93,5 % (VPI: 81 %).
- Cánh tay concept quá ngắn cho 3 servo nối tiếp → ua_yaw là ổ xoay bị động (22 servo). CẦN Danny duyệt.
- Khuỷu: servo trong cẳng tay + chuỗi bánh răng m0,5 z24 tỉ số 1. Khớp gập không đủ chỗ dùng "remote" (bánh răng), không dùng thanh đẩy (giới hạn góc).
- Lỗ bắt giáp lục giác 3,1 mm + chốt lục giác: một chốt đủ khoá xoay (make_shell style pins.frame_hole="hex").
- Thanh nối khung chỉ khoét khi khâu vẫn liền khối; va chạm còn lại → thu tầm tư thế (poses.json VPII = bản thu tầm của poses_vpi.json).
- Bên trái luôn là gương bên phải.
Liên quan: `mem:decisions/fidelity-gate-90`, `mem:decisions/frame-ownership`.
