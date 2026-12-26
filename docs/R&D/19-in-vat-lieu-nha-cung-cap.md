# 19. Máy in, vật liệu và nhà cung cấp (24/12/2026)

Báo cáo trả lời năm câu hỏi: mảnh nào in thường, mảnh nào in resin, servo ra sao, mảnh nào là kim loại, mua ở đâu tại TP. Hồ Chí Minh. Số liệu lấy từ mô hình máy tính. **Chưa in mảnh nào và chưa liên hệ cửa hàng nào.** Giá và tình trạng hàng là những gì trang web hiện ra ngày 24/12/2026.

> **Giá trong báo cáo này là giá sáng 24/12.** Builder đã tìm lại nơi rẻ hơn trong ngày: xem [`print-study/can-mua.csv`](print-study/can-mua.csv), [`cong-cu-hau-ky.csv`](print-study/cong-cu-hau-ky.csv) và [`nha-cung-cap.csv`](print-study/nha-cung-cap.csv).

> **Chiều 24/12 Danny trả lời:** có phòng riêng gắn quạt hút; đồng ý cục nguồn 12 V kín; **không gửi file ra tiệm in ngoài**, tự nghiên cứu và tự in; **servo phải là loại rẻ**, nên STS3032, SC09 và HL-3606-C001 dưới đây không còn là lựa chọn chính. Phương án mới: [`21-servo-gia-re.md`](21-servo-gia-re.md).

> **25/12 Danny đã chốt: máy Elegoo Saturn 4 Ultra 16K và resin Jamghe ABS Art Engineer.** Mọi mảnh phải vừa 211 × 118 × 220 mm. Các chữ "nên chọn", "nên mua" về máy và resin dưới đây là đề xuất ngày 24/12, giữ lại để biết lý do.

## Tóm tắt

1. **Máy in, đã chốt 25/12:** máy in resin **Elegoo Saturn 4 Ultra 16K**, giá 13.500.000 đồng ở Meme 3D. Các máy Bambu Lab đã xem đều in sợi nhựa, không hợp với mảnh nào của robot.
2. **Mảnh nhựa:** cả 214 loại (368 mảnh) nên in resin. Không mảnh nào nên in thường.
3. **Resin, đã chốt 25/12:** Jamghe ABS Art Engineer cho tất cả, giá 280.000 đồng một lít.
4. **Servo:** 12 cái STS3032 phải đặt từ nước ngoài. 10 cái SCS0009 có thể thay bằng SC09, có trên trang của một cửa hàng ở TP. HCM. Servo gập bụng vẫn quá tải.
5. **Kim loại:** 71 loại (122 mảnh). Phần lớn là chốt trơn, cắt từ bốn gói chốt inox giá 516.510 đồng.
6. **Chỗ khó nhất:** 8 chốt bi rất nhỏ. Chưa có xưởng nào được xác nhận là làm được.
7. **Thứ tự:** đo servo thật, in 50 mẫu thử, in một chân, rồi mới in cả robot.
8. **Chỗ đặt máy:** đã có phòng riêng gắn quạt hút.

## Mảnh nào in thường

"In thường" ở đây là in sợi nhựa: máy làm chảy sợi nhựa rồi đắp từng lớp (tên tiếng Anh là FDM). **Không mảnh nào của robot nên in kiểu này.** Lý do:

- Khe giữa các mảnh chỉ 0,02 đến 0,1 mm. Một lớp in sợi nhựa thường dày hơn khe đó.
- Chốt giữ mảnh có gờ chỉ cao 0,08 đến 0,31 mm. Chốt in sợi nhựa dễ gãy giữa hai lớp.
- Giáp trắng bóng sẽ lộ vân lớp, phải trét và chà nhiều.

Ba mảnh `foot_core`, `sole_welt`, `hip_well` lúc đầu được xếp vào nhóm in thường. Lượt kiểm chéo đo lại thấy chúng chỉ cách mảnh bên cạnh 0,10 đến 0,17 mm, nên đã chuyển sang resin.

In sợi nhựa vẫn có ích cho việc khác:

| Dùng để làm gì | Món nào |
|---|---|
| Dùng thật | Đế và trụ trưng bày, đồ gá uốn dây, tay cầm khi sơn, khối giả thay servo khi lắp thử. Các món này chưa thiết kế |
| Chỉ để xem hình và lắp khô | 14 mảnh lớn: `thigh_bone`, `shin_bone`, `foot_base`, `pelvis_frame`, `hip_yoke`, `t_waist_ring`, `t_abdomen_core`, `t_chest_core`, `t_spine_upper`, `a_upper_arm`, `a_arm_lower`, `a_forearm`, `a_hand`, `h_skull` |
| In được nhưng xấu và phải sửa tay | 7 loại: `thigh_carbon_rear`, `thigh_slot`, `knee_cap`, `knee_skirt`, `knee_hub_out`, `ankle_ring_out`, `front_cover` |

Vài món như vậy thì thuê in rẻ hơn mua máy. Giá thuê xem ở phần nhà cung cấp.

## Mảnh nào in resin

In resin là chiếu ánh sáng qua màn hình để làm cứng nhựa lỏng, từng lớp 0,05 mm. Nét mịn hơn in sợi nhựa nhiều.

| Loại | Số loại mảnh | Số mảnh | Thể tích | Mảnh nào |
|---|---|---|---|---|
| Resin dai | 190 | 322 | 597,9 cm3 | Toàn bộ khung chịu lực, ổ giữ servo, mọi mảnh có chốt bấm, móc hoặc vòng khoá, và các mảnh dài, mỏng |
| Resin giống ABS (người bán ghi là ABS-like) | 24 | 46 | 38,2 cm3 | `thigh_gold`, `thigh_carbon_rear`, `thigh_gap`, `hip_well`, `thigh_slot`, `knee_cap`, `knee_skirt`, `knee_disc_out`, `knee_disc_in`, `knee_hub_out`, `knee_hub_in`, `knee_drum_out`, `knee_drum_in`, `knee_barrel`, `knee_link_bar`, `knee_barrel_gap`, `knee_post_frame`, `cup_liner_out`, `cup_liner_inn`, `ankle_ring_out`, `front_cover`, `crotch_strut`, `stand_plug`, `t_sternum_pin` |

Resin dai là loại kéo giãn được nhiều trước khi đứt. Resin giống ABS cứng vừa phải, đủ cho mảnh không bị bẻ cong. Danh sách đủ 296 loại mảnh: [`print-study/phan-loai-manh.md`](print-study/phan-loai-manh.md).

**Nên dùng một loại resin dai cho cả hai nhóm.** Nhóm thứ hai chỉ chiếm 6 % lượng nhựa. Dùng hai loại thì phải rửa khay và chỉnh máy nhiều lần, tiết kiệm không đáng kể.

### Chọn chai resin nào

