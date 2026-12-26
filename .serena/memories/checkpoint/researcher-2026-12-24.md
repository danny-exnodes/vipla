# Checkpoint: researcher — 2026-12-24, 23:40 (đọc cái này trước, đủ để làm tiếp từ phiên trắng)

Nhật ký chi tiết trong ngày: `mem:archive/checkpoints/researcher-2026-12-24-nhat-ky`.

## Vai trò và quy tắc của phiên này
- Tên phiên: **researcher**. Danny: "session này chỉ phụ trách nghiên cứu và ghi lại tài liệu, không được phép can thiệp hay chỉnh sửa bất kỳ files nào khác". Chỉ ghi vào `docs/R&D`, `env/cache`, Serena; không sửa `docs/vipla`.
- Tự giao việc cho builder thì phải xin phép Danny. Builder hỏi thì trả lời ngay.
- Không commit, đẩy, đăng, in, mua, liên hệ nhà cung cấp, gửi file ra tiệm in ngoài, trừ khi Danny bảo.
- Không keo, không ốc vít, không ren, không đai ốc: ghi vào mọi yêu cầu cho agent (`mem:decisions/no-glue-no-screws`).
- Giá thành phải chạm đáy vì sẽ sản xuất hàng loạt (`mem:decisions/cheap-servos`).
- Danny dùng chế độ chỉ thấy tin cuối: báo ngắn, dễ hiểu, tiếng Việt, xưng em, kèm thời gian từng bước. Chỉ chạy nhiều agent khi Danny yêu cầu.

## Current state
- **Robot:** `docs/R&D/upper-body/whole/out`: 296 loại, 510 mảnh, khoảng 1,2 kg, còn vẽ theo servo cũ. Quy tắc tư thế 26 hộp; `snapshots/5-cap-spine-blade` có quy tắc cũ và khung chậu chưa có lỗ dây. Mô tả: `docs/R&D/18-upper-body.md`, `upper-body/whole/RESULT.md`.
- **Đế trưng bày có chỗ pin:** bản nháp 2, chạc ba có thanh chéo, `docs/R&D/stand/README.md`. **Danny đã duyệt hình đế** (24/12, 17:50, nhắn cho builder: "anh duyệt tất cả 4 ý em nhá"). Ba quy tắc tư thế khi đứng trên đế nằm ở `stand/out/check-motion-1.json`.
- **Servo:** Danny chọn SG90 cho cả 22 khớp, thử trước: `docs/R&D/21-servo-gia-re.md` (lực, tỉ số bánh răng, 7 lượt thử).
- **Máy in, vật liệu:** `docs/R&D/19-in-vat-lieu-nha-cung-cap.md`. Danny chưa đặt máy; đã khuyên Elegoo Saturn 4 Ultra 16K.
- **Bảng vật tư trên Drive** (`mem:decisions/export-to-drive-vipla`): phần servo CÒN GHI loại cũ.
- **Builder** đã xong gói in và sơ đồ lắp có màu: `docs/vipla/armors/Tusker/whole-robot/README.md`; 51 loại mảnh chờ servo.
- **Git:** cto đã push tối 24/12, Danny duyệt ở phiên cto: `origin/main` = `3cabf79` (gộp ba commit trước đó), có phần `docs/R&D` của mình. Danny: không đưa nhạc, video, bản vẽ lên GitHub; các file này chỉ có trên ổ D. Quy tắc: `mem:decisions/git-repo-scope`.
- Đã dọn ổ C và D 24/12 lúc 17:49 (Danny duyệt); đã xoá gì, lỗi đã gặp và thứ không được dọn ở `mem:comms/active/researcher-cleanup-2026-12-24`.

