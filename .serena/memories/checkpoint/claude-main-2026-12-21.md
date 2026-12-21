# Checkpoint: claude-main — 2026-12-21

## What was done
- Danny: chỉ dùng chốt (không keo), tạm bỏ servo ua_yaw, cho làm giáp trượt (spec docs/superpowers/specs/2026-12-20-sliding-armor-design.md).
- joint_armor.py: gối = vành tròn xoay lồng nhau (đùi R0, ống chân R0−1,7) + mảnh nửa góc (follow ratio 0,5) + đĩa che hai bên; khuỷu = chỉ vành lồng nhau. Khớp follow: kin_check/render/build_frame hiểu "follow".
- place_modules: ZONE_MIN/ZONE_KEEP (servo dời đi ngoài vùng gối/khuỷu). build_frame: --caps, lỗ chỉ khi gốc cột trong khối giáp, vùng trụ đỡ (EXT) bị quét thì bỏ lỗ, khoét lại sau khi nối/cắt.
- pin_fix.py (chốt theo từng mảnh) + blade_fix.py (dựng lại ngà). Bỏ 2 mảnh uarm_*_py (không đặt được chốt).
- Kết quả: verify 8/8 ĐẠT (0 va chạm, không keo, có ngà); khung 0 va chạm 290 tư thế (gồm mảnh gối); độ chính xác 83,2 % (không ngà), 81,9 % có ngà. Ảnh renders/views_sheet, poses_sheet, knee_side.
- Nghiên cứu Dust (agent): docs/vipla/research/2026-12-20-dust-research.md — không dùng (CC BY-NC).

## Next
- Còn lỗ mất: vai (giáp vai treo trên yoke kiểu Gunpla), thanh gót chân lộ, dải cổ, mặt sau gối. Song song hoá make_shell theo khâu (chờ Danny duyệt). GIF + báo cáo cập nhật.

## Risks
- make_shell ~70 phút, đỉnh RAM ~80 GB. pin_fix/blade_fix sửa trực tiếp file sau make_shell: chạy lại make_shell phải chạy lại cả hai.
