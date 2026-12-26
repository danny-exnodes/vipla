# Rửa và sấy resin: vì sao bàn chân còn dính, làm gì cho bàn kế tiếp

Bản nhanh ngày 26/12/2026, 12 giờ, viết cho bàn đen ra máy chiều nay. Nghiên cứu đầy đủ đang chạy, sẽ sửa lại các số bên dưới nếu có chứng cứ tốt hơn. **Chưa thử trên vật thật của mình.**

> **Đã sửa hai lần trong ngày.** 12:40: thời gian sấy từ 10 thành 30 phút mỗi mặt. 12:55, sau khi builder đọc lại nguồn: con số 30 phút là **suy đoán yếu**, nên thêm phép thử ở mục 4b; ví dụ "100 W, 20 đến 30 phút" nằm ở bảng 2022 và nói về đồ trang sức. Nhãn chai Danny chụp đúng là JAMG HE Art-Engineering 10K, nên bỏ khả năng sai loại nhựa.

> **14:40, Danny trả lời:** đã in bàn `Resin calibration`, miếng phơi **3,0 và 3,2 giây cứng và chắc hơn hẳn**; cồn đang dùng là **cồn y tế 90 độ**. Vì vậy nguyên nhân nghi nhất đổi thành **phơi lúc in thiếu** (2,6 giây). Đọc mục 2b trước.

## 1. Để nguyên khay in vào máy rửa: không

- **Máy đang có là Elegoo Mercury XS Bundle** (hai máy rời: một rửa, một sấy). Nhận ra từ khung hình: đế trắng, một núm xoay tròn có màn số, hai cột đèn, bàn xoay trong, cạnh đó là máy rửa cùng kiểu; trùng hình của hãng. Mercury Plus V3.0 là máy khác: một máy hai việc, bấm bằng nút cảm ứng.
- Mercury XS: có khay in thì chỉ nhận tối đa 180 × 121 × 153 mm; vùng in của Saturn 4 Ultra 16K đã dài 211 mm, khay còn to hơn. Trang bán ghi rõ: dòng Saturn 4 phải tháo mảnh khỏi khay rồi mới rửa.
- Khay của máy in có cụm lò xo tự cân bằng ở trong. Nhựa lỏng theo cồn chui vào thì không rửa ra được (nguồn cộng đồng, chưa thấy hãng viết).

Khay in chỉ lau bằng khăn thấm cồn.

## 2. Vì sao còn dính và xước

| Khả năng | Chứng cứ | Mức nghi |
|---|---|---|
| Lớp mặt không chín vì sấy trong không khí | Ôxy cản lớp mặt đông lại, để lại một lớp dính (kiến thức chung về nhựa sấy đèn). Hãng Jamghe gợi ý sấy **ngâm trong nước**, nhưng lý do hãng ghi là chống cong vênh, không nhắc ôxy | cao |
| Còn màng nhựa lỏng do rửa chưa sạch | Hãng dặn hai hộp cồn trên 95 %, hộp sau phải sạch. Cồn đã bẩn thì khô đi vẫn để lại nhựa. Sấy thêm không chữa được | cao |
| Cồn loãng: đang dùng 90 độ | Elegoo và Jamghe đòi từ 95 %. Formlabs ghi 90 % trở lên là được, nhưng là cồn IPA và nhựa của họ. Vậy 90 độ là sát mức thấp nhất, góp phần chứ khó là lỗi chính | vừa |
| **Phơi lúc in thiếu** | Đang dùng 2,6 giây, số của nơi bán cho đúng máy. **Miếng thử của Danny ở 3,0 và 3,2 giây cứng hơn hẳn.** Hãng ghi 2,5 đến 3,5 giây trên một máy khác. Nhựa đen chắn sáng nên lúc sấy khó bù được phần ruột | **cao nhất** |
| Nhựa vốn dẻo | Mô đun uốn 979 đến 994 MPa. Giải thích được "bóp thấy mềm", **không** giải thích được "dính" | có, nhưng không phải lý do duy nhất |
| Đèn yếu, sấy chưa đủ lâu | Bảng 2026 của đúng loại nhựa này: 30 đến 60 giây mỗi mặt, ngâm nước, với hộp 200 mW/cm². Độ mạnh của máy XS (36 W): `?`; nếu khoảng 5 mW/cm² (ước) thì phải cỡ 40 phút mỗi mặt mới bằng. Bàn chân mới sấy 30 phút | vừa |

