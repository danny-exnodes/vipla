# Quyết định của Danny và hướng đã chỉnh sau hội đồng — 2026-12-21

> **Đính chính 2026-12-22** (xem `06-inner-frame-mechanics-and-servo-layout.md` §4.3): lớp trượt ở mặt trước đùi **tiến về phía gối để che**, không lùi ra để tránh va chạm. Kit của Danny là Bandai RG Strike Freedom, gối hai trục.

> Loại: ghi nhận quyết định + đề xuất kỹ thuật đã chỉnh. Phần đề xuất **chưa thử, chưa chuyển cho phiên builder**.
> Nguồn: Danny trả lời ba câu hỏi ở `03-council-review.md` §9, ngày 2026-12-21.

## 1. Danny đã trả lời gì

| Câu hỏi | Trả lời của Danny (2026-12-21) |
|---|---|
| Lớp 2 chuyển động thế nào, ở đâu | Theo quan sát ("có vẻ"): ở **khớp gối, hông, bắp tay, bắp đùi** có **một lớp trượt tịnh tiến**. Lớp giáp chi tiết bên ngoài chia thành **nhiều module độc lập, gắn vào các lớp trượt này** |
| Mục tiêu chính | **Che phủ toàn bộ khung xương** |
| Chi tiết nằm ở đâu | Hiện **chỉ nằm trên vỏ**. Phần lộ qua khe sẽ nâng cấp sau, khi bản in thật đã được kiểm chứng hoạt động tốt |
| In trước mốc 90 % | **Cho phép in mẫu kỹ thuật** trước mốc 90 % |
| Quy tắc làm việc | Phiên `researcher` **phải xin phép Danny mỗi lần** muốn chuyển việc cho phiên builder |

Chưa có trong câu trả lời: **cái gì đẩy lớp trượt** (khớp đẩy bằng tiếp xúc, thanh nối, hay tay người kéo), hành trình bao nhiêu, và video hoặc ảnh từ kit thật. Chữ "có vẻ" cho thấy đây là quan sát chưa tháo kiểm.

## 2. Điều này đổi gì so với kết luận hội đồng

| Kết luận hội đồng (`03`) | Sau câu trả lời của Danny |
|---|---|
| Bỏ "lớp 2 trượt"; trượt chỉ có ích ở sau gối và váy hông | **Giữ lớp trượt tịnh tiến ở bốn vùng:** gối, hông, bắp tay, bắp đùi. Hội đồng bác vì thiếu ảnh; quan sát trực tiếp của Danny là bằng chứng mạnh hơn ảnh video 480×270 |
| Lớp 3 gắn trên lớp mang **cố định** | Ở bốn vùng trên, module chi tiết gắn trên **lớp trượt**, đi theo nó |
| Chi tiết cơ khí nên nằm dưới vỏ, lộ qua khe (ghế sản phẩm) | **Hoãn.** Giai đoạn này chi tiết chỉ nằm trên vỏ |
| Thước đo mới: nhiều tiêu chí | **Tiêu chí số một: tỉ lệ khung lộ**, ở tư thế đứng và ở mọi tư thế kiểm |
| Mốc 90 % chặn in mẫu thử | **Đã gỡ** cho mẫu kỹ thuật |

Những kết luận của hội đồng **vẫn đứng** vì không phụ thuộc vào câu trả lời:

- Ba lớp chồng không vừa ở chỗ lề 2,0 mm (cần 3,2 mm; có chốt 3,9 mm). Bắp đùi và bắp tay là vùng thân chi, nhiều khả năng sâu hơn, nhưng **chưa có bản đồ độ sâu**.
- Cơ cấu truyền cứng có thể ghì đứng servo khi kẹt; gối có thể đã sát giới hạn mô-men (số ước lượng, chưa xác nhận).
- Mảnh nhỏ giữ bằng ma sát dễ rơi; nên nhốt hoặc dùng chốt lục giác.
- Mọi dung sai phải đo trên máy và resin thật trước.

## 3. Hướng kỹ thuật đã chỉnh (đề xuất của phiên researcher, chưa thử)

### 3.1 Cấu trúc ở bốn vùng có lớp trượt

```
khung (khâu)  →  ray dẫn trên khung  →  LỚP TRƯỢT (ống/máng trơn, tịnh tiến dọc chi)  →  các module chi tiết (gắn chốt lên lớp trượt)
```

