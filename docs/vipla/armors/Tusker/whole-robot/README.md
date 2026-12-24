# Cả robot VPII Tusker: bộ in resin và sơ đồ lắp ghép

Robot đứng cao 468 mm: 305 loại khối, 519 khối. In 375 mảnh (221 loại), mua 144 món (84 loại). Mọi mối nối bằng chốt, lỗ, ngàm và lưỡi bấm: không vít, không keo, không ren. Mẫu của researcher ở `../vpii-modular/whole-robot` (chỉ đọc, bản 13:55 ngày 24/12/2026).

> **Chưa in gì, chưa mua gì.** Độ vừa, lực bấm và độ bền là số tính trên máy. In và mua phải chờ Danny cho phép.

> **86 mảnh (51 loại) chưa được chốt bản in.** Danny chọn thử servo rẻ SG90 cho cả 22 khớp (`mem:decisions/cheap-servos`), nên khoang servo, then giữ, răng trục và 16 loại mảnh nằm sát servo phải đổi hình. Các mảnh này nằm riêng trên các bàn `ban-cho-servo-*`, có nhãn đỏ trong bản vẽ và chữ "CHƯA IN" trong `print-list.csv`. Khung chậu A63 còn chờ duyệt giá đỡ vì sẽ thêm lỗ luồn dây. 289 mảnh còn lại (170 loại) không chạm thân SG90. Nhưng gối, hông, vai, bụng có thể phải thêm bánh răng in, khi đó còn mảnh khác đổi hình: in bàn chính sau khi khung mới xong thì chắc nhất. Hai bàn thử thì in trước được.
>
> Hình vẽ và các bước lắp servo trong sơ đồ đang theo STS3032 và SCS0009, sẽ vẽ lại sau khi sửa mẫu theo SG90. Đừng mua hai dòng servo và dòng tay quay trong `buy-list.csv`.

Bộ này thay cho `../lower-body` (chỉ có nửa dưới, mẫu cũ).

## Có gì ở đây

| Đường dẫn | Có gì |
|---|---|
| `drawings/VPII-Tusker-assembly-guide.pdf` | sơ đồ lắp ghép có màu, A3: bản đồ chín cụm, lưu ý khi in, 14 hình tách rời, 99 công đoạn (gộp từ 292 bước của mẫu và nút che), cách tháo ra |
| `drawings/VPII-Tusker-part-drawings.pdf` | bảng mọi mảnh, hình chiếu và kích thước từng loại mảnh in |
| `print/test-pieces/` | hai bàn in thử `in-thu-1` (19 mảnh), `in-thu-2` (54 mảnh) và bảng câu hỏi `test-pieces.csv` |
| `print/plates/` | bàn in chính: 5 bàn trắng, 7 bàn đen, 7 bàn chờ servo; kèm hình ghi mã từng mảnh |
| `print/stl/` | từng mảnh ở vị trí lắp ráp: `<mã>_<tên khối>_<L, R hoặc M>.stl`. Bên phải đã lật gương |
| `print/print-list.csv` | mã, bàn, nhựa, sơn, kích thước, độ nghiêng của chốt, phần mặt cần giá đỡ, trạng thái, ghi chú |
| `print/buy-list.csv` | danh sách mua cho cả robot. Nhà cung cấp: `?` (bảng giá riêng ở `docs/R&D/print-study`) |
| `print/plates.json`, `print/check.json` | số liệu từng bàn; kết quả kiểm |
| `check/whole.json` | kết quả kiểm độc lập cả robot: khối, va chạm, chuyển động, thứ tự lắp |
| `part-codes.json` | mã của từng khối. Đã cấp thì không đổi; mã nửa dưới giữ nguyên như bộ cũ. Không sửa tay |

Mã: A khung, G giáp trắng và vàng, H giáp đen và chi tiết sơn, S servo, CK món mua hoặc gia công. Số lẻ bên phải, số chẵn kế tiếp bên trái, khối giữa thân một số.

## In cái gì, khi nào

| Bước | In | Điều kiện |
|---|---|---|
| 1 | `in-thu-1` | máy đã về, đã chỉnh phơi sáng, có đúng loại resin sẽ in robot |
| 2 | `in-thu-2` | bàn 1 đạt |
| 3 | `ban-den-*` | hai bàn thử đạt |
| 4 | `ban-trang-*` | khung lắp thử đạt |
| 5 | `ban-cho-servo-*` | đã thử và đo SG90 thật, researcher đã sửa mẫu, đã sinh lại bộ này |

