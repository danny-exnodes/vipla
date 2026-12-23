# Checkpoint: content-creator — 2026-12-21

## What was done
- Showreel VPII Tusker: Danny viết lại lời (bản 2, 8 cảnh, chữ màn hình tiếng Anh) và chốt ngày 2026-12-21: độ dài theo lời, giữ nguyên lời thoại, giọng Hải Đăng, logo "s1001", nhạc chèn sau.
- Claude sửa số: `294 POSES` → `290`; câu kết cảnh 8 theo đề xuất của Danny.
- Sinh giọng VieNeu v3 Turbo (Hải Đăng, đọc số kiểu Bắc); VO2 seed 11, VO8b seed 7 vì bản đầu bị vỡ tiếng.
- Viết `make_showreel.py` (Pillow + numpy + ffmpeg), dựng video 1920×1080, 30 fps, 106,9 s, chỉ có lời đọc. Điểm cắt theo lưới 128 BPM.
- Logo VIPLA: 8 concept Qwen (4 hướng × 2 seed); video dùng `vipla-logo_a_s1001_v01.png`.

## Files changed
- `docs/superpowers/specs/2026-12-21-showreel-script.md`
- Mới: `docs/vipla/tools/showreel/make_showreel.py`
- Mới: `docs/vipla/showreel/` (vo-lines.json, vo/, audition/, out/: mp4 gốc 286 MB, bản nén 17 MB, vo_mix.wav, timeline.json)
- Mới: `docs/vipla/brand/logo/` (thư mục `brand/` mới, Danny chưa xác nhận vị trí)

## Current state
- Video xong, đã kiểm khung hình từ file mp4 và mức âm (đỉnh −3,4 dB). Chưa có nhạc.

## Phiên 2 (cùng ngày)
- Danny báo nhiều khung hình cắt mất robot/concept. Dựng lại: bỏ cắt cận và phóng to, mọi ảnh đặt trọn trong vùng nhìn (`fit()`), chữ dời sang cột riêng. Bộ đếm `CUT` trong script báo 0 ảnh bị cắt trên 3206 khung. File mp4 và bản nén đã ghi đè.
- Lần dựng giữa chừng lỗi hết bộ nhớ ở giây 65; đã thêm xoá cache ảnh khi sang cảnh.

## Phiên 3 (cùng ngày): tải lên Google Drive
- Danny yêu cầu (2026-12-21) tải tư liệu và video lên Drive `VIPLA/showreel` (thư mục có sẵn, id `10uZ7knDjlLoC5sadp1EilBYnow5mgkIy`). Đã tải 51 file qua connector: kịch bản, vo-lines, timeline, script dựng, logo, và 46 file zip tư liệu (nhóm 01–08, chia phần < 7 MB).
- Connector giới hạn ~7 MB mỗi file: video gốc 284 MB và bản nén 14 MB KHÔNG tải được; đã tải bản xem trước 720p (6 MB) và `vo_mix.m4a` thay cho wav. Danny cần tự kéo hai file mp4 lên.

## Next steps
- Danny xem và góp ý; xác nhận logo là hướng a; đưa nhạc 128 BPM để chèn (mốc ở `out/timeline.json`).
- Trước khi đăng công khai: cân nhắc bỏ ảnh `tusker_frame_a_s3001_v03*.png` khỏi đoạn lướt concept (đầu giống mecha của hãng khác).

## Blockers / Risks
- Ảnh render VPII trong `armors/Tusker/vpii/renders/` đã đổi hôm nay (có mảnh gối vàng, phiên khác đang làm giáp trượt); số 86 % / 42 mảnh trong video là của báo cáo 2026-12-20, có thể lệch với hình.
- Đoạn lướt concept có 37 ảnh đơn; "~50" là tính cả 12 bảng tổng hợp.
- TTS chạy qua WSL: `wsl.exe -d Ubuntu --exec bash /mnt/d/Projects/Danny/.tts.sh …`.
- Logo AI chỉ là concept: cần vẽ lại vector và tra cứu nhãn hiệu (`?`).
