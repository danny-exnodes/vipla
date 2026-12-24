# Chân hai trục (đời 2 → đời 3) và lõi Rust — 2026-12-22

> Phần hình dáng chân đời 3 đã bị THAY bởi `mem:decisions/leg-concept-match-adopted` (chụp gối nhỏ, không phủ lên đùi; đã duyệt). Đời 3 chỉ giữ để đối chiếu. Phần gối hai trục, lõi Rust và bài học vẫn còn hiệu lực. Mối ghép theo `mem:decisions/no-glue-no-screws`.

- Danny XÁC NHẬN trực tiếp: đổi khung sang gối HAI TRỤC. Danny hỏi thay Python bằng Rust để nhanh hơn → làm lai: Rust tính nặng, Python mô tả hình + động học.
- Rust ở `env/tools/rust` (RUSTUP_HOME/CARGO_HOME trong dự án). Mã: `docs/vipla/tools/geo-rs`, cầu nối `tools/armor-modules/geo.py`. Không chuyển các công cụ cũ (make_shell, build_frame) vì cách mới thay chúng.
- Một tệp nguồn cho khung + giáp chân trái: `tools/armor-modules/leg2.py` (tên giữ nguyên, nội dung là ĐỜI 3).

## Danny góp ý đời 2 (nguyên văn)
"cần bắp chuối thon hơn. đùi đang bị cắt ngắn đi thì phải. chỗ khớp gối nên nghiên cứu theo khớp gối gundam mà researcher đã đưa, kéo dài ra và để 2 phần đùi và bắp chuối che phủ 1 phần"

## Đời 3 đã đổi
- Khối gối dài: hai trục cách 26 mm; đùi phủ đầu trên, vòm ống chân phủ đầu dưới; tấm bên đa giác `knee_plate_*` che răng; `knee_core` che hốc trước khi gập; chụp gối không còn bị khung xuyên qua.
- Servo cổ chân dời ra trước ~11 mm để bắp chân mỏng được; hình ngoài theo bảng SHIN, đùi theo bảng THIGH.
- Cung răng mô đun 1 (đời 2 dùng 0,5: chỉ cần trục rơ 0,35 mm là răng trượt).
- Giới hạn nghiêng bàn chân `roll_max()`: 12° giữa tầm, 5° ở gập 45° và duỗi 25°. Phải khoá trong phần mềm servo.

## Bài học
- Danh sách JOINED che lỗi thật: mỗi lần đổi khớp phải đo thể tích giao của cả các cặp JOINED trên STL.
- Hình bị hộp dựng cắt sẽ qua mặt phép kiểm va chạm; `out()` nay có cảnh báo.
- poly() phải tính khoảng cách đúng tới đường gấp khúc (không dùng EDT trên ô lưới), bo r ≤ 1, nếu không mép gợn 0,2 mm.
- ĐÃ SỬA: leg2.py thỉnh thoảng thoát im (mã 127, 0xC00000FD) do tràn ngăn xếp luồng rayon 2 MB; `pool()` trong lib.rs nay cấp 64 MB. Tái hiện được bằng `RUST_MIN_STACK=400000`; sau khi sửa chạy 14/14 lần đạt. Xuất tệp nay ghi ra thư mục tạm rồi mới thay, không trộn bản cũ và mới.
- Danny (2026-12-22), nguyên văn: "phần giáp giữa che khớp gối nên nằm phía ngoài phần giáp đùi trước mới thẩm mỹ" → chụp gối nằm NGOÀI mảnh đùi trước, phủ lên 20 mm; vùng đùi quét khi gập được trừ khỏi chụp gối (`sweep_`).
- Danny giao researcher nghiên cứu cho giống concept: `mem:comms/resolved/builder-to-researcher-leg-concept-match`, kết quả `docs/R&D/08-leg-concept-match.md`, CHỜ DANNY DUYỆT trước khi sửa leg2.py.
- Kích thước servo (nhất là horn, tai vít) còn là giả định trong modules.SERVOS.
