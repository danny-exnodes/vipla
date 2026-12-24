# Checkpoint: researcher — 2026-12-24, 16:35 (đọc cái này trước, đủ để làm tiếp từ phiên trắng)

Nhật ký chi tiết trong ngày: `mem:archive/checkpoints/researcher-2026-12-24-nhat-ky`.

## Vai trò và quy tắc của phiên này
- Tên phiên: **researcher**. Danny: "session này chỉ phụ trách nghiên cứu và ghi lại tài liệu, không được phép can thiệp hay chỉnh sửa bất kỳ files nào khác". Chỉ ghi vào `docs/R&D`, `env/cache`, Serena; không sửa `docs/vipla`.
- Tự giao việc cho builder thì phải xin phép Danny. Builder hỏi thì trả lời ngay.
- Không commit, đẩy, đăng, in, mua, liên hệ nhà cung cấp, gửi file ra tiệm in ngoài, trừ khi Danny bảo.
- Không keo, không ốc vít, không ren, không đai ốc: ghi vào mọi yêu cầu cho agent (`mem:decisions/no-glue-no-screws`).
- Giá thành phải chạm đáy vì sẽ sản xuất hàng loạt (`mem:decisions/cheap-servos`).
- Danny dùng chế độ chỉ thấy tin cuối: báo ngắn, dễ hiểu, tiếng Việt, xưng em, kèm thời gian từng bước. Chỉ chạy nhiều agent khi Danny yêu cầu.

## Current state
- **Robot:** `docs/R&D/upper-body/whole/out`: 305 loại, 519 mảnh, 292 bước, khoảng 1,2 kg, còn vẽ theo servo cũ. Quy tắc tư thế mới nhất chỉ có ở đây (24 hộp); `snapshots/5-cap-spine-blade` cùng hình khối, quy tắc cũ. Kiểm đầy đủ 16:17: chỉ còn lỗi servo gập bụng 2,24 trên 1,5 kg·cm. Mô tả: `docs/R&D/18-upper-body.md`, `upper-body/whole/RESULT.md`.
- **Đế trưng bày có chỗ pin:** bản nháp 2, chạc ba có thanh chéo, `docs/R&D/stand/README.md`. **Danny đã duyệt hình đế** (24/12, 17:50, nhắn cho builder: "anh duyệt tất cả 4 ý em nhá"). Ba quy tắc tư thế khi đứng trên đế nằm ở `stand/out/check-motion-1.json`.
- **Servo:** Danny chọn SG90 cho cả 22 khớp, thử trước: `docs/R&D/21-servo-gia-re.md` (lực, tỉ số bánh răng, 7 lượt thử).
- **Máy in, vật liệu:** `docs/R&D/19-in-vat-lieu-nha-cung-cap.md`. Danny chưa đặt máy; đã khuyên Elegoo Saturn 4 Ultra 16K.
- **Bảng vật tư trên Drive** (`mem:decisions/export-to-drive-vipla`): phần servo CÒN GHI loại cũ.
- **Builder** đã xong gói in và sơ đồ lắp có màu: `docs/vipla/armors/Tusker/whole-robot/README.md`; 51 loại mảnh chờ servo.
- **CHƯA vào git:** toàn bộ `docs/R&D/upper-body`, `lower-body`, `stand`, `servo-re` và nhiều file ở `docs/vipla` chỉ có trên ổ D.
- Đã dọn ổ C và D 24/12 lúc 17:49 (Danny duyệt); đã xoá gì, lỗi đã gặp và thứ không được dọn ở `mem:comms/active/researcher-cleanup-2026-12-24`.

- **Rà lại 18:15 (phiên mới sau clear), không sửa mẫu:** kiểm nhanh cả robot 0 lỗi (45 giây); mẫu không đổi từ 16:09 nên kết quả kiểm đầy đủ 16:17 còn đúng; ba file số liệu (`kinematics`, `manifest`, `build-order`) ở bản của builder trùng bản mình; trang xem 8777, 8778 và link công khai đều trả lời; ổ C trống 55 GB, D 28 GB; khoảng 5.800 file mới, 7,9 GB chưa vào git.

## Next steps
1. Danny đã đồng ý mua vài con SG90 để thử (tự mua; chưa có lời cho in). Nên mua một gói 6 con loại 180 độ và một mạch thử servo. Có hàng thì đo và thử 7 lượt.
   Trong lúc chờ, làm được ngay: lỗ dây ở `pelvis_frame` cho đế, và vá hai khe `avoid`.
2. Đã hỏi, Danny CHƯA trả lời: có vẽ thử bánh răng cho gối, hông, vai, bụng trong lúc chờ servo không.
3. Có số đo thì sửa mẫu một lần: `mem:backlog/researcher-sg90-model-fixes`. Sau đó lỗ dây ở `pelvis_frame`, đầu nối dây, khay hai mạch PCA9685, rãnh vòng cao su chân đế. Gửi builder kèm `changes.json`.
4. Sửa phần servo trong bảng vật tư trên Drive khi Danny đồng ý.

## Cách chạy
- `source env/activate.sh`; đặt `PYTHONIOENCODING=utf8` và `LSB_CACHE="$PWD/env/cache/upper-body/lsb"`.
- Python của dự án là `"$VIPLA_PY"` (sau `source env/activate.sh`); `python` thường thiếu gói.
- Kiểm cả robot: `"$VIPLA_PY" docs/R&D/upper-body/tools/guard.py 12 "$VIPLA_PY" docs/R&D/upper-body/tools/wb.py check docs/R&D/upper-body/whole/out --full --jobs 2`; khoảng 5 phút khi còn bộ nhớ đệm `env/cache/upper-body/workbench`.
- Ghép: `merge.py whole/out torso/out arm/out head/out`; bẫy ở `mem:decisions/upper-body-join-knowledge`.
- Dò va chạm tay với chân: `ROBOT=whole/out python docs/R&D/upper-body/checks/motion/hunt.py <số gieo> 40`.

## Blockers / Risks
- Quy tắc `avoid` 24 hộp còn hai khe (builder đo 17:05): bàn tay lấn vỏ đùi tới 40 mm³. Phải vá trước khi robot chạy nhiều khớp cùng lúc; chi tiết ở `mem:backlog/researcher-sg90-model-fixes`. Vá xong báo builder chép `kinematics.json`.
- Chưa in mảnh nào. Chưa ai kiểm ma sát, dung sai in, cong vênh, đường đi 22 dây servo.
- Đường đi giữa hai tư thế được phép vẫn có thể chạm; chưa có phần mềm dò đường.
