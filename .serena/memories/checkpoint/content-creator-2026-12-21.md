# Checkpoint: content-creator — 2026-12-21

## What was done
- Showreel quá trình nghiên cứu VPII Tusker: kịch bản bản 1 (Claude), Danny viết lại lời thành bản 2 (giọng kể chuyện, chữ màn hình tiếng Anh, 8 cảnh) và chọn câu kết ba tầng "Một ý tưởng bắt đầu từ hình ảnh…".
- Claude sửa trong bản 2: `294 POSES` → `290` (theo báo cáo); thay câu kết cảnh 8 theo đề xuất của Danny.
- Ước độ dài lời: ~100 s ở 4 âm tiết/giây (mục tiêu 90–92 s).
- Nghe thử 3 giọng nam VieNeu v3 Turbo (Hải Đăng, Thái Sơn, Adam), 2 câu mỗi giọng. Hải Đăng đọc nhanh nhất (~0,82× ước), Thái Sơn chậm nhất (~1,05×).
- Logo VIPLA: Danny yêu cầu dùng Qwen. 4 hướng × 2 seed = 8 ảnh, chữ VIPLA đúng chính tả cả 8.

## Files changed
- `docs/superpowers/specs/2026-12-21-showreel-script.md` (bản 2)
- Mới: `docs/vipla/showreel/vo-lines.json`, `docs/vipla/showreel/audition/` (6 wav + log)
- Mới: `docs/vipla/brand/logo/` (DESIGN-OPTIONS.md, ledger.csv, 8 png + sidecar, `vipla-logo_sheet_v01.png`). Thư mục `brand/` là mới trong `docs/vipla/`, Danny chưa xác nhận vị trí.

## Current state
- Chưa dựng video, chưa sinh giọng chính thức, chưa có nhạc.

## Next steps
- Chờ Danny: độ dài (theo lời hay cắt lời), câu "thử sửa tiếp" cảnh 4, chú thích 9 mảnh keo, giọng, nhạc, hướng logo.
- Sau đó: sinh giọng từ `vo-lines.json`, dựng theo độ dài thật của từng câu.

## Blockers / Risks
- TTS chạy qua WSL: `MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu --exec bash /mnt/d/Projects/Danny/.tts.sh …` (venv và cache ở `D:\Projects\Danny\.venvs`, ngoài `en-gunpla/env/`; dùng sẵn của film lab, không cài mới).
- Logo AI chỉ là concept: cần vẽ lại vector và tra cứu nhãn hiệu (`?`).
- Công cụ nhạc của film lab (`tools/audio/score.py`) chưa kiểm.
