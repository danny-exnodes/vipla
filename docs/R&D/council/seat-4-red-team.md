> Báo cáo nguyên văn của một ghế hội đồng (2026-12-21), trích bằng mã từ bản ghi phiên. Là ý kiến tư vấn, chưa được Danny duyệt. Kết luận chung: ../03-council-review.md

# Báo cáo ghế Red Team: đề xuất giáp ba lớp cho VPII Tusker

**Phán quyết: chấp nhận có sửa đổi.** Ba lớp chỉ nên là một thí nghiệm trên một chi, sau khi có số đo thật; chưa nên là kiến trúc. Độ tin cậy khoảng 70 %.

Phạm vi tôi đã đọc: bản tổng hợp R&D, ba file NOTES, hai spec, báo cáo 12-20, `modules_fit.md`, `verify.json`, các file accuracy, decisions và checkpoint, cùng bốn ảnh. Bốn báo cáo thô trong `sources/` tôi chỉ quét phần caveat; file plan 12-19 và `fidelity-90.md` chưa đọc kỹ. Tôi không ghi hay sửa file nào.

## Số liệu trong đề bài đã cũ

- **Độ chính xác hiện tại là 83,2 %, không phải 86,0 %.** `accuracy_final_noblade.json` (12-21 11:26) ghi 83,2 %. Con số 86,0 % là vòng 6, có tính 9 mảnh dán keo.
- **Trạng thái mới nhất là không keo, verify 8/8 đạt**, nhưng đã bỏ hai mảnh `uarm_*_py` (theo checkpoint 12-21).
- **Chuỗi dựng không còn "một lệnh, lặp lại được".** `pin_fix.py` và `blade_fix.py` sửa thẳng file sau `make_shell`; chạy lại `make_shell` phải chạy lại cả hai.

## 1. Chất lượng bằng chứng

**Bằng chứng**
- LAYER-NOTES tự kết luận giả thuyết ba lớp "chỉ được hỗ trợ một phần". Lớp 1 (khung hợp kim) được xác nhận.
- Không ảnh Motor Nuclear nào cho thấy giáp trượt, và không chi nào được thấy ở cả 0° lẫn gập.
- Phần lớn ảnh Motor Nuclear là khung video 480×270. Tôi xem ảnh Lu Bu 03: thấy tấm mang váy với viền gắn lên, không đọc được chốt hay rãnh.
- JiHu-II ngược thứ tự: lớp chi tiết ở dưới, lớp trơn ở ngoài và mở ra.
- Ngực Ao Bing và Lu Bu: lớp nhựa đầu tiên là ốp có điêu khắc, không phải tấm trơn.
- "Hơn 30 điểm giáp bung" và "liên động toàn thân" là lời nhà bán lẻ. toy-people chỉ đọc qua đoạn trích (403). Không mở được bằng sáng chế nào của hãng Trung Quốc.
- Bản tổng hợp sai một chỗ đã được sửa (nắp JP5025033B1 ở **sau** gối), nhưng mục gợi ý của nó vẫn xếp cơ cấu đó là "thử trước" cho gối. Gợi ý đó dựa trên cách đọc sai.

**Kết luận sẽ sụp nếu bỏ nguồn yếu**
- "Motor Nuclear có lớp giáp trượt."
- "Chi tiết gắn lên lớp trơn" như một quy tắc toàn thân; nó chỉ đứng ở váy, vai và vỏ chi lớn.
- Mọi kích thước chốt và độ giữ của chi tiết nhỏ.
- Toàn bộ công thức cơ cấu trong bản tổng hợp, do chính tài liệu ghi là suy diễn.

**Nhận định**
- Danny nhiều khả năng đang mô tả một trong hai thứ: tấm mang trên giáp treo (có ảnh), hoặc giáp ống kiểu Moshow trượt tách khi nâng chân (có ảnh, nhưng là hãng khác và là hàng lắp sẵn).
- Bằng chứng quyết định: Danny quay 30 giây một chi của kit đang có, ở 0° và gập hết, rồi tháo từng lớp và chụp mặt trong kèm thước. Việc này thay được toàn bộ phần nghiên cứu web về câu hỏi này.

## 2. Vật lý và hình học

