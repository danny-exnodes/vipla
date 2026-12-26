# Gói in và sơ đồ lắp ghép cả robot (builder)

Mã: `docs/vipla/tools/lower-body/` (tên cũ, dùng cho cả robot). Ra: `docs/vipla/armors/Tusker/whole-robot/`. Lệnh sinh lại: `README.md` ở đó. Mẫu đầu vào: `docs/vipla/armors/Tusker/vpii-modular/whole-robot` (chép nguyên từ `docs/R&D/upper-body/whole/out`).

## Bản đồ mã
- `VIPLA_ROBOT` = `whole-robot` (mặc định) hoặc `lower-body` (bộ nửa dưới cũ).
- `parts.py` tên, mã, nhóm, vật liệu; `orient.py` hướng in; `make_print.py` STL, bàn, danh sách; `test_pieces.py` hai bàn thử; `buy_list.py` danh sách mua; `check_print.py` kiểm, phải in `ĐẠT`.
- `view_prep.py` → `render_views.py` (Blender) → `make_drawings.py` (`--book assembly`, `--book parts` chạy song song được).
- `texts.py` lời lắp nửa dưới; `upper.py` nửa trên: `HOLD` (mảnh chưa cho in và lý do), `STAGE` (công đoạn), `WAY` (hướng đưa vào). Hai tệp này viết tay: mẫu đổi thì phải đọc lại.
- `check_whole.py` kiểm độc lập (khối, tĩnh, chuyển động, từng bước lắp, chỗ khó in; xem cả `snap_named_but_nothing_bends`: ngàm có khai mà không chạm gì, tức là mảnh không còn bấm, cờ `passed` không báo chỗ này). Bộ nhớ tạm theo mã băm của mẫu, dừng rồi chạy lại là làm tiếp.
- `pdf2png.ps1 -pdf <đường dẫn Windows> -out <thư mục> -width N -pages "1,3"`: xem lại PDF thành ảnh.
- `pdf_light.py <vào> <ra>`: bản PDF nhẹ (ảnh nén lại) để đưa lên Drive; mức nén đã dùng ghi trong README của gói. Sau khi nén, đổi cả hai bản ra ảnh rồi so từng tờ.

## Giá đỡ và kiểm cắt lớp (25/12/2026)
Máy Saturn 4 Ultra 16K, resin Jamghe ABS Art Engineer: `mem:decisions/print-materials-suppliers`. Ra `print/plates-supported/`: `<bàn>-co-gia-do.stl` (2 bàn thử, 12 bàn chính; 7 bàn chờ servo không làm), `supports.csv`, `check.json`.
- `supports.py --jobs 5` (4 phút): dựng giá đỡ và đế cho từng mảnh, trái và phải lật gương từ một bộ. Lưới 0,1 mm; vươn 3 mm thì đặt chân, trên mặt ghép (lấy từ mẫu lắp ráp) chờ tới 5 mm. Mỗi đảo ở mỗi lớp phải tự có đủ đầu chạm (`LOAD`, `PEAK`), tính cả hốc kín bị hút. Bộ nhớ tạm theo nội dung và mã băm của chính tệp mã: sửa một chữ là tính lại hết.
- `MUST`: chỗ bắt buộc có chân mà lưới 0,1 mm không thấy (nay chỉ `h_jaw`). Mảnh đổi hướng hoặc đổi hình thì lệnh dừng và báo, phải đo lại toạ độ.
- `--only MÃ,MÃ` tính thử vài mảnh, ra `env/cache/.../supports/only/`; mảnh có cặp thì ghi cả hai mã.
- `post()`: đường cuối cho đảo mà mọi đường khác đều bí, là chân ngắn đứng lên chính mảnh in. Cột `chan_dung_tren_manh` trong `supports.csv` đếm mọi chân đứng trên mảnh, kể cả loại này: 13 mảnh chính và T63. Đảo tự dính mà to hơn 0,6 mm² vẫn phải có chân (chừa biên so với ngưỡng 1 mm² của bộ kiểm).
- `check_supports.py` (khoảng 15 phút, chia ba luồng thì 11 đến 13 phút): cắt lớp bằng PrusaSlicer, dò bằng UVtools, tự xét từng đảo có dính vào khối trong 0,5 mm và còn dưới 1 mm² không. Phải in `ĐẠT`. Không kiểm lực bóc lớp, cong vênh.
- Kết quả chiều 25/12/2026: 14 bàn ĐẠT, 353 mảnh, 5797 chân, 741 chân chạm mặt ghép; bàn chính 680 chân chạm mặt ghép trên 207 mảnh. `ban-den-05` còn một cạnh chung cho hơn hai mặt (hai chân chạm nhau đúng một đường, dài 11,8 mm): cắt lớp vẫn sạch, phần mềm có thể báo cần sửa lưới.
- Bài học: đừng lọc đảo theo diện tích lớp đầu, mầm nhỏ có thể lớn dần (một trụ đỡ lơ lửng từng lọt vì vậy). Đừng cho chân đặt vào nhánh bên cạnh: phải cùng một vùng liền ở lớp đó.
- `render_supports.py`: ảnh mảnh (cam) và giá đỡ (xám), dùng trong sách hướng dẫn in.
- `test_pieces.exposure()` → `print/test-pieces/in-thu-0-phoi-sang.stl`: 8 miếng giống nhau cho phép thử 8 vùng của máy.
- `docs/vipla/tools/resin/make_guide.py` → `drawings/VPII-Tusker-print-guide.pdf`: sách hướng dẫn in 3D cho người mới, mọi số có nguồn. Cần `check.json` đạt mới dựng được; tự dừng nếu trang tràn hoặc số trang nhắc sai.