Mẫu thử nào không đạt thì ghi lại, sửa mẫu trước, chưa in bàn chính.

- Bàn là STL đã xếp và đã xoay đúng hướng, **chưa có giá đỡ, chưa cắt lớp**. Tính cho vùng in 211 × 118 × 220 mm. Lượng resin 635 cm³ chưa tính giá đỡ.
- Mọi mảnh có chốt hoặc lưỡi bấm đã nằm nghiêng ít nhất 44° so với phương dựng. Đừng dựng đứng lại.
- Đừng đặt giá đỡ lên chốt, lỗ, ngàm, gân ép và mặt tựa. Tờ 3 của sơ đồ lắp ghép có danh sách mảnh phải tự tay chọn chỗ đỡ, chỗ đọng resin và lưới cần sửa.
- Mẫu giá đỡ robot Danny đã duyệt ngày 24/12/2026 (`docs/R&D/stand/`, bản nháp 2). Chưa có bản vẽ in cho giá: chờ lỗ luồn dây ở `pelvis_frame`.

## Kiểm độc lập (`check/whole.json`)

Tính trên máy, bằng mã viết riêng, không dùng mã của researcher.

- **Đạt:** 519 khối kín, không lấn nhau ngoài các chỗ ép đã khai; 292 bước lắp đều đưa vào được, chỉ chạm ở ngàm và gân đã khai.
- **Chưa đạt: quy tắc giới hạn góc còn hai khe hở** (phần mềm điều khiển, không phải hình mảnh in). Researcher đã vá hai lỗ hổng cũ lúc 16:20 (24 hộp `avoid`): 6.800 tư thế bốc ngẫu nhiên không còn chạm. Nhưng khi cho máy tự dò tới chỗ gần chạm nhất thì vẫn thấy bàn tay lấn vào vỏ đùi:
  - ngả người ra sau, tay đưa hết ra sau và ép sát người, khuỷu gập ra trước 44 đến 68°: tới 40 mm³ (9 trong 800 lượt dò);
  - cúi người ra trước 15°, chân gần thẳng, tay thả, khuỷu gập ra sau 57°: 39 mm³ (1 trong 500 lượt dò).
- Đừng cho robot chạy nhiều khớp cùng lúc trước khi vá xong. Đổi quy tắc thì chạy lại `check_whole.py` các bước `self arms edge combo hunt report` (khoảng 25 phút).

## Sinh lại khi mẫu đổi

Chép bản mới vào `../vpii-modular/whole-robot`, rồi chạy trong Git Bash:

```bash
cd D:/Projects/Danny/en-gunpla
source env/activate.sh
export PYTHONIOENCODING=utf-8
T=docs/vipla/tools/lower-body
"$VIPLA_PY" $T/parts.py && "$VIPLA_PY" $T/orient.py && "$VIPLA_PY" $T/make_print.py && "$VIPLA_PY" $T/check_print.py &&
"$VIPLA_PY" $T/view_prep.py &&
"$FILM_BLENDER" -b --factory-startup -t 4 -P $T/render_views.py &&
"$VIPLA_PY" $T/make_drawings.py
```

Bản nhẹ để đưa lên Drive (công cụ nối Drive chỉ nhận tệp dưới khoảng 7 MB); chữ và nét giữ nguyên, chỉ nén lại ảnh:

```bash
"$VIPLA_PY" $T/pdf_light.py <gốc>-assembly-guide.pdf <ra>.pdf --scale 0.92 --quality 74
"$VIPLA_PY" $T/pdf_light.py <gốc>-part-drawings.pdf <ra>.pdf --scale 0.75 --quality 64 --colors 13
```

`check_print.py` phải in `ĐẠT`. Hình và hình chiếu không đổi được dùng lại từ `env/cache/whole-robot`. Lời lắp ráp viết tay trong `texts.py` (nửa dưới) và `upper.py` (nửa trên): mẫu đổi thì phải đọc lại. Đặt `VIPLA_ROBOT=lower-body` để chạy cho bộ nửa dưới cũ.

## Còn hỏi

- Hãng và mã resin dai: `?`
- SG90 có đủ sức không, có cần bánh răng ở khớp nào: `?`, chờ mua mẫu và thử (`docs/R&D/21-servo-gia-re.md`).
