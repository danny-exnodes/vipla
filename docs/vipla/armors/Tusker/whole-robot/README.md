# Cả robot VPII Tusker: bộ in resin và sơ đồ lắp ghép

Robot đứng cao 468 mm: 296 loại khối, 510 khối. In 368 mảnh (214 loại), mua 142 món (82 loại). Mọi mối nối bằng chốt, lỗ, ngàm và lưỡi bấm: không vít, không keo, không ren. Mẫu của researcher ở `../vpii-modular/whole-robot` (chỉ đọc; bản 00:45 ngày 25/12/2026, đầu theo phương án A Danny đã chốt ngày 25/12, khung chậu có lỗ luồn dây 8 × 8 mm). Bộ in và hai cuốn bản vẽ sinh lại theo mẫu này sáng 25/12/2026.

> **Chưa in gì, chưa mua gì.** Độ vừa, lực bấm và độ bền là số tính trên máy. In và mua phải chờ Danny cho phép.

> **Máy và resin Danny đã chốt ngày 25/12/2026:** Elegoo Saturn 4 Ultra 16K và Jamghe ABS Art Engineer (`mem:decisions/print-materials-suppliers`). Đừng nhầm với "Jamghe ABS-Like": loại đó giòn, chốt sẽ gãy.

> **86 mảnh (51 loại) chưa được chốt bản in.** Danny chọn thử servo rẻ SG90 cho cả 22 khớp (`mem:decisions/cheap-servos`), nên khoang servo, then giữ, răng trục và 16 loại mảnh nằm sát servo phải đổi hình. Các mảnh này nằm riêng trên các bàn `ban-cho-servo-*`, có nhãn đỏ trong bản vẽ và chữ "CHƯA IN" trong `print-list.csv`. 282 mảnh còn lại (163 loại) không chạm thân SG90. Nhưng gối, hông, vai, bụng có thể phải thêm bánh răng in, khi đó còn mảnh khác đổi hình: in bàn chính sau khi khung mới xong thì chắc nhất. Hai bàn thử thì in trước được.
>
> Hình vẽ và các bước lắp servo trong sơ đồ đang theo STS3032 và SCS0009, sẽ vẽ lại sau khi sửa mẫu theo SG90. Đừng mua hai dòng servo và dòng tay quay trong `buy-list.csv`.

Bộ này thay cho `../lower-body` (chỉ có nửa dưới, mẫu cũ).

## Có gì ở đây

| Đường dẫn | Có gì |
|---|---|
| `drawings/VPII-Tusker-assembly-guide.pdf` | sơ đồ lắp ghép có màu, A3: bản đồ chín cụm, lưu ý khi in, 14 hình tách rời, 99 công đoạn (gộp từ 283 bước của mẫu và nút che), cách tháo ra |
| `drawings/VPII-Tusker-step-by-step.pdf` | sách lắp ráp từng bước, A4 ngang, kể bằng hình như sách của Bandai và LEGO: mỗi bước một hình, mũi tên chỉ chiều đưa vào và chiều xoay, chữ chỉ ở chỗ phải lưu ý mạnh. Số công đoạn và số bước trùng với sơ đồ A3. Cách tháo ra chỉ có trong sơ đồ A3. Kèm bản nhẹ `-light.pdf` |
| `drawings/VPII-Tusker-print-guide.pdf` | hướng dẫn in 3D, 24 trang A4: an toàn, lắp máy, resin, cắt lớp, tìm phơi sáng, rửa, sấy, gọt, xử lý lỗi, bảo trì, phiếu ghi. Dựng bằng `docs/vipla/tools/resin/make_guide.py` |
| `drawings/VPII-Tusker-part-drawings.pdf` | bảng mọi mảnh, hình chiếu và kích thước từng loại mảnh in |
| `print/plates-supported/` | **bàn để in**: hai bàn thử và 12 bàn chính đã có giá đỡ và đế, tên `<bàn>-co-gia-do.stl`; `supports.csv` (số chân đỡ từng mảnh, chân nào chạm mặt ghép); `check.json` (kết quả dò lỗi cắt lớp) |
| `print/test-pieces/` | hai bàn in thử `in-thu-1` (17 mảnh), `in-thu-2` (54 mảnh) và bảng câu hỏi `test-pieces.csv` |
| `print/plates/` | bàn chưa có giá đỡ, để dự phòng: 5 bàn trắng, 7 bàn đen, 7 bàn chờ servo; kèm hình ghi mã từng mảnh |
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
| 1 | `in-thu-1` | đã in `in-thu-0-phoi-sang` và chọn được thời gian phơi sáng cho đúng resin sẽ in robot |
| 2 | `in-thu-2` | bàn 1 đạt |
| 3 | `ban-den-*` | hai bàn thử đạt |
| 4 | `ban-trang-*` | khung lắp thử đạt |
| 5 | `ban-cho-servo-*` | đã thử và đo SG90 thật, researcher đã sửa mẫu, đã sinh lại bộ này |

