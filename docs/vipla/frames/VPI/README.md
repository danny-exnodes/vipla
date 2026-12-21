# Khung VPI (đời I)

Khung xương có truyền động, cao 455 mm, 24 khớp servo. Thư mục này là dữ liệu bàn giao để làm giáp và để in.

Khung được sinh từ mã parametric bên cloud. Không sửa tay STL hay JSON ở đây; cần đổi gì thì ghi yêu cầu.

Hệ toạ độ và tên khâu: [../../standards/coordinates.md](../../standards/coordinates.md).

![Khung nhìn trước](images/frame_front.png)

## Nội dung

| File | Nội dung |
|---|---|
| `links/<khâu>.stl` | Khung in của từng khâu, tư thế nghỉ, toạ độ lắp ráp (25 file) |
| `envelopes/<khâu>.stl` | Bao của từng khâu: khung + servo + horn + ổ bi + vít + bánh răng + pin/mạch. Dùng để tính khe hở và va chạm (26 file, thêm `base`) |
| `VPI_assembly.glb` | Mô hình lắp ráp có màu |
| `joints.json` | 24 khớp: ID servo, khâu cha/con, tâm quay, trục, tỉ số truyền, tầm quay (độ) |
| `hardpoints.json` | 251 điểm bắt giáp khoan sẵn: vị trí, pháp tuyến hướng ra ngoài, khâu, loại lỗ (233 lỗ `D3.1x5`, 18 lỗ `M2-pilot-D1.8x5`) |
| `poses.json` | 134 tư thế kiểm tra: 11 tư thế tải nặng và chuỗi động tác của video mô phỏng |
| `servo_loads.json` | Mô-men tĩnh lớn nhất từng khớp khi **chưa** có giáp, và hệ số an toàn |
| `kin_check.py` | Kiểm tra giáp chạm khung hoặc giáp khác qua mọi tư thế |
| `images/` | Ảnh khung nhìn trước và nhìn 3/4, nền trắng |
| [bom.md](bom.md) | Danh mục linh kiện |
| [electronics.md](electronics.md) | Điện tử và điều khiển |
| [print-settings.md](print-settings.md) | Thông số in |
| [change-requests/](change-requests/) | Yêu cầu sửa khung gửi bên sinh khung. Đang mở: [CR-001 lắp không vít](change-requests/CR-001-screwless-joints.md), [CR-002 điểm bắt giáp](change-requests/CR-002-armor-hardpoints.md) (đã duyệt), [CR-003 in resin](change-requests/CR-003-frame-printability.md), [CR-004 sinh khung từ concept](change-requests/CR-004-concept-first-frame.md) |
| `print/resin_plates/` | Bàn in resin của khung (giả định máy khổ lớn), do `tools/resin/resin_plates.py --parts-dir links` sinh |

## Khối lượng

Theo `servo_loads.json`, chưa có giáp:

- `total_g`: 1242 g (hiểu là cả khung, servo và linh kiện; cần xác nhận)
- `frame_g`: 510 g (hiểu là riêng phần khung in; cần xác nhận)

## Khớp

Bảng sinh từ `joints.json`.

| ID | Khớp | Servo | Loại | Khâu cha → con | Tỉ số | Tầm quay (°) |
|---|---|---|---|---|---|---|
| 1 | `hip_roll_R` | STS3032 | U | `pelvis` → `hipyoke_R` | 1,0 | -5 … +30 |
| 2 | `hip_pitch_R` | STS3032 | U | `hipyoke_R` → `thigh_R` | 1,0 | -15 … +70 |
| 3 | `knee_R` | STS3032 | U | `thigh_R` → `shin_R` | 1,0 | -110 … +110 |
| 4 | `ankle_pitch_R` | SCS0009 | U | `shin_R` → `ankle_R` | 1,0 | -105 … +100 |
| 5 | `ankle_roll_R` | SCS0009 | U | `ankle_R` → `foot_R` | 1,0 | -15 … +60 |
| 6 | `hip_roll_L` | STS3032 | U | `pelvis` → `hipyoke_L` | 1,0 | -30 … +5 |
| 7 | `hip_pitch_L` | STS3032 | U | `hipyoke_L` → `thigh_L` | 1,0 | -70 … +15 |
| 8 | `knee_L` | STS3032 | U | `thigh_L` → `shin_L` | 1,0 | -110 … +110 |
| 9 | `ankle_pitch_L` | SCS0009 | U | `shin_L` → `ankle_L` | 1,0 | -100 … +105 |
| 10 | `ankle_roll_L` | SCS0009 | U | `ankle_L` → `foot_L` | 1,0 | -60 … +15 |
| 11 | `waist_yaw` | STS3032 | B | `pelvis` → `abdomen` | 1,0 | -70 … +70 |
| 12 | `crunch` | STS3032 | G | `abdomen` → `chest` | 2,0 | -95 … +50 |
| 13 | `neck_yaw` | SCS0009 | D | `chest` → `neck` | 1,0 | -180 … +180 |
| 14 | `neck_pitch` | SCS0009 | U | `neck` → `head` | 1,0 | -80 … +20 |
| 15 | `sh_pitch_R` | STS3032 | B | `chest` → `shyoke_R` | 1,0 | -180 … +180 |
| 16 | `sh_roll_R` | STS3032 | U | `shyoke_R` → `uarm_R` | 1,0 | -180 … +0 |
| 17 | `ua_yaw_R` | SCS0009 | B | `uarm_R` → `uarm2_R` | 1,0 | -180 … +180 |
| 18 | `elbow_R` | SCS0009 | U | `uarm2_R` → `farm_R` | 1,0 | -110 … +110 |
| 19 | `wrist_R` | SCS0009 | D | `farm_R` → `hand_R` | 1,0 | -180 … +180 |
| 20 | `sh_pitch_L` | STS3032 | B | `chest` → `shyoke_L` | 1,0 | -180 … +180 |
| 21 | `sh_roll_L` | STS3032 | U | `shyoke_L` → `uarm_L` | 1,0 | +0 … +180 |
| 22 | `ua_yaw_L` | SCS0009 | B | `uarm_L` → `uarm2_L` | 1,0 | -180 … +180 |
| 23 | `elbow_L` | SCS0009 | U | `uarm2_L` → `farm_L` | 1,0 | -110 … +110 |
| 24 | `wrist_L` | SCS0009 | D | `farm_L` → `hand_L` | 1,0 | -180 … +180 |