## Sách lắp từng bước (`make_manual.py`, 25/12/2026)
- **Danny, 25/12/2026:** làm đúng cách của Bandai và LEGO: chỉ hình và mũi tên chỉ hướng lắp, hướng xoay; **không viết lời hướng dẫn**, chữ chỉ ở chỗ phải lưu ý mạnh.
- `manual_scene.py` chọn cảnh (đường đi lấy của mẫu), `manual_panel.py` mũi tên, nhãn, ô tư thế, `manual_draw.py` nét vẽ, `manual_text.py` lưu ý đỏ và dấu nhắc, `make_manual.py` dàn trang. Dựng lại hết: khoảng 7 phút, hai tiến trình, không cần GPU. Đổi ba tệp vẽ thì mọi hình dựng lại.
- `check_manual.py` phải in `LỖI: 0` (đủ bước, đủ 510 mảnh, chiều mũi tên thẳng, xoay, gập khớp, chỗ của mảnh ở tư thế của mẫu, đường đi không đâm mảnh khác).
- Góc nhìn chọn tay cho từng bước ở `VIEW`, `FAR`, `TIGHT`, `GLASS` (vẽ xuyên qua mảnh che): số bước đổi thì phải xem lại các bảng này, cùng `MADE`, `PUSH`, `HAND`, `WARN`, `ZERO`, `PRESS`.
- Máy chấm góc nhìn không đủ: phải nhìn từng tờ. Hai vòng tám người soát (mỗi người 13 tờ, có bảng "việc thật" lấy từ mẫu) tìm ra khoảng 40 chỗ mà bộ kiểm không thấy; phát hiện của họ phải đối chiếu số liệu trước khi sửa (có chỗ họ sai).
- Bước lắp trên bàn mà mảnh thuộc hai khâu khác nhau thì vẽ ở tư thế của mẫu (`pose_deg`), không vẽ ở tư thế thẳng: con lăn chụp vai (bước 242) từng bị vẽ sai đầu rãnh ở cả hai sách. `pose.place()` lo việc này.
- Chân: mẫu không ghi servo phải ở góc 0 khi lồng tay quay (bước 3, 22, 105, 117), khác với nửa trên. Chưa thêm dấu 0° vào sách, chờ researcher.

