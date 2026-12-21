# Hệ toạ độ, khâu và khớp

Áp dụng cho mọi STL, JSON và công cụ trong bộ tài liệu.

## Hệ toạ độ lắp ráp

- Đơn vị: mm và độ.
- Z hướng lên. Robot nhìn về +Y. +X là bên **phải** của robot.
- Đáy bàn chân ở z = 0.
- Tư thế nghỉ: mọi khớp ở 0°.
- Hậu tố `_R` là bên phải, `_L` là bên trái, tính theo robot.

Mọi STL của khung và của giáp đưa vào công cụ đều phải ở toạ độ lắp ráp, tư thế nghỉ. Hướng in do `runner.py` tự chọn, không phải toạ độ lắp ráp.

## Tên khâu (link)

Khâu gốc là `pelvis`, gắn vào giá đỡ `base`.

| Vùng | Khâu |
|---|---|
| Thân | `pelvis`, `abdomen`, `chest`, `neck`, `head` |
| Chân (mỗi bên `_R`, `_L`) | `hipyoke`, `thigh`, `shin`, `ankle`, `foot` |
| Tay (mỗi bên `_R`, `_L`) | `shyoke`, `uarm`, `uarm2`, `farm`, `hand` |
| Giá đỡ | `base` (chỉ có trong `envelopes/`) |

## Tên khớp (joint)

Tên và ID servo lấy từ `joints.json` của từng đời khung. Với VPI xem [../frames/VPI/README.md](../frames/VPI/README.md).

## Tên tư thế

Khoá trong `poses.json` là tên tư thế. Hiện là tiếng Việt không dấu (`dung_yen`, `da_chan_truoc`…) và các khung hình chuyển động `motion_f<số>`. Chưa chuẩn hoá sang tiếng Anh vì phải đổi đồng thời ở mã sinh khung bên cloud.
