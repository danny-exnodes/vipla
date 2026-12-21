> Báo cáo nguyên văn của một ghế hội đồng (2026-12-21), trích bằng mã từ bản ghi phiên. Là ý kiến tư vấn, chưa được Danny duyệt. Kết luận chung: ../03-council-review.md

# Báo cáo ghế CƠ CẤU / ĐỘNG HỌC: đề xuất ba lớp cho VPII Tusker

**Kết luận: CHẤP NHẬN CÓ SỬA ĐỔI.** Giữ khung xương và ý "lớp mang + mô-đun chi tiết tách màu". Bỏ ý "lớp 2 trượt" như một lớp toàn thân: nó chỉ có nghĩa ở sau gối và váy hông, còn lại lớp 2 là lớp mang cố định có đầu mút tròn xoay quanh trục khớp.

Phạm vi đã đọc: toàn bộ tài liệu được giao; ảnh `frame_sheet.png`, `knee_side.png`, `views_sheet.png`, và ba hình bằng sáng chế (JP5025033B1 hình 8, CN111790164A hình 15, WO2014054340A1 hình 2). Chưa mở `modules_sheet.png`, hình JP4641326B2 và JP7203005B2 (dựa vào FIGURE-NOTES), và mã `kin_check.py`. Không đọc Serena, không ghi gì.

Ký hiệu: **[BC]** = bằng chứng trong file dự án, **[NĐ]** = nhận định của tôi.

## 0. Ba dữ kiện chi phối mọi thứ

- **Ngân sách bề dày không đủ cho ba lớp chồng.** Lề 2,0 mm bằng đúng một vỏ (thành 1,4 + khe 0,3) [BC `modules_fit.md`]. Hai vỏ lồng nhau cần 2 × 1,7 = 3,4 mm, chỉ vừa ở chỗ có lề 3,5 mm. Ở lề 3,5 mm: gối vừa 100 %, nhưng khuỷu chỉ 93,9 %, cổ chân gập 92–94 %, cổ tay 93–94 % [BC]. Vậy lớp 3 phải **khảm vào hốc của lớp 2** hoặc nhô ra ≤ 1 mm (ngưỡng tính khớp là 2 mm), không chồng thành lớp thứ ba [NĐ].
- **Độ chính xác đo ở tư thế nghỉ, 8 hướng** [BC báo cáo §6]. Phần mất 4–6 điểm là khe **lúc đứng yên**, do khoét theo vùng quét. Cơ cấu cần "đóng kín khi nghỉ, tránh ra khi gập", không cần định vị chính xác giữa hành trình [NĐ].
- **Bảng khớp khác đề bài.** Theo `joints.json`, hông chỉ có 2 bậc (roll + pitch, không yaw); vai có 2 bậc servo + 1 ổ xoay tay bị động [BC]. Tôi đánh giá theo file.

## 1. "Lớp 2" là gì ở từng khớp

