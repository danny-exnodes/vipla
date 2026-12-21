# Kết luận hội đồng: đề xuất ba lớp và hướng cải tiến khung, giáp VPII — 2026-12-21

> Loại: ý kiến tư vấn. **Chưa được Danny duyệt, chưa có gì được thử hay in.** Không sửa mã hay tài liệu nào của phiên builder.
> Đề xuất được xét (Danny, 2026-12-21, rút từ kinh nghiệm lắp kit Motor Nuclear): chia mô hình thành ba phần: (1) khung xương; (2) lớp giáp trượt bề mặt phẳng; (3) lớp giáp chi tiết nhiều module tách lớp, tách màu, lắp trên lớp giáp trượt.
> Hội đồng: bốn ghế độc lập (cơ cấu, chế tạo, sản phẩm/thiết kế, phản biện), mỗi ghế đọc `docs/R&D` và hiện trạng VPII ở chế độ chỉ đọc. Báo cáo nguyên văn từng ghế: `council/`. Phần "trọng tài" dưới đây do phiên `researcher` tổng hợp; chỗ nào là phán đoán của trọng tài đều ghi rõ.

## 1. Kết luận

**Cả bốn ghế: chấp nhận có sửa đổi.** Không ghế nào bác đề xuất, không ghế nào chấp nhận nguyên dạng.

| Phần của đề xuất | Kết luận | Lý do chính |
|---|---|---|
| (1) Khung xương là lớp chịu lực riêng | **Giữ** | Xác nhận bằng ảnh trên mọi kit Motor Nuclear tìm được; VPII đã làm đúng thế |
| "Lớp mang + module chi tiết tách màu gắn trên lớp mang" | **Giữ, làm theo vùng** | Có ảnh xác nhận ở giáp treo (váy, vai) và vỏ chi lớn; là cách tách màu không sơn; mở đường cho nền tảng đổi giáp |
| Lớp 2 "trượt" như một lớp phủ toàn thân | **Bỏ ở dạng này** | Không ảnh Motor Nuclear nào cho thấy lớp trơn trượt trên khung; trượt tịnh tiến thêm tải và nguy cơ kẹt servo; chỉ có ích ở sau gối và váy hông |
| Ba lớp chồng đều khắp thân | **Không khả thi** | Bề dày giáp hiện có 2,0–3,5 mm; ba lớp theo quy trình hiện tại cần 3,2 mm, có chốt cần 3,9 mm |

Điều cả bốn ghế cùng yêu cầu trước khi thiết kế tiếp: **bằng chứng từ kit thật của Danny** (lớp 2 chuyển động thế nào) và **in mẫu thử để đo dung sai thật**.

## 2. Số liệu hội đồng dùng, và chỗ số liệu đầu vào đã cũ

Đề bài giao cho hội đồng ghi độ chính xác 86,0 % và 9 mảnh cần keo. Ghế phản biện đọc file mới nhất của phiên builder và thấy khác:

| Mục | Số đã giao | Số mới nhất ghế phản biện đọc được |
|---|---|---|
| Độ chính xác nhìn thấy | 86,0 % (vòng 6, tính cả 9 mảnh dán keo) | **83,2 %** (`accuracy_final_noblade.json`, 2026-12-21) |
| Keo | 9 mảnh cần keo | Không keo, kiểm 8/8 đạt, đã bỏ hai mảnh bắp tay |
| Chuỗi dựng | một lệnh | Có hai bước vá sau `make_shell` (`pin_fix.py`, `blade_fix.py`) |

Trọng tài chưa tự kiểm ba số ở cột phải; cần phiên builder xác nhận.

Các chỗ tài liệu dự án lệch nhau mà các ghế ghi nhận (chưa ai sửa):

- Khe chốt có ba giá trị: 0,2 mm (`style.json`), 0,05 mm bán kính (lỗ 3,1 / chốt 3,0), 0,1 mm (`resin-production.md`).
- Khe giáp – khung có hai giá trị: 0,3 mm (`style.json`) và 0,6 mm (`resin-production.md`).
- `verify.json` ghi không cần keo, báo cáo 2026-12-20 ghi 9 mảnh cần keo, `style.json` vẫn đặt `allow_glue: true`.
- Số tư thế kiểm: báo cáo ghi 134, spec ghi 290.
- `joints.json`: hông có 2 bậc tự do (không có yaw), vai có 2 bậc servo và 1 ổ xoay bị động.

