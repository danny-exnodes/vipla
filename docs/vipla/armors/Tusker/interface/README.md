# Tusker: giáp giao diện với khung VPI

Bộ này trả lời câu hỏi "giáp gắn vào khung thế nào cho đúng kỹ thuật", trước khi có vỏ giáp tạo dáng theo concept. Nó được sinh bằng mã từ dữ liệu khung, không dựng tay.

**Đây chưa phải giáp Tusker theo concept.** Mỗi mảnh là một tấm phẳng dày 1,6 mm có chốt; hình dáng vỏ ngoài (mặt cong, láng bóng) vẫn phải dựng 3D. Khi dựng, vỏ ngoài phải giữ nguyên phần giao diện ở đây: vị trí chốt, khe hở, và các chỗ đã phải thu mép.

## Cách sinh

`tools/armor-interface/make_interface.py` đọc `frames/VPI/hardpoints.json` và `frames/VPI/envelopes/`:

1. Gom lỗ chốt `D3.1x5` theo khâu và theo mặt (±X, ±Y, ±Z); mặt bậc thang tách thành nhiều tấm.
2. Mỗi cụm thành một tấm nằm cách mặt khung 0,4 mm, mép rộng hơn cụm lỗ 7,0 mm, và được khoét theo bao của khâu để không ăn vào khung, servo hay vít.
3. Mỗi lỗ nhận một chốt Ø3,0 dài 4,5 mm, in liền với tấm.
4. Chạy `kin_check.py` qua 134 tư thế; tấm nào chạm thì thu mép dần (tối thiểu 2 mm) rồi kiểm lại.
5. Mặt ngoài cẳng tay không nhận tấm phẳng mà nhận ngà: đế hai chốt và lưỡi cong dài 165 mm chạy dọc cánh tay.

```
source env/activate.sh
"$VIPLA_PY" docs/vipla/tools/armor-interface/make_interface.py --frame docs/vipla/frames/VPI --out docs/vipla/armors/Tusker/interface --blades --fit 6
```

## Kết quả

- 67 mảnh, 233 chốt: dùng hết 233 lỗ chốt Ø3,1 của khung.
- Khối lượng nếu in đặc: 117 g. Ngân sách giáp của khung là 560 g, nên còn dư nhiều cho vỏ tạo dáng.
- Mọi mảnh đều kín nước.
- Hai ngà không chạm khung hay giáp khác ở tư thế nào trong 134 tư thế.

| Runner | Nội dung | Số mảnh | Số chốt | Khối lượng đặc (g) |
|---|---|---|---|---|
| G | Giáp giao diện · đầu và thân | 19 | 43 | 15,2 |
| H | Giáp giao diện · hai tay | 22 | 66 | 29,8 |
| J | Giáp giao diện · hai chân | 24 | 120 | 53,8 |
| M | Ngà | 2 | 4 | 17,8 |

## File

| File | Nội dung |
|---|---|
| `assembly/*.stl` | Từng mảnh ở toạ độ lắp ráp. Tên: `<khâu>_<mặt>`; `px/nx/py/ny` là mặt +X/−X/+Y/−Y; chữ `a`, `b` thêm vào khi một mặt có nhiều bậc |
| `armor_map.json` | Mảnh nào gắn vào khâu nào |
| `runner_spec.json` | Phân runner |
| `interface_report.json` | Từng mảnh: số chốt, mép, khối lượng, cảnh báo; và danh sách va chạm còn lại |
| `runners/` | Runner in được và file bố trí, do `runner.py` sinh |
| `renders/` | Ảnh 3D của runner và từng mảnh |
| `runner_drawing.pdf` | Bản vẽ runner, 5 tờ A3 |
| `part_sheets.pdf` | Bản vẽ từng mảnh, 67 tờ A4 |

## Việc còn phải xử lý

### Va chạm còn lại sau khi đã thu mép (8 cặp)

| Vật 1 | Vật 2 | Thể tích giao lớn nhất (mm³) |
|---|---|---|
| `bao:shyoke_L` | `giap:chest_nx.stl` | 213,53 |
| `bao:shyoke_R` | `giap:chest_pxb.stl` | 213,53 |
| `bao:abdomen` | `giap:chest_pxa.stl` | 170,2 |
| `bao:hipyoke_L` | `giap:pelvis_py.stl` | 18,79 |
| `bao:chest` | `giap:chest_nyb.stl` | 8,86 |
| `bao:chest` | `giap:chest_pxb.stl` | 0,92 |
| `bao:chest` | `giap:chest_nx.stl` | 0,92 |
| `bao:head` | `giap:head_py.stl` | 0,31 |

Đọc các dòng này như sau:

- **Tấm bên ngực chạm khâu vai** (`chest_nx`, `chest_pxb` với `shyoke`): các lỗ chốt ở hai bên ngực nằm ngay trong vùng khâu vai chiếm chỗ. Thu mép hết mức vẫn chạm, nên đây là vấn đề của vị trí lỗ trên khung, cần bên sinh khung xem.
- **Tấm bên ngực thấp chạm bụng** (`chest_pxa` với `abdomen`): chạm khi gập ngực.
- **Tấm hông trước chạm khâu hông** (`pelvis_py` với `hipyoke_L`).
- **Các dòng dưới 10 mm³ với chính khâu mang tấm** (`chest`, `head`): chốt tròn Ø3,0 cọ vào thành lỗ, do lỗ trong lưới STL là đa giác. Không phải va chạm thật, nhưng cho thấy khe 0,05 mm mỗi bên là sát; in thử mẫu dung sai sẽ trả lời.

### 11 mảnh chỉ có một chốt

Một chốt không chống được xoay. Vỏ thật ở các vị trí này cần gờ tựa vào khung hoặc ghép với mảnh bên cạnh:

`abdomen_py`, `abdomen_nx`, `head_px`, `head_nx`, `head_ny`, `uarm2_R_py`, `uarm2_R_nx`, `uarm2_R_ny`, `uarm2_L_py`, `uarm2_L_px`, `uarm2_L_ny`.

### 10 mảnh phải thu mép để tránh va chạm khi khớp chuyển động

`pelvis_py` (còn 2,0 mm), `abdomen_py` (còn 4,0 mm), `chest_pxa` (còn 2,0 mm), `chest_pxb` (còn 2,0 mm), `chest_pya` (còn 2,5 mm), `chest_nx` (còn 2,0 mm), `chest_nya` (còn 2,5 mm), `chest_nyb` (còn 2,0 mm), `head_py` (còn 2,0 mm), `head_ny` (còn 5,5 mm). Vỏ tạo dáng ở các vùng này không được nở ra quá mép đã thu.

### Hướng in của chốt

`runner.py` đặt mặt phẳng lớn nhất xuống bàn in, nên chốt đứng thẳng và yếu theo hướng tách lớp, trái quy tắc 2 của [chuẩn mối ghép](../../../standards/snap-fit.md). Cần chọn: chốt rời in nằm, hoặc tăng đường kính gốc chốt. Mẫu thử dung sai sẽ cho biết chốt đứng Ø3 gãy ở lực nào.

### Runner

- Runner J dài 341 mm, vượt bàn in 256 mm phổ biến: cần tách J1/J2 khi biết kích thước bàn in của farm.
- Mỗi ngà hiện chỉ có một cuống phun; mảnh dài 165 mm nên có ít nhất hai.
- 18 lỗ mồi vít M2 trên 9 khâu (vai, bắp tay trên, hông, cổ chân, cổ) chưa dùng: chờ CR-001 đổi thành lỗ chốt.