## Sinh lại cả gói (đo 25/12/2026, khoảng 10 phút)
- `parts`, `orient`, `make_print`, `check_print` 2,5 phút; `view_prep` 1,7; `render_views` 1,3 (chỉ bước này cần GPU); hai cuốn song song 4,2.
- Trước khi chạy: đổi `DATE` ở đầu `make_drawings.py` (ghi cứng); chép `drawings/*.pdf`, `print-list.csv`, `buy-list.csv` và `env/cache/whole-robot/drawings/mesh` cũ ra chỗ khác để so; báo content-creator, vì `view_prep.py` ghi đè thư mục lưới mà công cụ phim đang đọc.
- `make_drawings.py` không kiểm hình đã cũ hay chưa: luôn chạy `render_views.py` trước (hình không đổi thì tự bỏ qua).
- `orient.py` dùng một dãy ngẫu nhiên chung: đổi một mảnh thì phần lớn bàn in xếp lại. Khi đã có bàn cắt lớp thì sửa cho mỗi mảnh một hạt giống riêng trước.
- Giữ A63 trong `HOLD` tới khi đổi SG90 (còn khoang servo).
- Màu và độ bóng: manifest chỉ có `colour`; mặt kính đen nhận ra qua chữ "black glass" trong `what` (`parts.GLASS`). Mảnh mới có cách hoàn thiện đặc biệt thì xem lại dòng `hoan_thien`.

## Bài học
- Mã mảnh trong `part-codes.json` đã cấp thì không đổi, không cấp lại.
- Chỉ đổi lời hoặc `HOLD`: chạy `make_print.py`, `check_print.py`, rồi hai cuốn; khỏi dựng lại hình.
- Chỉ đổi `kinematics.json`: gói in không phải sinh lại; chép tệp rồi chạy `check_whole.py` các bước `self arms edge combo hunt report`. Nếu quy tắc chỉ siết thêm thì chép kết quả các bước `part static single step legstep wall pocket` sang thư mục mã băm mới, khỏi đo lại.
- **Bốc tư thế ngẫu nhiên không đủ để kết luận hết va chạm:** 6.800 tư thế không thấy gì trong khi phép dò xuôi dốc (`hunt`) thấy ngay. Luôn chạy `hunt`, và luôn có nhóm đối chứng với quy tắc cũ. Tầm góc khi dò phải bằng đúng `limits_deg` (researcher bỏ sót vì chỉ dò `crunch` từ −12, trong khi giới hạn là −25).
- Thêm tư thế vào nhóm kiểm cố định thì chép đủ số lẻ và thử với quy tắc cũ trước: phải được phép ở quy tắc cũ, bị cấm ở quy tắc mới. Làm tròn arm_twist −1,983 thành −2 là rơi vào hộp 3 cũ, phép thử mất nghĩa (24/12).
- Chỉ đổi hình một mảnh: `solids static single steps legsteps` cộng năm bước chuyển động, `risk`, `report`: 55 phút. `wall` và `pocket` tính riêng từng mảnh nên chép được dòng của mảnh không đổi sang thư mục mã băm mới.
- `report` thiếu bước nào thì in `CHƯA ĐỦ` và ghi `complete: false`, nhưng cờ `passed` của bước trống vẫn là đúng: luôn xem `complete` trước. Quy tắc có chỗ nới ra thì không chép `single`, phải đo lại.
- Bước `combo` nhớ kết quả theo tên tư thế, không theo góc: đổi góc của tư thế trong nhóm cố định thì xoá dòng đó trong `combo-*.jsonl` rồi chạy lại.
- Dò có đích phải có đối chứng chạm được: dò quanh khe E với quy tắc hiện tại mà ra 0 lần thì phép dò đó chưa nói được gì; bắt đầu từ đúng tư thế đã chạm rồi giữ từng giá trị khớp cho rõ biên.
- Hướng crunch: −25 là cúi ra trước, +15 là ngả ra sau (mặt trước là +y).
- Quy tắc dạng hộp dễ hở ở khe giữa hai hộp (chân gần thẳng: hip_roll dưới 1, hip_pitch −1 đến 1, knee dưới 30).
- `min_gap` của manifold3d quá chậm với các mảnh này; dùng đám mây điểm và cây tìm điểm gần nhất.