## 3. Bằng chứng về đề xuất ba lớp

Chi tiết và ảnh: `figures/layers/LAYER-NOTES.md`.

| Nhận định | Bằng chứng | Mức |
|---|---|---|
| Khung hợp kim đứng độc lập, giáp cắm chốt tròn vào lỗ trên khung, 2–3 chốt mỗi chi tiết | Ảnh Lu Bu, Ao Bing (hình vẽ sách hướng dẫn), Zhao Yun | Chắc |
| Module chi tiết gắn trên tấm mang, tấm mang gắn vào thân | Ảnh váy Lu Bu, vỏ ngựa Zhao Yun, chân Ao Bing | Chắc ở giáp treo và vỏ chi lớn |
| Lớp nhựa đầu tiên là mặt phẳng trơn | Đúng ở chi và ngựa; **sai ở ngực** Ao Bing, Lu Bu (đã có điêu khắc) | Một phần |
| Lớp trơn trượt trên khung khi khớp gập | **Không có ảnh nào** của Motor Nuclear; không thấy ray, rãnh | Chưa có bằng chứng |
| Lớp chi tiết nằm ngoài lớp trơn | JiHu-II **ngược lại**: chi tiết ở trong, giáp trơn ở ngoài và mở ra | Trái chiều |
| Giáp hai lớp trượt thật | Moshow Bontenmaru (đùi hai lớp tách khi nâng chân), Bandai MG RX-78-2 Ver.3.0 (giáp đùi dịch vài mm) | Chắc, nhưng là hãng khác |

Giới hạn: phần lớn ảnh Motor Nuclear là khung video 480×270, không đọc được cỡ chốt hay số chốt của chi tiết nhỏ.

Ghế phản biện nêu khả năng Danny đang mô tả một trong hai thứ: tấm mang trên giáp treo, hoặc giáp ống kiểu Moshow. **Một video 30 giây** quay một chi của kit thật ở tư thế thẳng và gập, rồi tháo từng lớp chụp mặt trong kèm thước, sẽ trả lời dứt điểm.

## 4. Vì sao ba lớp chồng đều không vừa

Phép tính của ghế chế tạo, từ mặt concept vào trong (thành lớp 3 + khe + thành lớp 2 + khe tới khung):

| Phương án | Phép tính (mm) | Tổng | Lề 2,0 mm | Lề 3,5 mm |
|---|---|---|---|---|
| Tối thiểu lý thuyết | 0,8 + 0,05 + 0,8 + 0,3 | 1,95 | dư 0,05 | vừa |
| Khả thi nếu sửa bước làm sạch lưới | 1,0 + 0,1 + 1,2 + 0,3 | 2,6 | thiếu 0,6 | dư 0,9 |
| Theo quy trình hiện tại | 1,4 + 0,1 + 1,4 + 0,3 | 3,2 | thiếu 1,2 | dư 0,3 |
| Có trụ chốt lớp 3 → lớp 2 (chốt Ø2) | 1,0 + 0,1 + 2,5 + 0,3 | 3,9 | không | không |

- Thành thiết kế 1,4 mm hiện đo ra p1 = 0,80 mm, p5 = 1,02 mm (`vpii/verify.json`): bước làm sạch lưới làm mất khoảng 0,6 mm ở chỗ mỏng nhất, nên thành mỏng hơn chưa in được.
- 18/24 mô-đun khớp còn lề 3,5 mm; 6 mô-đun (cổ chân gập, khuỷu, cổ tay, hai bên) chỉ có 2,0 mm.
- Vùng thanh nối giữa các mô-đun (ngực, hông, thân đùi, thân ống chân) nhiều khả năng sâu hơn, vì đầu cột bắt giáp nằm sâu 8,5 mm dưới mặt giáp. **Chưa có bản đồ độ sâu** để khẳng định.
- Cả ba ghế kỹ thuật đều không muốn nới lề khung: sẽ phá kết quả 24/24 khớp vừa và hạ trần độ chính xác.

## 5. Kiến trúc đề xuất (trọng tài tổng hợp)

Bốn ghế đặt tên lớp khác nhau nhưng mô tả cùng một cấu trúc. Trọng tài gộp lại như sau; **đây là đề xuất, chưa thử**.