| Khớp | Lớp 2 nên là | Lý do |
|---|---|---|
| **Gối** (dùng −90…0, servo ở đùi, 5 bánh răng) | Mặt trước: **ống tròn xoay đồng trục** lồng nhau + chụp gối. Mặt sau: **tấm bản lề** trên đùi, kín khi duỗi, ống chân đẩy vào khi gập | `joint_armor.json` đã có R0 20,5–27,7 mm, `bilateral: false`, tức mặt sau chưa giải; ảnh nhìn sau còn lộ khung sau gối [BC]. Mọi bằng gối đã xem đều xử lý **mặt sau** (FIGURE-NOTES sửa lại) [BC]. Tấm đẩy bằng tiếp xúc không khoá được servo [NĐ] |
| **Khuỷu** (−90…+70, servo ở cẳng tay) | Ống đồng trục hai phía, không chụp | `bilateral: true`, R0 = 19,1 mm [BC]. Con trượt cẳng tay của MG Ver.3.0 bị kẹt, hành trình ngắn [BC] |
| **Vai** | **Giáp vai cố định trên khâu yoke**: mặt trong tròn xoay quanh trục sh_roll, bắp tay quay bên trong; khe ngực–yoke che bằng vành đồng trục quanh trục sh_pitch. Không trượt | Không có bằng nào về giáp vai tự nâng; SNAA đặt giáp vai độc lập với tay; "mũ bị nhốt" trong JP6059786B1 [BC]. Giải luôn 4 mảnh vai chưa có chốt [NĐ] |
| **Hông** | Đầu trên giáp đùi tròn xoay quanh trục hip_pitch, chui dưới lớp mang của chậu; mặt trước là **tấm váy bản lề có chốt nhốt**, đùi đẩy ra | Váy liên động không tăng tầm; váy bật ra là lỗi lặp lại; nguyên tắc "trượt vào – xoay – nhốt" [BC]. Tấm treo trên khớp cầu + thanh giằng (WO2014054340A1) chỉ là dự phòng, vì cầu resin nứt [BC] |
| **Cổ chân** | **Vòng che cố định trên khâu ankle** (giữa hai trục), mặt trên tròn xoay quanh trục gập; váy ống chân phủ lên. Trượt là vô ích | Servo yếu nhất, chuỗi 6 bánh răng; `pose_range` của ankle_roll = [0, 0], tức không tư thế nào dùng [BC]. Chỉ nên khoét theo tầm thật dùng [NĐ] |
| **Eo / ngực** | Eo xoay: hai vành tròn xoay quanh trục Z. Gập ngực (−25…30): 2–3 lá chồng tròn xoay quanh trục crunch. Cố định | Kit thật có chỗ gập "trông rỗng" (RG Nu) [BC]. Giải 2 mảnh bụng chưa có chốt [NĐ] |
| **Cổ** | Vành cổ tròn xoay quanh Z + đáy đầu dạng cầu úp lên. Cố định | Tầm nhỏ [BC] |
| **Cổ tay** | Vành tròn xoay quanh trục cổ tay. Trượt là vô ích | Khớp xoay dọc trục: mặt tròn xoay tự kín [NĐ] |

Ngoài tấm sau gối và váy hông, không khớp nào cần chi tiết chuyển động thêm. Không ảnh Motor Nuclear nào cho thấy lớp trơn trượt; JiHu-II còn đảo thứ tự hai lớp [BC LAYER-NOTES].

## 2. Quan hệ với "giáp đồng trục + mảnh nửa góc"

**Bổ sung cho nhau, với một điểm xung đột.**

- **Trùng:** "lớp 2 trơn, phẳng" chính là ống tròn xoay của spec 12-20. Mặt tròn xoay vốn trơn, nên chi tiết phải nằm ở lớp 3.
- **Xung đột:** "trượt" kiểu tịnh tiến trên ray cần cam hoặc chốt-rãnh, tức thêm tải và nguy cơ kẹt. Đồng trục là trượt quay, không cần dẫn động.
- **Lỗ hổng của spec 12-20:** "một chốt chạy trong rãnh của cả khâu cha và khâu con" không xác định được nửa góc. Cơ cấu phân giác đúng cần 5 chốt (§2.5 của nguồn 04) [BC]. `joints.json` đã mô hình hoá chụp gối với `ratio 0.5` như thể chính xác [BC].

Sơ đồ thống nhất đề nghị:

- **L1:** khung.
- **L2:** lớp mang, một mảnh mỗi khâu; trong dải khớp là mặt tròn xoay lồng nhau, kiêm vai trò "giáp đồng trục".
- **L2′:** chi tiết khớp (chụp gối, tấm sau gối, váy hông).
- **L3:** mô-đun chi tiết khảm vào hốc L2, tách màu; **cấm nằm trong dải khớp**.

Chụp gối nên đổi sang kiểu **đĩa hành trình chết** của CN111790164A: đĩa tự do trên trục, một vấu chạy trong hốc cung ở đùi và ở ống chân, mỗi cung dài θmax/2. Hình 15 tôi xem khớp với mô tả này [BC]; bằng còn hiệu lực, cần ý kiến pháp lý [BC]. Vị trí chụp là một **khoảng**, không phải một điểm, nên phải kiểm cả hai biên.

Phương án B nếu cần đúng nửa góc [NĐ, chưa kiểm chỗ trong bản lề 14 mm]: bánh z16 gắn đồng trục trên bánh áp chót của chuỗi, ăn với z32 trên chụp. Khoảng tâm 0,5 × (16+32)/2 = 12 mm, trùng khoảng tâm hiện có; tỉ số 0,5, đúng chiều quay.

