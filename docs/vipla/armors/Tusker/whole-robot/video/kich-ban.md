# Kịch bản tập 3: THE BODY — bản 2, Danny đã duyệt lời 2026-12-25

Nối tiếp tập 2 (`../../legs4/video/kich-ban.md`). Quy trình: `docs/vipla/standards/assembly-video.md`. Người viết: content-creator, 2026-12-25.

Yêu cầu của Danny (2026-12-25):
- "tiếp tục lên kịch bản rồi dựng tập 3 cho Tusker nhé. tập trước là The Legs. Tập này cũng vậy, tập trung vào việc build các module còn lại, dùng nhạc nền chính thức, logo 3D 2D chính thức. không đưa phần dựng video vào nhé"
- Sau khi đọc bản 1: "bỏ qua các vấn đề kỹ thuật về servo đi em, tập trung showoff sản phẩm của mình". Bản 2 bỏ hẳn chuyện servo, cảnh kiếm chạm lưng, 26 điều cấm và mọi chỗ yếu.
- "làm nhạc bằng model Suno gì đó rất hay, em thử trước việc làm lại nhạc nền OST bằng Suno được không". Lời mô tả đã soạn: `docs/vipla/tools/postfx/requests/suno-ost.json`. Chưa chạy.
- "nhạc suno tạm thời bỏ qua, đến khi anh có thông báo mới": tập 3 dựng theo bài chính thức "Người gác thành phố" bản 4.

## Ý chính

Lắp cho Tusker đủ người, rồi đèn tắt: nó đứng im như một bức tượng. Ngay trước khi nhạc bùng lên, nó quay đầu nhìn người xem. Sợi dây xuyên suốt là tiếng "tách": nghe lần đầu ở giây 27, lặp lại ở từng cú bấm khớp, và quay lại ở cuối khi hai nửa logo bấm vào nhau.

## Quy cách

- 1920 × 1080, 30 hình/giây, khoảng 2 phút 7 giây. Mốc giây dưới đây theo bài "Người gác thành phố" (120 BPM). Đổi nhạc thì phải đo lại mốc và căn lại các cú khớp (biến `EP3_MOC` của `docs/vipla/tools/body/plan.py`).
- Kiểu hình như tập 2: bản vẽ xanh, bung ra rồi dừng hình, ráp từng mảnh. Máy quay đứng yên khi ráp, không tự xoay 360°. Chữ tiếng Anh ở cột trái, không đè lên robot.
- Logo chính thức: chữ V 2D ở góc trên suốt tập; logo 3D bấm khớp ở cú nhạc cuối, rồi logo 2D.
- Luôn có dòng "3D SIMULATION · NOT PRINTED YET". Cuối tập ghi nhạc có phần do AI tạo.
- Servo để màu khung, không tô đỏ, không gắn nhãn, không nêu số lượng.

## Cảnh