| Mã | Tên | Là gì | Màu (Tusker) | Tương ứng với đề xuất của Danny |
|---|---|---|---|---|
| L0 `FRAME` | Khung | Chịu lực, servo. Ở chỗ mỏng, mặt ngoài khâu khung được tạc chi tiết cơ khí để làm nền nhìn thấy qua khe | Xám súng / đen carbon | Phần (1) |
| L1 `JOINT` | Giáp khớp | Chi tiết ở dải quanh khớp: mặt tròn xoay đồng trục lồng nhau, chụp gối, tấm bản lề sau gối, váy hông. Là nơi duy nhất có chuyển động | Tối | Phần "trượt" của (2) |
| L2 `SHELL` | Giáp vỏ (lớp mang) | Một hoặc vài tấm mỗi khâu, **mặt trơn**, cố định trên khung bằng chốt lục giác; mang lớp 3 | Trắng, hai tông | Phần "mặt phẳng" của (2) |
| L3 `ACCENT` | Module chi tiết | Chi tiết khác màu hoặc cần tách lớp: nẹp, đĩa, kính, ngà. Gắn trên L2, **không nằm trong dải khớp** | Vàng, trong | Phần (3) |

Các điểm chính:

- **Lớp 2 của Danny được tách làm hai vai:** phần "mặt phẳng trơn" thành lớp mang cố định (L2), phần "trượt" thu về các chi tiết quanh khớp (L1). Mặt tròn xoay quanh trục khớp vốn trơn và tự kín khi quay, nên đạt cùng mục đích mà không cần ray hay cam.
- **Thứ tự "chi tiết gắn trên lớp trơn" của Danny được giữ** cho chi tiết màu (L3 trên L2).
- **Ghế sản phẩm đề nghị thêm một điều ngược với đề xuất:** chi tiết *cơ khí* nên nằm ở lớp tối bên dưới (mặt khung và giáp khớp), lộ qua khe giữa các tấm vỏ, không chồng lên vỏ trắng. Lý do: concept Tusker có vỏ trắng rất trơn, và ở vòng 8 Danny đã yêu cầu vỏ "láng, liền, ít đường chia". Phủ nhiều module lên vỏ sẽ ra phong cách Lu Bu, không phải Tusker. *Phán đoán của trọng tài:* hai ý không loại nhau, nhưng tỉ lệ giữa "chi tiết ở dưới" và "chi tiết ở trên" là lựa chọn thẩm mỹ của Danny (câu hỏi 2 ở §9).
- **Ba lớp theo vùng độ sâu, không đồng đều:**

| Độ sâu sẵn có | Cấu trúc |
|---|---|
| dưới 2,6 mm | Hai lớp. Chi tiết màu là mảnh khảm lắp từ mặt trong qua cửa sổ của vỏ; bề dày chồng vẫn 1,7 mm |
| 2,6–3,9 mm | L3 ngồi trên L2 bằng ngàm hoặc khảm, không chốt |
| từ 3,9 mm | Ba lớp có chốt |

- **Phân bổ theo vùng cơ thể** (ghế sản phẩm): đủ lớp ở đùi, ống chân, cẳng tay, ngực trước, hông và váy, vai; ít lớp ở bụng, bắp tay, lưng, bàn chân; một lớp cộng điểm nhấn ở đầu, cổ, bàn tay.

### 5.1 Lớp 1 ở từng khớp (ghế cơ cấu)

| Khớp | Giáp khớp nên là | Có chi tiết chuyển động thêm? |
|---|---|---|
| Gối | Mặt trước: ống tròn xoay lồng nhau + chụp gối. Mặt sau: tấm bản lề trên đùi, kín khi duỗi, ống chân đẩy vào khi gập | Có: chụp gối, tấm sau |
| Khuỷu | Ống đồng trục hai phía, không chụp | Không |
| Vai | Giáp vai cố định trên khâu yoke, bắp tay quay bên trong; vành đồng trục che khe ngực – yoke | Không |
| Hông | Đầu trên giáp đùi tròn xoay, chui dưới giáp chậu; mặt trước là tấm váy bản lề có chốt nhốt, đùi đẩy ra | Có: váy |
| Cổ chân | Vòng che cố định giữa hai trục, váy ống chân phủ lên | Không |
| Eo, ngực | Vành tròn xoay quanh trục đứng; 2–3 lá chồng quanh trục gập ngực | Không |
| Cổ, cổ tay | Vành tròn xoay | Không |

Hai nhận xét của ghế cơ cấu về thiết kế giáp trượt ngày 2026-12-20, **cần phiên builder kiểm**:

