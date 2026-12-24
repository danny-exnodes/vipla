# Checkpoint: content-creator — 2026-12-24 (cập nhật 18:05, đủ để phiên trống làm tiếp)

## Đang ở đâu
Danny vừa nhận hai tệp: **nhạc phim bản 3** và **đoạn phim thử 6 giây có chuyển động**. Chưa có câu trả lời. Không có tiến trình nền nào của phiên này đang chạy.

## Đã làm hôm nay
- Tập 2: Danny đã tải và đã đăng.
- Hậu kỳ: bộ công cụ, thư viện 24 nhạc + 70 tiếng + 23 hiệu ứng, demo cảnh logo. **Danny chọn nhạc logo bản C**; builder đã đặt thành `docs/vipla/brand/logo/v2/vipla-logo-sting_v2.mp4`.
- Nhạc phim `vipla-ost_nguoi-gac-thanh-pho`: bản 1 Danny khen "đỉnh, đúng ý anh"; bản 2 thêm bass và trống, Danny khen cú "thùng thùng" nhưng chê trống chát, như một trống đơn, bass chưa sâu; bản 3 dùng dàn trống trận kiểu viking. Cách làm và số đo: `mem:decisions/postfx-sound-and-vfx`.
- Phim ngắn: Danny cho phép vài cảnh cận. Đoạn thử 6 giây dựng xong. Chi tiết: `mem:decisions/cutscene-robot-film`.
- Researcher dọn ổ theo danh sách Danny đã duyệt (17:49), lỡ xoá vài tệp tạm mới của phiên này; đã dựng lại hết, không mất gì đáng kể. ACE-Step và Stable Audio đã xoá, cần thì tải lại bằng `get_models.py ace sfx` (hỏi Danny trước).

## Câu hỏi đang chờ Danny
1. Trống và bass bản 3 đã đúng kiểu phim viking chưa?
2. Xem đoạn thử rồi có duyệt dựng cả phim 2 phút theo kịch bản không? (chưa duyệt thì chưa dựng)

## Bước tiếp theo
- Duyệt phim → viết kế hoạch → bàn với builder → dựng từng cảnh, nén ngay, xoá khung. Cần thêm tiếng gầm quái thú.
- Chỉnh nhạc → `docs/vipla/tools/postfx/ost_saga.py` (dàn trống `DAN`, `lop_trong`, `nhuong`, `bit`, mức lớp `MUC`), chạy lại ~40 s, đo bằng `ost_drums.py`, `ost_flow.py`, chép wav và `_moc.json` vào `library/music/ost/`. Danny chọn xong thì xoá `_ban2.flac`.
- Trước khi viết lời tập sau: hỏi researcher/builder mẫu mới nhất và số mảnh.

## Tệp (tất cả chưa commit; Danny chưa yêu cầu commit)
- `docs/vipla/tools/postfx/`, `docs/vipla/tools/cutscene/`, `docs/vipla/library/`, kịch bản `docs/superpowers/specs/2026-12-24-cutscene-bao-ve-thanh-pho.md`.
- Thư mục tạm `<scratchpad>/film2` (cảnh Blender, chuyển động, lửa) và `<scratchpad>/ost/fin6`: mất thì dựng lại khoảng 3 phút theo README của `tools/cutscene`.
- `env/models/audio/` (MiniMax 11,4 GB + CLAP 0,7 GB): giữ tới khi Danny chốt nhạc.

## Lời dặn của Danny còn hiệu lực
- Video mới: gửi kịch bản duyệt trước; sau đó tự quyết việc dựng nhưng phải bàn với builder. Luôn hiện đủ robot (trừ vài cảnh cận trong phim ngắn), chữ không đè robot. Không nói robot đã in hay tự đi được; ghi "3D SIMULATION · NOT PRINTED YET".
- Cài đặt chỉ trong `en-gunpla/env/`; ổ D giữ ≥ 6 GB (đang ~28 GB). Tải tệp phải hỏi trước. Nhạc MiniMax khi đăng công khai phải ghi do AI tạo.

## Rủi ro
- Agent không nghe được, chỉ đo; Danny là người chấm.
- `docs/vipla/library/` chưa commit: mất là phải làm lại.