## 3. Tải servo và cách hỏng

Mô-men servo **không có trong file dự án** ("servo đủ khoẻ" là giả định [BC]). Số tôi dùng lấy từ trí nhớ, phải xác nhận: STS3032 ≈ 4,5 kg·cm (0,44 N·m), SCS0009 ≈ 2,3 kg·cm (0,23 N·m) ở 6 V.

| Cơ cấu | Khoá được servo? | Ước lượng |
|---|---|---|
| Ống đồng trục | Không, chỉ ma sát | Lực tì 1 N, µ tĩnh 0,77 (resin cứng, khô [BC]), R = 27,7 mm → 0,021 N·m ≈ 5 % STS3032. Khuỷu R = 19,1 mm → 0,015 N·m ≈ 6 % SCS0009. Lớp cong vênh tì 5 N thì thành 25–30 %: **phải có khe, cấm tì** |
| Đĩa hành trình chết, tấm bản lề, váy | Không: bị cản thì thôi không bị đẩy | An toàn khi hỏng. Tấm cần lực hồi; trọng lực không đủ ở đùi khi chân nâng |
| Cam đẩy con trượt (JP5025033B1) | Có, nếu con trượt kẹt trên ray | F = τ/r: tại r = 10 mm là 44 N (gối) hoặc 23 N (khuỷu) lên tai resin 1,4 mm |
| Chốt-rãnh, tay quay – con trượt, bánh răng z16/z32 | **Có**, truyền cứng | Chốt resin Ø1 chịu cắt ≈ 20 N (giả định 25 MPa) → gãy trước khi servo dừng. Cần chốt kim loại và mắt xích yếu chủ ý |
| Cầu + thanh giằng | Không, bật cầu | Cầu resin nứt, lỏng dần [BC] |

Hai điểm thêm:

- **Độ rơ.** Chuỗi bánh răng ước 0,5°/bánh [BC, chưa đo]: gối ≈ 2,5°, tức ≈ 1,2 mm cung tại R = 27,7 mm. Mặt đồng trục **miễn nhiễm** với sai số này; cơ cấu định thời bằng cam thì không [NĐ].
- **Dự trữ mô-men gối.** Robot ước ~1,2 kg (khung ~310 g + giáp 356 g [BC] + 22 servo ~440 g + pin, giả định). Khuỵu 90° trên một chân, tay đòn ~50 mm → ~0,5 N·m, vượt 0,44 N·m. Nếu ước lượng đúng thì gối đã hết dự trữ, mọi ma sát giáp thêm phải gần 0 [NĐ].

## 4. Khung phải đổi gì (vẫn sinh bằng mã)

1. **Lề cục bộ ≥ 3,5 mm trong dải khớp** (|trục| ≤ hw, bán kính ≤ R0 + 5): thêm ràng buộc vào `place_modules.py`. Khuỷu, cổ chân, cổ tay hiện chưa đạt [BC].
2. **Moay-ơ trục khớp:** trục kim loại Ø2–3 xuyên suốt, thò mỗi bên ≥ 3 mm làm ổ cho chụp; gờ trụ đồng trục mang hốc cung θmax/2 ở cả hai khâu.
3. **Điểm bắt loại "vòng khớp":** cột lục giác hướng tâm trên đường tròn quanh trục, cho mép ống đồng trục và tai bản lề của tấm sau gối, váy hông.
4. **Giao diện L2–L3 chuẩn, không tốn bề dày:** chốt lục giác của mô-đun L3 **xuyên lỗ thông trên L2 rồi cắm vào cột khung**, một chốt kẹp cả hai lớp, cộng ≥ 1 ngạnh móc qua khe L2. Tấm váy Lu Bu có dải viền xuyên khe tấm mang [BC]; chốt xuyên là đề xuất của tôi [NĐ]. Dưới mỗi mô-đun L3 phải có ≥ 1 cột.
5. **Hạ giá chữ U vai** (đang nhô ~1,6 cm³ mỗi bên [BC]) và sinh cột theo từng mảnh cho 9 mảnh chưa có chốt.
6. Không thêm ray, không thêm vấu cam.

## 5. Kiểm tự động cần thêm