Mẫu thử nào không đạt thì ghi lại, sửa mẫu trước, chưa in bàn chính.

- In từ `print/plates-supported/`. Trong Chitubox hoặc phần mềm của Elegoo: chọn máy Saturn 4 Ultra 16K, **tắt giá đỡ tự động**, đừng xoay, để đáy chạm bàn, lớp 0,05 mm. Cách làm từng bước, từ mở hộp máy tới bảo trì: `drawings/VPII-Tusker-print-guide.pdf`.
- Resin kể cả giá đỡ: hai bàn thử 62 cm³, 12 bàn chính 509 cm³. Chưa tính 7 bàn chờ servo và hao hụt.
- Phơi sáng chưa có số chính hãng cho cặp máy và resin này. Số để bắt đầu thử, do Meme 3D công bố cho nhựa này trên bản 16K: đen 2,6 giây, trắng 2,1 giây, 5 lớp đáy 50 giây. In `print/test-pieces/in-thu-0-phoi-sang.stl` (8 miếng, không giá đỡ) bằng Resin Calibration của máy để chọn số đúng, mỗi màu một lần.
- Mọi mảnh có chốt hoặc lưỡi bấm đã nằm nghiêng ít nhất 44° so với phương dựng. Đừng dựng đứng lại.
- Chân đỡ tránh chốt, lỗ, ngàm theo mẫu lắp ráp, nhưng 680 trong 4986 chân của bàn chính buộc phải chạm mặt ghép (207 mảnh, thường vì đó là điểm thấp nhất của mảnh). Gọt sát và chà phẳng trước khi lắp; xem cột `chan_tren_mat_ghep` trong `supports.csv`.
- Kiểm giá đỡ bằng hai phần mềm khác với phần mềm dựng: PrusaSlicer cắt lớp, UVtools dò. Đạt nghĩa là mọi đảo còn lại đều nhỏ hơn 1,0 mm² và tự dính vào khối trong 0,5 mm (`tu_dinh` trong `check.json`), không chỗ nào vươn quá 5 mm mà không có chân (`vuon_xa_nhat_mm` trong `supports.csv`). Chưa kiểm được lực bóc lớp và độ cong vênh: phải in thử.
- Mẫu giá đỡ robot Danny đã duyệt ngày 24/12/2026 (`docs/R&D/stand/`, bản nháp 2). Chưa có bản vẽ in cho giá: lỗ luồn dây ở `pelvis_frame` đã có trong mẫu, còn chờ researcher làm đầu nối dây, khay mạch và đưa khoảng cấm tay quanh giá vào quy tắc `avoid`.

## Kiểm độc lập (`check/whole.json`)

Tính trên máy, bằng mã viết riêng, không dùng mã của researcher.

Kết quả dưới đây là của mẫu có đầu phương án A, kiểm lúc 01:20 ngày 25/12/2026 (`input_sha256_12`: `cdcc81bb9cde`).

