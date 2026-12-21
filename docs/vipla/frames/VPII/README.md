# Khung VPII (đang thiết kế)

Khung đời II, sinh bằng mã của dự án từ khối 3D của concept ("concept trước, khung sau"). Claude chịu trách nhiệm khung từ 2026-12-19, vì không còn bên nào giữ mã sinh khung VPI.

- Thiết kế: `docs/superpowers/specs/2026-12-19-vpii-generative-frame-design.md`
- Kế hoạch 7 bước: `docs/superpowers/plans/2026-12-19-vpii-generative-frame.md`

## Trạng thái (2026-12-20)

| Bước | Trạng thái |
|---|---|
| 1. Bộ xương concept | Xong |
| 2. Mô-đun khớp | Xong: direct / remote (bánh răng m0,5) / passive. Kích thước horn, trục ra servo còn giả định |
| 3. Đặt mô-đun | Xong: 24/24 khớp vừa ≥ 95 % trong concept co 2,0 mm |
| 4. Thân khâu | Xong: 25 khâu, mỗi khâu một khối; 0 va chạm qua 290 tư thế (`sh_roll_R` giới hạn −113°) |
| 5. Điểm bắt giáp | Xong: 267 lỗ lục giác 3,1 × 5 trên cột Ø7 |
| 6. Giáp trên VPII, ≥ 90 % | **Chưa đạt: 86,0 %** (trần 93,5 %); 42 mảnh, 9 mảnh tạm cần keo |
| 7. Bàn in | Đã xếp và cắt lớp (khung 3 bàn, giáp 7 bàn). **Chưa in** |

Báo cáo đầy đủ: `docs/vipla/research/2026-12-20-vpii-tusker-report.md`.

## File

| File | Nội dung |
|---|---|
| `concept.stl` | Khối concept đặt chuẩn (cao 468 mm, nhìn +Y, chân ở z = 0), không ngà: đích so sánh cho VPII |
| `skeleton.json` | Tâm khớp giải phẫu (mm), tiết diện concept ở mỗi khớp, độ lệch đối xứng |
| `skeleton_preview.stl`, `skeleton_*.png` | Que xương để xem |
| `joints.json` | 24 khớp VPII: tâm, trục, servo, kiểu mô-đun, vị trí servo dời đi, độ vừa |
| `modules_fit.md` | Bảng độ vừa từng khớp (lề 3,5 mm và 2,0 mm) |
| `modules_preview.stl`, `modules_*.png`, `modules_sheet.png` | Khối bao mô-đun (xanh) trong concept |
| `segments/`, `segments.json`, `segments_sheet.png` | Concept chia theo khâu (mặt ngoài giáp) |
| `links/`, `envelopes/`, `parts/` | Khâu in (đã khoét hốc servo, lỗ), bao kiểm va chạm, càng rời + bánh răng |
| `hardpoints.json`, `frame_report.json` | Lỗ bắt giáp; tóm tắt dựng khung |
| `poses_vpi.json`, `poses.json`, `frame_check*.json` | Tư thế gốc VPI, bản thu tầm cho VPII, kết quả mô phỏng |
| `motion/` | Chuỗi tư thế cho ảnh động |
| `drawings/` | Bản vẽ kỹ thuật PDF + ảnh từng tờ |
| `print/plates/` | Bàn in resin của khung |

Lệnh bước 3: `"$VIPLA_PY" docs/vipla/tools/frame/place_modules.py --vp docs/vipla/frames/VPII` (~2 phút), ảnh: `"$FILM_BLENDER" -b --python docs/vipla/tools/frame/render_modules.py -- <đường dẫn tuyệt đối frames/VPII>`

## Ghi chú bước 3

- Khớp gập không đủ chỗ cho servo tại khớp thì để bản lề gọn (rộng 14 mm) và dời servo vào khâu dày hơn, truyền bằng chuỗi bánh răng m0,5 Ø12 tỉ số 1 (giữ nguyên tầm quay, khác thanh đẩy). Khớp xoay dọc chi (cổ tay) dời servo lên phần trên cẳng tay, nối bằng trục và cặp bánh răng lệch tâm.
- Rủi ro: chuỗi 8 bánh ở cổ chân pitch cộng dồn độ rơ (ước 8 × ~0,5° ≈ 4°, chưa đo); phương án thay: đai răng nhỏ. Cần in thử một chuỗi để đo.
- Tâm vai lấy thấp hơn đỉnh cánh tay 18 mm; ua_yaw đặt ở 30 % cánh tay để khâu dưới đủ dài chứa servo khuỷu.
- Thứ tự đặt: khớp khó trước (theo độ vừa khi đứng một mình), rồi 2 lượt đặt lại từng khớp.

Lệnh bước 1: `"$VIPLA_PY" docs/vipla/tools/frame/skeleton.py --mesh docs/vipla/armors/Tusker/sculpt/mesh_concept_hy_s7.glb --out docs/vipla/frames/VPII`
