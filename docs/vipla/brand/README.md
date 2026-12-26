# Logo VIPLA

Logo chính thức cho mọi thứ làm từ ngày 2026-12-24 (Danny duyệt): chữ V ghép từ hai mảnh khớp bấm, dưới là chữ VIPLA.

Cách dùng đầy đủ, có hình: [`guideline/VIPLA-logo-guideline.pdf`](guideline/VIPLA-logo-guideline.pdf) (bản đầu, 24/12/2026: 2D, 3D, đơn sắc, có màu, mockup). Hai màu vàng và phông Be Vietnam Pro: Danny duyệt ngày 24/12/2026. Cỡ nhỏ nhất vẫn là đề xuất, chờ bản in thử.

## Dùng tệp nào

Tất cả nằm trong [`logo/v2/files/`](logo/v2/files/), nền trong suốt.

| Cần gì | Nền sáng | Nền tối |
|---|---|---|
| Logo đầy đủ: bìa tài liệu, bao bì, trang giới thiệu | `vipla-logo_dark.svg` / `.png` | `vipla-logo_white.svg` / `.png` |
| Chỉ chữ V, khung vuông: ảnh đại diện, biểu tượng, dấu nhỏ trên mảnh in | `vipla-mark_dark.svg` / `.png` | `vipla-mark_white.svg` / `.png` |
| Bản có màu (mảnh phải vàng): ưu tiên khi in được từ hai màu | `…_color-light.svg` / `.png` | `…_color-dark.svg` / `.png` |
| Một màu vàng: ép nhũ, mạ, đồng | `…_gold.svg` / `.png` | `…_gold.svg` / `.png` |
| Logo 3D, nền trong suốt | [`guideline/3d/`](guideline/3d/) `vipla-logo_3d-….png`, mô hình `vipla-logo_3d.glb` | như bên trái |
| Mockup trên hộp và vật liệu | [`guideline/mockup/`](guideline/mockup/) | |
| Kết video | | `vipla-logo-sting_v2.mp4` (11 giây, nhạc Danny chọn ngày 24/12/2026; từ 25/12/2026 chỉ còn trên Drive, thư mục `VIPLA`, tên `logo-cutscene_demo_c-ost.mp4`) hoặc ảnh tĩnh `vipla-logo-sting_v1_still.png`. **Đăng công khai phải ghi "nhạc do AI tạo"**; không ghi được thì dùng `vipla-logo-sting_v1.mp4`, cũng trên Drive |

- Ưu tiên SVG: phóng to bao nhiêu cũng nét. PNG dành cho nơi không nhận SVG.
- Rộng dưới 20 mm (đắp nổi, khắc: 30 mm) hoặc 64 điểm ảnh thì dùng chữ V, vì chữ VIPLA không còn đọc rõ.

## Giữ nguyên

- Không vẽ lại, không sinh bằng AI, không kéo méo, không nghiêng, không đổi khe giữa hai mảnh.
- Màu: đen `#131418`, trắng `#FFFFFF`, vàng đậm `#B5832A` trên nền sáng, vàng sáng `#D9A63F` trên nền tối. Vân carbon chỉ dùng cho logo 3D.
- Chừa khoảng trống quanh logo ít nhất bằng đường kính đầu chốt tròn (14 % bề rộng chữ V). Lề có sẵn trong tệp nhỏ hơn mức này.
- Phông chữ đi cùng: Be Vietnam Pro (giấy phép SIL OFL 1.1, tệp ở `guideline/fonts/`), Danny duyệt ngày 24/12/2026. Chữ VIPLA trong logo là hình vẽ riêng, không gõ lại bằng phông.

## Còn thiếu

- Chưa tra cứu nhãn hiệu cho logo và tên VIPLA: `?`.
- Mã màu in CMYK và Pantone cho hai màu vàng: `?`, chọn theo bảng màu thật và bản in thử của xưởng.

## Logo cũ

Các tệp `logo/vipla-logo_a…d_*.png` (2026-12-21, sinh bằng AI) chỉ giữ làm tư liệu, không dùng cho thứ gì mới. Video và tài liệu đã đăng trước ngày 2026-12-24 thì để nguyên.

## Xuất lại

```bash
source env/activate.sh
"$VIPLA_PY" docs/vipla/tools/brand/make_logo_files.py     # ảnh gốc → 20 tệp trong logo/v2/files, tự kiểm độ lệch
"$FILM_BLENDER" -b --factory-startup -t 4 -P docs/vipla/tools/brand/mockups.py -- env/cache/brand/f all    # mockup và ảnh 3D
"$VIPLA_PY" docs/vipla/tools/brand/make_guideline.py env/cache/brand/f      # sổ hướng dẫn PDF
```

Mặt hộp trong mockup là `docs/vipla/tools/brand/box_art.html`, chụp bằng Chrome cỡ 2640 x 3280 ra `guideline/art/box_art.jpg`. Cỡ hộp chỉ để minh hoạ, cỡ thật: `?`.
