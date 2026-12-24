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

- **Bộ hai chân `docs/vipla/armors/Tusker/legs4/` (README ở đó): TẠM DỪNG** vì `mem:decisions/no-glue-no-screws`. Đã có: STL + 7 bàn in, 2 tệp Blender (tách lớp, lắp ráp 136,8 s), kịch bản nháp. Chưa có: bản vẽ in PDF, clip cuối. Công cụ `docs/vipla/tools/legs/`; `make_print.py` tự từ chối khi mẫu còn vít hoặc keo (hiện 52 khối mỗi chân).
- Blender: gốc vật đã dời về giữa khối (sửa lỗi mảnh hiện ra ở sát mép khung); khung xương không còn trôi trong S01–S02. Đã gửi Danny video xem trước 28 giây (S01, S11, S12), Danny trả lời "ổn rồi". Danny yêu cầu video chân nối tiếp showreel 21/12 thành một câu chuyện: đã viết hướng dẫn vào `legs4/video/kich-ban.md` và giao content-creator viết lời.
- Researcher nhận đủ 4 yêu cầu bàn giao của leg-snap (giữ tên khối, giữ go/stage/bent, đánh dấu bước ngàm biến dạng).
- Serena: thêm `mem:decisions/video-and-machine-rules`, bổ sung INDEX, thư leg-concept-match chuyển sang resolved. Chưa commit.

- Đoạn lắp ráp kiểu bom tấn ĐÃ XONG, 70,07 s, có bullet time giới thiệu 3 servo (Danny yêu cầu): `legs4/video/clips/lap-rap-co-chu.mp4`, `lap-rap-khong-chu.mp4`, `lap-rap-sfx.wav` (thư mục clips không lên git). Đã gửi Danny, chờ duyệt. Mốc: `legs4/video/assembly-events.json`. Số servo: `servo-panels.json`, đã đối chiếu datasheet.
- Đã xuất nốt bốn clip không tiếng: `mo-dau` 6 s, `ket-va-sua` 30,5 s, `chuyen-dong` 16 s, `ket-thuc` 10 s. Kiểm: đủ khung, không khung đen, chỉ có một chỗ cắt chủ ý (khung 811 của ket-va-sua). Đã báo content-creator. PNG gốc còn trong scratchpad, xoá sau khi Danny duyệt.
- `ket-va-sua.mp4` đã dựng lại khung 265–675: bản đầu mất màu đỏ vì Cycles giữ dữ liệu cũ (`use_persistent_data`) khi vật phát sáng bật tắt. Cảnh này phải dựng với `render_frames.py --fresh`. Đã so khung mẫu các clip khác: khớp.
- Content-creator đã ghép bản nháp tập 2 (`legs4/video/out/vipla_ep2_legs_draft.mp4`, 143,6 s) bằng clip cũ, đang ghép lại bằng clip mới.
- Danny ĐÃ DUYỆT cả bốn (bullet time, lấp lỗ vít trên hình, hai câu đọc, nền tối cả tập) và góp ý bố cục mảnh chờ, xem `mem:decisions/video-and-machine-rules`.
- **Video chân XONG BẢN CUỐI (21:13), chờ Danny xem.** Kiểu blueprint, máy quay đi từng điểm dừng (`mem:decisions/leg-video-blueprint`). Danny chốt dùng vỏ ống chân liền một khối cho video. `legs4/video/clips/`: `lap-rap-*` 95,23 s (156 mảnh, 140 cú đóng), `mo-dau` 6 s, `ket-va-sua` 30,5 s, `chuyen-dong` 16 s, `ket-thuc` 10 s. Kiểm: đủ khung, tiếng −17,5 LUFS, đỉnh −1,3 dBFS. Đã báo content-creator ghép draft 3. Lưới lấp lỗ vít dùng bản đã kiểm gần nhất; vòng sửa cuối bị dừng nên còn vài viền nắp rất mờ ở góc sát.
- Mẫu in: Danny đã duyệt hình ống chân hai nửa (theo lời researcher), áp dụng cho cả mô hình (`mem:decisions/armor-split-halves`). KHÔNG đọc/nhập `docs/R&D/lower-body/out` tới khi researcher báo xong (`changes.json`).
- Đã nêu với Danny, chưa trả lời: câu đọc "Không một con vít" chưa đúng với mẫu trong video (34 vít ẩn mỗi chân); nên đăng sau khi mẫu không vít xong.

- Quy trình làm video lắp ráp đã ghi thành chuẩn: `docs/vipla/standards/assembly-video.md`, `mem:decisions/assembly-video-workflow`. Bản nháp 4 của tập 2 (`legs4/video/out/vipla_ep2_legs_draft4.mp4`, 168,79 s) đang chờ Danny xem.
- **Logo mới của Danny** (chữ V từ hai mảnh khớp bấm): Danny giao làm đoạn diễn hoạt 3D 11 giây, tự chọn màu, hình, tiếng, làm một lần rồi gửi. Mã ở `docs/vipla/tools/brand/`, kết quả và cách dựng lại ở `docs/vipla/brand/logo/v2/README.md`. Chưa quyết: có thay logo chung và màn kết tập 2 không. Bản 1 đã dựng xong và gửi Danny (22:55), chờ góp ý; khung gốc 2,1 GB ở `scratchpad/lf`, xoá sau khi duyệt. Lưu ý kỹ thuật: `mathutils.noise.noise_vector` cho số khác nhau ở mỗi lần mở Blender, dùng `noise.noise` thì dựng lại từng đoạn mới khớp.

## Next steps
- Danny góp ý đoạn logo → sửa; nếu duyệt thì báo content-creator thay màn kết tập 2 (`make_ep2.py`, cảnh "logo").
- Danny duyệt clip → xoá PNG `scratchpad/n` và `ani*`.
- Khi researcher báo xong: nhập mẫu mới, tự kiểm va chạm và thứ tự lắp, sinh lại bản in, bản vẽ PDF, Blender.
- Researcher báo `docs/R&D/leg-snap/` xong (94 khối, còn 4 vít hông) nhưng KHÔNG chép bản đó: chờ `docs/R&D/lower-body/out` (hai chân + hông chậu, đã kiểm độc lập), researcher sẽ nhắn. Khi có: chép vào leg4_L (hoặc bản mới), kiểm riêng, rồi sinh lại bản in, Blender, video theo README của legs4. Sau đó mới làm bản vẽ PDF và giao content-creator.
- Thư: `mem:comms/active/builder-to-researcher-leg-snap`, `mem:comms/active/builder-to-content-creator-leg-video`.

## Blockers / Risks
- Góc mục tiêu đã chốt (`mem:decisions/leg-concept-match-adopted`). Chưa có nguồn mua tay quay 20 răng có bi ở 9,4 mm và chén bi 3 mm. ankle_core mỏng < 0,4 mm cạnh thanh dưới.