- **Đạt:** 510 khối kín, không lấn nhau ngoài các chỗ ép đã khai; 283 bước lắp đều đưa vào được, chỉ chạm ở ngàm và gân đã khai.
- **Chuyển động: đạt** với quy tắc giới hạn góc bản 21:16 ngày 24/12 (26 hộp `avoid`, nằm trong phần mềm điều khiển, không phải hình mảnh in). 9.800 tư thế bốc ngẫu nhiên và 800 lượt cho máy tự dò tới chỗ gần chạm nhất: không lượt nào chạm. Để biết phép dò có tác dụng: cũng phép dò đó với quy tắc đầu tiên (20 hộp) thì chạm 29 trong 64 lượt. Dò là tìm, không chứng minh được là hết chạm; robot thật còn sai số in và độ rơ khớp.
- Lần đầu cho robot thật chạy nhiều khớp cùng lúc thì chạy chậm và nhìn hai bàn tay, vì mọi khe từng tìm thấy đều ở tay hoặc mũi dao. Đổi quy tắc hay đổi hình mảnh thì chạy lại đủ các bước của `check_whole.py`, `report` sau cùng (khoảng 55 phút). Muốn rút còn khoảng 26 phút khi quy tắc chỉ siết thêm: xem cách chép kết quả cũ ở `mem:services/whole-robot-package`. Nếu `report` in `CHƯA ĐỦ` thì đừng tin chữ đạt của các bước còn thiếu.

## Sinh lại khi mẫu đổi

Chép bản mới vào `../vpii-modular/whole-robot`, rồi chạy trong Git Bash:

```bash
cd D:/Projects/Danny/en-gunpla
source env/activate.sh
export PYTHONIOENCODING=utf-8
T=docs/vipla/tools/lower-body
"$VIPLA_PY" $T/parts.py && "$VIPLA_PY" $T/orient.py && "$VIPLA_PY" $T/make_print.py && "$VIPLA_PY" $T/check_print.py &&
"$VIPLA_PY" $T/supports.py && "$VIPLA_PY" $T/check_supports.py &&
"$VIPLA_PY" $T/view_prep.py &&
"$FILM_BLENDER" -b --factory-startup -t 4 -P $T/render_views.py &&
"$VIPLA_PY" $T/make_drawings.py &&
"$VIPLA_PY" $T/make_manual.py && "$VIPLA_PY" $T/check_manual.py
```

`make_manual.py` (sách từng bước) chỉ dùng CPU, hai tiến trình, khoảng 7 phút nếu phải vẽ lại hết. `--only 0,7,22` dựng thử vài công đoạn ra `env/cache` (0 là các tờ đầu sách). `check_manual.py` đo lại cả quyển: đủ bước, đủ 510 mảnh trong các ô lấy mảnh, mũi tên đúng chiều, kéo mảnh theo mũi tên không đâm xuyên mảnh đã lắp; phải in `LỖI: 0`.

Bản nhẹ để đưa lên Drive (công cụ nối Drive chỉ nhận tệp dưới khoảng 7 MB); chữ và nét giữ nguyên, chỉ nén lại ảnh:

```bash
"$VIPLA_PY" $T/pdf_light.py <gốc>-assembly-guide.pdf <ra>.pdf --scale 0.92 --quality 74
"$VIPLA_PY" $T/pdf_light.py <gốc>-part-drawings.pdf <ra>.pdf --scale 0.75 --quality 64 --colors 13
```

`check_print.py` và `check_supports.py` phải in `ĐẠT`. `supports.py` khoảng 4 phút, `check_supports.py` khoảng 15 phút (bàn không đổi thì dùng lại kết quả). Hình và hình chiếu không đổi được dùng lại từ `env/cache/whole-robot`. Lời lắp ráp viết tay trong `texts.py` (nửa dưới), `upper.py` (nửa trên) và lưu ý của sách từng bước trong `manual_text.py`: mẫu đổi thì phải đọc lại. Đặt `VIPLA_ROBOT=lower-body` để chạy cho bộ nửa dưới cũ.

## Còn hỏi

- Thời gian phơi sáng: `?`, có sau khi in `in-thu-0-phoi-sang`.
- SG90 có đủ sức không, có cần bánh răng ở khớp nào: `?`, chờ mua mẫu và thử (`docs/R&D/21-servo-gia-re.md`).