| Giây | Hình | Chữ trên hình |
|---|---|---|
| 0–6 | Đôi chân trắng, đen, vàng đứng một mình giữa sàn tối, bóng phản chiếu nhẹ dưới sàn. Một dải sáng quét chậm từ mũi chân lên đùi rồi dừng ở mép trên, chỗ chưa có gì. Khung hình chừa sẵn khoảng trống cho nửa người còn thiếu. Máy đứng yên. | PREVIOUSLY · THE LEGS |
| 6–12 | Cùng góc máy. Bản vẽ nét xanh mọc từ hông lên: bụng, ngực, hai tay với hai lưỡi kiếm cong, cuối cùng là đầu. Cả robot nằm trọn trong khung. Giây 11 nét xanh sáng rực, chờ cú nhạc ở giây 12. | EPISODE 03 · THE BODY |
| 12–28 | Giây 12, đúng cú nhạc: nét xanh hoá thành robot hoàn chỉnh, đủ giáp, đủ kiếm, đứng yên hai giây cho người xem ngắm. Giây 14: cả người bung ra, gồm cả đôi chân, rồi đứng hình giữa không trung, vẫn đọc ra dáng người và nằm trọn trong khung. Máy trôi ngang rất chậm. Bốn món lần lượt bắt sáng, mỗi món một phách mạnh: giáp ngực trắng, lưỡi kiếm, nắp vai tròn, tấm kính đen. Servo để màu tối trung tính, không tô đỏ, không gắn nhãn. Giây 27: hai mảnh nhỏ bấm vào nhau, một tiếng 'tách' thật rõ; mảnh của đôi chân khép lại, mảnh nửa trên trôi ra ngoài khung, còn đôi chân đứng chờ. | 500+ PARTS · 0 SCREWS · 0 GLUE |
| 28–38 | Góc máy cố định ở vùng hông. Khung chậu vào giữa khung hình, giáp trước, giáp sau, đai trắng và đai vàng bấm vào theo phách. Rồi ba nhịp, mỗi động tác rơi đúng một phách sau chữ: chân cắm vào hông, vòng khoá xoay một phần tư vòng, đĩa hông bấm vào đậy lại. Giây 36 đến 38 chân bên kia làm y hệt, nhanh hơn, chỉ có tiếng động. Khung đẹp cuối cảnh: từ hông xuống đã đủ giáp, đèn viền chạy quanh đai hông. | HIPS · 270 / 509 PARTS |
| 38–52 | Khung ngực và khung bụng ghép vào nhau, còn trơ khung. Giây 42 cắt sang góc cố định chếch sau lưng: tấm nền đen có múi, các đốt cột sống bấm lên, rồi hai sợi mảnh màu đồng gắn vào hai bên và bắt sáng, hai tấm lưng trắng ốp vào. Giây 47,5 về góc trước: giáp ngực trắng và tấm xương ức ốp vào, mỗi mảng một phách. Giây 50, đúng cú nhạc: cả thân hạ xuống eo, vòng khoá xoay, giáp bụng carbon khép lại che kín chỗ khoá. Một vệt sáng quét ngang ngực. | TORSO · 354 / 509 PARTS |
| 52–68 | Gần bốn giây đầu không lời, nhường cho chủ đề nhạc: tay trái ráp cạnh thân, khung, bàn tay, hai nửa vỏ cẳng tay khép lại, dải giáp đè lên che đường ghép, khúc dưới của lưỡi kiếm cắm vào cẳng tay, vỏ bắp tay. Giây 55,5: nắp vai trắng, một mảnh liền, úp vào vai. Giây 58: tay dang chậm tới 55 độ, khuỷu hơi gập ra trước, nắp vai nhấc lên theo; giữ một nhịp; giây 60,5 tay hạ xuống, nắp khép lại. Giây 62 đèn dồn về cẳng tay. Giây 64, đúng cú nhạc: khúc mũi bấm vào khúc dưới thành một đường cong liền, vệt sáng chạy từ gốc tới mũi kiếm. Giữ khung đẹp tới hết cảnh. | LEFT ARM · SELF-LIFTING SHOULDER CAP, giây 62 đổi thành TWO-PIECE BLADE · 412 / 509 PARTS (hai mảnh vai còn lại khoá ở giây 74) |
| 68–76 | Tay phải ráp rất nhanh, mỗi phách một cụm: khung, bàn tay, vỏ cẳng tay, bắp tay, nắp vai. Giây 72, ngay sau chữ 'hai': lưỡi kiếm thứ hai bấm vào. Giây 74: hai tay cùng cắm vào hai vai và khoá lại trong một cú nhạc. Robot đủ thân, đủ tay, hai lưỡi kiếm đối xứng hai bên, cổ còn trống. | RIGHT ARM · MAKE IT TWO · 474 / 509 PARTS |
| 76–92 | Khung sọ và cổ hiện ra phía trên thân. Giây 80: tấm kính đen đi lên từ dưới, khớp vào mặt; một vệt đèn trượt ngang mặt kính, kính chỉ phản chiếu, không phát sáng. Giây 82: mũ trắng liền khối úp xuống, rồi hai tấm bên, hai đĩa tai và dải vàng trên đỉnh. Giây 85: đầu hạ thẳng xuống cổ và khoá lại, hàm trắng khép vào. Giây 87 mọi thứ khựng lại: chỉ còn một nắp tròn vàng rất nhỏ lơ lửng bên phải hàm. Giây 90, đúng cú nhạc: nó bấm vào, bộ đếm nhảy từ 508 lên 509. Máy lùi ra, robot hoàn chỉnh đứng trọn trong khung. | HEAD · BLACK GLASS FACE · 508 / 509 PARTS, giây 90 đổi thành 509 / 509 PARTS |
| 92–100 | Nhạc mỏng đi. Đèn tắt gần hết, chỉ còn viền sáng vẽ dáng robot đủ người và hai lưỡi kiếm, đầu hơi quay sang một bên. Nó đứng im hoàn toàn. Giây 99,2, ngay sau chữ 'tượng', cái đầu quay về phía người xem; mặt kính đen bắt một vệt sáng đúng lúc nhạc trở lại. | (không chữ) |
| 100–116 | Giây 100: nhạc trở lại to nhất, đèn bật hết, robot luôn đủ từ đầu tới chân, sàn phản chiếu. Mỗi động tác bắt đầu và hãm đúng ô nhịp: eo xoay sang trái rồi sang phải, hai lưỡi kiếm quét theo; hai tay dang rộng, hai nắp vai cùng nhấc; tay trái đưa thẳng ra trước, lưỡi kiếm bắt sáng. Tám giây đầu không lời. Giây 112 chốt dáng áp phích: eo xoay nhẹ, tay trái đưa ra trước và gập khuỷu, tay phải dang thấp, mặt kính nhìn thẳng ống kính. Giữ dáng tới giây 116, máy trôi rất chậm. | IN MOTION, giây 112 đổi thành TUSKER |
| 116–127 | Nền tối. Hai mảnh logo chữ V 3D, một trắng, một vân carbon, trượt vào nhau và bấm khớp ở cú nhạc cuối, khoảng giây 118, cùng đúng tiếng 'tách' đã nghe ở giây 27; đường ghép loé màu đồng. Giây 122 chuyển sang logo 2D trên nền phẳng, dòng chữ tập sau hiện lên, đứng yên đến hết. Một dòng nhỏ ghi nhạc có phần do AI tạo. | VIPLA · NEXT: TEST PRINT (dòng nhỏ: MUSIC PARTLY MADE WITH AI) |

