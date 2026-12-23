# Khung xương của các hãng, cơ cấu trượt trong đùi, và bố trí servo cho khung mới — 2026-12-22

> Loại: nghiên cứu + phương án sơ bộ. Chỉ tính toán trên giấy; **chưa dựng, chưa in, chưa chuyển cho phiên builder**.
> Yêu cầu của Danny (2026-12-22): hiểu kỹ nguyên lý khung của các hãng, nhất là khớp và cơ chế dẫn động; chú ý cơ chế trượt trong xương đùi của Bandai; cho ra khung vừa khoa học vừa đẹp, đặt được servo. **Giai đoạn đầu: mô hình gắn trên giá đỡ, servo chỉ mô phỏng chuyển động, không cần giữ thăng bằng.**
> **Danny đã quyết (2026-12-22):** (1) gối **hai trục**; (2) cổ chân, cổ tay **vẫn gắn servo**; (3) kho GitHub giữ nguyên, Danny tự đổi khi phù hợp; (4) cho phép gửi phương án này cho phiên builder.
> Nhãn: **[ĐO]** đo từ video hoặc tính bằng mã · **[THẤY]** nhìn trên ảnh, sách hướng dẫn · **[NGUỒN]** tài liệu nói · **[SUY]** suy luận.

## 1. Kết luận chính

1. **Cơ cấu trượt trong đùi là tay quay – con trượt, do khối gối kéo.** Con trượt mang giáp đùi trước chạy **xuống phía gối** khi gập, để che khe hở mở ra ở mặt trước. Không cần servo riêng.
2. **Gối và khuỷu của hầu hết các khung đã xem là khớp hai trục** trên một khối trung gian. Trên đồ chơi, hai trục không khoá với nhau; robot dùng một servo **phải nối chúng**, nếu không khối gối bị lỏng.
3. **Với giá đỡ, mô-men không còn là điểm nghẽn ở gối.** Khớp căng nhất là hông khi giơ thẳng chân.
4. **Phương án đề xuất:** gối hai trục, một servo STS3032 nằm trong đùi, thanh đẩy kim loại, một cặp cung răng. **Cổ chân và cổ tay vẫn có servo** (Danny quyết 2026-12-22), tổng 22 servo.

## 2. Kit của Danny: nhận dạng và số đo

**Nhận dạng [THẤY, gần như chắc chắn]: Bandai RG 1/144 Strike Freedom**, không phải Motor Nuclear. Khớp ở thanh trắng chéo trên cửa sổ vàng, chụp gối xanh ba ngạnh, tấm vàng hai chốt, chi tiết chữ H sau gối. Khung là vỉ lắp sẵn "ADVANCED MS JOINT 4".

### 2.1 Ba chốt trên khối gối

| Chốt | Vị trí | Việc |
|---|---|---|
| P1 | trên, phía sau (đầu to trong video) | Trục đùi quay trên khối gối |
| P2 | trên, phía trước (đầu nhỏ) | Kéo con trượt trong đùi qua một thanh ngắn |
| P3 | dưới, phía sau, bị chụp xanh che | Trục ống chân quay trên khối gối |

### 2.2 Số đo từ video

11 khung hình, toạ độ đọc bằng mắt, đơn vị e = khoảng cách P1–P2. Mã và dữ liệu: `figures/owner-kit/measure_knee.py`, `.json`; ảnh: `knee-sequence-annotated.jpg`.

| Tổng góc gập | Khối / ống chân | Đùi / khối | Con trượt cách P1 |
|---|---|---|---|
| 0° | 0° | 0° | 1,92 e |
| 38° | 29° | 9° | 1,61 e |
| 101° | 90° | 12° | 1,60 e |
| 134° | 93° | 41° | 1,12 e |
| 156° | 92° | 64° | 0,75 e |
| 172° | 90° | 82° | 0,35 e |

