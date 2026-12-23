# geo-rs: lõi hình học Rust

Build: `bash docs/vipla/tools/geo-rs/build.sh` (Rust nằm trong `env/tools/rust`, không cài ra ngoài dự án). Python gọi qua `../armor-modules/geo.py`; tự kiểm: `"$VIPLA_PY" docs/vipla/tools/armor-modules/geo.py`.

| Việc (một chân, 2026-12-22) | Python cũ | Rust |
|---|---|---|
| Dựng hình, voxel 0,4 mm | 194 s (34 khối) | 9,3 s (45 khối) |
| Kiểm va chạm | 280 s (77 tư thế) | 2,4 s (126 tư thế, cả khung) |

Python giữ phần mô tả hình và động học; Rust tính trường khoảng cách, marching cubes, va chạm, đo che phủ.
