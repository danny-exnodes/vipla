# Quy trình làm video lắp ráp (Danny, 2026-12-23) — DÙNG CHO MỌI TẬP SAU

**Lời Danny, nguyên văn:** "em ghi lại kiến thức và quy trình làm video này để những lần sau áp dụng theo y vậy nhé"

**Tài liệu đầy đủ, đọc trước khi làm:** `docs/vipla/standards/assembly-video.md` (kiểu hình, 12 bước, thông số, thời gian, chia việc, lỗi đã gặp, phần phải viết lại cho cụm mới).
**Bản mẫu:** tập 2, `docs/vipla/armors/Tusker/legs4/video/`. **Lệnh gộp:** `docs/vipla/tools/legs/cine.sh` (build, sheet, preview, render, encode); soát clip: `scan_clip.py`.

## Điều không được bỏ
1. Kiểu hình: nổ tung → bullet time servo → bản vẽ xanh → ráp từng mảnh → cụm hoàn chỉnh. Máy đứng yên khi ráp, đi và phóng tới chỗ ráp; không tự xoay 360°.
2. Giáp ráp trực tiếp lên khung xương, theo hướng lắp thật; thấy được chỗ khoá.
3. Danny duyệt bản xem thử (nửa kích thước, có tiếng) TRƯỚC khi dựng bản cuối; duyệt lời đọc TRƯỚC khi sinh giọng.
4. Clip và tệp mốc giây cùng một lần dựng; lời bám tên điểm dừng, không gõ giây tay.
5. Đo tiếng bằng đỉnh thật trên tệp MP4 cuối, ≤ −1 dBFS.
6. Ưu tiên GPU, tối đa 2 tiến trình CPU.

## Liên quan
`mem:decisions/video-and-machine-rules` (lời Danny về hình và máy), `mem:decisions/leg-video-blueprint` (quá trình duyệt kiểu blueprint), `mem:decisions/armor-split-halves` (cảnh ráp giáp hai nửa chưa dựng, phải duyệt lại).
