# Checkpoint: claude-main (builder) — 2026-12-22

## What was done
- Danny đổi hướng: `mem:decisions/modular-armor-design`; làm mẫu MỘT chân trái, gửi rồi chờ góp ý.
- Đời 1 (một trục) → đời 2 (hai trục) → ĐỜI 3 theo góp ý mới nhất, xem `mem:decisions/leg-v2-and-rust-core`. Đời 3 ĐÃ GỬI, CHỜ GÓP Ý.
- Ba người soát độc lập (workflow review-leg-v3) tìm thêm lỗi mà phép kiểm của builder bỏ sót; đã sửa phần dáng, mép, răng, chốt các thanh, ổ cầu bàn chân.

## Files changed
- docs/vipla/tools/armor-modules/leg2.py, leg_modules.py (tham số `mod`), geo.py + geo-rs/src/lib.rs (phép LOG).
- Kết quả: docs/vipla/armors/Tusker/vpii-modular/leg2_L (STL + modules.json), renders3 (ảnh, leg3_bend.mp4).

## Current state (đo trên bản pitch 0,28)
- 47 khối (29 giáp). 0 cặp lún > 0,12 mm qua 154 tư thế; kiểm lại bằng manifold3d trên STL: chỉ f_thigh–f_kservo 0,6 mm³.
- So đời 2: bắp chân sâu 59,6 → 49,1 mm, chỗ thon 45,8 → 32,5, ngang 47,5 → 38,2; tấm đùi trước cao 50 → 72 mm, đùi sâu 73 → 62.
- Lộ khung đứng 3,2 % (sau gối 1,6 %), gối 90° 1,3 %. Giáp ~102 cm³, khung in ~49 cm³.

## Next steps
- Danny nói "gần đạt"; đã đưa chụp gối ra ngoài giáp đùi trước (0 cặp lún qua 154 tư thế, lộ khung đứng 3,19 %), gửi ảnh trực diện. bend/explode/video trong renders3 còn là bản trước thay đổi này.
- `docs/R&D/08-leg-concept-match.md` ĐÃ BỊ ĐÍNH CHÍNH: không dùng số mm và bảng SHIN/THIGH trong đó (sai tỉ lệ ảnh 12–14 %; "đùi thừa phía sau" là sai). Bản thay thế researcher đang làm ở `docs/R&D/leg-straight/`. Bốn câu hỏi builder gửi Danny dựa trên 08 đã rút lại; CHƯA dựng đời 4.
- Tối 22/12: researcher bàn giao mẫu chân đứng thẳng khớp concept, đọc `docs/R&D/leg-straight/HANDOFF.md` và `DECISIONS.md` (ghi lại quyết định của Danny: bỏ giới hạn lộ khung 2 %, chấp nhận sơn/decal, chụp gối nhỏ KHÔNG phủ lên đùi). Danny đã "duyệt" trực tiếp: `mem:decisions/leg-concept-match-adopted`. Đã nhập vào `vpii-modular/leg4_L` và kiểm độc lập bằng `tools/armor-modules/check_leg4.py` (check.json): 112 khối kín, chỉ 1 cặp chồng 0,285 mm³ (ép chốt có chủ ý), 74/88 bước tháo thông. leg4_L đã cập nhật bản sửa đùi/hông của researcher, check lại vẫn đạt. Mô phỏng xong (`docs/R&D/10-leg-motion-limits.md`; builder kiểm lại chạm gối, cổ chân: khớp): đủ giáp mọi hướng chạm trong 5°, khung cũng kẹt sớm. ĐANG CHỜ Danny duyệt sửa khung trước (thanh kéo gối, thiết kế lại cụm đẩy cổ chân) và chốt tầm góc mục tiêu; chưa nới khe hở, chưa làm giáp trượt.
- Sau khi dáng được duyệt, lắp thật: ổ cầu đầu trên thanh đẩy ở tay servo, ray + kéo cho mảnh trượt cổ chân (sfront đang không có gì giữ), tai vít servo, chốt giáp–khung, chia mảnh, dây, đỡ trục (lỗ trục má ống chân dài ~2,2 mm), thành lót mỏng 0,4–0,5 mm.
- Rồi gương chân phải → hông → toàn thân; vai bản lề (Danny đã chọn).

## Blockers / Risks
- Độ rơ bánh răng gối ±1,75° theo mô hình, cần chỉnh sau bản in thử.
- Ổ D còn ~7,6 GB. Kho công khai: không thêm ảnh/video kit của Danny vào git.
