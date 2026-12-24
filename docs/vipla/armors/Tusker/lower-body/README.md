# Thân dưới VPII Tusker: bộ in resin

Hai chân, hông và khung chậu, cao 293 mm. Mọi mối nối bằng chốt, ngàm và lỗ: không vít, không keo. Mẫu gốc của researcher ở `../vpii-modular/lower-body` (chỉ đọc).

> **Chưa in gì.** Máy in chưa về, mọi bàn đang ở trạng thái "chờ in thử mảnh nhỏ" và chờ Danny cho in. Bản tính trên máy đạt, bản thật thì chưa biết.

> **Đã có bộ thay thế, đừng in bộ này.** Dùng [`../whole-robot`](../whole-robot/README.md): cả robot, mẫu mới hơn (24/12/2026), mã nửa dưới giữ nguyên. Bộ này chỉ để đối chiếu.

Bộ in này sinh từ mẫu 140 loại khối của researcher (24/12/2026). Cả robot có 271 khối: in 186 mảnh (96 loại) trên 2 bàn trắng và 7 bàn đen, mua 85 món (44 loại).

## Có gì ở đây

| Đường dẫn | Có gì |
|---|---|
| `part-codes.json` | mã của từng khối. Đã cấp thì không đổi; khối mới nối số tiếp theo. Dòng `_retired` là mã đã bỏ, không bao giờ cấp lại. Không sửa tay, trừ khi một khối đổi nhóm (xem "Sinh lại") |
| `print/test-pieces/` | bàn in thử 50 mảnh (`ban-in-thu.stl`, `.png`) và bảng `test-pieces.csv`, mỗi mảnh một dòng: mảnh nào trả lời câu hỏi nào, thử theo thứ tự nào. Cột `tep` tính từ thư mục mẫu gốc |
| `print/plates/` | các bàn in chính, mỗi bàn một màu nhựa: `ban-trang-NN`, `ban-den-NN`, có hình mã từng mảnh |
| `print/stl/` | từng mảnh ở vị trí lắp ráp: `<mã>_<tên khối>_<L, R hoặc M>.stl`. Bên phải đã lật gương |
| `print/print-list.csv` | danh sách in: mã, bàn, nhựa, sơn, kích thước, ghi chú |
| `print/buy-list.csv` | danh sách mua cho cả robot: servo, tay quay, ổ bi, chốt thép, chốt bi, dây, thanh thép. Nhà cung cấp: `?` |
| `print/plates.json`, `print/check.json` | số liệu từng bàn; kết quả kiểm |
| `drawings/VPII-Tusker-lower-body-drawings.pdf` | bộ bản vẽ A3, 47 tờ: hình tách rời từng cụm, bảng mọi mảnh, hình chiếu và kích thước từng loại mảnh in, 45 công đoạn lắp (gộp từ 138 bước của mẫu và nút che), tờ cuối là cách tháo ra |
| `blender/VPII-Tusker-lower-body-layers.blend` | mô hình tách lớp, 271 khối, chia theo cụm, bên và lớp. Kéo thanh thời gian 1 → 60 để tách. Nút che H92 hiện, ống giá đỡ CK74 ẩn, vì hai khối chiếm cùng một chỗ. Không dùng để in |
| `pictures/` | ba hình màu sơn: lắp xong nhìn từ trước, từ sau, và tách rời. Robot ở dạng rời giá đỡ: có nút che, không có ống |
| `check/` | kiểm lắp ráp và chuyển động (`check_assembly.py`, `check_motion.py`), không thuộc bộ in |

Mã: A khung, G giáp trắng và vàng, H giáp đen và chi tiết sơn, S servo, CK món cơ khí mua hoặc gia công. Bên phải số lẻ, bên trái số chẵn kế tiếp, khối giữa thân một số. Mã này khác mã của `../legs4`: đừng dùng lẫn hai bộ.

Mã đổi so với bộ 139 loại trước đó:
- `thigh_spear` (mũi giáo sau đùi) là khối mới: **H93** bên phải, **H94** bên trái.
- `stand_plug` (nút che lỗ giá đỡ) đổi từ trắng sang kim loại tối, nên đổi từ G29 sang **H92** và in bằng nhựa đen. **G29 đã bỏ**, không dùng lại cho khối nào.
- Số T trên bàn in thử đã đánh lại từ đầu; đừng dùng bảng thử cũ.

## In cái gì, khi nào