- **Lớp trượt** là một máng hoặc ống trơn ôm thân chi, chỉ có một bậc tự do: tịnh tiến dọc trục chi.
- **Module chi tiết** gắn lên lớp trượt bằng giao diện loại A/B của hội đồng (`03` §5.2); chi tiết nặng hoặc chìa xa (ngà) vẫn bắt thẳng vào khung, **không** gắn lên lớp trượt.
- Ở các vùng khác (ngực, lưng, cẳng tay, ống chân, đầu, bàn tay, bàn chân): lớp mang cố định như hội đồng đề xuất.

### 3.2 Cái gì đẩy lớp trượt: ba phương án

Kit tạo dáng bằng tay khác robot servo ở chỗ này: lực đẩy lớp trượt là tải thêm lên servo.

| Phương án | Cách làm | Kẹt thì sao | Bằng chứng / tiền lệ | Đánh giá |
|---|---|---|---|---|
| **A. Đẩy bằng tiếp xúc, hồi bằng lò xo** | Một vấu trên khâu bên kia khớp tì vào mép lớp trượt và đẩy nó lùi khi gập; dây chun hoặc lò xo kim loại kéo về khi duỗi | Vấu trượt qua hoặc lớp trượt đứng yên; **servo không bị ghì** | JP5025033B1 (Bandai, Google ghi hết hiệu lực 2018): nắp có rãnh dài bị khối khớp đẩy, khoá khi duỗi. MG RX-78-2 Ver.3.0: giáp đùi dịch vài mm khi gập sâu | **Đề xuất thử trước** |
| B. Chốt trong rãnh cam | Chốt trên khâu bên kia chạy trong rãnh của lớp trượt; vị trí xác định ở mọi góc | Truyền cứng: **ghì servo** hoặc gãy chốt | Công thức rãnh ở `01` §5.1 (suy diễn, chưa kiểm) | Chỉ dùng nếu A không đủ chính xác; cần mắt xích yếu chủ ý |
| C. Tay quay – con trượt | Thanh nối hai khớp bản lề | Truyền cứng | JP4641326B2 (Konami, còn hiệu lực tới 2029) | Tránh: còn bảo hộ, nhiều chi tiết |

Lớp trượt **không dẫn động** (chỉ ma sát giữ, tay người đẩy) là phương án thứ tư, đúng với kit tạo dáng tay; trên robot tự cử động thì lớp sẽ không tự về chỗ, nên không đề xuất.

### 3.3 Từng vùng

| Vùng | Lớp trượt trượt theo hướng nào | Khớp nào đẩy | Ghi chú |
|---|---|---|---|
| Bắp đùi | Dọc đùi, lùi về phía hông khi gối gập | Gối (vấu trên ống chân) | Tiền lệ rõ nhất (MG Mk-II 2.0, MG Ver.3.0, Moshow). Vùng có khả năng đủ độ sâu nhất |
| Gối | Mảnh nhỏ trượt dọc đùi ở mặt sau gối | Gối | Theo hình JP5025033B1 các nắp trượt nằm ở **mặt sau** gối. Mặt trước vẫn cần chụp gối của thiết kế 2026-12-20 |
| Hông | Đầu trên giáp đùi trượt xuống khi đùi nâng, hoặc váy trượt/lật | Hông pitch | Hông VPII có 2 bậc (roll + pitch): lớp trượt phải chịu được cả dạng chân; đây là vùng khó nhất |
| Bắp tay | Dọc bắp tay, lùi về phía vai khi khuỷu gập | Khuỷu | Khuỷu chỉ vừa 93,9 % ở lề 3,5 mm và hai mảnh bắp tay vừa bị bỏ khỏi bản dựng: **vùng thiếu chỗ nhất** |

### 3.4 Phép tính cần làm trước khi vẽ

Chưa có số, vì cần hình học thật của VPII; đây là các đại lượng phải tính bằng mã:

1. **Hành trình cần:** với mỗi vùng, mép lớp trượt phải lùi bao nhiêu để không va khâu bên kia ở góc gập lớn nhất. Va chạm mép xảy ra khi `θ = 2·atan(g / 2R)` (g là khe giữa hai mép, R là bán kính vỏ tại khớp; công thức suy diễn ở `01` §5.7).
2. **Chỗ cho ray:** lớp trượt cần chiều dài dẫn hướng ít nhất 1,5–2 lần bề rộng để không chèn (quy tắc chung, chưa dẫn nguồn), cộng hành trình.
3. **Độ sâu:** khung + khe trượt + lớp trượt + khe + module. Với thành 1,2 mm và khe trượt 0,15 mm: 0,15 + 1,2 + 0,1 + 1,0 = 2,45 mm tối thiểu, chưa tính ray và ổ chốt.
4. **Tải thêm lên servo:** lực lò xo hồi × tay đòn của vấu + ma sát ray; so với mô-men servo thật (hiện chưa có số).
5. **Tỉ lệ khung lộ** ở tư thế đứng và ở từng tư thế kiểm, trước và sau khi thêm lớp trượt. Đây là tiêu chí số một theo mục tiêu của Danny.