**Bằng chứng**
- **Bề dày:** lề 2,0 mm hiện đã dùng hết 1,7 mm (thành 1,4 + khe 0,3). Chỉ 18/24 khớp còn lề 3,5 mm. Khuỷu, cổ tay và cổ chân pitch vừa 92–94 %.
- **Chốt:** chốt resin cần sâu 3,0 mm và da 0,6 mm. Thành 1,4 mm không chứa nổi ổ chốt cho lớp 3 nếu không có bệ lồi vào trong.
- **Khối lượng:** giáp chân đã 54–58 g, vượt ngân sách 45 g của VPI. Khớp `crunch` có hệ số an toàn 0,93 khi **chưa** có giáp. Chưa có bảng tải cho VPII.
- **Ngoài phạm vi hiện tại:** dây, pin, mạch chưa được chừa chỗ.
- **Độ rơ:** chuỗi bánh răng cổ chân ước rơ khoảng 4°, chưa đo.

**Nhận định**
- Ba lớp tối thiểu cần khoảng 0,8 + 0,3 + 0,8 + 0,3 = 2,2 mm, và đó là trước khi tính bệ chốt. Tại mô-đun servo thì không vừa. Giữa các mô-đun thì vừa, vì thanh khung chỉ Ø10.
- Nếu ép ba lớp toàn thân, hoặc khung lùi vào và phá kết quả 24/24, hoặc giáp phồng ra và tụt điểm.
- Ma sát trượt Tough–Tough là 0,77, có giật cục. Giáp trượt bị servo kéo sẽ thành tải ký sinh. Kẹt là servo hãm, nóng trong vỏ kín.
- Va chạm khi bước đi sẽ làm rơi chi tiết giữ bằng ma sát. Đồ chơi tạo dáng bằng tay không gặp tải này.

## 3. Phạm vi và trình tự

- **Thiết kế ba lớp lúc này là quá sớm.** Mọi dung sai (0,15, 0,2, 0,3 mm) và kích thước horn đều là giả định. Máy in và resin vẫn là `?`. Lớp trượt nhạy với dung sai hơn vỏ cố định.
- **Thước đo đang sai mục tiêu.** Mốc 90 % so với khối Hunyuan trơn kiểu cơ bắp; báo cáo 12-20 tự nhận khối này mất gần hết chi tiết cơ khí. Ảnh render tôi xem là thân trơn, vai lộ khung, không có đường phân tấm. Ba lớp là yêu cầu về vẻ ngoài phân tấm và tách màu, thứ thước này không đo. Chi tiết nổi còn có thể làm tụt điểm.
- **Giáp trượt vừa làm đã làm tụt điểm**, từ 86,0 xuống 83,2, dù đổi lại được không keo.
- **Mốc 90 % đang chặn chính việc gỡ rủi ro**: in mẫu thử. Cần tách "mẫu thử kỹ thuật" khỏi "bản in sản phẩm".
- **Chi phí lặp:** mỗi vòng 70 phút, đỉnh RAM khoảng 80 GB, thêm hai bản vá tay. Ba lớp nhân số mảnh lên nhiều lần.

## 4. Mâu thuẫn nội bộ

| Xung đột | Bên nên nhường |
|---|---|
| Lớp 2 "trượt" (tịnh tiến) của Danny và spec 12-20 (vành tròn xoay lồng nhau, mảnh nửa góc) | Spec 12-20 giữ cho gối và khuỷu, vì đã chạy 0 va chạm. Ý của Danny áp cho đoạn thân chi, sau khi có video. |
| Không keo và chi tiết nhỏ giữ bằng chốt ma sát (viền Zhao Yun "dễ bay") | Kiểu gắn nhường: chi tiết nhỏ phải bị nhốt giữa hai lớp hoặc gộp vào mảnh bên cạnh. Chưa nới luật keo. |
| "Giáp chỉ sinh bằng mã" và lớp chi tiết | Quyết định mã nhường một phần. Khối concept không chứa chi tiết để sinh. Chính quyết định 12-18 đã ghi "người dựng dáng, mã kiểm". |
| Mốc 90 % và lớp chi tiết | Mốc nhường: đổi đích so, hoặc thêm duyệt bằng mắt. |
| Mục tiêu nền tảng (lỗ lục giác trên khung) và lớp 3 gắn trên lớp 2 | Chưa bên nào nhường. Đây là điểm mạnh thật của ý Danny: lớp 2 là tấm mang chuẩn theo khung, lớp 3 đổi theo mẫu giáp. Nhưng nó là chuẩn giao diện thứ hai, phải quyết có chủ đích. |
| Spec 12-20 dẫn USPTO 10434664 (vỏ lamellar cho khớp robot) làm nguồn | Chưa ai tra tình trạng bằng này. Cần tra trước khi dùng tiếp. |

## 5. Phơi nhiễm sở hữu trí tuệ (việc cần kiểm, không phải kết luận)

