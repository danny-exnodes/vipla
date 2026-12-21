# Runner kit: runner, bản vẽ và hướng dẫn lắp

Bộ công cụ dùng chung cho khung và cho mọi bộ giáp. Đầu vào là STL ở toạ độ lắp ráp và một file spec; đầu ra là runner in được, bản vẽ PDF và sách hướng dẫn lắp.

Quy ước đánh số runner và chi tiết: [../../standards/part-numbering.md](../../standards/part-numbering.md).

**Đã chạy thử (2026-12-18):** `runner.py`, `runner_drawing.py`, `part_sheets.py` và `kin_check.py` chạy được trong môi trường `env/` của dự án. Với cùng ba khâu khung, `runner.py` bộ mới cho `A_layout.json` và `A_runner.stl` giống hệt bản gốc trong `docs/runner_kit`. `render_kit.py` cũng đã chạy với Blender 5.3 trên bộ giáp giao diện của Tusker. Chưa chạy thử: `armor_assembly.py`.

**Khi chạy bằng Blender, đưa đường dẫn tuyệt đối cho `--out`.** Blender hiểu đường dẫn tương đối theo gốc ổ đĩa: `--out renders` đã ghi ảnh ra `C:\renders` thay vì thư mục đang đứng.

**Sửa lỗi so với bản gốc:** `runner.py` gốc dừng với lỗi khi một mảnh trong spec có cột ghi chú thứ tư, dù cột này được phép có. Bộ mới bỏ qua cột thừa.

## Yêu cầu

- Môi trường Python của dự án: `source env/activate.sh` rồi gọi script bằng `"$VIPLA_PY"`. Cách dựng lại: [`env/README.md`](../../../../env/README.md).
- Blender 5.3 (có sẵn trên máy) cho ảnh 3D: `"$FILM_BLENDER" -b --python …`.
- Không cài gói nào ra ngoài thư mục `env/` của dự án.

## Các script

| Script | Việc | Chạy bằng |
|---|---|---|
| `runner.py` | Xếp mảnh lên runner, thêm cuống phun và thẻ số | Python |
| `render_kit.py` | Ảnh 3D của runner và từng mảnh | Blender |
| `runner_drawing.py` | Bản vẽ runner A3 (PDF) | Python |
| `part_sheets.py` | Bản vẽ từng mảnh A4 (PDF): ba hình chiếu, kích thước bao, ảnh 3D | Python |
| `armor_assembly.py` | Hướng dẫn lắp giáp A4 (PDF), hình nổ theo từng chi | Blender (ảnh), rồi Python (trang) |
| `drw.py`, `render.py` | Thư viện vẽ và render, các script trên gọi tới | — |

## 1. File spec

```json
{"G": {"title": "Giáp vàng · chân phải", "color": "#d4a73a",
       "parts": [["G1", "Ống quyển phải · trước", "assembly/G_shin_R_front_01.stl", "chốt D3.1 ×2"]]}}
```

Mỗi khoá là một runner. Mỗi mảnh gồm số chi tiết, tên, đường dẫn STL và ghi chú (ghi chú có thể bỏ). Mẫu: `armors/Tusker/runner_spec.example.json`.

## 2. Các lệnh

Chạy trong thư mục của bộ giáp, với `KIT` là đường dẫn tới thư mục này và `FRAME` là `frames/VPI`.

```
python $KIT/runner.py --spec runner_spec.json --out runners
blender -b --python $KIT/render_kit.py -- --spec runner_spec.json --layouts runners --out renders
python $KIT/runner_drawing.py --spec runner_spec.json --layouts runners --renders renders --pdf runner_drawing.pdf --project "VPI Tusker" --title "Bản vẽ khuôn (runner) · giáp"
python $KIT/part_sheets.py --spec runner_spec.json --layouts runners --renders renders --pdf part_sheets.pdf --project "VPI Tusker"
blender -b --python $KIT/armor_assembly.py -- --stage render --frame $FRAME --armor assembly --map armor_map.json --spec runner_spec.json --out guide
python $KIT/armor_assembly.py --stage pages --frame $FRAME --armor assembly --map armor_map.json --spec runner_spec.json --out guide --pdf armor_assembly.pdf --project "VPI Tusker"
```

`runner_drawing.py` nhận thêm `--hw hardware.json` (tuỳ chọn), dạng `[["Mã","Tên","SL","Ghi chú"], ...]`, để in danh mục linh kiện mua sẵn ở tờ tổng.

## 3. Kết quả mỗi runner

| File | Nội dung |
|---|---|
| `<X>_runner.stl` | Cả runner in liền: thanh 4×4, cuống phun Ø1,6, thẻ số nổi |
| `<X>_<số>_on_runner.stl` | Từng mảnh theo hướng in, để in rời nếu muốn |
| `<X>_layout.json` | Vị trí, hướng, cuống phun, kích thước và thể tích của từng mảnh |

Runner rộng tối đa 220 mm (biến `MAXW` trong `runner.py`).

## 4. Kiểm tra trước khi gửi duyệt

- Mọi mảnh đều kín nước. Tờ bản vẽ từng mảnh báo "KHÔNG" nếu có mảnh hở.
- Không có hai mảnh nào trên runner chạm nhau. Khe tối thiểu 7 mm.
- Mỗi mảnh có ít nhất một cuống phun, kiểm bằng `gates` trong `<X>_layout.json`.
- Số trên bản vẽ runner, bản vẽ từng mảnh và hướng dẫn lắp khớp nhau.
- Giáp đã qua `frames/VPI/kin_check.py`.
