# Chân đứng thẳng khớp concept: giải pháp, kết quả, giới hạn — 2026-12-22

> Thay cho báo cáo 08. Chỉ là mô hình 3D: chưa in, chưa thử tải, chưa mô phỏng chuyển động, đã được Danny cho phép giao cho builder (xem `leg-straight/HANDOFF.md`).
> Quyết định của Danny: `leg-straight/DECISIONS.md`. Chi tiết tiếng Anh: `leg-straight/build/RESULT.md`. Ảnh: `leg-straight/build/out/compare-{full,side2,back}.png`, `xray.png`, `exploded.png`.

> **Cập nhật tối 22/12:** đã đắp chỗ lõm ở đùi theo chân phải. Điểm mới: 96,8 % / 91,5 %, một tư thế 90,1 % / 78,9 %. Chỗ lõm khi nhìn ngang còn sâu nhất 2,0 mm; tấm hông chân trái nhô tới 10,8 mm (đã chấp nhận). Số trong bài là trước lần sửa này; số mới ở `leg-straight/build/RESULT.md`. Góc chuyển động: báo cáo 10. Cách bấm thanh đẩy cổ chân: `leg-straight/rod-assembly/README.md`.

## 1. Trả lời
Chân đứng thẳng **khớp rất sát concept** với khung đủ và ba servo bên trong. **Không thể đúng tuyệt đối 100 %**, vì các ảnh concept mâu thuẫn nhau, nhiều nhất 13 mm ở hông.

| | Chân đời 3 | Chân thử |
|---|---|---|
| Trùng hình bóng (trung bình 5 góc) | 82,0 % | **96,9 %** |
| Đúng màu đúng chỗ | 53,1 % | **91,5 %** |

Cách đọc điểm: mỗi ảnh được chỉnh nhẹ tư thế chân (tối đa 1,55°, tối đa 5,5 mm ở hông) để bù việc các ảnh lệch nhau. Nếu dùng đúng một tư thế cho mọi ảnh thì còn 90,3 % / 78,9 %. Vùng bị tay và chậu che không được chấm.

## 2. Giải pháp
1. Căn góc máy các ảnh concept, dựng vỏ ngoài và tách màu theo ảnh trước, rồi xếp khung vào trong.
2. Khớp dời theo concept: cổ chân cao 33 mm (cũ 42,5), ống chân dài 112,8 mm (cũ 102,7), bàn chân xoay ra khoảng 15°, trục gập hông đặt ở đĩa hông, cao 246 mm (cũ 220,5; **giả định**, đội khung chậu phải làm theo).
3. Gối vẫn hai trục, cách nhau 12 mm, bánh răng 12:12, nấp sau một đĩa tròn.
4. Hai servo cổ chân xếp dọc trong bắp chân, hai thanh đẩy phía trước. Phải cắt 3 trong 4 tai bắt vít.
5. Vỏ ống chân liền một mảnh như concept; khung lắp vào từ phía trên.

## 3. Còn khác concept
- Mép trên trước của đùi lõm vào tới 4,9 mm khi nhìn ngang; tấm hông nhô ra tới 8 mm khi nhìn chân trái từ phía trước. Hai lỗi này kéo ngược nhau.
- Vành sau trên của ống chân thấp hơn 4–6 mm (ảnh sau).
- Mặt trắng lớn còn gợn nhẹ khi phản chiếu; vân carbon mới có trong ảnh dựng, cần làm decal.

## 4. Giới hạn kỹ thuật
- **Không thể:** các ảnh mâu thuẫn ở hông, vành sau ống chân, gót. Mặt không có ảnh thì phải tự thiết kế.
- **Nhượng bộ:** thay servo cổ chân phải tháo gần hết cẳng chân, vì vỏ liền một mảnh.
- **Tốn công:** 11/88 bước lắp còn chạm nhẹ (0,06–0,42 mm³); 13 mảnh có chỗ mỏng 0,6–0,8 mm; servo hông mới là giả định.

## 5. Bước sau
Mô phỏng chuyển động để có góc mở tối đa, dùng `leg-straight/build/out/kinematics.json`. Danny đã duyệt tư thế đứng (22/12). Còn cần chốt vị trí servo hông cùng các trục hông còn lại.