### 3.5 Tiêu chí thành công đề xuất cho giai đoạn này

| # | Tiêu chí | Ghi chú |
|---|---|---|
| 1 | Tỉ lệ khung lộ (điểm ảnh khung hoặc servo nhìn thấy, 8 hướng) ở tư thế đứng | Ngưỡng do Danny đặt; ghế sản phẩm gợi ý tối đa 2 % |
| 2 | Tỉ lệ khung lộ ở tư thế xấu nhất trong bộ tư thế kiểm | Gợi ý tối đa 8 % |
| 3 | 0 va chạm giáp × giáp, giáp × khung, kể cả lớp trượt ở hai đầu hành trình | |
| 4 | Lớp trượt về đúng chỗ sau 200 chu kỳ gập, không kẹt | Đo trên mẫu in |
| 5 | Dòng servo có lớp trượt không cao hơn 20 % so với khung trần | Đo trên mẫu in |
| 6 | Không module nào rơi sau 200 chu kỳ và thả 5 cm | Đo trên mẫu in |

Các ngưỡng là đề xuất, chưa có nguồn.

## 4. Mẫu kỹ thuật đề xuất (đã được phép in, chưa giao)

Hai đợt, đợt sau chỉ làm khi đợt trước cho số đo:

**Đợt 1: mẫu thử dung sai (một bàn in, ước khoảng 2 giờ in).** Bảy mẫu ở `03` §7, thêm một mẫu riêng cho lớp trượt:

| Mẫu | Đo gì |
|---|---|
| Ray trượt dài 40 mm, khe 0,10 / 0,15 / 0,20 / 0,30 mm, có và không có chốt đồng dẫn | Khe nào trượt êm, không lắc, sau 200 lần |
| Vấu đẩy + lò xo hồi (dây chun và lò xo thép), ba độ cứng | Lực hồi nhỏ nhất vẫn đưa lớp về chỗ |

**Đợt 2: một chân phải, từ hông tới gối.** Khung trần trước (đo dòng servo và độ rơ), rồi thêm lớp trượt bắp đùi theo phương án A, 3–4 module chi tiết gắn lên, mảnh trượt sau gối. So tỉ lệ khung lộ và dòng servo trước – sau.

Điều kiện tiên quyết còn thiếu: máy in và loại resin của dự án (`?`), servo và horn thật để đo.

## 5. Việc muốn chuyển cho phiên builder: **chờ Danny cho phép từng việc**

Chưa việc nào được gửi. Mỗi dòng là một yêu cầu riêng.

| # | Việc | Loại | Ảnh hưởng tới phiên builder |
|---|---|---|---|
| H1 | Sinh bản đồ độ sâu (mặt concept tới bao khung) cho bốn vùng trượt | Chỉ tính toán, không sửa hình học | Một script mới, vài phút chạy |
| H2 | Tính hành trình cần và va chạm mép cho bốn vùng (§3.4 mục 1–2) | Chỉ tính toán | Dùng dữ liệu sẵn có |
| H3 | Thêm phép đo "tỉ lệ khung lộ theo tư thế" | Thêm thước đo | Thêm một bước render |
| H4 | Dựng và in bàn mẫu thử dung sai (đợt 1) | In thật | Một bàn in |
| H5 | Dựng mẫu một chân có lớp trượt bắp đùi (đợt 2) | Thiết kế + in | Việc lớn nhất; nên sau H1–H4 |
| H6 | Báo cho builder các chỗ tài liệu lệch nhau (`03` §2) | Thông tin | Không |

## 6. Còn cần từ Danny

- Video hoặc ảnh một chi của kit Motor Nuclear ở tư thế thẳng và gập, rồi tháo lớp ngoài: để biết **cái gì đẩy lớp trượt** và hành trình bao nhiêu. Không có thì dùng phương án A làm mặc định.
- Ngưỡng "che phủ toàn bộ" chấp nhận được (tỉ lệ khung lộ tối đa ở tư thế đứng và khi gập).
- Máy in và loại resin dùng cho mẫu kỹ thuật.
- Cho phép từng việc H1–H6.
