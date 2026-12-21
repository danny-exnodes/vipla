# Checkpoint: claude-main — 2026-12-21

## What was done
- Danny: chỉ dùng chốt (không keo), tạm bỏ servo ua_yaw, cho làm giáp trượt (spec docs/superpowers/specs/2026-12-20-sliding-armor-design.md).
- joint_armor.py: gối = vành tròn xoay lồng nhau + mảnh nửa góc (follow 0,5) + đĩa che hai bên; khuỷu = chỉ vành. kin_check/render/build_frame hiểu "follow".
- place_modules ZONE_MIN/ZONE_KEEP; build_frame --caps, lỗ chỉ khi gốc cột trong khối giáp, EXT bị quét thì bỏ lỗ.
- pin_fix.py + blade_fix.py. Bỏ 2 mảnh uarm_*_py (không đặt được chốt).
- Kết quả: verify 8/8 ĐẠT; khung 0 va chạm 290 tư thế; chính xác 83,2 % (không ngà) / 81,9 % có ngà.
- Đã báo cáo Danny. Danny DUYỆT (21/12): song song hoá make_shell theo khâu (3–4 tiến trình) rồi làm giáp vai.
- Kiểm tra ổ C (còn 26 GB trống): pagefile.sys 37 GB (PeakUsage 38 GB) — do tiến trình của ta đỉnh 80–97 GB RAM, Windows tự nới pagefile; khởi động lại máy sẽ thu lại. Temp của Claude ~1 GB. Còn lại không phải do dự án: Comfy-Desktop 189 GB (mô hình ComfyUI, không đổi 7 ngày), Docker 52 GB, Zalo 37 GB, uv cache C 9,5 GB (dự án dùng env/uv-cache trên D).

## Next
- make_shell song song theo khâu, giới hạn RAM tổng (tránh nới pagefile), TMP trỏ về en-gunpla/env/tmp.
- Giáp vai trượt kiểu Motor Nuclear; che thanh gót/vai; dải cổ, mặt sau gối, eo. Sau đó GIF, PDF bản vẽ, plates, báo cáo.

## Risks
- make_shell ~70 phút, đỉnh RAM ~80 GB/tiến trình đơn → song song phải tách theo khâu nhỏ. pin_fix/blade_fix sửa file sau make_shell: chạy lại make_shell phải chạy lại cả hai.
- Ổ C chỉ còn 26 GB, ổ D 18 GB: theo dõi dung lượng khi xuất render.
