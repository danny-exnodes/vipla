# Robot chia thành cụm độc lập, nối bằng chốt và lỗ — nháp 2026-12-23

> **Kết quả mới nhất của phần thân dưới (chân, hông, chậu đã ghép): `lower-body/RESULT.md`.**
>
> Ý của Danny (`leg-straight/DECISIONS.md` mục 16). Bản nháp; kích thước đầu nối chốt khi dựng cụm hông. Không dùng keo.

## 1. Nguyên tắc
1. **Mỗi cụm tự chứa khung, servo, giáp, dây** và tự thử hết góc khi đứng một mình.
2. **Cắt ngay sau servo:** cụm phía thân giữ servo và ổ đỡ; cụm ngoài chỉ cắm vào mặt bích đầu ra. Tháo một cụm không phải tháo servo.
3. **Mỗi chỗ nối là một đầu nối chuẩn:** hai chốt thép lệch nhau (định vị, truyền lực xoay, không cắm ngược được) cộng một ngàm bật hoặc khoá xoay bằng nhựa, không ren, giữ không tuột, và một giắc dây. **Không ốc vít, không keo** (`mem:decisions/no-glue-no-screws`).
4. **Hợp đồng không gian:** mỗi cụm có một vùng riêng và một giới hạn góc. Cụm nào cũng không ra khỏi vùng của mình trong giới hạn đó, nên đổi một cụm không phải thử lại toàn thân.

## 2. Bảy cụm

| Cụm | Servo trong cụm | Cắm vào |
|---|---|---|
| Hông và chậu | xoay eo 1, hông 4 | gốc, gắn giá đỡ |
| Ngực và bụng | gập ngực 1, xoay cổ 1, vai gập 2 | mặt bích xoay eo |
| Chân trái, chân phải | gối 1, cổ chân 2 mỗi chân | mặt bích gập hông |
| Tay trái, tay phải | dang vai 1, khuỷu 1, cổ tay 1 mỗi tay | mặt bích gập vai |
| Đầu | gật cổ 1 | mặt bích xoay cổ |

Tổng 22 servo, như hiện tại.

## 3. Hợp đồng ở mỗi chỗ nối
Vị trí và trục đầu nối; góc cho phép; tải lớn nhất; vùng không gian của hai bên (STL); số dây và loại giắc.

### 3.1 Hông – chân (số thật từ mô hình, 2026-12-23)
Toạ độ mm, chân trái, dáng thẳng; chân phải đối xứng x → -x. Bản đầy đủ: `hip-pelvis/interface.json`. Chưa in, chưa thử lực.

| Mục | Giá trị |
|---|---|
| Mặt bích | `hip_flange`; gốc (-57.54, 6.67, 245.80), trục hướng ra ngoài (-0.975, -0.136, 0.174) |
| Chốt thép | 3 mm và 2 mm, ép vào mặt bích, nhô ra 2 mm; lỗ trên `thigh_bone` 3.04 và 2.04 mm; hai cỡ khác nhau nên không cắm ngược được |
| Khoá | vòng `hip_lock` xoay 90 độ, có nấc bấm; `hip_disc` chỉ đậy được khi khoá đã đóng và giữ khoá không tự xoay |
| Cách cắm | đưa chân lên khi còn cách mặt bích 4.9 mm, rồi đẩy vào trong 4.9 mm dọc trục; không phải tháo giáp. Tháo: ra ngoài 4.9 mm, xuống thẳng 18 mm, ra thêm 1.5 mm trong 6 mm xuống tiếp theo, rồi xuống thẳng |
| Góc cho phép | gập -10 (sau) đến 45 (trước); dang -5 (vào) đến 20 (ra); hai gối cùng gập sâu thì phải dang thêm, xem bảng trong `hip-pelvis/RESULT.md` |
| Tải tĩnh lớn nhất | chân 222.2 g; gập 1.72 kg cm; dang 1.49 kg cm; lực lên chốt 9.6 N |
| Khi servo gập kẹt cứng | 9.1 kg cm; lực lên chốt 50.4 N |
| Vùng không gian | `hip-pelvis/out-frame/`: `volume_hip_side.stl`, `volume_leg_side.stl`, `keepout_moving_left.stl`; khe 0.3 mm |
| Dây | 3 dây (nguồn, đất, dữ liệu), giắc 3 chân bước 1.25 mm; **chưa chọn loại, chưa dựng trong mô hình**; cần dư khoảng 40 mm dây |

Đã ghép: chỉ còn một `thigh_bone`, không ốc ở cả hông lẫn gối. Lấy file in ở `lower-body/out/stl`.

### 3.2 Hông – eo và giá đỡ
- **Eo:** tâm (0, 7.58, 289.5), trục thẳng đứng, một STS3032; bụng hiện tại lắp vừa, xoay được 30 độ mỗi bên. Chưa có chốt và khoá chuẩn như mục 1.
- **Giá đỡ:** ống vuông 10 x 10 x 1 mm cắm từ sau lưng, tâm x = 0, z = 250; lưỡi lò xo bấm vào lỗ 3 mm. Chưa tính lực và độ lật.

### 3.3 Các chỗ nối khác
Chưa có số.

## 4. Vẫn phải thử, nhưng ngắn
Chỉ thử hai cụm chạm nhau ở chỗ nối: đùi với giáp chậu, hai chân với nhau, tay với ngực và chậu. Không phải dựng lại hay quét lại bên trong cụm.

## 5. Cái giá
Đầu nối chiếm chỗ và thêm độ rơ; chỗ nối hông và eo chịu lực nhiều nhất. Vùng không gian phải để dư, nên góc mở có thể nhỏ hơn so với thử chung cả thân.
