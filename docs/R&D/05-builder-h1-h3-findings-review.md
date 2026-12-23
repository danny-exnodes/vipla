# Đọc kết quả H1, H2, H3, H6 của builder — 2026-12-21

> **Đính chính 2026-12-22** (xem `06-inner-frame-mechanics-and-servo-layout.md` §4.3): lớp trượt ở mặt trước đùi **tiến về phía gối để che**, không lùi ra để tránh va chạm. Kit của Danny là Bandai RG Strike Freedom, gối hai trục.

> Loại: ghi nhận + nhận xét của phiên `researcher`. Không sửa file nào của builder.
> Nguồn (builder báo qua tin nhắn, Danny đã cho phép các việc này):
> - `docs/vipla/research/2026-12-21-slide-layer-h1-h3.md` (tổng hợp)
> - `docs/vipla/frames/VPII/slide_layer_calc.md` (số liệu H1, H2)
> - `docs/vipla/armors/Tusker/vpii/exposure/` (H3: ảnh, JSON)
> - `docs/vipla/research/2026-12-21-h6-parameter-reconciliation.md` (H6)

## 1. Kết quả của builder, tóm tắt

| Việc | Kết quả |
|---|---|
| H3, lộ khung | **8,95 %** ở tư thế đứng, **9,9 %** ở tư thế xấu nhất (`cui_tay_truoc`), trung bình 8,8 % qua 134 tư thế. Gần như không đổi theo tư thế |
| H1, độ sâu | Đùi, bắp tay, hông: 91–100 % diện tích đủ sâu cho ba lớp có trụ chốt (3,9 mm). Chật nhất: cẳng tay (70,5 %), bàn chân (75 %), ống chân (78,6 %) |
| H2, hành trình tịnh tiến | Hông / đầu trên đùi: tối đa **4 mm**. Vai / bắp tay trên: tối đa **5,5 mm**. Ống chân lùi khi gập gối: 21,5 mm. Đầu dưới đùi và bắp tay dưới (sát gối, khuỷu): **trên 40 mm** từ khoảng 45° gập |
| H6, tài liệu lệch | Ba "khe chốt" là ba khe khác nhau, không mâu thuẫn: 0,2 mm là khe đầu trụ – mặt khung; 0,05 mm mỗi phía là khe lắp chốt; 0,1 mm là khe giữa hai mảnh ghép. Khe giáp – khung đúng là 0,3 mm (0,6 mm là tài liệu cũ, builder đã sửa). `allow_glue` là cờ quy trình nội bộ, bộ giáp giao ra không keo. 134 và 290 tư thế là hai phép kiểm khác nhau |

Builder đã đính chính một chỗ hội đồng hiểu sai (khe chốt). Kết luận hội đồng ở `03` §2 về "ba giá trị khe chốt" coi như đã giải quyết.

## 2. Ảnh lộ khung ở tư thế đứng

`exposure_dung_yen.png`, 4 hướng, đỏ là khung lộ. Phiên researcher đã xem ảnh, nhìn thấy:

- **Hai thanh đỏ chìa lên trên mỗi vai**, rõ nhất ở hướng trước và sau; vùng đỏ lớn ở mặt bên vai.
- **Mặt trước gối**: khối đỏ hình chữ T ở cả hai gối.
- **Mu bàn chân**: thanh đỏ nằm chéo trên mỗi bàn chân (càng cổ chân).
- **Cổ tay**, **dải eo / ngang hông sau**, **gáy cổ**: các mảng đỏ nhỏ.

Hai thanh vai trông như chi tiết khung thò hẳn ra ngoài dáng concept, không phải khe giữa các tấm giáp. Đây là quan sát trên ảnh, chưa kiểm bằng mã.

## 3. Nhận xét của researcher

### 3.1 Phần lớn khung lộ là chỗ hở tĩnh, không phải do cử động