## 2b. Thời gian phơi: đổi 2,6 thành 3,0 giây cho nhựa đen (tạm, chờ đo cỡ)

- Tám miếng nằm chung một lần in, chung chai nhựa. Nếu rửa và sấy như nhau thì chỉ khác thời gian phơi, nên đây là chứng cứ mạnh nhất đang có. Danny đánh giá bằng tay, chưa có số đo.
- Liqcreate thử một nhựa dai màu đen khác: từ mức phơi đúng trở lên, phơi thêm gần như không làm mảnh cứng hơn; phơi gấp đôi thì mảnh kém đều. Suy ra: đã thấy cứng hơn **hẳn** thì 2,6 giây nằm dưới mức đúng.
- 3,0 và 3,2 là **hai mức lâu nhất** của bàn thử (3,2 xuống 1,8). Bàn thử chưa cho biết phơi tới đâu là quá tay.
- Chọn 3,0 trước 3,2: phơi lâu hơn làm chốt to ra, lỗ nhỏ lại, mà khe lắp của mẫu chỉ 0,05 mm mỗi phía. Thêm 0,4 giây mỗi lớp là thêm khoảng 12 phút cho bàn 1736 lớp.

**Đo cỡ trước khi chốt**, trên hai miếng 3,0 và 3,2:

1. Cắm lưỡi của miếng 3,0 vào rãnh của miếng 3,2 (cả hai vẽ rộng đúng 10,00 mm). Vào được bằng tay, hơi chặt: đạt. Phải ép mạnh hoặc không vào: quá tay.
2. Soi đèn qua hàng bốn khe: khe thứ hai (0,2 mm) còn thấy sáng là đạt.
3. Có thước cặp thì đo lưỡi và rãnh, lấy lưỡi trừ rãnh. Gần 0 là đúng; trên khoảng 0,1 mm là quá tay (0,1 là khe lắp tổng của mẫu).

Cả hai miếng còn lỏng thì mức đúng có thể trên 3,2: in lại bàn thử từ 2,6 đến 4,0 giây.

**Còn phải loại trừ một khả năng (15:40, sau lượt kiểm lại nguồn):** chưa biết tám miếng thử đã chiếu UV trước khi bóp hay chưa. Nếu chưa, chúng chỉ cho biết độ cứng lúc vừa ra máy. Thử không tốn gì: sau khi đo cỡ xong, lấy miếng 2,6 và miếng 3,0 giây, ngâm chung một cốc nước sạch, sấy thêm 30 phút mỗi mặt.

- Miếng 2,6 cứng lên bằng miếng 3,0: lỗi chính là **sấy chưa đủ**.
- Miếng 2,6 vẫn mềm hơn: lỗi chính là **phơi thiếu**, đổi hẳn sang 3,0 giây.

Đo cỡ trước, sấy thêm sau, vì sấy làm mảnh co lại một chút.

**Bàn den-1 đang in ở 2,6 giây:** để in cho xong, không đổi giữa chừng. Dùng để thử lắp và thử cách rửa. Đừng lấy nó để đánh giá độ bền hay độ giữ của chốt.

**Cồn:** chiều nay chỉ có cồn 90 độ thì vẫn dùng được, chia hai hộp, **hộp sau phải là cồn mới**, phơi khô kỹ hơn. Lần mua tới lấy IPA 99 % hoặc ethanol 96 %, nhãn ghi rõ thành phần. Tránh cồn công nghiệp không ghi thành phần, vì có thể chứa methanol.

**Cồn làm móng 96 độ (Danny có sẵn):** đạt mức trên 95 % của hãng, dùng cho hộp sau, cồn 90 độ dùng cho hộp đầu. Chỉ dùng khi nhãn ghi ethanol hoặc isopropyl, không có acetone, tinh dầu, hương, chất dưỡng, methanol. Thử nhanh: nhỏ vài giọt lên kính, bay hết không để lại vệt là đạt (không phát hiện được methanol hay acetone, phải đọc nhãn). Chưa xem nhãn chai: `?`.

## 3. Quy trình cho bàn đen ra chiều nay

Đeo găng, kính, mở quạt hút. Không có lửa, không bật mỏ hàn gần hộp cồn.

