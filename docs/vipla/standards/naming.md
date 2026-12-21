# Quy ước đặt tên

Chốt ngày 2026-12-18 (Danny).

## Tên sản phẩm

Format: `VP<số La Mã> <Mật danh giáp>`, ví dụ **VPI Tusker**.

| Phần | Ý nghĩa | Quy tắc |
|---|---|---|
| `VP` | Vipla, tên loại sản phẩm | Cố định |
| Số La Mã | Đời khung xương | Tăng dần từ I, không dùng lại. Đời kế tiếp là VPII |
| Mật danh | Bộ giáp | Một từ tiếng Anh, đặt theo đặc điểm nổi bật của bộ giáp |

Số đi theo khung, không theo bộ giáp: một khung dùng cho nhiều bộ giáp, và giáp lắp được hay không phụ thuộc đời khung (vị trí điểm bắt giáp). Nhìn tên là biết giáp hợp khung nào.

| Tên | Là gì |
|---|---|
| VPI | Khung đời I (tên cũ: ÉN-01 Mk-II) |
| Tusker | Giáp motif voi (tên cũ: Bà Triệu) |

## Từ không dùng trong tên sản phẩm và tài liệu cho khách

- "Mk", "Mark" kèm số La Mã.
- "Gundam", "Gunpla".
- Ký hiệu hạng HG, MG, PG, RG.

Lý do: đây là tên hoặc nhãn hiệu gắn với sản phẩm của hãng khác. Trước khi thương mại hoá cần tra cứu nhãn hiệu cho "Vipla", "VPI" và từng mật danh giáp; việc này chưa làm.

## Tên file và thư mục

- Tiếng Anh, chữ thường, nối bằng `_` cho file và `-` cho thư mục công cụ (`runner-kit`). Tên sản phẩm giữ nguyên chữ hoa (`VPI`, `Tusker`).
- Tên khâu và tên khớp theo [coordinates.md](coordinates.md).
- STL của khung: `<tên khâu>.stl`.
- Mô hình lắp ráp: `<đời khung>_assembly.glb`.
- Số chi tiết trên runner theo [part-numbering.md](part-numbering.md).

## Chưa quyết

- Tên các phân khúc sản phẩm: xem [../platform/tiers.md](../platform/tiers.md).
- Quy tắc đặt tên file STL của giáp: `?` (spec mẫu đang dùng dạng `G_shin_R_front_01.stl`).