## Lời đọc

Giọng Hải Đăng như hai tập trước. Tệp cho máy đọc: `vo-lines.json`. Cột dài là ước, chưa đo bằng giọng thật; cả tập khoảng 49 giây lời. Ba câu "Cắm", "Xoay", "Khoá" sinh thành ba tệp riêng để đặt đúng phách.

| Mã | Giây | Lời | Dài ước |
|---|---|---|---|
| E3-01 | 0,6 | Lần trước, Tusker mới có đôi chân. Đứng rất oai. Chỉ thiếu… phần còn lại. | 4,7 |
| E3-02 | 7 | Hôm nay, chúng tôi lắp cho nó đủ người. | 2,4 |
| E3-03 | 15 | Cả con robot này: hơn năm trăm mảnh. | 2,1 |
| E3-04 | 19 | Không một con vít. | 0,9 |
| E3-05 | 21 | Không một giọt keo. | 0,9 |
| E3-06 | 24 | Chỉ có chốt, có ngàm… và một tiếng tách. | 2,7 |
| E3-07 | 28,8 | Bắt đầu từ hông. | 0,9 |
| E3-08 | 32 | Cắm. | 0,2 |
| E3-09 | 33,5 | Xoay. | 0,2 |
| E3-10 | 35 | Khoá. | 0,2 |
| E3-11 | 38,8 | Khung vào trước. Rồi mới mặc giáp. | 1,9 |
| E3-12 | 43,2 | Sau lưng cũng có cái để ngắm: hai sợi màu đồng, chạy dọc cột sống. | 4 |
| E3-13 | 50,5 | Ra dáng rồi đấy. | 0,9 |
| E3-14 | 55,8 | Để ý cái vai nhé. | 1,1 |
| E3-15 | 58 | Tay dang ra… nắp vai tự nhấc lên. | 2,1 |
| E3-16 | 62,6 | Còn đây… là kiếm. | 1,2 |
| E3-17 | 68,6 | Một thanh thì lẻ quá. Nên chúng tôi cho nó hẳn hai. | 3 |
| E3-18 | 76,8 | Giờ tới gương mặt. | 0,9 |
| E3-19 | 80,8 | Kính đen, liền một tấm. Nhìn mãi… vẫn không biết nó đang nghĩ gì. | 4,2 |
| E3-20 | 87 | Còn đúng một mảnh. Bé xíu. | 1,7 |
| E3-21 | 93 | Đứng yên thế này… trông cứ như một bức tượng. | 2,6 |
| E3-22 | 97 | Mà chúng tôi… đâu có định làm tượng. | 2,1 |
| E3-23 | 108,2 | Tập trước, chỉ có đôi chân cử động. Giờ thì cả người. | 3,4 |
| E3-24 | 113 | Đây… là Tusker. | 1 |
| E3-25 | 119,2 | Đến cái logo… cũng phải có tiếng tách. | 2,1 |
| E3-26 | 122,8 | Trạm tiếp theo: ra khỏi màn hình. | 1,9 |

