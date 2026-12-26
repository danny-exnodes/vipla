# Checkpoint: content-creator — 2026-12-25 (11:20)

## What was done
- Đêm 24→25/12: dựng phim 126 giây, clip múa võ, clip lắp ghép; gửi Danny 06:09.
- Khoảng 11:00 Danny: "video ko đạt, thôi bỏ đi em", bảo dọn mọi nguồn của phim robot đánh quái vật và video logo.
- **Đã xoá hẳn**, theo lời Danny "xoá đi, rồi empty toàn bộ thùng rác luôn nha": mọi nguồn của phim (khoảng 17 GB), video logo v1, v2 và các bản demo A, B, B2, C. Đã dọn sạch Thùng rác Windows ở cả hai ổ, gồm vài mục cũ ngày 17 và 18/12 (`runner_kit.zip`, `khung_mkII.zip`, `out`, ba thư mục rỗng).
- Trước khi xoá v2 đã thấy bản y hệt trên Drive (cùng dung lượng 23.777.894 byte, tên `logo-cutscene_demo_c-ost.mp4`).
- Trả lời researcher về lớp bọc khung TB-I (góc nhìn làm phim).

## Files changed
- Sửa cho khỏi trỏ vào tệp đã bỏ: `postfx/library_index.py`, `library/README.md` (sinh lại), `library/sfx/catalog.json`, `brand/README.md` (một dòng), `brand/logo/v2/README.md` (hai dòng).

## Current state
- Ổ D trống 25,2 GB, ổ C trống 47 GB (11:11).
- Giữ nguyên: nhạc phim đã duyệt, thư viện tiếng động, hiệu ứng hình, ảnh tĩnh và tệp logo.
- Không có gì của phiên này đang chạy; card trống.

- Danny đồng ý gỡ 20 tệp của phim khỏi GitHub: đã commit và push `e2d8e72` (chỉ 20 tệp ấy, nhánh `main`), đã kiểm `origin/main` không còn tệp nào. Bản cũ vẫn xem được trong lịch sử, commit `6dd3586`.

## Tập 3 "The Body" (từ 12:20)
- Danny giao: "tiếp tục lên kịch bản rồi dựng tập 3 cho Tusker", dựng các module còn lại, dùng nhạc nền chính thức, logo 2D và 3D chính thức, "không đưa phần dựng video vào".
- Đã viết kịch bản và lời: `docs/vipla/armors/Tusker/whole-robot/video/kich-ban.md`, `vo-lines.json`. Tập dài 127 giây, bằng đúng bài "Người gác thành phố", cú khớp theo lưới 120 BPM. **Chờ Danny duyệt lời**; chưa sinh giọng, chưa dựng cảnh.
- Bảng phân cảnh 10 khung dựng từ mẫu thật đã gửi Danny. Script và ảnh: `env/cache/ep3/` (không vào git). 10 khung 1600 × 900 mất 25 giây cả nạp lưới. Blender không cho ghi ảnh ra ổ C, phải ghi vào `env/cache` trên ổ D.
- Đã báo builder: chỉ đọc lưới ở `env/cache/whole-robot/drawings`, nhờ báo trước khi chạy lại `view_prep.py`.

- **Bản 2 (chiều 25/12):** Danny: "bỏ qua các vấn đề kỹ thuật về servo đi em, tập trung showoff sản phẩm của mình". Đã viết lại toàn bộ lời (26 câu, khoảng 49 giây), bỏ servo, bỏ cảnh kiếm chạm lưng và 26 điều cấm; bảng phân cảnh 12 khung đã gửi Danny. Vẫn **chờ Danny duyệt lời**.
- **Suno:** Danny muốn thử làm lại OST bằng Suno. Kết quả tìm hiểu ở `mem:decisions/postfx-sound-and-vfx`. Ba lời mô tả đã soạn: `docs/vipla/tools/postfx/requests/suno-ost.json`. Chờ Danny đăng ký và đăng nhập; chưa tạo bài nào.