- **Phiên tối (18:56 đến 19:22), Danny: "bắt đầu vá hai tư thế bàn tay chạm vỏ đùi và khoét lỗ luồn dây ở khung chậu trong mẫu nghiên cứu". XONG cả hai:**
  - Quy tắc `avoid` 26 hộp (thêm hai, nới một); tìm và vá thêm một khe thứ ba (mũi dao chạm đai hông). Công cụ `checks/motion/hunt.py` nay dò hết giới hạn khớp, cả hai bên; bài kiểm `gaps.py` + `gaps.json`. 0 chạm trong 3.122 lượt dò.
  - `pelvis_frame` có lỗ 8 x 8 mm: mã `hip-pelvis/build/frame_pelvis.py`, bài kiểm `wire_check.py`, hình `stand/pictures/wire-opening.png`. Đã đi qua đủ `lower-body/out`, `torso`, `arm`, `whole/out`; ghép lại ra đúng từng tệp.
  - Kiểm đầy đủ 19:17: 3.317 tư thế, chỉ còn lỗi servo gập bụng 2,24/1,5 (tư thế đó nay bị cấm; tư thế được phép vẫn cần 2,23). Chưa tính độ bền ổ cắm ống sau khi khoét. Chưa commit.
  - Danny duyệt cho builder đồng bộ (không dùng GPU, content-creator đang dựng phim). Builder làm xong 21:00, tìm thêm một khe nhỏ (tay chạm nắp gối). Đã nới hộp 10 và 4. Có lúc thu hẹp hộp 24 cho tay chạy bộ, builder phát hiện làm hở lại 9,6 mm³ khi chân nhấc, nên 21:16 đã trả về bản rộng; kiểm đầy đủ lại sau đó. **Builder kiểm lại bản 21:16: ĐẠT cả năm nhóm (21:48).** Hộp 24 hẹp hơn cho tay chạy bộ mới đo một nửa, CHƯA dùng; trước mắt chạy bộ dang tay 6 độ. Chi tiết ở cuối `mem:comms/active/researcher-to-builder-whole-robot`.
  - `hunt.py` từng bỏ sót khe đó dù dò 2.252 lượt: khe hẹp nửa độ. Đã thử cho bắt đầu từ góc của các hộp, đối chứng 877 lượt không tìm ra, nên đã bỏ. Luôn để builder kiểm bằng mã riêng.
- **Đầu theo phương án A (22:35 đến 23:40), lời chọn của Danny do builder chuyển: XONG trong mẫu nghiên cứu.** Bỏ 10 loại, thêm `h_neck_plate`, đổi hình 19 loại ở đầu và cổ. Kiểm đầy đủ đạt như trước (chỉ còn lỗi servo gập bụng). Chưa commit; bản đầu cũ nằm ở commit `3cabf79`. Chi tiết và thứ tự dựng lại: `docs/R&D/upper-body/head/RESULT.md`, `mem:comms/active/researcher-to-builder-head`. Bẫy: đừng chạy `h-face-mouth` hay `h-face-ear-barrel` với `--finished`, mảnh đã bỏ sẽ quay lại. Chờ Danny xem hình; builder chép mẫu, kiểm, sinh lại gói in.

## Next steps
1. Danny đã đồng ý mua vài con SG90 để thử (tự mua; chưa có lời cho in). Nên mua một gói 6 con loại 180 độ và một mạch thử servo. Có hàng thì đo và thử 7 lượt.
2. Đã hỏi, Danny CHƯA trả lời: có vẽ thử bánh răng cho gối, hông, vai, bụng trong lúc chờ servo không.
3. Có số đo thì sửa mẫu một lần: `mem:backlog/researcher-sg90-model-fixes`. Sau đó đầu nối dây, khay hai mạch PCA9685, rãnh vòng cao su chân đế. Gửi builder kèm `changes.json`.
4. Sửa phần servo trong bảng vật tư trên Drive khi Danny đồng ý.

## Cách chạy
- `source env/activate.sh`; đặt `PYTHONIOENCODING=utf8` và `LSB_CACHE="$PWD/env/cache/upper-body/lsb"`.
- Python của dự án là `"$VIPLA_PY"` (sau `source env/activate.sh`); `python` thường thiếu gói.
- Kiểm cả robot: `"$VIPLA_PY" docs/R&D/upper-body/tools/guard.py 12 "$VIPLA_PY" docs/R&D/upper-body/tools/wb.py check docs/R&D/upper-body/whole/out --full --jobs 2`; khoảng 5 phút khi còn bộ nhớ đệm `env/cache/upper-body/workbench`.
- Ghép: `merge.py whole/out torso/out arm/out head/out`; bẫy ở `mem:decisions/upper-body-join-knowledge`.
- Dò va chạm tay với chân: `ROBOT=whole/out python docs/R&D/upper-body/checks/motion/hunt.py <số gieo> 40`.

## Blockers / Risks
- Dò tư thế là tìm, không phải chứng minh hết chạm. Đổi hình mảnh nào ở tay, chân, hông thì chạy lại `gaps.py` và `hunt.py`.
- Dây chưa vẽ: đường từ ống đế lên bụng rộng khoảng 5 mm khi đứng yên, chưa thử khi eo và chân cử động.
- Chưa in mảnh nào. Chưa ai kiểm ma sát, dung sai in, cong vênh, đường đi 22 dây servo.
- Đường đi giữa hai tư thế được phép vẫn có thể chạm; chưa có phần mềm dò đường.