- **Gập hai giai đoạn [ĐO]:** khối quay trên ống chân trước, khoảng 90°; rồi đùi quay trên khối, khoảng 80°. Thứ tự này do ma sát và chỗ tay đẩy, không có gì khoá [SUY].
- **Mô hình tay quay – con trượt khớp số đo [ĐO]:** thanh L ≈ 1,76 e, đường trượt cách P1 d ≈ 1,30 e, sai lệch RMS 0,05 e. Chiều dài thanh đo trực tiếp là 1,78 ± 0,05 e.
- **Tấm gân trước đi cùng con trượt [ĐO]:** khoảng cách tới đầu thanh gần như không đổi.
- **Hành trình:** khoảng 1,25 e trong giai đoạn hai, tức khoảng 0,15–0,22 chiều dài đùi (luồng tra cứu ước riêng từ ảnh).

Công thức, φ là góc giữa P1→P2 và trục đùi: `y(φ) = e·cos φ + √(L² − (d − e·sin φ)²)`. Hình: `figures/vpii-frame-study/kit-knee-mechanism.png`.

**Sách hướng dẫn của hãng xác nhận [THẤY]** (trang 5): khoanh đỏ các tấm giáp trượt theo khớp và dặn không giữ tay vào chúng khi gập. Giáp đùi sau và hộp bên gắn vào lõi cố định; chỉ giáp đùi trước đi theo con trượt.

## 3. Khung của các hãng

Chi tiết và ảnh: `figures/frames-bandai/FRAME-NOTES.md`, `figures/frames-other/FRAME-NOTES.md`.

### 3.1 Cách tạo chuyển động trượt

| Mẫu | Cơ cấu | Mức chắc |
|---|---|---|
| Bandai RG Strike Freedom | Chốt trước trên khối gối kéo con trượt trong đùi | [ĐO] |
| Bandai RG RX-78-2 Ver.2.0 | Con trượt đùi và chụp gối nối thành **một chuỗi** | [NGUỒN + THẤY] |
| Bandai PG Unleashed RX-78-2 | Hai vòng ổ lớn; thanh trước mang giáp đùi; xi lanh hai cần ở ống chân | [THẤY] |
| CangDao Long Ji | Đòn bập bênh trong đùi: một đầu có rãnh ô van bắt vào mảnh trước, đầu kia mang tấm sau. Khi gập, hai tấm nhiều khả năng đi ngược chiều | [THẤY] cấu tạo, [SUY] chuyển động |
| Motor Nuclear Bai Qi | Thanh ghim ở góc trước khối gối chạy trên rãnh cung ở ống chân, che rãnh khi duỗi | [THẤY] |

### 3.2 Nguyên lý chung theo khớp

| Khớp | Cách làm phổ biến | Ý dùng cho robot servo [SUY] |
|---|---|---|
| Gối | Hai trục trên khối; hai tấm bên mang trục | Giữ, thêm cặp cung răng nối hai trục |
| Khuỷu | Hai trục trên một tấm giữa | Như gối, nhỏ hơn |
| Hông | "Khớp cầu" thật ra là **tang trống trên trục ngang trong vỏ hình cầu**, cộng trụ xoay đùi | Xếp chồng servo một trục, che bằng vỏ tang trống |
| Hông hạ xuống | Tấm lệch tâm có chốt khoá, tay lắc, hoặc rãnh trượt | Bỏ ở giai đoạn này |
| Vai | Khối đưa vai ra trước → trục nâng → trục xoay tay | Khối đưa vai để thụ động, làm sau |
| Eo | Xoay ở chậu, gập một hoặc hai tầng | Như VPII đang có |
| Cổ chân | Trụ xoay + trục gập + trục nghiêng | Hai servo: gập (trong ống chân), nghiêng (trong bàn chân) |

Hãng nào cũng giữ tư thế chủ yếu bằng ma sát. **Không sao chép độ chặt đó:** ma sát là tải của servo.

### 3.3 Vì sao các khung này đẹp

