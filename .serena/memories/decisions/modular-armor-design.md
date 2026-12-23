# Giáp mô-đun thiết kế từng mảnh (Danny 2026-12-22)

- Danny chọn giáp vai bản lề tự nâng theo sh_roll (làm sau chân mẫu).
- Tách mô-đun, thiết kế nâng cao từng mảnh. Concept chỉ là tham chiếu; kích thước được tăng giảm để bọc khung.
- Mép mọi mảnh phải liền một đường, không lồi lõm. Làm thử chân trái, gửi feedback trước khi nhân ra toàn thân.
- Thay cách khoét lưới concept theo vùng quét (`mem:decisions/armor-shell-approach`): công cụ `docs/vipla/tools/armor-modules/leg_modules.py` vẽ bằng trường khoảng cách; lớp lót tối kín + mô-đun trắng/vàng; mép là cung đồng tâm trục khớp / đường φ(r) / đa giác bo góc nên không cần khoét.
- Quy tắc va chạm: hai khâu quanh một khớp tách nhau góc ≥ tầm gập ở MỌI bán kính (φs(r) = φt(r) + 93° ở gối).