1. Chụp ảnh khay in trước khi tách, để còn nhận ra mảnh. Tách mảnh khỏi khay, **giữ nguyên giá đỡ**. Đếm đủ 27 mảnh.
2. **Rửa thô, 1 phút:** hộp nhựa riêng, cồn cũ, lắc nhẹ. Hai mặt mảnh rỗng đều phải ngập.
3. **Rửa máy, 2 phút:** xếp mảnh vào giỏ của máy, cồn **mới** (từ 95 %; chưa có thì cồn 90 độ mới), ngập quá mảnh cao nhất. Mảnh cao nhất khoảng 87 mm kể cả giá đỡ, nên cần khoảng 3 đến 3,5 lít (ước tính). Chia hai mẻ nếu mảnh chồng lên nhau.
4. Bơm cồn sạch qua các lỗ chốt, chải nhẹ hốc sâu. **Tổng thời gian trong cồn không quá 5 phút.**
5. Tráng nước sạch vài giây, thổi khô bằng gió mát.
6. Để trước quạt ít nhất 30 phút, tới khi hết mùi cồn và hết vệt ướt trong lỗ.
7. Sờ bằng tay đeo găng. **Còn dính thì rửa lại bằng cồn sạch, chưa sấy.**
8. **Sấy ngâm trong nước:** thả mảnh vào hộp nhựa hoặc cốc thuỷ tinh trong suốt, nước ngập mảnh, đặt lên bàn xoay. **Thử mẩu trước (mục 4b) để chọn thời gian.** Chưa thử thì tạm dùng 30 phút, để máy nguội, lật mặt, thêm 30 phút. Không để máy chạy liền quá 40 phút.
9. Thổi khô cả trong lẫn ngoài. Cắt giá đỡ. Đợi khô hẳn rồi mới lắp.

## 4. Thử tìm nguyên nhân bằng mẩu bỏ đi

Không còn bắt buộc sau tin 14:40; chỉ làm nếu bàn phơi 3,0 giây vẫn dính.

Lấy bốn mẩu cùng loại từ giá đỡ hoặc chân đế của bàn chân trái, vì chúng cùng lần in, cùng thời gian phơi.

| Mẩu | Làm gì |
|---|---|
| 1 | để nguyên, làm mốc |
| 2 | sấy thêm 20 phút trong nước, không rửa |
| 3 | rửa cồn sạch 1 phút có chải, tráng nước, phơi 30 phút, sấy trong không khí 20 phút |
| 4 | như mẩu 3, nhưng sấy ngâm trong nước |

- Chỉ mẩu 3 và 4 hết dính: lỗi ở **rửa**.
- Chỉ mẩu 2 và 4 hết dính: lỗi ở **sấy trong không khí**.
- Cả bốn mẩu móng tay vẫn làm lún: nghi **phơi lúc in thiếu** hoặc **chai nhựa**.
- Cắt đôi một mẩu dày: ruột mềm hơn vỏ thì chắc thêm là phơi thiếu.

## 4b. Tìm thời gian sấy cho đúng máy của mình

Làm một lần, khoảng 40 phút, bằng mẩu giá đỡ của chính bàn vừa in, đã rửa và khô.

1. Cắt bốn mẩu bằng nhau, thả cả bốn vào cốc nước trong, đặt lên bàn xoay, bật đèn.
2. Cứ 10 phút vớt ra một mẩu, đánh dấu 10, 20, 30, 40.
3. Thổi khô, để nguội 10 phút, rồi bấm móng tay và bẻ nhẹ từng mẩu.
4. Từ mẩu nào trở đi không cứng thêm nữa thì lấy thời gian của mẩu đó **cho mỗi mặt**. Mẩu 40 vẫn cứng hơn mẩu 30 thì thử lại với 60 và 80, có nghỉ giữa chừng.

Muốn biết ngâm nước có ích thật không thì để thêm một mẩu khô cạnh cốc, cùng thời gian, rồi so.

## 5. Cứu bàn chân đã in

Tháo rời, rửa cồn sạch 1 phút có chải, tráng nước, phơi 30 phút, sấy ngâm nước 30 phút mỗi mặt. Mặt đã chiếu đèn khó rửa sạch hơn mặt mới in, nên có thể chỉ đỡ dính chứ không hết. Thử trên một mảnh trước.

## Nguồn