So với khung VPII hiện tại (`frame_sheet.png`): VPII là các hộp servo nối bằng ống và cột bắt giáp chìa ra nhiều hướng, mỗi khâu một kiểu [THẤY]. Các khung đẹp có chung:

1. **Vòng tròn đánh dấu đúng trục khớp**, cỡ gần bằng nhau ở gối và cổ chân.
2. **Dáng thon có chủ ý:** đùi hộp thon, bắp chân phình, thắt ở cổ chân. Gối tới cổ chân dài khoảng 1,6 lần đùi.
3. **Hai tấm bên đối xứng** mang trục; servo hoặc lõi nằm giữa.
4. **Một bộ chi tiết lặp lại:** bậc nông, cạnh vát, rãnh ngắn, dãy 3–5 gân, đầu vít xẻ rãnh.
5. **Xi lanh là chi tiết đi theo,** không phải bộ dẫn động.
6. **Chỗ lộ ra khi giáp trượt cũng có chi tiết.** Sau gối của kit Danny để lộ khung vàng, và đó là điểm nhấn.

## 4. Phương án gối cho VPII

Hình đúng tỉ lệ: `figures/vpii-frame-study/vpii-double-knee-concept.png`. Mã: `double_knee.py`, `draw.py`.

### 4.1 Hai trục và lùi trục ra sau

Trên mặt cắt dọc của concept qua gối, tính phần phải cắt để hai bên không chạm nhau khi gập:

| Phương án | Mất diện tích, gập 90° | Gập 110° |
|---|---|---|
| Một trục, vị trí hiện tại | 21,4 % | 32,7 % |
| Một trục, lùi ra sau 8 mm | 11,2 % | 19,5 % |
| Hai trục cách 16 mm, lùi 8 mm | **7,9 %** | **13,4 %** |
| Hai trục cách 16 mm, lùi 10 mm | 6,1 % | 10,7 % |

- **Riêng việc lùi trục đã cho phần lớn lợi ích.** Nếu gối hai trục quá phức tạp, một trục lùi 8 mm là phương án dự phòng tốt.
- Đây là so sánh trên một mặt cắt với phép cắt lý tưởng (mỗi bên dừng ở mặt phân giác); các lớp lồng nhau của builder có thể tốt hơn. Dùng để so các phương án, không phải dự báo độ khớp.

### 4.2 Dẫn động bằng một servo

- **Cặp cung răng bằng nhau** trên hai trục buộc mỗi trục quay đúng nửa góc gối.
- **Servo STS3032 trong đùi** → tay 6 mm → thanh đẩy kim loại Ø2 → tay 9 mm trên khối gối.
- Servo quay 70° cho gối gập 90° [ĐO]. Mô-men servo bằng 1,15–1,33 lần mô-men gối, chưa tính ma sát.
- Thay chuỗi 5 bánh răng hiện tại; độ rơ ước giảm từ khoảng 2° xuống dưới 1° ở phần truyền tới khối, cộng một lần ăn khớp của cung răng [SUY, chưa đo].
- **Đính chính 2026-12-22:** servo phải đặt **nằm ngang**, trục cách trục gối trên **30–34 mm**. Vị trí cũ (đặt dọc, 42 mm) va vào khâu hông khi nâng đùi. Chi tiết: `07-rg-frame-hip-and-other-joints.md` §4.2.

### 4.3 Con trượt giáp đùi trước

- e = 12 mm, L = 21 mm, d = 15,6 mm cho hành trình **9,3 mm** khi gập 90°.
- Trên kit, đùi quay tới 82° trên khối gối; ở đây hai trục chia đôi góc nên chỉ 45°, vì vậy e phải lớn hơn theo tỉ lệ.
- Khe trước mở khoảng 26 mm mỗi bên ở 90° [SUY]. Con trượt một mình không đủ: cần **chụp gối gắn trên khối** cao tới khoảng 26 mm trên và dưới tâm. Hai phần cộng lại vừa đủ che.
- Chiều dài dẫn hướng ít nhất 12–16 mm, chạy trên hai thanh kim loại Ø2 để không kẹt [SUY từ quy tắc 2:1].

