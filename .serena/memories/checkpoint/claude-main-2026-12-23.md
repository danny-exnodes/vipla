# Checkpoint: claude-main (builder) — 2026-12-23

## What was done
- Nhận khung chân mới của researcher (`docs/R&D/11-leg-frame-redesign.md`, `leg-straight/HANDOFF.md`), chép vào `docs/vipla/armors/Tusker/vpii-modular/leg4_L`, kiểm độc lập.

## Files changed
- leg4_L (STL, kinematics, build-order, README, check.json); tools/armor-modules/check_leg4.py, check_leg4_motion.py (mới).

## Current state
- Khung + servo: 45/45 tư thế không chạm (gối −5…100°, cổ chân ±20°, nghiêng ±10°). Tĩnh: 112 khối kín, 1 cặp ép chốt 0,285 mm³. Đủ giáp vẫn kẹt.
- 16 bước lắp đi cong/bấm khớp builder chưa kiểm lại.

- Researcher xong phần gối (`docs/R&D/leg-sliding/knee-only/`, 117 khối): builder kiểm riêng −4…91° sạch, chạm ở 92°. CHƯA chép vào leg4_L, chờ bản ghép cổ chân. Researcher ghi Danny cho lệch góc 10 % (gối ≥ 90°), chấp nhận lộ khung khi chuyển động (`leg-straight/DECISIONS.md` 12–14). Ảnh/video: `vpii-modular/renders4/`. `front_plate` 8,6 % bề mặt mỏng < 0,5 mm.
- Kiểm bản khác bằng biến `LEG4_DIR`, `LEG4_OUT`.

- Bản ghép gối + cổ chân (116 khối, `docs/R&D/leg-sliding/RESULT.md`) ĐÃ chép vào leg4_L, kiểm riêng đạt: gối 90°, cổ chân ±18°, nghiêng ±9°, cả kết hợp. Đã gửi Danny ảnh/video `renders4/leg4_motion.*`.

## Next steps
- Chờ Danny chọn: in thử cụm nhỏ trước, hay làm hông + khung chậu, hay che 17 chỗ hở. Builder đề xuất làm hông + khung chậu (máy in chưa về).

## Blockers / Risks
- Góc mục tiêu đã chốt (`mem:decisions/leg-concept-match-adopted`). Chưa có nguồn mua tay quay 20 răng có bi ở 9,4 mm và chén bi 3 mm. ankle_core mỏng < 0,4 mm cạnh thanh dưới.
