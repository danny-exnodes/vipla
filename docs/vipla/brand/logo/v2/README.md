# Logo VIPLA bản 2: chữ V từ hai mảnh khớp bấm

Ý tưởng của Danny (2026-12-23): hai mảnh khớp vào nhau thành chữ V, một mảnh có ổ tròn, một mảnh có đầu cầu. Danny chốt làm logo chính thức ngày 2026-12-24. Chọn tệp nào, dùng ra sao: [`brand/README.md`](../../README.md).

| Tệp | Là gì |
|---|---|
| `vipla-logo_v2_source.jpg` | Ảnh gốc Danny đưa |
| `files/` | 20 tệp để dùng: logo và chữ V, mỗi loại năm bản (đen, trắng, vàng, có màu cho nền sáng, có màu cho nền tối), SVG và PNG; lệch ảnh gốc nhiều nhất 0,35 điểm ảnh trên ảnh rộng 1.320 |
| `logo-outline.json`, `logo-mesh.npz` | Đường viền và lưới 3D cho Blender |
| `vipla-logo-sting_v2.mp4` | **Bản dùng từ 24/12/2026.** Cùng cảnh với v1, thêm hiệu ứng và nhạc bản C do Danny chọn; 11 giây, 1920×1080, 30 khung/giây. **Không còn trong máy từ 25/12/2026** (Danny cho xoá), bản lưu ở thư mục `VIPLA` trên Drive, tên `logo-cutscene_demo_c-ost.mp4`. Nhạc có phần do MiniMax Music 3 tạo: đăng công khai phải ghi "nhạc do AI tạo" |
| `vipla-logo-sting_v1.mp4` | Bản đầu, tiếng tự tổng hợp bằng mã, không có nhạc AI; cùng độ dài và khổ hình. **Không còn trong máy từ 25/12/2026** (Danny cho xoá), bản lưu ở thư mục `VIPLA` trên Drive |
| `vipla-logo-sting_v1_still.png` | Khung cuối, dùng làm ảnh tĩnh |
| `sting-events.json` | Mốc khung của từng cú đóng, cho phần tiếng và hậu kỳ |

## Dựng lại

Lệnh dưới đây dựng bản v1. Bản v2: xem `docs/vipla/library/README.md`.

```bash
source env/activate.sh
T=docs/vipla/tools/brand; F=<thư mục khung, ngoài kho git>
"$VIPLA_PY" $T/trace_logo.py                                                       # ảnh → đường viền, lưới cho Blender
"$FILM_BLENDER" -b --factory-startup -t 4 -P $T/logo_sting.py -- $F 1-330 100 96   # dựng khung, bỏ qua khung đã có
"$VIPLA_PY" $T/logo_sting_sound.py $F/logo.wav                                     # tiếng, đọc sting-events.json
"$VIPLA_PY" $T/logo_sting_post.py $F $F/logo.wav docs/vipla/brand/logo/v2/vipla-logo-sting_v1.mp4
```

Đổi màu, vật liệu, đèn, máy quay: sửa trong `logo_sting.py` rồi dựng lại các khung liên quan. Đổi nhịp: sửa `HIT`, `CLICK`, `LET`, `SWEEP` ở đầu tệp; tiếng tự dời theo.