1. **Chồng bề dày:** tại mọi điểm lấy mẫu trong dải khớp, (R concept − R bao khung) ≥ n lớp × 1,7 mm; in bản đồ lề nhỏ nhất.
2. **Sai lệch do tròn xoay hoá:** tỉ lệ diện tích dải khớp lệch concept > 2 mm, tính **trước** khi dựng vỏ.
3. **Chi tiết theo khoảng:** chạy va chạm ở cả hai biên φ = max(0, θ − θmax/2) và φ = min(θmax/2, θ), thay cho `ratio 0.5`.
4. **Chịu độ rơ:** nhiễu mỗi khớp `remote` ± n_gears × 0,5°, yêu cầu 0 va chạm và khe nhỏ nhất ≥ 0,2 mm (đo khoảng cách, không chỉ giao nhau).
5. **Khung lộ theo tư thế:** tỉ lệ điểm ảnh khung trong dải khớp, 8 hướng, ở nghỉ **và** ở các tư thế biên.
6. **Chồng góc:** hai lớp lồng nhau chồng ≥ 10° tại mọi θ trong `pose_range` ± 10°.
7. **Không bị kẹp:** mỗi chi tiết thụ động phải có khoảng vị trí hợp lệ khác rỗng ở mọi tư thế.
8. **Lực hồi:** với tấm hồi bằng trọng lực, mô-men trọng lực quanh bản lề phải theo chiều đóng ở mọi tư thế; không thì bắt buộc lò xo kim loại hoặc nam châm.
9. **Mô-men ký sinh:** tổng ma sát + cam mỗi khớp ≤ 10 % mô-men servo; góc áp lực ≤ 30°.
10. **Trình tự lắp:** mỗi mảnh có hướng rút thẳng không va, theo thứ tự L1 → L2 → L2′ → L3; L3 nằm ngoài dải khớp.

Cần thống nhất số tư thế: báo cáo ghi giáp kiểm qua 134, spec ghi 290 [BC].

## 6. Năm khuyến nghị, xếp theo giá trị / công sức

1. Chạy kiểm 1 và 2 trên dữ liệu hiện có: biết ngay khớp nào làm đồng trục được.
2. Định nghĩa lại lớp 2 là lớp mang cố định + đầu mút đồng trục; lớp 3 khảm, chốt xuyên; cấm L3 trong dải khớp.
3. Thêm tấm bản lề sau gối và đổi chụp gối sang hành trình chết: đây là phần lớn của 4–6 điểm đang mất.
4. Giáp vai trên yoke + hạ giá chữ U: bỏ keo 4 mảnh, thêm ước 1–2 điểm [BC báo cáo §9].
5. Thêm kiểm 3, 4, 7 vào `kin_check` trước khi sinh thêm bất kỳ chi tiết động nào.

## 7. Ba thí nghiệm rẻ nhất

1. **Mô phỏng:** bản đồ chồng bề dày + sai lệch tròn xoay cho 8 loại khớp. Không cần in.
2. **Mô phỏng:** gối với chụp ở hai biên và độ rơ ±2,5°, đếm va chạm và khung lộ ở 0°, 45°, 90°.
3. **Vật thật, một mẫu gối** (hai mẩu khâu, chuỗi 5 bánh răng, ống đồng trục, chụp, tấm sau): đo độ rơ và đọc tải servo qua bus khi có và không có giáp. **Cần chủ dự án cho phép**, vì quy định hiện là chưa in trước mốc 90 %.

## 8. Điều tôi chưa chắc

- Mô-men thật của hai servo và khối lượng toàn robot; kết luận "gối hết dự trữ" phụ thuộc hai số này.
- Tròn xoay hoá có giữ được sai lệch ≤ 2 mm trên dáng "cơ bắp" của concept hay không (kiểm 2 trả lời).
- Khuỷu tầm 160° có đủ cung cho chồng ≥ 90° như spec đòi hay không: tôi nghi là không, chưa tính.
- Bản lề 14 mm còn chỗ cho cặp z16/z32 hay không; kích thước horn và trục ra vẫn là giả định [BC].
- Kit Motor Nuclear của chủ dự án có trượt thật hay không: ảnh không cho thấy. Cần ảnh chi ở 0° và lúc gập từ kit trong tay.
- Tình trạng pháp lý của CN111790164A và CN112675554A nếu bán hàng.