## Nguồn

| Ý | Nguồn |
|---|---|
| Hơn năm trăm mảnh; bộ đếm 270, 354, 412, 474, 508, 509 | Cộng cột `copies` theo `module` trong `manifest.json` của `vpii-modular/whole-robot`, không tính ống giá đỡ: chân 198, hông 72, thân 84, tay 120, đầu 35 |
| Không vít, không keo | `docs/R&D/18-upper-body.md`, mục Kết quả |
| Cắm, xoay, khoá | `build-order.json` bước 136 đến 138; `docs/R&D/14-hip-pelvis-module.md` |
| Hai sợi màu đồng ở cột sống; nắp vai tự nhấc; kiếm hai khúc; kính liền một tấm | `docs/R&D/18-upper-body.md` |
| Mảnh cuối là nắp tròn bên phải hàm (`h_jaw_cap_r`), khoảng 6 mm | `build-order.json` bước 283; kích thước đo trên STL |

## Lưu ý khi dựng

- Tư thế ở giây 92 đến 116 (độ: vai trước / vai dang / khuỷu): buông 0/6/0; dang rộng 0/55/8; đưa trước 90/10/0; dáng cuối tay trái 60/20/60, tay phải 0/30/20, eo 12, đầu 14 (nhìn thẳng ống kính ở góc máy 26°). Các dáng nằm ngoài 26 hộp `avoid`; đã kiểm va chạm trên lưới ở 17 thời điểm (58,4–60,9 và 91,5–112 giây, `tools/body/check_pose.py`): không cặp mảnh nào chồng nhau thêm quá 1 mm³ so với lúc đứng yên. Chưa kiểm mọi khung ở giữa.
- Khúc mũi kiếm bấm vào sau nắp vai (giây 64), khác thứ tự trong `build-order.json`: chưa thử đường lắp riêng cho trường hợp này.
- Góc nhìn sau lưng chỉ dùng ở giây 42 đến 47,5.
- Miệng robot (`h_visor`) là kính đen, không phát sáng.
- Đôi chân là mẫu mới, khác tập 2; lời không nhắc số mảnh của chân.
