# Phim ngắn "Bảo vệ thành phố" – kịch bản hình, CHỜ DANNY DUYỆT

**Yêu cầu của Danny (24/12/2026):** "dựng 1 đoạn cutscene với mẫu 3D robot đang có … dài tầm 2 phút, cảnh robot được triệu hồi, lắp ghép rồi chiến đấu với đạo quân quái thú để bảo vệ thành phố". Nhạc: hùng vĩ hơn, chuyển đoạn liền mạch, tham khảo Iron Man, Avengers, Final Fantasy, Gundam.

Khung: 2:06, 1920×1080, 30 khung/giây. Nhạc đã làm: `docs/vipla/library/music/ost/vipla-ost_nguoi-gac-thanh-pho.wav` (bản 3, chờ Danny nghe; Danny đã khen bản 1), 120 BPM: một ô nhịp đúng 2 giây (60 khung); mọi cú cắt và cú đập rơi vào đầu phách. Ba cú lớn của nhạc: 0:52, 1:40, 1:56.

| Giây | Cảnh | Hình | Nhạc và tiếng |
|---|---|---|---|
| 0:00–0:12 | Thành phố thất thủ | Toàn cảnh đêm; đèn tắt dần từng khu; bầy quái thú tràn qua đại lộ, con chúa cao hơn nhà | Nền trầm, trống như tim đập, kèn xa gợi chủ đề |
| 0:12–0:28 | Triệu hồi | Dấu chữ V vẽ bằng ánh sáng trên quảng trường, cột sáng từ trời xuống | Hợp xướng dâng; mạch dây chạy từ đây tới hết phim, không ngừng |
| 0:28–0:52 | Lắp ghép | Khung xương hiện trong cột sáng; 519 khối bay vào theo thứ tự lắp thật (`build-order.json`), lớp giáp trắng sau cùng | Dày dần từng lớp; mỗi cụm khớp vào đúng phách |
| 0:52–1:08 | Tỉnh giấc | Đứng thẳng, máy quay vòng từ chân lên, thấy đủ thân | Chủ đề mở ra trọn 8 ô nhịp: kèn, hợp xướng, cả dàn |
| 1:08–1:32 | Chiến đấu | Năm, sáu đòn chém bằng kiếm tay, xoay người, đỡ, hất văng; mỗi đòn một góc máy | Trống dồn, kèn nhấn từng cụm |
| 1:32–1:40 | Nguy | Con chúa ép robot khuỵu gối; sau lưng là khu phố cuối cùng còn sáng đèn | Trống lùi, còn hợp xướng và mạch dây, **không tắt nhạc** |
| 1:40–1:56 | Đòn quyết định | Đứng dậy, một nhát chém xuyên, bầy quái thú tan | Chủ đề trở lại, cao hơn một giọng, to nhất bài |
| 1:56–2:06 | Bình minh | Robot đứng trước thành phố, đèn sáng lại; logo | Hợp âm trưởng, ngân rồi tan |

## Ràng buộc
- Robot dùng đúng mẫu `docs/R&D/upper-body/whole/out`, chuyển động trong giới hạn khớp thật: tay đưa trước tối đa 90°, dang ngang 81°, đùi nhấc 45°, gối 90°; ngón tay là một khối nên không nắm lại được. Đánh bằng kiếm ở cẳng tay, không đá cao, không giơ tay quá đầu.
- Tên gọi "VPII Tusker"; ghi "3D SIMULATION · NOT PRINTED YET"; nhạc MiniMax thì ghi nhạc do AI tạo. Không dùng tên, giai điệu hay hình của phim, game tham khảo.
- Ổ đĩa: không giữ khung hình rời cả phim (PNG ~11 GB). Render từng cảnh, nén ngay, xoá khung.

## Cách làm
1. **3D toàn bộ trong Blender (đề xuất).** Robot đúng từng mảnh, sửa từng cảnh được. Đo thử: 1,0–1,4 s mỗi khung, khoảng 3 800 khung là 65–90 phút máy, chưa kể sửa. Nhược: diễn xuất quái thú và lửa khói phải dựng công phu.
2. AI sinh video từ ảnh. Quái thú, khói lửa sống động nhanh hơn, nhưng robot sẽ bị vẽ sai mảnh giữa các khung: trái mục đích giới thiệu mẫu thật.
3. Ghép: robot 3D, nền AI. Để dành nếu nền 3D chưa đủ đẹp.

Bước đầu tiên sau khi duyệt: một đoạn chuyển động 5–6 giây (một nhát chém, có quái thú) để Danny xem trước khi dựng cả phim. **Đã dựng 24/12/2026**, giây 96–102 của nhạc: `docs/vipla/library/demo/cutscene-thu/vipla-phim-thu_nhat-chem.mp4`; chờ Danny xem.

## Chờ Danny
- Xem đoạn thử 6 giây rồi duyệt kịch bản cả phim.

Đã trả lời: Danny cho phép vài cảnh cận để thêm chất điện ảnh (24/12/2026); cảnh toàn thân vẫn phải hiện đủ robot.
