# resin: xếp bàn in và cắt lớp cho máy in resin MSLA

| File | Việc |
|---|---|
| `resin_plates.py` | Đặt hướng in từng mảnh (mặt ngoài lên, nghiêng 30°), xếp lên bàn theo màu, ghép mỗi bàn thành STL, gọi PrusaSlicer cắt lớp có giá đỡ tự động, đọc lượng resin, ước thời gian, vẽ sơ đồ bàn |
| `printers/msla-16k-211x118.ini` | Thông số máy và giá đỡ cho PrusaSlicer (chế độ SLA). Máy 16K khổ 211,68 × 118,37 × 220 mm. Danny chốt Elegoo Saturn 4 Ultra 16K ngày 25/12/2026; số phơi sáng trong file chỉ để tính thử |

Công cụ ngoài (bản portable, trong `env/tools/`, không cài vào máy):

| Công cụ | Phiên bản | Dùng cho |
|---|---|---|
| PrusaSlicer | 2.9.8 | Cắt lớp SLA, giá đỡ dạng cây, đế (`prusa-slicer-console.exe --datadir env/tools/prusaslicer-data`) |
| UVtools | 7.2.1 | Chuyển file `.sl1` sang định dạng của máy (Elegoo `.goo`, Chitu `.ctb`…), kiểm đảo lớp, hút chân không (`UVtoolsCmd.exe`). Bộ cả robot dùng để dò đảo và chỗ hút: `../lower-body/check_supports.py` |

## Chạy

```bash
source env/activate.sh
"$VIPLA_PY" docs/vipla/tools/resin/resin_plates.py --armor docs/vipla/armors/Tusker/resin \
    --printer docs/vipla/tools/resin/printers/msla-16k-211x118.ini --out docs/vipla/armors/Tusker/resin/plates \
    --slicer D:/Projects/Danny/en-gunpla/env/tools/prusaslicer/PrusaSlicer-2.9.8/prusa-slicer-console.exe \
    --datadir D:/Projects/Danny/en-gunpla/env/tools/prusaslicer-data
```

Đường dẫn tới PrusaSlicer phải tuyệt đối.

## Giới hạn

- Giá đỡ tự động ở đây không biết đâu là mặt ghép. Bộ cả robot dùng `../lower-body/supports.py`, tránh chốt, lỗ và ngàm theo mẫu lắp ráp.
- Thời gian in là ước lượng: số lớp × (phơi sáng + `--lift-s` giây nâng hạ) + lớp đáy. Số đúng tuỳ máy và resin.
- Hướng in là luật cố định (mặt ngoài lên, nghiêng 30°), chưa tối ưu theo diện tích giá đỡ hay hút chân không.
- PrusaSlicer xuất định dạng `.sl1` của Prusa; máy khác cần chuyển bằng UVtools.
