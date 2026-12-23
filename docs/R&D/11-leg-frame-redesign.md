# Khung chân sửa lại: gối và cụm đẩy cổ chân — 2026-12-23

> Mô hình 3D chân trái, chưa in, chưa thử tải. Thay phần khung trong báo cáo 10. Bản đầy đủ: `leg-straight/build/RESULT.md`, `leg-straight/motion/RESULT.md`; ảnh `leg-straight/motion/limits.png`, `combined.png`, `leg-straight/build/out/xray.png`.

## 1. Trả lời
**Khung và servo đã chạy hết các góc mục tiêu, riêng từng khớp và kết hợp; bên ngoài nhìn như cũ.** Đủ giáp thì vẫn kẹt sớm: gối 19,4°, cổ chân 0,4–2,9°. Phần còn lại là việc của giáp trượt.

| | Mục tiêu (tự đặt) | Khung giữ đủ khe: trước → nay | Đủ giáp chạm: trước → nay |
|---|---|---|---|
| Gập gối | 100° | 4,1 → **111,4°** | 4,5 → 19,4° |
| Gối ngửa | 3–5° | 3,4 → **8,4°** | 0,5 → 0,7° |
| Mũi chân lên | 20° | 1,2 → **25,9°** | 0,4 → 0,4° |
| Mũi chân xuống | 20° | 5,0 → **24,0°** | 0,7 → 0,7° |
| Nghiêng ra ngoài | 10° | 5,0 → **21,0°** | 2,0 → 2,0° |
| Nghiêng vào trong | 10° | 0,6 → **18,1°** | 2,1 → 2,9° |

## 2. Giải pháp
- **Gối:** thanh kéo dốc và mảnh hơn (40,25 mm), khoét chỗ cho nó trong xương đùi, kéo dài cung răng để vẫn dẫn ở 100°.
- **Cổ chân:** giữ hai servo SCS0009 ở bắp chân và hai thanh đẩy phía trước; đưa hai viên bi ở bàn chân lên ngang trục gập, tay quay 9,4 mm. Hai kiểu kia bị loại: một kiểu gần như không còn dư, một kiểu cần xương mới và rất chật khi luồn vào vỏ.

## 3. Giới hạn
- **Servo gối** còn dư 1,28 lần ở 6 V; giáp trượt phải nhẹ. Bánh răng gối rơ khoảng 1,5° mỗi bên, tức cổ chân xê dịch 2–3 mm.
- **Không có chốt chặn cơ khí**, phần mềm phải giới hạn góc.
- **Chưa có nguồn mua** tay quay kim loại 20 răng có bi 3 mm ở 9,4 mm, và chén bi POM 3 mm.
- **`ankle_core`** mỏng như giấy cạnh thanh dưới (11,6 mm² dưới 0,4 mm), dễ thủng khi in.
- **Lắp ráp:** 84/97 bước lọt. Vòng cổ chân phải mài khoảng 0,25 mm mới vào vỏ; lỗi này có từ trước, thứ tự cũ bỏ sót. Chỗ đưa dụng cụ bấm chén bi ở bàn chân rất chật.

## 4. Độ tin cậy
Chương trình viết riêng thử 531 tư thế cổ chân, 24 tư thế có gập gối và 72 tư thế xoay thanh: không chạm, không mất khe. Chưa thử: in, độ bền, servo kẹt, dây điện khi chân cử động.

## 5. Bước sau
Giáp trượt. Danh sách tám yêu cầu ở `leg-straight/motion/RESULT.md`. Khung chậu và servo hông vẫn chưa thiết kế.