- "Một chốt chạy trong rãnh của cả khâu cha và khâu con" không xác định được vị trí nửa góc của chụp gối; cơ cấu phân giác đúng cần năm chốt. `joints.json` đang mô hình hoá chụp gối với tỉ số 0,5 như thể chính xác.
- Đề nghị thay bằng **đĩa hành trình chết**: đĩa tự do trên trục gối, một vấu chạy trong hốc cung ở đùi và ở ống chân. Vị trí chụp khi đó là một khoảng, phải kiểm va chạm ở cả hai biên. Kiểu này giống CN111790164A (Bandai, Google ghi còn hiệu lực), cần kiểm tra pháp lý.

### 5.2 Giao diện lớp 2 ↔ lớp 3

Hai ghế đề xuất khác nhau:

| | Ghế chế tạo | Ghế cơ cấu |
|---|---|---|
| Cách gắn | L3 định chuẩn **lên L2** bằng chốt liền thân | Chốt của L3 **xuyên lỗ trên L2 rồi cắm vào cột khung**, một chốt kẹp cả hai lớp |
| Ưu | Khe nhìn thấy đều hơn: sai số cộng dồn 0,17 mm (RSS) so với 0,26 mm | Không tốn thêm bề dày; chi tiết nặng bám thẳng vào khung |
| Nhược | Cần bề dày cho ổ chốt (3,9 mm) | Khe kém đều; dưới mỗi module phải có cột khung |

*Phán đoán của trọng tài:* dùng cả hai theo loại chi tiết, đúng như bảng ba loại của ghế chế tạo, và để mẫu thử số 5 (§7) quyết định:

| Loại | Áp dụng | Giữ bằng |
|---|---|---|
| A, module 15–60 mm | Phần lớn L3 | 2 chốt liền thân trên L3 cắm vào L2 (một lục giác 2,0, một tròn Ø2,0); 3 chốt nếu dài quá 40 mm |
| B, khảm màu dưới 15 mm | Dải vàng, đĩa, gân | **Bị nhốt:** vành mỏng nằm trong bậc ở mặt trong L2, bị kẹp khi ấn L2 lên khung. Không chốt, không keo |
| C, nặng hoặc chìa xa | Ngà, vòm vai | 2–3 chốt lục giác 3,0 xuyên cửa sổ L2 thẳng vào khung, thêm một chốt kim loại |

Chống lắp nhầm trái/phải: bước chốt khác nhau hai bên (ví dụ 8,0 và 9,0 mm) và số khắc ở mặt trong. Lý do nhốt mảnh nhỏ: viền mỏng giữ bằng ma sát trên Zhao Yun "dễ bay" (có ảnh).

### 5.3 Giá trị nền tảng

Ghế sản phẩm và ghế phản biện cùng coi đây là điểm mạnh thật của ý Danny: lớp gắn với đời khung (giáp khớp, lưới điểm bắt, bao tối đa) làm chuẩn một lần; mẫu giáp mới chỉ thay vỏ và module. Lợi: che khe khớp và kiểm va chạm làm một lần cho mỗi đời khung. Rủi ro: khung VPII sinh từ chính khối Tusker nên dáng nền nghiêng về Tusker; chuẩn hoá trước khi có mẫu thử thật sẽ khoá sai. **Cả hai ghế khuyên chỉ viết chuẩn sau một mẫu thử thật.**

## 6. Phản biện chính (ghế phản biện, và chỗ các ghế khác đồng tình)

