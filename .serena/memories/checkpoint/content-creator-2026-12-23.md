# Checkpoint: content-creator — 2026-12-23

(Viết ngày 24/12 vì Serena mất kết nối suốt ngày 23/12.)

## What was done
- Danny giao content-creator làm đạo diễn tập 2 (video lắp chân, nối tập 1): "giao toàn bộ cho em làm đạo diễn, không cần hỏi anh. lưu ý trao đổi với bên builder nhé". Không gồm: đăng ra ngoài, xoá dữ liệu của người khác, dịch vụ trả tiền.
- Viết lời đọc tập 2 (Danny duyệt; giữ câu "Không một con vít", phương án B), thu giọng Hải Đăng bằng VieNeu-TTS.
- Viết `docs/vipla/tools/showreel/make_ep2.py`: ghép clip của builder + chữ + lời đọc + tiếng động; mốc lời lấy từ `assembly-events.json`; tự dừng nếu thời lượng, tên điểm máy quay, số mảnh hoặc tệp giọng lệch.
- Bản duyệt: `docs/vipla/armors/Tusker/legs4/video/out/vipla_ep2_legs_draft4.mp4` (168,79 s, 1080p30, −14,6 LUFS, đỉnh thật −1,4 dBFS). Danny: "đẹp rồi".
- Viết bài đăng Facebook ngắn, giao bản 1080p cho Danny qua ngrok (Cloudflare quick tunnel hôm đó không lên DNS).
- Ghi quy trình vào mục 7 của `docs/vipla/standards/assembly-video.md` (xem `mem:decisions/assembly-video-workflow`).

## Files changed
- Tạo: `docs/vipla/tools/showreel/make_ep2.py`; `legs4/video/vo-lines.json`, `vo/*.wav`, `out/*`.
- Sửa (tệp của builder): `legs4/video/kich-ban.md` (phần lời đọc, mục đạo diễn), `docs/vipla/standards/assembly-video.md` (mục 4, mục 7).

## Current state
- Tập 2 xong, chưa có nhạc nền. Tập 1 cũng chưa có nhạc.
- Mẫu trong video còn 34 vít ẩn mỗi chân; lời vẫn nói "Không một con vít" theo quyết định của Danny. Có cờ `--no-screw-line` nếu cần bỏ câu đó.
- Video giữ vỏ ống chân liền khối (Danny chốt), mẫu in sẽ chia hai nửa.

## Next steps
- Chèn nhạc khi Danny đưa bản nhạc.
- Tập sau: làm theo `docs/vipla/standards/assembly-video.md`.

## Blockers / Risks
- Đo âm lượng phải dùng `ebur128=peak=true` trên tệp MP4 cuối; `volumedetect` báo thấp hơn đỉnh thật khoảng 1,5 dB.
- Trước khi mở đường hầm ra ngoài phải kiểm tra cổng đúng là máy chủ của mình (đã suýt trỏ nhầm cổng 8791 của phiên khác).