**Đính chính tài liệu 04 và 05:** ở đó lớp trượt được hiểu là lùi ra xa khớp để tránh va chạm, nên H2 tính ra trên 40 mm ở gối. Cơ cấu thật làm ngược lại: tấm **trước** tiến về khớp để che, còn va chạm phía **sau** được giải bằng khớp hai trục. Vì vậy con số trên 40 mm không áp dụng cho cơ cấu này.

## 5. Bố trí servo, giai đoạn gắn giá đỡ

Hình: `figures/vpii-frame-study/servo-layout-phase1.png`.

### 5.1 Tải khi chi treo tự do

Tính từ thể tích khâu và giáp hiện có × 1,15 g/cm³ cộng servo (`hang_torque.py`); chưa có dây, vít, ma sát, gia tốc. Trường hợp xấu nhất là chi nằm ngang.

| Khớp | Mô-men, kg·cm | Định mức servo hiện dùng, kg·cm |
|---|---|---|
| Hông dạng | 2,3 | 1,5 (tối đa 4,5) |
| Hông gập | 1,8 (luồng servo ước 2,0) | 1,5 (tối đa 4,5) |
| Gối | 0,85 (luồng servo ước 1,0) → servo 1,0–1,33 | 1,5 |
| Vai dạng | 0,94 | 1,5 |
| Khuỷu | 0,40 | 0,75 |
| Các khớp cổ, cổ chân, cổ tay | dưới 0,15 | 0,75 |

- Hông vượt định mức khi giơ thẳng chân ngang: chỉ giữ ngắn, giới hạn góc, hoặc thêm lò xo trợ lực. Hông dạng của VPII chỉ tới 30°, nên tải thật khoảng một nửa số trong bảng.
- Lo ngại ở `03` §6 ("gối cần 0,5 N·m") là cho robot tự đứng; không áp dụng cho giai đoạn này.

### 5.2 Servo từng khớp

| Khớp | Dẫn động | Servo |
|---|---|---|
| Hông dạng, hông gập | Trực tiếp, đỡ hai đầu trục | 4 × STS3032 |
| Gối | Servo trong đùi, thanh đẩy, cung răng | 2 × STS3032 |
| Eo xoay, gập ngực | Trực tiếp | 2 × STS3032 |
| Vai trước-sau, vai dạng | Trực tiếp | 4 × STS3032 |
| Khuỷu | Hai trục, thanh đẩy ngắn | 2 × servo nhỏ |
| Cổ xoay, cổ gập | Trực tiếp / thanh ngắn | 2 × servo nhỏ |
| Cổ chân gập | Servo trong ống chân, thanh đẩy Ø2 dài khoảng 55–65 mm | 2 × servo nhỏ |
| Cổ chân nghiêng | Servo dựng trong bàn chân, trực tiếp | 2 × servo nhỏ |
| Cổ tay | Servo ở nửa dưới cẳng tay, trục nối dọc cẳng tay | 2 × servo nhỏ |
| Xoay bắp tay | Thụ động, như hiện tại | 0 |

- **Servo nhỏ:** SCS0009 đang dùng (dày 12 mm), hoặc Feetech **SC-2304 dày 8 mm** (3,2 tối đa / 1,05 định mức kg·cm). SC-2304 chưa có giá, trọng lượng công bố lệch nhau.
- **Bảng dưới đã được thay** bằng kết quả kỹ hơn ở `07-rg-frame-hip-and-other-joints.md` §4.4: hai servo cổ chân cùng trong ống chân, servo khuỷu lên bắp tay.
- **Chỗ đặt đã kiểm** (`servo_fit_ankle_wrist.py`; khoảng cách tính từ khớp dưới của chi, lề là khoảng chừa tới mặt concept):