1. **Thiết kế ba lớp toàn thân lúc này là quá sớm.** Chưa in gì; mọi dung sai và kích thước horn là giả định; máy in và resin còn `?`. Lớp chuyển động nhạy với dung sai hơn vỏ cố định.
2. **Thước đo đang sai mục tiêu.** Mốc 90 % so với khối concept trơn đã mất chi tiết cơ khí; nó không đo vẻ ngoài phân tấm và tách màu, và chi tiết nổi còn có thể làm tụt điểm. Giáp trượt vừa làm đã đưa điểm từ 86,0 xuống 83,2 (đổi lại được không keo).
3. **Mốc 90 % đang chặn chính việc gỡ rủi ro** là in mẫu thử. Đề nghị tách "mẫu thử kỹ thuật" khỏi "bản in sản phẩm".
4. **"Giáp chỉ sinh bằng mã" mâu thuẫn với lớp chi tiết:** khối concept không chứa chi tiết để sinh. Quyết định 2026-12-18 vốn đã ghi hướng "người dựng dáng, mã kiểm".
5. **Tải servo.** Ước lượng của ghế cơ cấu (mô-men servo lấy từ trí nhớ, khối lượng robot là giả định, **phải xác nhận**): khuỵu 90° trên một chân cần khoảng 0,5 N·m so với khoảng 0,44 N·m của servo gối. Nếu đúng, mọi ma sát thêm ở gối phải gần bằng không. Khớp gập ngực có hệ số an toàn 0,93 khi chưa có giáp; giáp chân đã 54–58 g so với mức 45 g cũ.
6. **Sửa chữa:** servo hỏng dưới ba lớp phải tháo cả ba; chốt resin nứt sau vài lần tháo.
7. **Sở hữu trí tuệ** (việc cần kiểm, không phải kết luận): Google ghi còn hiệu lực với CN112675554A, CN111790164A, JP4641326B2, JP7479556B1, JP7614285B1, JP6059786B1, JP7069288B1. Nền an toàn hơn là khớp giáp tấm trung cổ. Spec 2026-12-20 dẫn USPTO 10434664 mà chưa ai tra tình trạng. Chưa tra hồ sơ ở Việt Nam và thị trường bán. Cần chuyên gia tra tự do khai thác trước khi bán.
8. **Bản tổng hợp nghiên cứu đợt 1 có sai** (nắp JP5025033B1 ở sau gối) và mục gợi ý của nó dựa trên cách đọc sai đó. Đã đính chính ở đầu `01-frame-armor-joint-research.md`; mục gợi ý cũ không còn giá trị.

## 7. Thứ tự việc đề xuất

Gộp từ đề xuất của bốn ghế; thứ tự theo ghế phản biện.

| Bước | Việc | Ai | Cần Danny duyệt? |
|---|---|---|---|
| 1 | Quay video kit Motor Nuclear thật; trả lời ba câu ở §9 | Danny | — |
| 2 | Chốt máy in và resin; mua và đo servo, horn | Danny | Có |
| 3 | **Sinh bản đồ độ sâu bằng mã** (mặt concept tới bao khung, theo khâu) và sai lệch khi tròn xoay hoá dải khớp. Không cần in, biết ngay vùng nào ba lớp được | builder | Không (chỉ tính toán) |
| 4 | In bộ mẫu thử dung sai (một bàn, khoảng 2 giờ, bảng dưới) | builder | **Có: in trước mốc 90 %** |
| 5 | In một chân khung trần, đo dòng servo và độ rơ chuỗi bánh răng | builder | Có |
| 6 | Mẫu ba lớp trên **một chi** (ống chân + gối): vỏ hiện tại làm lớp mang, 3–4 module màu bị nhốt, một tấm bản lề sau gối. Module dựng tay, không chạy lại vòng 70 phút | builder | Có |
| 7 | Quyết kiến trúc, định nghĩa lại mốc đo, viết chuẩn giao diện | Danny | Có |
| 8 | Sau đó mới sửa chuỗi sinh giáp | builder | — |

**Mẫu thử in trước** (ghế chế tạo; tiêu chí đạt là đề xuất, chưa có nguồn):

| # | Mẫu | Đo gì | Đạt khi |
|---|---|---|---|
| 1 | Thanh 50/100 mm theo X, Y, Z | Hệ số co | ±0,1 mm trên 100 mm sau bù |
| 2 | Thang lỗ lục giác 3,00–3,30 mm × chốt, ba hướng in | Khe thật | Ấn tay 5–15 N, rút từ 3 N, không nứt sau 20 lần |
| 3 | Thang chốt 2,0 mm, lỗ sâu 1,2 / 2,0 / 2,5 | Giao diện L3 | Rút từ 1 N |
| 4 | Tấm 60×30 dày 0,8–1,4, phẳng và cong, ba góc nghiêng | Cong vênh | Võng tối đa 0,15 mm sau 7 ngày |
| 5 | Khối chồng 40×40: cột khung + L2 + L3 + khảm, bốn độ cao | Khe và bậc giữa các lớp | Khe 0,3 ± 0,15 mm; lắc không rơi |
| 6 | Khảm nhốt, ba cỡ vành | Giữ không chốt | Không tuột, vành không gãy |
| 7 | Cổ cuống 0,3–0,8 mm trên runner Ø3 | Sống qua rửa và sấy | Không rụng; bẻ sạch |
| 8–10 | Sơn trên mặt ghép; ngàm; ray trượt | Chỉ khi cần | xem `council/seat-2-manufacturing.md` |