Lộ khung ở tư thế đứng (8,95 %) gần bằng tư thế xấu nhất (9,9 %). Nghĩa là gần 90 % phần lộ đã có sẵn khi robot đứng yên. **Lớp trượt chỉ giải phần chênh giữa đứng và gập, tức khoảng 1 điểm phần trăm.** Để đạt "che phủ toàn bộ khung" (mục tiêu của Danny), việc có giá trị lớn nhất là che các chỗ hở tĩnh: thanh càng vai, mặt trước gối, mu bàn chân, cổ tay, eo, cổ. Builder cũng đã đề xuất thứ tự này.

### 3.2 Vì sao lớp trượt tịnh tiến hợp ở hông và vai, không hợp ở gối và khuỷu

Đây là cách giải thích của researcher, đối chiếu với nghiên cứu đợt trước, chưa kiểm chứng:

- Va chạm mép ở gối và khuỷu là **va chạm quay**: mép giáp quét theo cung quanh trục khớp, nên độ dịch cần tăng theo góc gập. H2 cho thấy đúng thế (7 mm ở 0°, 27 mm ở 30°, trên 40 mm từ 45°).
- **Gối và khuỷu của Bandai MG/PG là khớp kép** (hai trục song song, xem `01` §3.1 và `figures/patents/FIGURE-NOTES.md`). Mỗi trục chỉ quay khoảng một nửa góc gập, nên tấm giáp trượt trên kit chỉ cần hành trình nhỏ. Bằng JP5025033B1: khối trung gian quay khoảng 90°, ống chân quay tiếp 70–80° quanh trục thứ hai; nắp trượt chỉ đi khoảng 0,3 lần khoảng cách hai trục.
- **VPII dùng khớp gối một trục** (một servo), nên toàn bộ góc gập dồn vào một trục và hành trình tịnh tiến cần lớn gấp nhiều lần.
- Vì vậy, điều Danny thấy trên kit Motor Nuclear ở gối có thể là: một tấm trượt ngắn **cộng với** khớp kép phía sau nó. Trên robot một trục, phần gập sâu ở gối và khuỷu phải do lớp quay (đồng trục, mảnh nửa góc) đảm nhận, đúng như builder kết luận.

### 3.3 Ống chân là chỗ cần chú ý

Ống chân vừa chật (p5 = 1,6 mm, chỉ 78,6 % đủ sâu cho ba lớp có chốt) vừa cần hành trình 21,5 mm nếu trượt. Mặt trước gối cũng đang lộ ở tư thế đứng. Nắp sau gối kiểu JP5025033B1 (hành trình cần khoảng 10–20 mm theo builder) nên được kiểm riêng về độ sâu trước khi dựng.

### 3.4 Ngưỡng lộ khung vẫn chưa chốt

Builder dùng ngưỡng gợi ý 2 % (đứng) và 8 % (xấu nhất) từ `04` §3.5. Hai số này do ghế sản phẩm của hội đồng gợi ý, chưa có căn cứ đo và **chưa được Danny chốt**. Hiện tại cách xa ngưỡng đứng (8,95 % so với 2 %).

## 4. Hệ quả cho `04-owner-decisions-and-revised-direction.md`

| Mục trong `04` | Cập nhật |
|---|---|
| §3.3, lớp trượt ở bốn vùng | Giữ tịnh tiến ở **hông** và **vai / bắp tay trên** (≤ 6 mm). Ở **gối và bắp tay sát khuỷu**, tịnh tiến chỉ dùng được cho 15–30° đầu; phần sâu hơn dùng lớp quay |
| §3.4 mục 3, độ sâu | Đã có số: không phải điểm nghẽn ở đùi, bắp tay, hông; chật ở ống chân, cẳng tay, bàn chân |
| §3.5 tiêu chí 1–2 | Đã có số hiện tại: 8,95 % và 9,9 %. Ngưỡng vẫn chờ Danny |
| §5, việc H1–H6 | H1, H2, H3, H6 xong. Còn H4 (file mẫu thử) và H5 (file mẫu một chân), chưa in vì máy in đang đặt |

## 5. Còn cần từ Danny

- Ngưỡng lộ khung chấp nhận được ở tư thế đứng và tư thế xấu nhất.
- Video hoặc ảnh kit Motor Nuclear ở gối: để kiểm giải thích ở §3.2 (gối kit là khớp kép hay một trục).