Cột "Loại" là trường `kind` trong `joints.json`; ý nghĩa các giá trị U, B, D, G: `?`.

## Tải servo khi chưa có giáp

Bảng sinh từ `servo_loads.json`. Hệ số an toàn = mô-men servo chia cho mô-men tải; dưới 1 nghĩa là tải vượt mức đó. Đơn vị của mô-men tải: `?`.

| Khớp | Servo | Mô-men tải | Tư thế nặng nhất | HSAT định mức | HSAT hãm |
|---|---|---|---|---|---|
| `hip_roll_R` | STS3032 | 0,826 | `dang_chan` | 1,82 | 5,45 |
| `hip_pitch_R` | STS3032 | 1,063 | `da_chan_truoc` | 1,41 | 4,23 |
| `knee_R` | STS3032 | 0,44 | `nhac_goi` | 3,41 | 10,23 |
| `ankle_pitch_R` | SCS0009 | 0,018 | `dung_yen` | 42,11 | 129,13 |
| `ankle_roll_R` | SCS0009 | 0,015 | `dang_chan` | 49,07 | 150,47 |
| `sh_pitch_R` | STS3032 | 1,034 | `tay_ngang_truoc` | 1,45 | 4,35 |
| `sh_roll_R` | STS3032 | 1,034 | `tay_dang_ngang` | 1,45 | 4,35 |
| `ua_yaw_R` | SCS0009 | 0,277 | `tay_gio_cao_vay` | 2,71 | 8,31 |
| `elbow_R` | SCS0009 | 0,277 | `tay_ngang_truoc` | 2,71 | 8,31 |
| `wrist_R` | SCS0009 | 0,003 | `tay_dang_ngang` | 257,16 | 788,62 |
| `waist_yaw` | STS3032 | 0,0 | — | 1500,0 | 4500,0 |
| `crunch` | STS3032 | 1,621 | `cui_tay_truoc` | **0,93** | 2,78 |
| `neck_yaw` | SCS0009 | 0,001 | `nga_sau` | 750,0 | 2300,0 |
| `neck_pitch` | SCS0009 | 0,012 | `nghieng_dau` | 61,15 | 187,54 |

File chỉ có 14 dòng cho 24 khớp: các khớp bên trái không được liệt kê riêng.

**Cần xử lý:** khớp `crunch` (gập ngực) có hệ số an toàn định mức 0,93 ở tư thế `cui_tay_truoc`, tức đã vượt mô-men định mức của servo khi chưa có giáp. Giáp ngực, lưng và đầu sẽ làm tải này tăng thêm.

## Ngân sách khối lượng giáp

Tính từ mô-men còn dư tới mức định mức của servo.

| Vùng | Gắn vào khâu | Tối đa | Ghi chú |
|---|---|---|---|
| Giáp vai mỗi bên | `shyoke_R/L` | 40 g | Gần trục vai, gần như không thêm tải |
| Tay mỗi bên (bắp tay, cẳng tay, bàn tay) | `uarm*`, `farm*`, `hand*` | 60 g | Trọng tâm cách vai khoảng 75 mm |
| Ngực + lưng + đầu | `chest`, `neck`, `head` | 120 g | Giữ trọng tâm trong ±15 mm quanh trục gập ngực (y = 0, z = 322); nếu không phải giảm tầm gập ngực |
| Chân mỗi bên dưới hông | `thigh*`, `shin*`, `ankle*`, `foot*` | 45 g | |
| Váy giáp, giáp hông | `pelvis` | 150 g | Khâu gốc gắn giá, không tải servo |

Váy giáp trước và sau phải có bản lề bị động (đùi đẩy lên được) vì hông gập tới +70°.

## Kiểm tra giáp bằng `kin_check.py`

Cần Python 3.10+, `numpy`, `trimesh`, `manifold3d`.

```
python kin_check.py --armor <thư mục STL giáp> --map armor_map.json [--poses poses.json] [--tol 0.3] [--sweep]
```

`armor_map.json` có dạng `{"ten_file.stl": "<khâu gắn vào>"}`; tên khâu là tên file trong `envelopes/`. STL giáp phải ở toạ độ lắp ráp, tư thế nghỉ.

Kết quả gồm ba phần:

1. Giáp chạm khung ở tư thế nghỉ (thể tích giao lớn hơn `--tol` mm³), kể cả khâu nó gắn vào.
2. Giáp chạm khung hoặc giáp khác ở các tư thế trong `poses.json`.
3. Với `--sweep`: tầm quay còn lại của từng khớp khi có giáp, bước 5°.