| Bước | In | Điều kiện |
|---|---|---|
| 1 | `print/test-pieces/ban-in-thu.stl` | máy đã về và đã chỉnh phơi sáng. In bằng đúng loại resin sẽ in robot; dùng hai màu resin thì in hai lần |
| 2 | các bàn `ban-den-NN` | mọi mẫu nối ở bước 1 đạt. Khung nằm rải trên cả bảy bàn đen, nên in đủ bàn đen rồi lắp thử khung |
| 3 | các bàn `ban-trang-NN` | khung lắp thử đạt. Không còn chờ researcher: hai vỏ đùi, tấm sau và nút che đã là bản cuối của researcher, hình dáng Danny duyệt ngày 23/12 |

Thứ tự thử ở bước 1:

| Thứ tự | Mẫu nối | Câu hỏi | Cần thêm |
|---|---|---|---|
| 1 | `spline-test-bar` | Răng giả định có vừa trục SCS0009 không? Lấy lỗ chặt nhất còn lắp được bằng tay | servo SCS0009, thước cặp |
| 2 | `hip-lock` | Vòng khoá hông có xoay, bấm và giữ không? Chốt ép vào lỗ đã doa có chặt không? | chốt thép Ø3 × 10, Ø2 × 6,2; dao doa Ø2,98 và Ø1,98 |
| 3 | `stud-*`, `peg-*` (mới: `peg-thigh-spear`, `peg-thigh-spear-in`: đủ ba chốt của mũi giáo sau đùi) | Chốt chẻ có bấm vào mà không gãy không? | |
| 4 | `buttock-tongue`, `waist-key`, `stand-tongue` (nay có cả nút che), `rear-plate-arm` (mới), `roll-cover-arm` (mới), `hook-carrier`, `ring-tongue` | Lưỡi lò xo, tay lò xo và ngàm có làm việc không? | ống vuông 10 × 10 × 1 có lỗ Ø3 |
| 5 | `ball-cup`, `press-peg-knee-cap`, `slide-rod-lug`, `rear-plate-peg` | Thành mỏng có in được không? Sau vài ngày ma sát còn giữ không? | chốt bi Ø3, dây Ø1,2, thanh thép Ø1,5 |

Mẫu nào không đạt: ghi kết quả, báo researcher sửa mẫu, chưa in bàn chính. Mỗi mảnh thử nằm đúng hướng của khối thật trên bàn chính, nên kết quả dùng được cho khối thật nếu không đổi hướng in.

## Lưu ý khi in và sơn
- Bàn là STL đã xếp, **chưa có giá đỡ và chưa cắt lớp**. Tính cho máy 211,68 × 118,37 × 220 mm; máy thật `?`. Giờ in và lượng resin là ước lượng, chưa tính giá đỡ.
- **Mọi khối in đều cần resin dai kiểu ABS**, kể cả hông và chậu; nhựa giòn sẽ gãy ngàm. Hãng và mã resin: `?`
- **Doa lỗ trước khi ép năm loại chốt hông.** Lỗ vẽ khít bằng chốt, nên sau khi in phải doa bằng dao nhỏ hơn chốt 0,02 mm. Đây là số ước, thử trước trên mẫu `hip-lock`:

  | Khối có lỗ | Dao doa | Chốt ép vào |
  |---|---|---|
  | `A63` khung chậu | Ø3,98 | CK41, CK42 (Ø4 × 31) |
  | `A61`, `A62` mặt bích hông | Ø3,98 | CK65, CK66 (Ø4 × 32) |
  | `A61`, `A62` mặt bích hông | Ø2,98 | CK67, CK68 (Ø3 × 10) |
  | `A61`, `A62` mặt bích hông | Ø1,98 | CK69, CK70 (Ø2 × 6,2) và CK71, CK72 (Ø2 × 5,45) |

  Cột `ghi_chu` của `print-list.csv` và `buy-list.csv` cũng ghi điều này. Dao doa chưa nằm trong danh sách mua.
- Đừng xoay lại `A11` đến `A14` (tay quay cổ chân): lỗ có răng 0,14 mm phải đứng thẳng.
- Che chốt, lỗ và ngàm trước khi sơn: lớp sơn ước 0,1 đến 0,16 mm, dày ngang gờ ngàm (0,09 đến 0,2 mm).
- Đo chốt thép, tay quay và trục servo thật trước khi in bàn chính: khe hở thiết kế ở các chốt còn lại chỉ 0,02 đến 0,06 mm mỗi bên. Chốt thật lệch cỡ thì đổi dao doa theo chốt.

## Sinh lại khi mẫu đổi
Chép bản mới của researcher vào `../vpii-modular/lower-body`, rồi chạy cả khối này (Git Bash, một đến hai phút):

