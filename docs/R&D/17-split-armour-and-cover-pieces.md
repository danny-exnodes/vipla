# 17. Giáp chia nửa và mảnh che đường ghép: cách làm chung cho cả mô hình

Ngày 2026-12-23. Danny duyệt ống chân mẫu và cho phép áp dụng cho cả mô hình. Nguyên văn: "duyệt, thậm chí bản mới còn đẹp hơn, có điểm nhấn hơn. cho phép ghi lại kiến thức và cách làm này, áp dụng cho cả mô hình"
Mẫu: [shin-halves/PROPOSAL.md](shin-halves/PROPOSAL.md). Quy tắc gốc: Serena `mem:decisions/armor-split-halves`, `mem:decisions/no-glue-no-screws`.

## Ý chính
Khung lắp xong trước, giáp ốp sau. Vỏ ôm khung chia hai nửa, đi thẳng vào từ hai bên. Đường ghép nằm dưới một mảnh giáp ngoài cùng; mảnh đó vừa che, vừa khoá hai nửa, vừa là điểm nhấn.

## Thứ tự làm cho mỗi cụm
1. **Tìm vỏ khép kín quanh khung.** Vỏ nào phải luồn khung qua thì chia nửa.
2. **Đặt đường ghép** vào nét hoặc ranh giới màu có sẵn trong concept.
3. **Tách mảnh có sẵn nét viền** thành tấm riêng đè lên đường ghép. Vỏ bên dưới hạ thấp xuống, nên mặt ngoài không đổi.
4. **Đoạn còn lộ thì thêm mảnh mới** ở lớp ngoài cùng.
5. **Thử đường lắp** với khung thật trước khi trau chuốt hình.
6. **Gửi ảnh cho Danny duyệt**: bốn mặt, tách rời, so ba cột (concept, mẫu cũ, mẫu mới). Duyệt xong mới làm ngàm hoàn chỉnh.

## Để mảnh thêm trông như cố ý thiết kế
- Nối tiếp nét đang có: chữ Y theo mép V đen dưới gối; mũi nhọn nối trụ kim loại sau gối.
- Dáng thuôn, góc mềm, khe tối khoảng 0,35 mm, nhô 0,3 đến 0,5 mm.
- Đổi vật liệu ở chỗ hai mảnh gặp nhau. Mũi sau bằng carbon bị lẫn vào dải bắp chân, trông như miếng vá; đổi sang kim loại thì rõ hình.
- Lặp lại vật liệu ở mặt đối diện (nẹp kim loại phía trước) để cả cụm thống nhất.

## Số liệu từ ống chân mẫu (chưa in thử)
- Chồng lớp: mảnh che 0,95 mm, khe 0,1 mm, vỏ dưới 0,85 mm; tổng 1,9 mm dưới mặt ngoài.
- Mảnh che phủ quá đường ghép ít nhất 3 mm mỗi bên.
- Mỗi mảnh che có hai chốt xẻ, mỗi chốt vào một nửa: hai nửa bị khoá với nhau.
- Hai nửa có chốt thẳng vào khung, một chốt bấm và một chốt chống xoay.
- Biến dạng ngàm dưới 4 %, thành mỏng nhất 0,6 mm, khe với phần chuyển động 0,3 mm.

## Lỗi đã gặp, cần kiểm ở mọi cụm
- **Chốt xẻ trên mặt nghiêng:** thân mảnh lấp mất gốc khe xẻ, lò xo ngắn hơn tính toán (6,1 % thay vì 3,4 %). Phải khoét khe tới gốc, chừa vòng 0,3 mm quanh chốt, và **đo chiều dài lò xo trên file STL**, không lấy số lý thuyết (`shin-halves/final/peg_length.py`).
- **Lỗ chốt trong khung:** đo thành quanh lỗ ở mọi hướng, kể cả rãnh ngàm. Chỉ khoét rãnh ở chỗ ngàm đứng. Lỗ gần thủng thì dời đi, đừng để lại màng mỏng.
- **Lưới 0,3 mm làm viền răng cưa:** mảnh lộ ra ngoài dùng lưới 0,2 mm.
- **Mảnh nhỏ:** hai chốt trên cùng một hàng vẫn còn lỏng; thêm chốt thứ ba lệch hàng.
- **Mỗi mảnh cần chỗ cạy**, giấu dưới mảnh đè.

## Chấm điểm giống concept
Ghi hai số: điểm thật và điểm khi coi mảnh thêm là màu vỏ cũ. Ở ống chân, điểm màu là 89,4 % và 90,8 %; Danny đã duyệt mức này.
Phần giảm không do mảnh che đường ghép thì vẫn phải giữ mức 90 %.
