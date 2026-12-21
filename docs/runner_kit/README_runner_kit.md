# Bộ công cụ runner + bản vẽ + hướng dẫn lắp (kiểu Gunpla)

Dùng chung cho khung ÉN-01 Mk-II (runner A–F, đã làm) và mọi bộ giáp (runner G trở đi).

Thư viện Python cần có: `numpy trimesh manifold3d shapely>=2 matplotlib cairocffi`. Ảnh 3D cần Blender 4.x/5.x (`blender -b --python …`). Nếu thiếu gói nào thì hỏi anh Danny trước khi cài.

## Quy ước đánh số
- Mỗi runner là MỘT màu nhựa, giống Gunpla. Nhóm mảnh theo màu trước, rồi mới theo vùng cơ thể.
- Số chi tiết = chữ cái runner + số thứ tự, ví dụ `G1`, `G2` … `H1`. Chữ A–F đã dùng cho khung, nên giáp bắt đầu từ G. Không dùng chữ I, O, Q vì dễ nhầm với 1 và 0.
- Bên phải đánh số trước, bên trái đánh số ngay sau (P = phải, T = trái, nhìn theo robot).
- Linh kiện mua sẵn mang mã riêng: S01–S24 là servo theo ID, BR là ổ bi, V là vít, DT là điện tử, ST là giá đỡ. Giáp dùng thêm `V2` (vít M2×6 tự ren) và `V5` (trục bản lề Ø2, nếu không in liền).

## 1. `runner_spec_giap.json`
```json
{"G": {"title": "Giáp vàng · chân phải", "color": "#d4a73a",
       "parts": [["G1", "Ống quyển phải · trước", "lap_rap/G_shin_R_truoc_01.stl", "chốt D3.1 ×2"], ...]}}
```
Cột thứ tư (ghi chú) có thể bỏ trống. Đường dẫn trỏ tới STL ở **toạ độ lắp ráp**, cùng hệ với `khung_mkII/khau/*.stl`. Hướng in do `runner.py` tự chọn: mặt phẳng lớn nhất được đặt nằm dưới.

## 2. Các lệnh
```
python runner.py --spec runner_spec_giap.json --out runners
blender -b --python render_kit.py -- --spec runner_spec_giap.json --layouts runners --out anh
python ve_runner.py  --spec runner_spec_giap.json --layouts runners --renders anh --pdf ban_ve_runner_giap.pdf --project "ÉN-01 Mk-II · Giáp Bà Triệu" --title "Bản vẽ khuôn (runner) · giáp"
python manh_sheets.py --spec runner_spec_giap.json --layouts runners --renders anh --pdf ban_ve_tung_manh_giap.pdf --project "ÉN-01 Mk-II · Giáp Bà Triệu"
blender -b --python lap_giap.py -- --stage render --khung ../khung_mkII --armor lap_rap --map armor_map.json --spec runner_spec_giap.json --out hd
python lap_giap.py --stage pages --khung ../khung_mkII --armor lap_rap --map armor_map.json --spec runner_spec_giap.json --out hd --pdf huong_dan_lap_giap.pdf --project "ÉN-01 Mk-II · Bà Triệu"
```

## 3. Kết quả mỗi runner
- `<X>_runner.stl`: cả khung in liền, gồm thanh 4×4, cuống phun Ø1,6 và thẻ số nổi.
- `<X>_<số>_tren_runner.stl`: từng mảnh theo hướng in, để in rời nếu muốn.
- `<X>_layout.json`: vị trí, hướng, cuống phun, kích thước và thể tích của từng mảnh.

Runner rộng tối đa 220 mm (biến `MAXW` trong `runner.py`). Nếu chiều dài vượt bàn in thì tách thành runner X1/X2, hoặc để in rời từng mảnh.

## 4. Kiểm tra trước khi gửi duyệt
- Mọi mảnh đều kín nước. Tờ bản vẽ từng mảnh sẽ báo "KHÔNG" nếu có mảnh hở.
- Không có hai mảnh nào trên runner chạm nhau. Khe tối thiểu là 7 mm.
- Mỗi mảnh có ít nhất 1 cuống phun, kiểm bằng `layout.json` → `gates`.
- Số trên bản vẽ runner, bản vẽ từng mảnh và hướng dẫn lắp phải khớp nhau.