**Tiêu chí dừng** cho mẫu một chi (ghế phản biện; ngưỡng là đề xuất): dòng servo gối có giáp cao hơn 20 % so với khung trần, hoặc kẹt trong 200 chu kỳ; bất kỳ module nào rơi sau 200 chu kỳ gập và thả 5 cm; tấm phẳng vênh quá 0,3 mm trên 50 mm; mặt ngoài phồng quá 0,5 mm hoặc buộc dời mô-đun khung; thêm quá 15 % khối lượng chi; tháo tới servo mất quá 5 phút hoặc gãy chốt; Danny nhìn mẫu và thấy không đúng thứ mình muốn.

**Kiểm tự động nên thêm** (ghế cơ cấu, 10 mục đầy đủ trong `council/seat-1-mechanism.md`): bản đồ chồng bề dày; sai lệch do tròn xoay hoá; kiểm chi tiết thụ động ở cả hai biên vị trí; nhiễu độ rơ bánh răng và đo khe nhỏ nhất; tỉ lệ khung lộ theo tư thế; mô-men ký sinh mỗi khớp tối đa 10 % mô-men servo; trình tự lắp có hướng rút thẳng.

**Thước đo mới** (ghế sản phẩm, đề xuất): khớp theo màu so với concept đã tạc lại đường chia; tỉ lệ khung lộ theo tư thế; mật độ cạnh so với ảnh concept; số đoạn mép rách bằng 0; số chi tiết, lực rút module, giờ lắp.

## 8. Chỗ các ghế chưa thống nhất

| Vấn đề | Ý kiến | Phán đoán của trọng tài |
|---|---|---|
| Số mảnh giáp | Chế tạo: trần 88 (L2 tối đa 32, L3 tối đa 56). Sản phẩm: 150–220, trên 250 là quá nhiều | Để mẫu một chi quyết: đếm giờ gỡ đỡ và giờ lắp thật rồi nhân lên |
| L3 bám vào đâu | Chế tạo: lên L2. Cơ cấu: xuyên L2 vào khung | Theo loại A/B/C (§5.2); mẫu thử số 5 so sánh |
| Chụp gối | Spec 12-20: mảnh nửa góc. Cơ cấu: đĩa hành trình chết | Builder kiểm lại nhận xét về cơ cấu phân giác trước; đĩa hành trình chết vướng bằng còn hiệu lực |
| Chi tiết cơ khí nằm ở đâu | Danny: trên lớp trơn. Sản phẩm: ở lớp tối bên dưới | Lựa chọn của Danny (câu 2, §9) |
| Vàng không sơn | Sản phẩm: resin pha vàng dễ ra màu mù tạt, có thể cần xưởng phủ kim loại | Cần Danny quyết sau khi thấy mẫu màu |

## 9. Ba câu hỏi cho Danny

1. Trên kit Motor Nuclear của anh, lớp 2 **chuyển động thế nào** (tịnh tiến, xoay, hay mở bản lề), ở **vùng nào**, và **cái gì đẩy nó**? Kèm video hoặc ảnh một chi ở tư thế thẳng và gập, tháo từng lớp.
2. Mục tiêu chính của ba lớp là gì: **che khe khi cử động**, **vẻ ngoài tách màu nhiều tầng**, hay **nền tảng đổi giáp**? Mỗi mục tiêu dẫn tới một thiết kế khác. Kèm theo: chi tiết nên nằm trên vỏ trắng (kiểu Lu Bu) hay dưới vỏ, lộ qua khe (kiểu concept Tusker hiện tại)?
3. Anh có đồng ý **in mẫu thử kỹ thuật trước mốc 90 %**, và thay đích so sánh (khối concept trơn) bằng thứ anh muốn thấy không?

## 10. Giới hạn của kết luận này

- Bốn ghế là bốn luồng AI đọc tài liệu; không ghế nào chạy mã, đo hay in gì.
- Không ghế nào đọc hết tài liệu được giao (mỗi báo cáo có ghi phần chưa đọc).
- Mọi ngưỡng số trong §5–§7 là đề xuất chưa đo, trừ các số trích từ file dự án.
- Mô-men servo, khối lượng robot, bề dày màng sơn, hệ số co của resin đều là giả định.
- Bằng chứng ảnh về Motor Nuclear yếu ở đúng câu hỏi quan trọng nhất (lớp trượt).
