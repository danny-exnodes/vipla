# Checkpoint: claude-main — 2026-12-19

## What was done
- Resin: Hunyuan3D concept → `fit_concept.py` → `make_shell.py` → `resin_plates.py` + PrusaSlicer. Giáp vòng 4 trên VPI: visual 47,3 %. Trần giáp cứng trên VPI 81 % → không đạt cổng 90 % (`mem:decisions/fidelity-gate-90`).
- Claude chịu trách nhiệm khung (`mem:decisions/frame-ownership`). Khung mới **VPII** sinh từ concept; spec + kế hoạch 7 bước trong `docs/superpowers/`.
- Bước 1 xong: `tools/frame/skeleton.py` → `frames/VPII/skeleton.json`, `concept.stl`.
- Bước 2 xong (bản đầu): `tools/frame/modules.py` (direct / hinge / pod); mô-đun kín, thân servo không chạm hộp. Horn, trục ra, ổ đỡ còn giả định.
- Bước 3 xong ở tư thế nghỉ: `tools/frame/place_modules.py` → `frames/VPII/joints.json`, `modules_fit.md`, `modules_sheet.png`. 24/24 khớp vừa ≥ 95 % (min 96,1 %) trong concept co 3,5 mm, chồng ≤ 0,7 %; 15 direct + 9 remote (gối, cổ chân pitch, cổ pitch, khuỷu, cổ tay, vai roll). Remote = bản lề 14 mm + servo dời vào khâu, chuỗi bánh răng m0,5 Ø12 tỉ số 1 (hoặc trục nối cho cổ tay). Đặt khớp khó trước + 2 lượt đặt lại; bên trái là gương.

## Files changed
- Mới: tools/frame/modules.py, place_modules.py, render_modules.py; frames/VPII/joints.json, modules_fit.md, modules_preview.stl, modules_*.png, modules_sheet.png. Sửa: frames/VPII/README.md.

## Current state
- Chưa in gì (đúng yêu cầu). Chưa kiểm va chạm khi cử động.

## Next steps
- Bước 4: thân khâu từ concept co vào, nối mô-đun, trừ vùng quét; khung–khung không va chạm qua 134 tư thế (tầm quay VPI).
- Bước 5–7 theo kế hoạch.

## Blockers / Risks
- Cổ chân pitch dùng chuỗi 8 bánh răng: độ rơ cộng dồn (ước ~4°, chưa đo) → cần in thử; phương án thay đai răng nhỏ.
- Kích thước horn/trục ra servo phải đo thật. Dung sai resin chưa in thử. Mô-men khi dời servo (Danny cho giả định đủ).