Các bản tính độ bền trước đây giả định một loại resin dai, chưa dựa trên chai cụ thể. Bảng này so giả định đó với hàng thật:

| Resin | Giãn đến khi đứt | Độ cứng khi uốn (MPa) | Lực kéo đứt (MPa) | Giá đã thấy | Nhận xét |
|---|---|---|---|---|---|
| Mức đã giả định | từ 20 % | 1.800 đến 2.000 | 35 đến 45 | | |
| Jamghe ABS Art Engineer | 35 % | 994 | 31,5 | [280.000 đồng một lít](https://www.meme3d.com/san-pham/nhua-in-3d-resin-abs-jamghe-engineering-like/) | Thử đầu tiên. Đen, trắng, trong còn hàng |
| Phrozen Onyx Impact Plus | 90 % | 977 | 30,6 | [2.850.000 đồng một kg](https://3dthinking.vn/san-pham/nhua-in-3d-resin-phrozen-onyx-impact-plus/) | Thử thứ hai, chỉ mua nếu chốt Jamghe gãy |
| Siraya Blu | 32 % | 1.750 | 50 | chưa có giá trong nước | [Số liệu của hãng](https://siraya.tech/pages/blu-tough-resin-tds-for-regular-blu) gần giả định nhất. Chưa thấy nơi bán ở Việt Nam |
| Jamghe ABS-Like | 5,9 % | | | [350.000 đồng](https://www.meme3d.com/san-pham/nhua-in-3d-abs-like-resin-jamghe/) | Không mua: quá giòn cho chốt bấm |

MPa là đơn vị đo sức chịu của vật liệu. Số càng lớn thì càng cứng hoặc càng bền.

Điều cần lưu ý: **hai loại có số liệu và mua được trong nước chỉ cứng bằng khoảng một nửa mức giả định, sức chịu kéo kém hơn khoảng 10 đến 30 %.** Chốt sẽ dễ bấm hơn, nhưng khung sẽ võng nhiều hơn. Khung ống chân và khung đùi cần được tính lại bằng số của chai resin được chọn. Số chịu va đập mà người bán ghi cho Jamghe cao bất thường, nên chỉ tin sau khi in thử.

### Cần bao nhiêu

- Nhựa của robot: 635,1 cm3. Thêm 30 đến 40 % cho giá đỡ khi in thì cần khoảng 826 đến 889 ml. Tỉ lệ này là ước đoán, chưa tính bản in hỏng.
- Mua trước 2 chai, 1 đen và 1 trắng, để in thử. Dự trù 3 chai cho cả robot.
- Khoảng 56 % lượng nhựa là mảnh màu đen. In bằng resin đen thì không cần sơn.

### Khi in cần nhớ

- 21 loại mảnh có chốt bị uốn từ 3 % trở lên, trong khi giới hạn đặt ra là 4 %. Mức này cao ngay cả với resin dai. Chốt nào phải tháo nhiều lần thì nên uốn dưới khoảng 2,4 %. In mẫu thử cho các chốt này trước.
- Không chà nhám và không sơn lên chốt, lỗ và mặt lắp. Ba đến bốn lớp sơn dày khoảng 0,045 đến 0,08 mm mỗi mặt, dày hơn cả khe lắp.
- Đặt chốt nằm hoặc nghiêng khi in. Chốt in dựng đứng dễ gãy theo lớp.
- Trong thư mục `stl` chỉ có một bên. Mảnh bên kia phải lật gương.

## Servo

Servo là động cơ nhỏ có mạch điều khiển góc. Robot có 22 cái.

| Loại | Số cái | Ở khớp nào | Mua ở đâu |
|---|---|---|---|
| Feetech STS3032 | 12 | Gối 2, hông 4, eo 1, gập bụng 1, vai 4 | Chưa thấy nơi bán trong nước. Hãng bán 27 đô la Mỹ một cái, ít nhất 3 cái, chưa gồm phí gửi và thuế |
| Feetech SCS0009 | 10 | Cổ chân 4, khuỷu 2, cổ tay 2, cổ 2 | Loại SC09 của Waveshare có cùng kích thước. ProE ở TP. HCM ghi 590.000 đồng một cái |

- **Khớp gập bụng quá tải.** Ở tư thế xấu nhất, khớp cần 2,24 kg·cm. Mức chịu lâu dài của servo là 1,5 kg·cm. Loại HL-3606-C001 của cùng hãng có cùng kích thước, nên không phải sửa mảnh in. Theo tính toán nó nóng ít hơn 25 đến 40 %, nhưng mức chịu lâu dài vẫn là 1,5. Vì vậy phần mềm vẫn phải cấm giữ lâu tư thế ngửa người, hai tay ra sau và khuỷu gập ngược.
- **Đĩa kim loại.** Cần 12 đĩa tròn 18 mm để nối STS3032 với khớp. Tài liệu của hãng mâu thuẫn: chỗ thì ghi kèm đĩa kim loại, chỗ thì ghi đĩa nhựa. Phải hỏi người bán bằng văn bản trước khi trả tiền. Đĩa 25 răng bán phổ biến cho servo MG995 không vừa.
- **Cắt tai.** Tai là hai miếng nhô ra để bắt vít. Có **6** cái SCS0009 phải cắt tai: 2 cái ở cổ tay, 4 cái ở cổ chân. Con số 8 ghi ở chỗ khác là sai so với mô hình. Cắt xong thì mất bảo hành, nên chạy thử từng cái trước. Mua dư 3 cái để tập.
- **Răng trục.** Sáu loại mảnh nhựa ôm thẳng vào răng của trục SCS0009. Hình dạng răng trong mô hình là giả định. Phải in thanh thử `spline-test-bar` rồi ướm vào servo thật.
- **Điện áp.** Đặt 6,0 V, không cao hơn. Ở 4,8 V khớp gối gần như không còn dư lực. Servo không tự ngắt sớm khi điện áp cao, nên phải chỉnh và đo mạch hạ áp (mạch đổi 12 V xuống 6 V) trước khi cắm servo.
- **Dây tín hiệu.** Nên dùng hai đường riêng cho hai loại servo, vì chúng đọc số theo thứ tự ngược nhau. Dùng chung một đường vẫn có thể được, nhưng phải thử trên bàn trước.
- **Chỗ đi dây** cho 22 servo chưa có trong mô hình.

## Mảnh kim loại

| Nhóm | Số lượng | Cách có được |
|---|---|---|
| Chốt thép trơn, đường kính 1 đến 4 mm | 95 chốt | Loại 1,5, 2, 3, 4 mm: cắt từ bốn gói chốt inox. Loại 1, 1,2 và 1,6 mm: cắt từ dây thép cứng |
| Đĩa của servo STS3032 | 12 | Mua cùng servo |
| Ổ bi 684ZZ, cỡ 4 x 9 x 4 mm | 8 | Mua sẵn. Nên mua 10 |
| Dây thép lò xo uốn hai đầu | 6 | Tự uốn bằng đồ gá. Mỗi loại 1 cái trái, 1 cái phải, đối xứng gương |
| Thanh truyền nhỏ có hai lỗ | 6 | Thuê cắt. Thanh dày 1,5 mm cắt laser. Thanh dày 2,4 mm cắt bằng dây phóng tia lửa điện, vì cách này làm được lỗ nhỏ chính xác |
| Chốt có đầu bi 3 mm, chân trơn 1,6 mm | 8 | Thuê tiện. Chưa có xưởng xác nhận |
| Chốt hai bậc | 2 | Thuê tiện, sau khi đo đĩa servo thật |
| Ống vuông 10 x 10 x 1 mm của giá đỡ | 1 | Mua cắt lẻ |

Bốn chốt 1,6 mm gộp trong một file được đếm là một mảnh. Vì vậy bảng có 140 món, còn danh sách mảnh ghi 122.

**Chốt 1,6 mm cần thử trước khi mua.** Chốt phải lọt vào lỗ ren có sẵn trên đĩa servo. Lỗ thật có thể rộng 1,57 đến 1,68 mm. Nếu không lọt, cách sửa là khoan lỗ lên 2 mm và dùng chốt 2 mm. Khi đó builder phải sửa các lỗ khớp theo.

**Bốn trục 4 mm ở hông** không dùng loại chốt ép chặt, vì sẽ kẹt trong ổ bi. Gói chốt inox ở Mecsu nhỏ hơn 4 mm một chút nên lọt qua được. Nên đo và chọn cây sát 4,00 mm.

Bốn nhóm mảnh nhựa sau nên đổi sang kim loại, xếp theo lợi ích. Làm sau khi mẫu nhựa đã lắp thử:

1. `ankle_hub_out` và `ankle_hub_in`, 4 cái, đồng thau. Đây là bạc xoay ở cổ chân, thành rất mỏng.
2. `hip_flange`, 2 cái, nhôm. Trái và phải đối xứng gương nên cần hai bản vẽ.
3. `spacer_pitch` và `spacer_roll`, 4 cái, nhôm. Đây là ống tròn, dễ tiện.
4. `t_crunch_flange`, 1 cái, nhôm. Giúp chống chùng, nhưng không chữa được việc servo gập bụng quá tải.

Không cần in 3D kim loại. Danh sách mua đầy đủ: [`print-study/mua-kim-loai-servo.csv`](print-study/mua-kim-loai-servo.csv).

## Máy in nên chọn

Máy in **chưa đặt mua**. Sáng 24/12/2026 Danny cho biết đang xem Bambu Lab và Elegoo (`leg-straight/DECISIONS.md`, mục 28). Ghi chú "máy in đang đặt" ngày 21/12 không còn đúng.

**Giữa hai hãng này, nên chọn Elegoo, đúng dòng Saturn 4 Ultra 16K.** Elegoo bán cả máy in resin lẫn máy in sợi nhựa. Khi hỏi mua cần nói rõ tên Saturn, không phải Centauri.

Điểm ảnh là chấm sáng nhỏ nhất của màn hình trong máy in resin. Càng nhỏ thì nét càng mịn.

| Máy | Kiểu in | Khổ in (mm) | Điểm ảnh | Giá đã thấy | Hợp với robot không |
|---|---|---|---|---|---|
| **[Elegoo Saturn 4 Ultra 16K](https://www.meme3d.com/san-pham/may-in-3d-resin-elegoo-saturn-4-ultra-16k-lcd/)** | resin | 211 x 118 x 220 | 0,014 x 0,019 mm | 13.500.000 đồng, gồm VAT, còn hàng | **Nên mua.** In được mọi mảnh, khay resin được sưởi đến khoảng 30 độ |
| [Anycubic Photon P1](https://www.meme3d.com/san-pham/may-in-3d-resin-anycubic-photon-p1/) | resin | 223 x 126 x 230 | 0,017 x 0,025 mm | 16.345.000 đồng, còn hàng | Được. Sưởi đến 40 độ, hợp resin rất đặc. Nét kém hơn một chút |
| [UniFormation GK3 16K](https://3dcoretech.com.vn/san-pham/may-in-3d-resin-uniformation-gk3-16k/) | resin | 211 x 118 x 240 | 0,014 x 0,019 mm | 17.500.000 đồng, còn hàng | Được. Thay thế nếu Saturn hết hàng |
| [Bambu Lab A1](https://msport.vn/may-in-3d-bambu-lab-a1/) | sợi nhựa | 256 x 256 x 256 | không có | 5.679.000 đồng, giá tham khảo | Không cho robot. Chỉ để làm đế và đồ gá |
| [Elegoo Centauri Carbon](https://www.meme3d.com/san-pham/may-in-3d-fdm-elegoo-centauri-carbon/) | sợi nhựa | 256 x 256 x 256 | không có | 7.500.000 đồng, đang hết hàng | Không cho robot |

Nếu chọn máy khác, hãy so với năm điều kiện sau. Đủ cả thì dùng được:

- Khổ in ít nhất 135 x 90 mm, cao ít nhất 120 mm. Con số này tính với lưỡi dao đã chia đôi.
- Điểm ảnh 0,025 mm hoặc nhỏ hơn.
- Cho tự chỉnh thời gian chiếu sáng khi dùng resin hãng khác.
- Khay resin có sưởi thì tốt hơn, nhất là trong phòng máy lạnh.
- Mua được màng đáy khay thay thế.

Máy nhỏ hơn như Elegoo Mars 5 Ultra in được gần hết, trừ khung ngực `t_chest_core` cỡ 94 x 88 x 88 mm.

Điểm cần biết về Saturn: vài máy đời đầu bị lỏng cụm nghiêng khay, theo một bài đánh giá. Nên chạy thử tại cửa hàng và hỏi rõ bảo hành. Cả robot cần khoảng 24 lần in, tổng 31 đến 62 giờ. Đây là ước tính thô, chưa dùng phần mềm chuẩn bị bản in.

**An toàn:** resin lỏng và hơi của nó có hại cho da và phổi. Không đặt máy trong phòng ngủ hay phòng làm việc đông người. Cần phòng riêng có quạt hút ra ngoài, găng nitrile và kính. Cồn rửa phải để xa lửa.

### Tiền đã thấy giá

| Món | Tiền (đồng) |
|---|---|
| Máy in Saturn 4 Ultra 16K | 13.500.000 |
| Máy rửa và sấy Mercury XS, giá mua kèm máy in | 3.500.000 |
| 3 chai resin Jamghe, 1 lít mỗi chai | 840.000 |
| 5 màng đáy khay | 750.000 |
| **Cộng phần máy in** | **18.590.000** |
| 13 servo SC09 ở ProE, có 3 cái dự phòng | 7.670.000 |
| 13 servo STS3032 theo giá 27 đô la Mỹ, tỉ giá 26.250 đồng, có 2 cái dự phòng | 9.213.750 |
| Chốt, ổ bi, ống vuông | 616.510 |
| Đồ điện đã có giá | 1.656.192 |
| **Cộng tất cả các món đã thấy giá** | **37.746.452** |

Đây chỉ là tổng các món đã thấy giá, **chưa phải tổng chi phí**. Chưa có giá cho: servo HL-3606-C001, đĩa kim loại của servo, dây thép 1,0, 1,2 và 1,6 mm, sáu thanh truyền, tám chốt bi, hai chốt bậc, dây điện và phích cắm, các mảnh đổi sang kim loại. Cũng chưa có phí gửi và thuế nhập servo, sơn, găng tay, cồn, quạt hút và đế trưng bày.

## Nhà cung cấp ở TP. Hồ Chí Minh

"Đã mở" nghĩa là đã mở trang của cửa hàng để đọc và đã kiểm lại một lượt nữa. Không có nghĩa là đã gọi điện. Nên gọi trước khi đi, vì địa chỉ trên trang lẫn tên phường cũ và mới.

### Máy in, resin, sợi nhựa

| Tên | Địa chỉ | Điện thoại | Mua gì ở đó | Giá đã thấy | Ngày xem | Đã mở trang kiểm tra | Lưu ý |
|---|---|---|---|---|---|---|---|
| [Meme 3D](https://www.meme3d.com/san-pham/may-in-3d-resin-elegoo-saturn-4-ultra-16k-lcd/) | 28 Đường số 57 TML, P. Cát Lái; phòng trưng bày thứ hai: 496 Lê Thị Riêng, P. Thới An | 0963 033 309 (Cát Lái); 0866 533 309 (Thới An) | Máy Elegoo Saturn 4 Ultra 16K, máy rửa và sấy, resin Jamghe ABS Art Engineer, màng đáy khay, sợi PETG | Saturn 4 Ultra 16K 13.500.000 đồng, gồm VAT, còn hàng; Mercury XS 4.000.000, hoặc 3.500.000 khi mua kèm máy resin; Jamghe 280.000 một lít; 5 màng 750.000; PETG từ 120.000 một cuộn | 24/12/2026 | đã mở | Mua được gần đủ ở một chỗ. Trang resin: https://www.meme3d.com/san-pham/nhua-in-3d-resin-abs-jamghe-engineering-like/ |
| [3D CoreTech](https://3dcoretech.com.vn/san-pham/may-in-3d-resin-uniformation-gk3-16k/) | 338/7 Bình Trị Đông, P. Bình Trị Đông, Q. Bình Tân (văn phòng) | 0983 553 768 | Máy resin UniFormation GK3 16K, có thể thay cho Saturn | 17.500.000 đồng, trang ghi còn hàng | 24/12/2026 | đã mở | Bản GK3 Pro dùng ánh sáng 385 nm: phải chọn resin hợp |
| [3DThinking](https://3dthinking.vn/san-pham/nhua-in-3d-resin-phrozen-onyx-impact-plus/) | Số 9, Đường D20, Khu Phố 6, P. Phước Long B, Thủ Đức (chi nhánh) | 1900 7451; 0938 245 599 | Resin rất dai Phrozen Onyx Impact Plus, để so với Jamghe | 2.850.000 đồng một kg, còn hàng; Nylon-Green Tough 1.750.000 | 24/12/2026 | đã mở | Hỏi hàng nằm ở TP. HCM hay Hà Nội |
| [NGE 3D Printers Services](https://nge.vn/en/product/nhua-in-3d-esun-hard-tough-resin-cung-dai-nhu-abs-0-5kg-1kg-chai/) | 292 Ung Văn Khiêm, Phường 25, Q. Bình Thạnh | 094 144 0951 | Resin eSUN Hard-Tough | 520.000 đến 1.044.000 đồng cho 0,5 đến 1 kg, chưa VAT | 24/12/2026 | đã mở | Trang không ghi độ giãn đứt: hỏi bảng số liệu |
| [MSPORT](https://msport.vn/may-in-3d-bambu-lab-a1/) | 46E Trần Đình Xu, P. Cầu Ông Lãnh | 0817 068 068 | Máy in sợi nhựa Bambu Lab, chỉ khi cần làm đồ gá và đế | A1 5.679.000 đồng; A1 mini 5.299.000; P2S 15.499.000 | 24/12/2026 | đã mở | Trang ghi giá để tham khảo: hỏi giá thật |

### Dịch vụ in thuê

| Tên | Địa chỉ | Điện thoại | Mua gì ở đó | Giá đã thấy | Ngày xem | Đã mở trang kiểm tra | Lưu ý |
|---|---|---|---|---|---|---|---|
| [In Mô Hình 3D (Madman Studios)](https://inmohinh3d.com/bao-gia/) | D11/13B Quách Điêu, xã Vĩnh Lộc (Bình Chánh), hẹn trước qua Zalo | 0384 544 448 | In tấm thử bằng resin dai; sơn mô hình; in bột nylon | Resin 3.500 đến 5.000 đồng một gam; nylon 12.000 đến 18.000 một gam; sơn 250.000 đến 1.500.000 một mô hình | 24/12/2026 | đã mở | Đã làm robot cao 40 cm hơn 45 mảnh giáp. Mặc định có chà nhám: phải dặn không chà chốt và lỗ |
| [Trutech Manufacturing](https://trutech-mfg.com.vn/bang-gia-dich-vu-in-3d/) | 58/6 Võ Văn Hát, KP Phước Hiệp, P. Long Trường (Thủ Đức) | 0962 918 178 | In tấm thử thứ hai để so; in bột nylon | Resin kỹ thuật 5.500 đến 7.500 đồng một ml; nylon 8.000 đến 12.000 một cm3 | 24/12/2026 | đã mở | Bảng giá gọi loại này là resin chịu nhiệt, không ghi là resin dai: hỏi rõ tên resin và máy |
| [3DMaker](https://www.3dmaker.vn/products/dich-vu-in-3d-resin-sla) | 77A-77B Hiệp Bình, P. Hiệp Bình, Thủ Đức; 40 Đường số 23, P. Bình Phú | 0899 465 868; 0387 798 308 | In vài mảnh lớn để so; sơn theo mã màu | Từ 150.000 đồng một mảnh dưới 5 cm | 24/12/2026 | đã mở | Sai số hãng nêu 0,1 mm, tính tiền theo mảnh: không hợp với 370 mảnh nhỏ |
| [Tiệm 3D](https://tiem3d.com/bang-gia/) | 61 Đường Số 1, KP 2, P. Linh Tây, Thủ Đức, liên hệ trước khi đến | 0384 844 730 | In resin nét cao, sơn | Resin 8K 8.000 đến 12.000 đồng một gam; sơn 100.000 đến 500.000 một món | 24/12/2026 | đã mở | Giá cao nhất trong nhóm; chưa ghi có resin dai |
| [MOHINH3D](https://mohinh3d.org/in-3d-resin/) | Trang chỉ ghi Thủ Đức, không có số nhà | 0376 415 131 | In resin giống ABS loại dai | 4.500 đến 6.500 đồng một gam | 24/12/2026 | đã mở | Số liệu rõ nhất: sai số 0,1 mm, thành mỏng nhất 0,6 mm. Hỏi địa chỉ trước khi trả tiền |
| [CT3D Group](https://in3d.edu.vn/cong-nghe/bang-gia-in-3d-theo-yeu-cau-2026/) | 40 Đường 23, Phường 10, Quận 6; các xưởng khác ở Tam Bình, Linh Trung | 0975 008 728; 0888 799 938 | In bột nylon trên máy HP, chỉ khi resin nứt | Từ 11.200 đồng một gam; đơn nhỏ nhất 2.500.000 | 24/12/2026 | đã mở | Các trang ghi số nhà khác nhau: gọi trước |
| [GN3D Studio](https://gn3dstudio.com/bang-gia-in-3d) | 142 Liên Khu 5-6, P. Bình Tân | 096 999 9973 | In sợi nhựa: đồ gá, mẫu xem hình, lõi đế | PETG 1.000 đồng một gam cộng 8.000 một giờ máy; PLA 900 một gam | 24/12/2026 | đã mở | Không gồm phí giao hàng |
| [Good Gearz](https://goodgearz.com/bang-gia-in-3d/) | 143 Hồng Lạc, P. Bảy Hiền | 0363 516 019 | In sợi nhựa: đồ gá, mẫu xem hình | PLA hoặc PETG 1.200 đến 1.800 đồng một gam; đơn nhỏ nhất 70.000 | 24/12/2026 | đã mở | Nhận in một món |

Trước khi gửi file cho bên ngoài, chủ dự án cần đồng ý. Nên ghi "BẢO MẬT" trên từng file và báo bằng văn bản là không được đăng ảnh. Điều khoản của In Mô Hình 3D cho phép họ dùng ảnh sản phẩm nếu khách không từ chối trước. Khi đặt cũng cần dặn: không keo, không nam châm, không khoét rỗng, không chà chốt và lỗ.

### Servo và điện

| Tên | Địa chỉ | Điện thoại | Mua gì ở đó | Giá đã thấy | Ngày xem | Đã mở trang kiểm tra | Lưu ý |
|---|---|---|---|---|---|---|---|
| [ProE (Điện tử ProE)](https://www.proe.vn/sc09-servo) | Lô C1, Tòa nhà Lý Thường Kiệt, Đường Lý Thường Kiệt, P.7, Q.11 (góc Vĩnh Viễn) | 0938 946 849 | SC09 (thay cho SCS0009), mạch nối servo; hỏi đặt hộ STS3032 và HL-3606 | SC09 590.000 đồng; mạch Bus Servo Adapter (A) 390.000 | 24/12/2026 | đã mở | Trang không cho biết còn hàng hay không: gọi trước |
| [Thế Giới IC](https://www.thegioiic.com/) | 939/1A Kha Vạn Cân, P. Linh Xuân | (028) 2205 6688; 0972 924 961 | Nguồn 12 V, mạch hạ áp, mạch ESP32-S3, tụ, cầu chì | Mạch hạ áp 20 A 98.040 đồng; ESP32-S3 170.772; nguồn 12 V 5 A 94.620; tụ 2.280; cầu chì 1.140 | 24/12/2026 | đã mở | SC09 ở đây 256.500 nhưng đã hết. Tên hàng ghi 8,4 V là sai với hãng: chỉ dùng 6 V |
| [Potech](https://store.potech.vn/san-pham/nguon-meanwell-lrs-150-12-150w-12v-12-5a/) | 350/33/10/9B Quốc Lộ 1, KP 4, P. An Phú Đông | 0947 662 016 | Nguồn Mean Well LRS-150-12 | 394.200 đồng, gồm VAT, chưa phí giao | 24/12/2026 | đã mở | Đầu 220 V để hở: phải đặt trong hộp kín, nhờ thợ điện đấu |
| [Hshop (Điện tử Bảo Anh)](https://hshop.vn/mach-phat-trien-mke-k01-esp32-s3-dev-kit) | 269/20 Lý Thường Kiệt, P. Phú Thọ | 028 6670 4455 | Mạch ESP32-S3, nguồn nhỏ | ESP32-S3 235.000 đồng; nguồn 12 V 3 A 85.000 | 24/12/2026 | đã mở | Không thấy bán servo Feetech |
| [Thế Giới Module](https://thegioimodule.com/mach-giam-ap-buck-dc-dc-20a-300w-co-chinh-dong) | 148 Đại Lộ 3, P. Phước Bình, Thủ Đức | 0778 009 879; 0354 285 833 | Mạch hạ áp 20 A, nguồn thứ hai | 135.000 đồng, còn hàng | 24/12/2026 | đã mở | Không có bảo vệ khi cắm ngược cực |

### Chốt, ổ bi, dây, ống

| Tên | Địa chỉ | Điện thoại | Mua gì ở đó | Giá đã thấy | Ngày xem | Đã mở trang kiểm tra | Lưu ý |
|---|---|---|---|---|---|---|---|
| [Mecsu](https://mecsu.vn/chot-dinh-vi-inox-304-iso2338-d3x25/i/310912) | B28-29/I Đường số 2B, KCN Vĩnh Lộc, P. Bình Hưng Hòa B, Q. Bình Tân | 1800 8137 | Bốn gói chốt inox trơn Ø1,5, Ø2, Ø3, Ø4 | Ø3 x 25 (25 cái) 163.350 đồng; Ø2 x 10 (25 cái) 108.000; Ø4 x 35 (10 cái) 126.360; Ø1,5 x 25 (25 cái) 118.800 | 24/12/2026 | đã mở | Hai gói sau giao sau khoảng 7 ngày. Giao miễn phí từ 1.000.000 đồng |
| [robotstore.vn](https://robotstore.vn/vong-bi-684z-4x9x4) | 24/1A Đường 102, P. Tăng Nhơn Phú A, Thủ Đức | 0901 122 122; 028 3730 9879 | Ổ bi 684 cỡ 4 x 9 x 4 | 7.000 đồng một cái | 24/12/2026 | đã mở | Trang ghi 684Z, có thể chỉ che một mặt: hỏi loại ZZ |
| [PLB Việt Nam, chi nhánh Vĩnh Cường](https://plb.vn/cua-hang-bac-dan-ta-uyen-chi-nhanh-vinh-cuong) | 51-53 Tạ Uyên, P. Chợ Lớn | 0888 200 800 | Hỏi ổ bi 684ZZ; phố Tạ Uyên có nhiều tiệm cơ khí | chưa có giá | 24/12/2026 | đã mở | Trang không ghi có sẵn 684ZZ |
| [Lưới Thép Phan Lương](https://luoithepphanluong.com/day-inox-304-201-hang-cung-dan-hoi-chuan-lo-xo-day-du-size-theo-yeu-cau) | 91 Nguyễn Thi, Phường 13, Quận 5 | 0902 779 395; 0932 779 395 | Dây inox lò xo Ø1,0, Ø1,2, Ø1,6; hỏi bán vài mét | 185.000 đồng một kg, giá cũ, chưa rõ cho cỡ nào | 24/12/2026 | đã mở | Chỉ cần chưa đến 1 mét mỗi cỡ |
| [Kim loại Hồng Kim](https://nikeninox.com/san-pham/day-soi-thep-dan-hoi) | 76/6D/13 Đường Bình Chiểu, P. Bình Chiểu, Thủ Đức | 0987 578 771; 086 234 8918 | Dây thép lò xo 0,1 đến 4 mm, có bán lẻ | chưa có giá | 24/12/2026 | đã mở | Nguồn thứ hai cho dây Ø1,0, Ø1,2, Ø1,6 |
| [Pianocare.vn](https://pianocare.vn/danh-muc/phu-tung-linh-kien-dan-piano/day-dan-piano/) | Block A, Chung cư Hausneo, đường số 11, P. Phú Hữu, Thủ Đức | trang không hiện đủ số | Dây đàn piano Ø1,0 | Từ 165.000 đồng | 24/12/2026 | đã mở | Cỡ 1,2 đã hết |
| [Inox Đạt Phát](https://inoxdatphat.vn/hop-inox-vuong-304-10x10) | 120 Phan Văn Hớn, P. Đông Hưng Thuận | 0905 342 026 (Zalo) | Ống vuông inox 10 x 10 x 1 cho giá đỡ, cắt lẻ | Khoảng 30.000 đồng một mét; cây 6 mét 140.000 | 24/12/2026 | đã mở | Hàng đã cắt không đổi trả |
| [Dụng Cụ Sáng Tạo](https://www.dungcusangtao.com/mui-khoan-hss-6542.html) | 134 Lương Ngọc Quyến, P5, Gò Vấp | 0961 556 545 | Mũi khoan nhỏ; thân mũi khoan Ø1,6 có thể cắt làm chốt để thử | Mũi 1,6: 50.000 đồng 10 cái | 24/12/2026 | đã mở | Trang ghi độ cứng khá thấp: chưa chắc đủ cứng cho chốt chịu lực |

### Cắt, tiện, phay kim loại

| Tên | Địa chỉ | Điện thoại | Mua gì ở đó | Giá đã thấy | Ngày xem | Đã mở trang kiểm tra | Lưu ý |
|---|---|---|---|---|---|---|---|
| [OTP](https://otp.com.vn/cat-cnc-laser-kim-loai/) | 74/2 ấp 4, xã Bà Điểm | 0706 304 316; 0985 112 185 | Cắt laser sáu thanh truyền, nhận số ít | chưa có giá | 24/12/2026 | đã mở | Sai số trang nêu 0,1 mm. Chỉ cắt viền, lỗ nhỏ khoan sau |
| [Trương Gia Thiện](https://trangtriduongpho.com.vn/dich-vu-cat-laser-thep-tam-tai-hcm/) | 11/2 Đ. Liên Khu 5-6, Khu phố 9, Bình Tân | 0905 551 633 | Cắt laser thép tấm, nhận vài cái | Thép 1 mm 3.600 đồng một mét cắt; 2 mm 3.800 | 24/12/2026 | đã mở | Bản đồ trên trang lại chỉ Đà Nẵng: gọi hỏi địa chỉ trước |
| [An Thạnh Phú](https://anthanhphu.com/cat-day-edm/) | Đường NE3, khu phố 5, P. Chánh Phú Hòa (Bình Dương cũ) | 0334 499 359 | Cắt dây tia lửa điện cho bốn thanh truyền nhỏ, làm luôn lỗ | chưa có giá | 24/12/2026 | đã mở | Nhận một cái, sai số trang nêu 0,005 mm, lỗ nhỏ nhất 0,5 mm; tiện chỉ từ Ø6 trở lên |
| [Khuôn mẫu Nhân Lộc Phát](https://khuonmaulocphat.com/San-pham/dich-vu-gia-cong-cat-day-edm-chinh-xac-nhan-loc-phat-ad147.html) | 84/1/37 Tây Lân, P. Bình Tân | 0911 114 512; 0902 517 458 | Cắt dây tia lửa điện, gần hơn | chưa có giá | 24/12/2026 | đã mở | Sai số trang nêu 0,01 mm |
| [Lâm Phát](https://lamphat.vn/gia-cong-phay-cnc-tien-cnc-tphcm/) | 14 Võ Hữu Lợi, Ấp 6, xã Lê Minh Xuân | 0932 638 632; 0939 051 094 | Hỏi tiện chốt bi, bạc đồng, ống cách; phay mặt bích nhôm | Tiện 50.000 đến 200.000 đồng một chi tiết; phay 100.000 đến 500.000, giá hướng dẫn | 24/12/2026 | đã mở | Chưa ghi đường kính nhỏ nhất: hỏi có tiện được Ø1,6 không |
| [Cơ khí Gia An Phú](https://cokhitphcm.vn/dich-vu-tien-phay-cnc-tphcm-gia-cong-chinh-xac-gia-re/) | Đường Văn Tiến Dũng, xã Hưng Long, không có số nhà | 0937 200 476 | Hỏi tiện, nhận một cái | chưa có giá | 24/12/2026 | đã mở | Sai số trang nêu 0,03 mm, hơi lớn cho chốt bi |

### Sơn và decal

| Tên | Địa chỉ | Điện thoại | Mua gì ở đó | Giá đã thấy | Ngày xem | Đã mở trang kiểm tra | Lưu ý |
|---|---|---|---|---|---|---|---|
| [BoHobbyStore](https://bohobbystore.com/) | Chung cư Lavita Charm, Đường số 01, P. Thủ Đức, không có số căn | 0889 367 005 | Sơn lót, sơn trắng, bóng, sơn màu kim loại và vàng | Mr. Surfacer 1500 85.000 đồng; Shork trắng 59.500, bóng 63.750; Jumpwind kim loại 59.500 | 24/12/2026 | đã mở | Giá đã giảm 15 %, đến 2/1. Gọi trước khi đến |
| [GundamGDC](https://gundamchat.com/) | Hẻm 17 Tam Bình, Thủ Đức, không có số nhà | 0342 952 312; 0981 313 335 | Sơn lót trắng B511, bóng B522 | 220.000 đồng; 230.000 đồng, trang ghi còn hàng | 24/12/2026 | đã mở | Hỏi hàng ở TP. HCM hay Hà Nội |
| [LIB Gunpla](https://www.lib-gunpla.vn/collections/100202-top-coat-son-phu) | 275 Phan Đình Phùng, P.15, Phú Nhuận | 0767 302 186 | Lớp phủ gốc nước Premium Top Coat | 200.000 đồng | 24/12/2026 | đã mở | Bộ súng phun và sơn lót đang hết |
| [MIKE Sơn Mô Hình](https://mikesonmohinh.com/) | Lê Văn Duyệt, P. Gia Định, không có số nhà | 0977 859 697; 0938 218 171 | Sơn pha sẵn Raditz, dung dịch pha sơn | Sơn 121.900 đồng; dung dịch 261.000 | 24/12/2026 | đã mở | Súng phun và máy nén đang hết |
| [Tem Nước](https://temnuoc.com/in-decal-nuoc-hcm/) | 20 Võ Văn Vân, Vĩnh Lộc B, Bình Chánh | 0974 749 665 | In decal nước từ một tờ A4 | chưa có giá | 24/12/2026 | đã mở | Hỏi mực trắng và vàng |
| [Decal Nước](https://decalnuoc.com/) | 60 Hà Huy Giáp, Thạnh Lộc, Quận 12 | 0936 101 883 | In decal nước, mực kim loại | chưa có giá | 24/12/2026 | đã mở | Có làm cho mô hình Gundam |
| [In Phi Vân](https://inphivan.com/in-decal-truot-nuoc-tai-ho-chi-minh-theo-yeu-cau-cam-ket-mau-sac-sac-net/) | 1340 Lê Đức Thọ, P. An Hội Đông | 0909 586 014; 0828 659 639 | In decal nước mực vàng, bạc | chưa có giá | 24/12/2026 | đã mở | Xin tờ mẫu thử trên mảnh đã sơn |

### Đế trưng bày

| Tên | Địa chỉ | Điện thoại | Mua gì ở đó | Giá đã thấy | Ngày xem | Đã mở trang kiểm tra | Lưu ý |
|---|---|---|---|---|---|---|---|
| [Xưởng cắt khắc laser Hy Huy](https://catkhaclaser.com/cat-laser-mica-tphcm/) | 302 Lê Trọng Tấn, Tây Thạnh, Tân Phú | 096 295 7895 | Cắt đế mica hoặc gỗ, nhận một cái | Mica 5 mm 12.000 đến 18.000 đồng một mét cắt; 8 mm 18.000 đến 25.000; chưa gồm vật liệu | 24/12/2026 | đã mở | Hỏi đầu tiên khi làm đế |
| [Khởi Mộc](https://khoimoc.com/gia-cong-mica/) | 54B Bình Phú, P. Tam Bình | 0964 825 252 | Đế và hộp mica trong | Hộp mica 120.000 đến 800.000 đồng tuỳ cỡ, chưa VAT | 24/12/2026 | đã mở | Hộp ghép bằng keo |
| [CNC Yên Thành](https://cncyenthanh.com/cat-cnc-go) | G8/29 Trần Văn Giàu, xã Bình Lợi (Bình Chánh) | 08 6669 1668 | Đế gỗ phay | chưa có giá | 24/12/2026 | đã mở | Nhận số ít |

### Ngoài TP. Hồ Chí Minh
Chỉ dùng cho món trong thành phố chưa thấy.


| Tên | Địa chỉ | Điện thoại | Mua gì ở đó | Giá đã thấy | Ngày xem | Đã mở trang kiểm tra | Lưu ý |
|---|---|---|---|---|---|---|---|
| [Feetech (hãng làm servo, Thâm Quyến)](https://www.made-in-china.com/showroom/fitec88/product-detailVjZxBEdAnpWD/China-Feetech-Sts3032-Micro-Size-4-5-Kg-High-Precision-Coreless-All-Metal-Robot-Servo-Serial-Bus-Servo.html) | 2 Floor, No. 60, Puxia Road, Henggang Town, Longgang, Thâm Quyến, Trung Quốc | nhắn qua trang | STS3032; hỏi luôn HL-3606-C001, SCS0009, đĩa kim loại | STS3032 27 đô la Mỹ, mua ít nhất 3 cái | 24/12/2026 | đã mở | Ghi rõ mã ST-3032-C001. Chưa thấy phí gửi về Việt Nam |
| [Waveshare (Trung Quốc)](https://www.waveshare.com/sc09-servo.htm) | không ghi | nhắn qua trang | SC09, mạch nối servo | SC09 8,99 đô la Mỹ; từ 4 cái 8,31 | 24/12/2026 | đã mở | Chưa thấy phí gửi về Việt Nam |
| [MLAB](https://mlab.com.vn/serial-bus-servo-driver-board-integrates-servo-power-supply-and-control-circuit-applicable-for-stsc-series-serial-bus-servos-mlab-com-vn) | Số 30F9, Ngõ 104 Lê Thanh Nghị, P. Bạch Mai, Hà Nội | 024 3623 1170; 0984 058 846 | Mạch Bus Servo Adapter (A) | 190.000 đồng, chưa VAT | 24/12/2026 | đã mở | Hàng đặt trước, không có sẵn |
| [S-zero Spectral Hobby](https://spectral-hobby.com/decal-dan-mo-hinh-van-carbon-pattern-tamiya-detail-up-water-sticker) | 88 Trần Quý Cáp, Đống Đa, Hà Nội | 0876 732 479 | Decal vân carbon Tamiya | 220.000 đồng một tờ | 24/12/2026 | đã mở | Chỉ còn mã 12682; ba mã kia đã hết |

Các nơi đã xem nhưng không đưa vào bảng: Điện tử Khải Định (ở Đà Nẵng), Thép Vạn Phước (giá khó tin, hai số nhà khác nhau), K-Tech Global (trang cũ, không có giá), C3 Gundam (sơn và súng phun đều hết), Kim Khánh Tools và Kim khí Đức Tín (không có cỡ hoặc giá cần tìm), Caka (thông số mạch tự mâu thuẫn), 3D Smart Solutions (resin chỉ hợp máy Formlabs), Điện Tử Tuyết Nga (đĩa servo không vừa).

**Không mở được:** Shopee, Lazada và Alibaba. Nên tự tìm trên đó các từ `STS3032`, `ST-3032-C001`, `HL-3606`.

## Việc nên làm theo thứ tự

1. **Chốt máy in** và chỗ đặt máy. Nếu chưa đặt thì gọi Meme 3D hỏi hàng, bảo hành và giá trọn bộ với máy rửa và sấy.
2. **Mua hàng mẫu để đo:** 2 SC09, 3 STS3032, 1 HL-3606-C001, 1 mạch nối servo, bốn gói chốt, 10 ổ bi. Khi hỏi STS3032 thì hỏi luôn đĩa kim loại.
3. **Đo servo thật:** răng trục, tai, lỗ trên đĩa, chỗ ra dây. Chạy thử từng cái ở 6,0 V. Chưa cắt tai vội.
4. **Chỉnh máy in** bằng bảng thử thời gian chiếu sáng cho từng chai resin.
5. **In 50 mẫu thử** trong [`lower-body/out/test-pieces`](lower-body/out/test-pieces), theo thứ tự:
   1. `spline-test-bar`: răng có vừa trục SCS0009 không.
   2. `hip-lock`: vòng khoá hông có xoay, kêu tách và giữ chặt không.
   3. `stud` và `peg`: chốt bấm có vào được và không gãy không. Thử sau 1, 10 và 50 lần tháo lắp.
   4. `buttock-tongue`, `waist-key`, `stand-tongue`, `rear-plate-arm`, `roll-cover-arm`, `hook-carrier`, `ring-tongue`: lưỡi lò xo và móc.
   5. `ball-cup`, `press-peg`, `slide-rod-lug`, `rear-plate-peg`: thành mỏng, và độ chặt sau vài ngày.
6. **Chọn resin, sửa kích thước lỗ và chốt** theo kết quả đo. Chỉ in phần lớn hơn khi mẫu đã đạt.
7. **Đặt thanh truyền, chốt bi, chốt bậc.** Nên hỏi giá sớm, vì Tết vào đầu tháng 2/2027.
8. **In một chân:** 76 mảnh nhựa, 132,5 cm3, 20 loại mảnh kim loại và 3 servo. Lắp, cho chạy, sửa.
9. **Mua phần servo còn lại,** in hông, thân, tay, đầu. Danny đã bỏ mốc giống concept 90 % cho bản nháp (24/12/2026), nên mốc này không còn chặn việc in. Vẫn cần Danny cho phép trước khi in.
10. **Đổi bốn nhóm mảnh nhựa sang kim loại,** làm đế, sơn và dán decal.

~~Nếu muốn có kết quả trước khi máy về, có thể thuê xưởng ngoài in bộ mẫu thử.~~ Danny không cho gửi file ra ngoài (24/12): chờ máy về rồi tự in.

### Các điểm từng cần sửa trước khi in

Đã sửa trong bản trưa 24/12, trừ những dòng ghi "còn lại":

- Khe quá hẹp bên trong 16 loại mảnh: đã bịt hoặc mở rộng. Còn vài khe nhỏ, mỗi khe hẹp hơn 0,1 mm và rộng dưới 3 mm2; lớn nhất ở `sole_outsole` (2,7 mm2). Danh sách: `print-study/scripts/khe-hep.txt`.
- `hip_yoke`: ổ bi nay rộng 9,03 cho ổ bi 9,00. `roll_link`, `pitch_link`: lỗ nay là 1,65 và 2,05.
- Chốt gối nay dài 25, chốt đế giày nay dài 6, nên cắt được từ gói mua sẵn.
- Lưỡi dao đã chia thành `a_blade_low` và `a_blade_tip`, có đầu hở để resin chảy ra. Phải rửa kỹ bên trong.
- Còn lại: `knee_drum_out` có chỗ mỏng khoảng 0,24 mm. File `a_hand` có vài mẩu lưới rời rất nhỏ.
- Còn lại, chỉ để dễ mua hơn: thanh trượt 24,8 và chốt 7,6 chưa tròn cỡ; thanh truyền vẫn dày 2,4; thanh trang trí cẳng tay vẫn 1,6.
- Chỗ đi dây và chỗ cho phích cắm servo.

## Chưa rõ, cần hỏi

**Cần chủ dự án trả lời**

1. ~~Máy in đã đặt chưa?~~ Đã trả lời 24/12/2026: chưa đặt.
2. ~~Máy sẽ đặt ở đâu?~~ Có phòng riêng gắn được quạt hút ra ngoài (24/12/2026).
3. ~~Có cho phép gửi file mẫu thử ra xưởng ngoài không?~~ Không (24/12/2026).
4. ~~Có đồng ý thử HL-3606-C001 cho khớp gập bụng không?~~ Không, tìm loại rẻ (24/12/2026): xem [`21-servo-gia-re.md`](21-servo-gia-re.md).

**Cần hỏi người bán**

1. Meme 3D: bảo hành máy Saturn, giá màn hình thay thế, giá trọn bộ.
2. ProE: SC09 còn hàng không, có đặt hộ STS3032 và HL-3606 không, giá bao nhiêu.
3. Người bán STS3032: trong hộp có đĩa kim loại 18 mm không, có giấy xuất xứ để giảm thuế không, phí gửi bao nhiêu.
4. Lâm Phát và Gia An Phú: có tiện được chốt đầu bi 3 mm, chân 1,6 mm không.
5. Xưởng cắt laser và cắt dây: tiền tối thiểu cho một đơn nhỏ.

**Chưa ai biết cho đến khi in thử**

- Chốt uốn 3 đến 4 % có bền không, và lực giữ còn lại sau nhiều ngày.
- Khung có đủ cứng với resin mua được không. Khung ống chân và khung đùi gần tới giới hạn khi servo hông bị kẹt, nên phần mềm phải giới hạn lực.
- Servo gập bụng nóng bao nhiêu khi giữ tư thế nặng.
- Lượng resin thật, số lần in thật và thời gian thật.

**Đã phân loại lại trưa 24/12/2026** sau khi thay nắp vai, cột sống, lưỡi dao và sửa 70 loại mảnh cho dễ in. Các khe hẹp dưới 0,15 mm bên trong mảnh trước đây rộng tới 172 mm2 một mảnh, nay chỗ lớn nhất khoảng 3 mm2. Người kiểm chỉ xem kỹ hình của 46 loại mảnh nhựa của bản sáng 24/12. Các loại còn lại chỉ kiểm bằng số.

## File kèm theo

- [`print-study/phan-loai-manh.csv`](print-study/phan-loai-manh.csv): 296 loại mảnh, 510 mảnh, có lý do và lưu ý từng loại. File dùng dấu chấm cho số lẻ.
- [`print-study/phan-loai-manh.md`](print-study/phan-loai-manh.md): cùng nội dung, chia theo nhóm, dễ đọc.
- [`print-study/mua-kim-loai-servo.csv`](print-study/mua-kim-loai-servo.csv): danh sách mua kim loại, servo và đồ điện.
- [`print-study/scripts/`](print-study/scripts/): các đoạn mã đã tạo ra những bảng trên. Chạy lại theo thứ tự `parts.py`, `measure.py`, `fit.py`, `classify.py`, `slit.py` (lưu kết quả vào `khe-hep.txt`), `sua_phan_loai.py`, `mua_sam.py`.
