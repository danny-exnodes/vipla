# Thiết kế: giáp trượt / giáp liên động ở khớp cho VPII Tusker

Ngày 2026-12-20. Người quyết: Danny (cho phép, yêu cầu "khoa học và thẩm mỹ"; toàn bộ phải dùng chốt, không keo; tạm bỏ servo khớp xoay bắp tay).

## 1. Vấn đề (số đo)

- Giáp vòng 6 đạt 86,0 % độ chính xác nhìn thấy khi tính cả 9 mảnh dán keo; 79,7 % khi chỉ tính mảnh có chốt. Trần của khung VPII: 93,5 %.
- Phần mất lớn nhất còn lại là **khe khoét chéo quanh khớp**: `make_shell.py` khoét giáp của khâu sau theo vùng quét (mọi tư thế) của giáp khâu trước, nên quanh gối, khuỷu, vai, hông có khe rộng ngay ở tư thế đứng (bản đồ sai lệch vòng 6: đỏ sau gối, quanh vai).
- 9 mảnh chưa có chốt (bụng, vai, bắp tay trên, bàn tay trái sau): không được dùng keo.

## 2. Các hãng làm thế nào

| Nguồn | Cách làm | Bài học |
|---|---|---|
| Bandai PG Strike, PG Unleashed ν | Giáp gối tách mảnh, liên động với khớp gối: gập gối thì giáp bật ra rồi lùi về, lộ khung trong | Giáp ở khớp là chi tiết **riêng**, chuyển động theo góc khớp, không gắn cứng vào đùi hay ống chân |
| Bandai RG Crossbone | Một chi tiết nối để giáp gối dịch nhẹ khi gập | Cơ cấu liên động có thể rất đơn giản (1 chi tiết) |
| Bandai MG Ver.Ka (Victory) | Giáp gối và cánh sau liên động với đùi, kèm đùi trượt tầm rộng | Liên động + trượt cho phép gập trọn |
| Moshow Progenitor Effect (Lancelot) | Giáp đùi và gối trượt khi gập gối; khớp hông trượt lệch tâm | Giáp nhiều lớp trượt lên nhau |
| Giáp tấm châu Âu (poleyn, couter, lames) | Lá giáp cong chồng lên nhau, xoay quanh đinh tán chung trục ("shell articulation"), lá giữa che khe; có cánh (fin/rondel) che hai bên | Mặt giáp quanh khớp là **mặt tròn xoay quanh trục khớp** thì quay mà không hở, không va |
| Bằng sáng chế vỏ khớp robot (vỏ thứ ba trượt giữa hai vỏ cố định; vỏ lamellar) | Vỏ giữa trượt che khe hở khi khớp quay | Cùng nguyên lý: lớp giữa chuyển động bằng một phần góc khớp |

Nguồn: Dalong.net (PG Unleashed ν, MG Victory Ver.Ka), gundam-official.com (PG Unleashed), roboshopblog (PG Strike, RG Crossbone), lascalemodel (Moshow Lancelot), historyrise / Cunnan SCA / Wikipedia (couter, poleyn), USPTO 10434664 (lamellar covers).

## 3. Phương pháp cho Vipla: "giáp đồng trục + mảnh nửa góc"

Ba nguyên lý, đều kiểm được bằng mã:

1. **Đồng trục (shell articulation):** trong một dải quanh khớp gập (gối, khuỷu), mặt ngoài giáp của khâu cha và khâu con được thay bằng **mặt tròn xoay quanh trục khớp**, khớp với concept nhất có thể (bán kính theo từng tiết diện dọc trục). Hai mặt lồng nhau: khâu ngoài bán kính R, khâu trong R − (thành 1,4 + khe 0,3). Khi khớp quay, mặt tròn xoay trượt trên chính nó → **không va chạm, không cần khoét**, và vì lồng nhau nên **không hở** trong cả tầm quay.
2. **Mảnh nửa góc (poleyn/couter, kiểu giáp gối Bandai):** một mảnh giáp riêng ở mặt ngoài khớp (mặt trước gối, mặt sau khuỷu) quay quanh trục khớp bằng **½ góc khớp**, nhờ một chốt chạy trong rãnh của cả khâu cha và khâu con (cơ cấu phân giác). Mảnh luôn nằm giữa hai khâu nên che khe ở cả hai phía; chồng lên mỗi khâu ≥ ¼ tầm quay.
3. **Ngân sách chồng (overlap budget):** góc chồng giữa hai lớp ≥ nửa tầm quay dùng tới + 10°. Kiểm bằng `kin_check` qua 290 tư thế (giáp × giáp, giáp × khung = 0 va chạm) và bằng độ chính xác nhìn thấy ở tư thế nghỉ.

Thẩm mỹ: đường ráp giữa hai lớp đặt đúng chỗ concept có đường gân hay thay đổi độ cong (gối, khuỷu), các mặt tròn xoay theo tiết diện concept nên vẫn giữ dáng; mảnh nửa góc là chi tiết cơ khí lộ ra có chủ đích (như poleyn), nên có thể đổi màu (vàng/carbon) để nhấn.

## 4. Phạm vi lần này

| Khớp | Áp dụng |
|---|---|
| Gối (gập −90…0 trong tư thế mẫu) | Đồng trục + mảnh nửa góc mặt trước |
| Khuỷu (−90…+70) | Đồng trục + mảnh nửa góc mặt sau |
| Vai, hông, cổ chân (2–3 bậc tự do) | Lần sau: giáp vai treo trên khâu yoke kiểu Gunpla, váy hông có bản lề |

Chốt: mọi mảnh có ≥ 1 chốt lục giác vào lỗ lục giác của khung, hoặc nối chốt với mảnh cùng khâu. Không keo. Mảnh nửa góc gắn bằng trục chốt Ø3 vào trục khớp + chốt dẫn hướng trong rãnh.

## 5. Tiêu chí

| # | Tiêu chí | Đo bằng |
|---|---|---|
| 1 | 0 va chạm giáp × giáp, giáp × khung qua 290 tư thế (gồm mảnh nửa góc) | `kin_check.py` (có khâu theo tỉ lệ góc) |
| 2 | Không mảnh nào cần keo | `verify_shell.py` tiêu chí 3 |
| 3 | Độ chính xác nhìn thấy tăng so với 79,7 % (chỉ mảnh có chốt) | `visual_accuracy_bl.py` |
| 4 | Ảnh chuyển động gối, khuỷu cho thấy không lộ khe ở tư thế gập | render |
