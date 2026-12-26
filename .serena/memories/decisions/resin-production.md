# Giáp in resin MSLA; mục tiêu giống concept (Danny, 2026-12-19)

Danny chọn in resin cho giáp; mục tiêu: bản in ra bộ giáp giống y concept (`armors/Tusker/concept/vipla_space_s7002_v07_e8001.png`).

Quy trình (chi tiết `docs/vipla/standards/resin-production.md`):
concept → Hunyuan3D 2.1 (khối 3D) → `tools/armor-shell/fit_concept.py` (nắn lên khung, chia theo khâu) → `make_shell.py` (style `armors/Tusker/resin/style.json`, `outer_mesh`) → `verify_shell.py --wall 0.8,1.0,1.2` → `tools/resin/resin_plates.py` + PrusaSlicer SLA (giá đỡ tự động) → in.

- Máy và resin **đã chốt 25/12/2026**: Elegoo Saturn 4 Ultra, Jamghe ABS Art Engineer; số liệu và phần còn `?`: `mem:decisions/print-materials-suppliers`. Bàn xếp theo vùng nhỏ hơn của hai bản máy, 211,68×118,37×220 (`tools/resin/printers/msla-16k-211x118.ini`).
- Pin resin: gap 0,2, sâu 3,0, da 0,6 (style "pins").
- Hướng in: mặt ngoài lên, nghiêng 30°, giá đỡ ở mặt trong.

**Giới hạn đã đo (lần 1):** nhiều khâu không gắn được vì lỗ khung bị quét/khuất (CR-002) hoặc vỏ concept quá sát mặt lỗ; chân 56 g > 45 g ở thành 1,4.