- **13:35, cập nhật:** Danny **duyệt lời bản 2** và cho sinh giọng: 26 câu Hải Đăng ở `whole-robot/video/vo/` (WAV không vào git; E3-11 và E3-23 dùng bản đọc seed 77 vì bản đầu bị vỡ tiếng). **Suno tạm dừng** "đến khi anh có thông báo mới"; tập 3 dựng trên OST bản 4 chính thức. Danny giao một đội tìm hiểu, cài và học **ACE-Step 1.5 XL**, so với MiniMax: workflow `wf_d26d395e-e77` đang chạy, thư mục làm việc `env/cache/ace-xl`.
- **Cảnh tập 3:** bộ công cụ mới `docs/vipla/tools/body/` (bảng thứ tự chạy ở `docs/vipla/standards/assembly-video.md` mục 6). Va chạm lưới sạch ở 17 thời điểm; robot đủ trong khung ở mọi đoạn phải thấy đủ. Bản xem thử nửa cỡ: khung ở `env/cache/ep3/preview`, logo 3D ở `env/cache/ep3/logo50`, tiếng `env/cache/ep3/tieng.wav`.

## Next steps
- **15:25:** đã gửi Danny bản xem thử có tiếng `env/cache/ep3/thu/tap3_xem-thu.mp4` (127 giây, 720p, 26,8 MB). Đã soi: đủ 3.480 khung, chuyển cảnh chỉ ở các mốc định trước, không khung đen hay đứng hình ngoài ý muốn; mọi câu lời hơn nền ít nhất 9,2 dB trong dải 300–4000 Hz (`sound.py` tự hạ dải giữa của nền dưới câu yếu). **Đang chờ Danny duyệt; chưa duyệt thì chưa dựng bản cuối 1080p.** Ổ D trống 71 GB.
- **16:30:** đội ACE-Step XL xong; kiến thức ở `mem:decisions/postfx-sound-and-vfx`. Đã gửi Danny ba bản và một tệp so sánh, **chờ Danny nghe**. Danny chọn bản nào thì mới đổi nhạc tập 3 (`EP3_NHAC` trong `sound.py`; mốc hình giữ nguyên vì cùng 127 giây, 120 BPM). `env/cache/ace-xl` nặng 4,1 GB, xoá bản thử khi Danny đã chọn.
- **19:05, TẬP 3 XONG:** Danny duyệt bản xem thử, nguyên văn: "duyệt, ra bản 1080 đi, ost ko đổi nhé". Nhạc giữ OST bản 4; không chọn bản ACE-Step nào. Hai mục "đang chờ Danny" ở trên coi như đã khép.
  - Bản nét nhất: `env/cache/ep3/tap3_1080p.mp4` (H.264, 208 MB). Bản gọn đã gửi Danny: `env/cache/ep3/tap3_1080p_gon.mp4` (HEVC, 30,8 MB).
  - Đã đo cả hai: 1920 × 1080, 3.810 khung, 127,0 giây, −14,1 LUFS, đỉnh −1,2 và −1,3 dBFS. Khung đen chỉ ở đầu và cuối, đứng hình chỉ lúc logo 2D, chuyển cảnh trùng bản đã duyệt.
  - Khác bản xem thử: dòng "3D SIMULATION" sang cột trái; tia lửa và vòng sáng tắt mượt; hết vệt sáng góc trái dưới.
  - Dựng 3.480 khung robot (64 mẫu) mất 87 phút, ghép 5 phút rưỡi.
  - Chưa đăng, chưa đưa lên Drive: chờ Danny bảo. Bài đăng phải ghi nhạc có phần làm bằng AI.
- Chưa commit: `tools/body/`, tài liệu tập 3, các tài liệu ở mục "Files changed" và bộ nhớ Serena.

## Blockers / Risks
- Mã chạy H3 và nâng 2K chưa từng commit nên đã mất; bài học còn ở `mem:decisions/cutscene-robot-film`.