- **Google ghi còn hiệu lực, nên tránh làm giống:** CN112675554A (ngón khung đẩy tấm), CN111790164A (miếng lấp khe gối), JP4641326B2 (Konami, tới 2029), JP7479556B1, JP7614285B1, JP6059786B1, JP7069288B1.
- **Google ghi đã hết:** JP5025033B1, JP6285394B2, US5989658A, JP3136840U. Cần kiểm khả năng khôi phục và các bằng cùng họ.
- **Nền an toàn hơn:** khớp giáp tấm trung cổ (poleyn, couter, lá chồng).
- **Chưa tra:** hồ sơ tại Việt Nam và tại thị trường bán; bằng của Motor Nuclear, Moshow, CangDao; kiểu dáng công nghiệp; danh sách bằng trích dẫn chưa mở.
- **Cần chuyên gia** tra tự do khai thác trước khi bán.

## 6. Kiểu hỏng dễ bị xem nhẹ

- **Cong vênh:** tấm phẳng mỏng in resin bị cong; nguồn chỉ có một ca tấm 3 mm ra phẳng khi in gần thẳng đứng.
- **Cộng dồn dung sai:** ba lớp là bốn mặt ghép. Chính Bandai phải chỉnh khe trên khuôn qua nhiều lần thử; resin không có bước đó.
- **Sửa chữa:** servo chết dưới ba lớp phải tháo cả ba. Chốt và lẫy resin nứt sau vài lần tháo.
- **Lắp ráp và thất lạc:** kit tham chiếu có 700–960 chi tiết; chi tiết 1–4 cm dễ mất.
- **Tách màu:** mỗi màu một bàn in riêng, nên số bàn tăng theo số màu.

## Đề xuất

**(a) Bản tối thiểu, dưới một tuần, một chi (ống chân phải cộng gối hiện có)**
1. Vỏ ống chân hiện tại làm lớp mang, giữ thành 1,4 mm, gắn khung bằng chốt lục giác như cũ.
2. Thêm 3–4 mô-đun chi tiết khác màu, bị nhốt bằng lẫy hoặc mép, không dùng ma sát thuần.
3. Thêm một tấm trượt bị động ở sau gối, đẩy bằng tiếp xúc, tự nhả khi bị cản.
4. Mô-đun chi tiết dựng tay trong Blender. Không đụng `make_shell`, không chạy vòng 70 phút.
5. In cùng bàn: phiếu thử dung sai và hốc servo với servo thật.

Điều kiện: phải có máy in và resin đã chốt. Chưa có thì mốc một tuần không thực tế.

**(b) Tiêu chí dừng (ngưỡng là đề xuất của tôi, chưa có nguồn)**
- Dòng servo gối có giáp cao hơn 20 % so với khung trần cùng quỹ đạo, hoặc có điểm kẹt trong 200 chu kỳ.
- Bất kỳ mô-đun nào rơi sau 200 chu kỳ gập cộng thử gõ và thả 5 cm.
- Tấm phẳng vênh quá 0,3 mm trên 50 mm sau khi chiếu UV.
- Lớp thứ ba làm mặt ngoài phồng quá 0,5 mm so với hiện tại, hoặc buộc dời mô-đun khung.
- Thêm quá 15 % khối lượng chi, hoặc tháo tới servo mất quá 5 phút hay gãy chốt.
- Danny nhìn mẫu và không thấy đúng thứ mình muốn.

**(c) Thứ tự việc**
1. Danny quay video kit thật. Song song: chốt máy in và resin, mua và đo servo, horn.
2. In phiếu dung sai, hốc servo, một chuỗi bánh răng.
3. In một chân khung trần, đo dòng và độ rơ.
4. Làm mẫu (a).
5. Quyết kiến trúc và định nghĩa lại mốc 90 %.
6. Sau đó mới sửa `make_shell`. Việc đầu tiên là gộp `pin_fix` và `blade_fix` vào chuỗi và song song hoá.

**(d) Ba câu Danny phải trả lời trước khi dựng gì**
1. Trên kit của anh, lớp 2 **chuyển động thế nào** (tịnh tiến, xoay hay mở bản lề), ở **vùng nào**, và **cái gì đẩy nó**? Xin kèm video.
2. Mục tiêu của ba lớp là gì: **che khe khi cử động**, **vẻ ngoài tách màu nhiều tầng**, hay **nền tảng đổi giáp**? Mỗi mục tiêu dẫn tới một thiết kế khác.
3. Anh có đồng ý **in mẫu thử kỹ thuật trước mốc 90 %**, và thay đích so (khối Hunyuan trơn) bằng thứ anh thật sự muốn thấy không?