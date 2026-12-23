# Checkpoint: researcher — 2026-12-23

## What was done
- Chân đứng thẳng khớp concept (22/12): 96,8 % viền, 91,5 % màu; hông theo chân phải ảnh chếch trước. Báo cáo 09.
- Khung chân sửa lại: gối và cụm đẩy cổ chân mới, khung đạt 100/20/10. Báo cáo 10 (khung cũ), 11 (khung mới).
- Chân đủ giáp: gối −3 đến 90°, cổ chân ±18° × ±9° cùng lúc; đã kiểm bằng chương trình thứ hai. Báo cáo 12.
- Đã giao builder (Danny cho phép) và báo từng đợt: `leg-straight/HANDOFF.md`, `leg-sliding/RESULT.md`.

## Danny quyết (nói trực tiếp với researcher, 23/12)
- Góc được lệch tối đa 10 % (tối thiểu 90/18/9). Chấp nhận lộ khung khi chuyển động.
- Chỗ vướng thì khoét sâu thêm; giáp trượt để bước nghiên cứu sau. Ghi mọi chỗ khoét.
- Bản đầy đủ: `docs/R&D/leg-straight/DECISIONS.md` mục 6–14.

## Files changed
- `docs/R&D/09…12-*.md`, `README.md`, `leg-straight/` (bản giao, không sửa nữa), `leg-sliding/` (bản mới nhất), `sources/ankle-horn-and-ball-cups.md`. Chưa commit.

## Current state
- Mẫu mới nhất: `docs/R&D/leg-sliding/build/out/` (116 khối). Chưa in, chưa thử tải.
- 17 chỗ chờ giáp trượt: `leg-sliding/OPEN-FOR-SLIDING.md`; hai hướng gối và hai hướng cổ chân đã thử: `leg-sliding/studies/`.

## Next steps
- Đã đề xuất Danny: khung chậu và servo hông trước, giáp trượt sau. CHỜ DANNY trả lời.
- Builder chép bản ghép vào leg4_L; hỏi thì trả lời ngay.

## Blockers / Risks
- Góc gần như không còn dư, không có chốt chặn: phần mềm phải khoá. Servo gối 1,30 lần ở 6 V.
- Một STS3032 kéo thẳng không đủ lực ở hông (0,56 lần định mức khi chân đưa ngang).
- Chưa có nguồn mua tay quay 20 răng Ø3,95 có bi ở 9,4 mm và chén bi 3 mm.
- Serena không tự nối vào phiên sau lần khởi động lại máy 22/12 (quá 30 giây). Gõ `/mcp` để nối lại. Checkpoint này ghi qua một server Serena chạy riêng.
- Máy đặt tự ngủ sau 1 giờ (kiểm 22/12): việc dài phải giữ máy thức.