- Phơi lâu hơn có làm nhựa cứng hơn không (Liqcreate, nhựa dai màu đen của họ, máy khác): https://www.liqcreate.com/supportarticles/resin-properties-change-longer-exposure-time/
- Nồng độ cồn, IPA 90 % trở lên cho phần lớn nhựa của Formlabs: https://formlabs.com/support/Isopropyl-Alcohol-IPA/
- Cồn sát trùng, cồn công nghiệp có thể chứa methanol: https://nhandan.vn/canh-bao-con-cong-nghiep-doc-hai-co-ban-tai-cac-quay-thuoc-post688659.html
- Elegoo Mercury 3.0 Plus, sách hướng dẫn: cồn từ 95 %; không làm khô trước khi sấy thì có thể dính hoặc nứt. https://gzhls.at/blob/ldb/4/a/b/0/f05ee815c83ebbfee582e9b86083b6a33347.pdf
- Mercury XS, thông số và lời dặn cho dòng Saturn 4: https://www.hydrotech3dchennai.com/product-page/elegoo-mercury-xs-bundle-washing-and-curing-station
- Mercury XS, đèn sấy 36 W: https://www.meme3d.com/san-pham/may-rua-va-say-elegoo-mercury-xs-bundle/ ; máy cùng cỡ Mercury X, 30 đến 60 phút cho nhựa dai màu đen (Liqcreate đo với nhựa của họ): https://www.liqcreate.com/supportarticles/post-curing-3d-print-liqcreate-resin/
- Mercury XS, không chạy quá 40 phút: https://3dstisk.com/en/product/elegoo-mercury-xs-washing-and-curing-station-wash-cure-bundle
- Jamghe, bảng kỹ thuật 2022, các bước rửa và sấy (hãng gọi là "ABS like, engineering like"): https://filament2print.com/en/index.php?controller=attachment&id_attachment=2071
- Jamghe, bảng kỹ thuật 2026 có tên Art-Engineering, trang 6 là hình vẽ các bước (xịt cồn trên 95 % và lau khi còn trên khay, gỡ mảnh, ngâm cồn sạch 1 đến 2 phút trong máy siêu âm hoặc 2 đến 3 phút, thổi khô, sấy trong nước): https://cdn.shopify.com/s/files/1/0728/9120/3877/files/Engineering_Resin_TDS_20260423pdf.pdf
- Khay Saturn 4 Ultra 16K không được nhúng (cộng đồng): https://printer-hub.ru/en/posts/elegoo-saturn-4-ultra-16k-known-issues
- Bản in bị dính, sấy thêm không chữa được (cộng đồng): https://hackaday.com/2020/06/04/3d-printering-sticky-resin-prints-and-how-to-fix-them
- Ôxy làm lớp mặt dính, che ôxy thì cứng hơn (nghiên cứu trên nhựa nha khoa, không phải nhựa của mình): https://pmc.ncbi.nlm.nih.gov/articles/PMC12342113/ , https://pmc.ncbi.nlm.nih.gov/articles/PMC11750327/
- Sấy ngâm nước so với sấy trong không khí, trên nhựa in làm hàm giả: độ cứng uốn 2672 so với 2197 MPa, sức bền không khác: https://pubmed.ncbi.nlm.nih.gov/38184445/ . Bài PMC12342113 nhắc một nghiên cứu khác cho kết quả ngược: sấy khô 25 phút bền hơn. Vậy với nhựa của mình phải tự thử.
- Tổng thời gian trong cồn không quá 5 phút (Siraya, cho một loại nhựa dai khác): https://siraya.tech/pages/blu-user-guide

**Nhiệt độ nhựa lỏng khi in, hai bảng của hãng nói khác nhau:** bảng 2022 ghi 25 đến 30 °C, bảng 2026 ghi 40 đến 50 °C là tốt nhất. Máy có bộ sưởi khay; trước mắt để 30 °C vì hãng máy, nơi bán và bảng cũ cùng nói mức đó. Bảng 2022 còn dặn lắc chai rồi để yên 30 phút cho tan bọt.

**Số tự chọn, không có nguồn cho đúng nhựa và máy của mình:** 1 phút rửa thô, 2 phút rửa máy, 30 phút sấy mỗi mặt (suy đoán, chứng cứ yếu), lượng cồn 3 đến 3,5 lít.
