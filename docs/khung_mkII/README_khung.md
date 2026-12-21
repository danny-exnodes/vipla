# Khung ÉN-01 Mk-II: dữ liệu bàn giao để làm giáp

Toạ độ: mm, Z lên, robot nhìn về +Y, +X là bên PHẢI robot, đáy bàn chân z = 0, cao 455 mm. Tư thế nghỉ = mọi khớp 0°.
Hậu tố `_R` là phải, `_L` là trái. Khung được sinh từ mã parametric bên cloud: không sửa khung ở đây, cần đổi gì thì ghi yêu cầu.

| File | Nội dung |
|---|---|
| `khau/<khâu>.stl` | Khung in của từng khâu (tư thế nghỉ, toạ độ lắp ráp) |
| `bao/<khâu>.stl` | Bao toàn bộ những gì đi theo khâu đó: khung + servo + horn + ổ bi + vít + bánh răng + pin/mạch. Dùng để tính khe hở và va chạm |
| `EN01_MkII_lap_rap.glb` | Mô hình lắp ráp có màu |
| `joints.json` | 24 khớp: ID servo, khâu cha/con, tâm quay, trục, tỉ số truyền, tầm quay đo được (độ) |
| `hardpoints.json` | 251 điểm bắt giáp đã khoan sẵn trên khung: `D3.1x5` = lỗ Ø3,1 sâu 5 cho chốt Ø3; `M2-pilot-D1.8x5` = lỗ mồi vít M2 tự ren. Có vị trí, pháp tuyến (hướng ra ngoài) và khâu |
| `poses.json` | 134 tư thế kiểm tra: 11 tư thế tải nặng nhất + chuỗi động tác của video mô phỏng |
| `kin_check.py` | Kiểm tra giáp chạm khung / giáp khác qua mọi tư thế và tầm quay còn lại (`--sweep`) |
| `tai_servo.json` | Mô-men tĩnh lớn nhất từng khớp khi CHƯA có giáp và hệ số an toàn |
| `khung_truoc.png`, `khung_34.png` | Ảnh khung nhìn trước / 3/4 (nền trắng) |

## Ngân sách khối lượng giáp (để servo không quá tải)
Tính từ mô-men còn dư tới mức định mức của servo:

| Vùng | Gắn vào khâu | Tối đa | Ghi chú |
|---|---|---|---|
| Giáp vai (đầu voi) mỗi bên | `shyoke_R/L` | 40 g | gần trục vai, gần như không thêm tải |
| Tay mỗi bên (bắp tay, cẳng tay, bàn tay) | `uarm*`, `farm*`, `hand*` | 60 g | trọng tâm cách vai ~75 mm |
| Ngực + lưng + đầu | `chest`, `neck`, `head` | 120 g | trọng tâm giữ trong ±15 mm quanh trục gập ngực (y = 0, z = 322), nếu không phải giảm tầm gập ngực |
| Chân mỗi bên dưới hông | `thigh*`, `shin*`, `ankle*`, `foot*` | 45 g | |
| Váy giáp, giáp hông | `pelvis` | 150 g | khâu gốc gắn giá, không tải servo |

Váy giáp trước/sau phải có bản lề bị động (đùi đẩy lên được) vì hông gập tới +70°.