| Servo | SCS0009 (dày 12) | SC-2304 (dày 8) |
|---|---|---|
| Cổ chân gập, trong ống chân | Vừa trọn ở 60–68 mm, lề 3,5 | Vừa trọn ở 56–76 mm, lề 3,5 |
| Cổ chân nghiêng, dựng trong bàn chân | 99 % ở lề 3,5; 100 % ở lề 2,0 | 100 % ở lề 3,5 |
| Cổ tay + khuỷu, xếp dọc trong cẳng tay (tâm ở 42 và 70 mm) | 95 % ở lề 3,5; 99 % ở lề 2,0 | 98 % ở lề 3,5; 100 % ở lề 2,0 |

- **Cẳng tay là chỗ chật nhất.** SC-2304 vừa hơn, nhưng phải mua mẫu kiểm trước. Dùng SCS0009 thì giáp cẳng tay ở chỗ đó chỉ còn khoảng 2 mm.
- **Tải ở cổ chân, cổ tay rất nhỏ** (dưới 0,15 kg·cm), nên chọn servo theo kích thước, không theo lực.
- Phép kiểm chỉ xét hộp thân servo; chưa xét tai bắt vít, đĩa horn, dây, thanh đẩy và thanh dẫn của con trượt.
- **Số đúng để thay giả định của khung:** trục ra lệch tâm thân 5,79 mm (STS3032), 5,7 mm (SCS0009); đĩa horn kim loại STS3032 Ø18 × 2 mm, 8 lỗ M2 trên vòng Ø12.

### 5.3 Giá đỡ

- Ống kim loại có khoá chống xoay cắm vào lưng chậu; hông, eo, chân đều tự do.
- Nguồn, mạch điều khiển và cầu chì nằm trong đế; dây đi trong ống. Thân không phải chứa pin.
- Đo dòng thật trước khi chọn nguồn; cộng dòng kẹt của mọi servo là trường hợp xấu nhất, khoảng 1–1,2 A mỗi servo.

## 6. Việc nên thử trước (khi có máy in)

1. **Một khối gối:** cặp cung răng, thanh đẩy, servo thật. Đo độ rơ và dòng ở 90°.
2. **Con trượt** với dẫn hướng 8, 12, 16 mm: có kẹt không.
3. **Một servo SC-2304:** trọng lượng thật, nhiệt khi giữ 1 kg·cm.

## 7. Chưa rõ, giới hạn

- Toạ độ video đọc bằng mắt, góc máy hơi đổi: góc sai khoảng ±5°, chiều dài khoảng ±5 % e [SUY].
- Kiểm chỗ servo chỉ xét hộp trong concept, chưa xét chồng lấn giữa servo, con trượt, dây và cột bắt giáp.
- Mặt sau gối khi đứng vẫn hở; cần tấm che hoặc tạc khung cho đẹp như kit.
- Độ bền răng và ma sát resin trên resin: không có số.
- Hầu hết ảnh Bandai lấy từ một nguồn (dalong.net); ảnh hãng Trung Quốc phần lớn là khung video 720p.
- **Bản quyền:** dùng nguyên lý, không sao chép hình dạng chi tiết của Bandai. Cơ cấu đùi có thể còn bằng sáng chế; chưa tra riêng.
- **Ảnh bên thứ ba:** kho git đang công khai. Ảnh mới của đợt này đã được chặn bằng `figures/.gitignore`; ảnh đợt trước đã nằm trên kho; Danny sẽ tự đổi quyền kho khi phù hợp.

## 8. Việc đã chuyển cho builder (Danny cho phép 2026-12-22)

1. Kiểm phương án gối hai trục trong mô hình thật: va chạm servo gối × servo hông, con trượt, chụp gối, 290 tư thế.
2. Đặt lại servo cổ chân, cổ tay, khuỷu theo §5.2.
3. Thiết kế lại hình khung theo §3.3 và điểm cắm giá đỡ theo §5.3.

Chỉ dựng file, chưa in: máy in đang đặt mua.