```bash
cd D:/Projects/Danny/en-gunpla
source env/activate.sh
export PYTHONIOENCODING=utf-8
"$VIPLA_PY" docs/vipla/tools/lower-body/parts.py &&
"$VIPLA_PY" docs/vipla/tools/lower-body/make_print.py &&
"$VIPLA_PY" docs/vipla/tools/lower-body/check_print.py
```

Lệnh thứ ba phải in `ĐẠT`. Script dừng và nói lý do trong các trường hợp sau:
- Mẫu có vít, ren hoặc keo.
- Một khối đổi nhóm hoặc đổi số bên: phải quyết mã bằng tay. Trong `part-codes.json`, cho khối số trống kế tiếp của nhóm mới và thêm mã cũ vào `_retired`, như đã làm với G29.
- Manifest ghi phải doa lỗ mà script không đọc được lỗ nào, dao nào: sửa `ream()` trong `buy_list.py`.
- `KHÔNG KHỚP` ở mảnh thử: mảnh thử cắt từ mẫu cũ, nhờ researcher cắt lại `test-pieces`.
- "thiếu tên tiếng Việt" ở `parts.py`: thêm tên vào `VN` trong `docs/vipla/tools/lower-body/parts.py`.

Máy in khác: thêm `--printer <tệp .ini>` cho `make_print.py`; tệp phải nằm trong `docs/vipla/tools/resin/printers/`.

Vẽ lại bản vẽ và tệp Blender (chạy sau khối trên, khoảng 30 phút khi phải dựng lại mọi hình, 12 đến 17 phút khi hình cũ còn dùng được, cần card đồ hoạ):

```bash
"$VIPLA_PY" docs/vipla/tools/lower-body/view_prep.py &&
"$FILM_BLENDER" -b --factory-startup -t 4 -P docs/vipla/tools/lower-body/render_views.py -- part best module step cover &&
"$VIPLA_PY" docs/vipla/tools/lower-body/make_drawings.py &&
"$FILM_BLENDER" -b --factory-startup -t 4 -P docs/vipla/tools/lower-body/build_layers.py
```

- Lời lắp ráp, câu "giữ bằng gì" và tờ "Tháo ra" viết tay trong `texts.py`: mẫu đổi thì phải đọc lại. `view_prep.py` dừng nếu số bước không khớp `build-order.json`, nếu có khối mới mà lời chưa nhắc, hoặc lời nhắc khối chưa có mặt. Nó không biết câu chữ đúng hay sai.
- `render_views.py` dùng lại hình cũ khi mọi đầu vào không đổi (lưới, màu, chỗ đặt, hướng nhìn, mã script), so bằng sha256 ghi trong tệp `.json` cạnh hình. Bị ngắt giữa chừng thì chạy lại lệnh, nó làm tiếp. Thêm `--force` để dựng lại hết.
- Vùng sơn của `hip_drum`, `front_cover`, `belt_liner` lấy từ một bộ STL khác (xem "Còn hỏi"): mẫu đổi ba khối này thì phải nhìn lại hình.
- Kích thước trong bản vẽ đo theo trục của khớp gần nhất, còn `print-list.csv` đo theo hướng đứng trên robot, nên hai số có thể khác nhau.
- `make_drawings.py --only 1,8` vẽ nhanh vài tờ ra `env/cache/lower-body/drawings/xem.pdf`.

## Còn hỏi
- STL của `hip_drum`, `front_cover`, `belt_liner` chỉ có một vùng sơn, trong khi manifest ghi có thanh sáng, ống hoặc viền kim loại. Bản vẽ và tệp Blender lấy vùng này từ `docs/R&D/hip-pelvis/out-armour/stl`. Có đưa vào STL gốc không: `?` (researcher).
- Tay quay kim loại Ø18 × 2 có đi kèm servo STS3032 không, lỗ Ø1,6 có nằm cách tâm 6 mm không: `?`
- Độ giống concept: researcher đo viền ngoài 95,9 % (chậu) và 96,6 % (chân), màu 67,7 % và 88,8 %. Màu thấp hơn lần trước (69,4 % và 89,4 %) chủ yếu vì nút che và mũi giáo màu kim loại mà concept không có. Các số này đo trước lần sửa cuối của researcher (chín khối, tổng dưới 70 mm³). Danny đã bỏ mốc 90 % cho bản nháp (2026-12-24), nên các số này chỉ để biết. Bản sản phẩm có mốc nào không: `?`.
