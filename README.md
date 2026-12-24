<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/vipla/brand/logo/v2/files/vipla-logo_white.svg">
  <img src="docs/vipla/brand/logo/v2/files/vipla-logo_dark.svg" alt="Logo VIPLA" width="240">
</picture>

# VIPLA

**Vietnam plastic model: robot lắp ráp in 3D, khung xương có khớp, giáp thay được.**

Từ ảnh concept tới file in, mọi bước đều do mã sinh ra và chạy lại được.

![Mẫu](https://img.shields.io/badge/m%E1%BA%ABu-VPII%20Tusker-C9A24B?style=flat-square&labelColor=1F2428)
![Độ chính xác](https://img.shields.io/badge/%C4%91%E1%BB%99%20ch%C3%ADnh%20x%C3%A1c-86%25-C9A24B?style=flat-square&labelColor=1F2428)
![Va chạm](https://img.shields.io/badge/va%20ch%E1%BA%A1m-0%20%2F%20290%20t%C6%B0%20th%E1%BA%BF-C9A24B?style=flat-square&labelColor=1F2428)
![In thử](https://img.shields.io/badge/in%20v%E1%BA%ADt%20th%E1%BA%ADt-ch%C6%B0a-8B949E?style=flat-square&labelColor=1F2428)

[Tài liệu kỹ thuật](docs/vipla/README.md) ·
[Báo cáo VPII Tusker](docs/vipla/research/2026-12-20-vpii-tusker-report.md) ·
[Nghiên cứu R&D](docs/R&D/README.md) ·
[Showreel](docs/vipla/showreel/out/vipla_vpii_tusker_showreel_vo_share.mp4)

</div>

---

## Vipla là gì

Vipla là dòng mô hình robot lắp ráp in 3D bằng resin. Mỗi mẫu gồm một **khung xương** có khớp chạy bằng servo và một **bộ giáp** gắn lên khung bằng chốt, tháo ra thay được. Kho này là nguồn chuẩn cho việc thiết kế, in và lắp, và là nền để xây printing farm platform.

Tên mẫu đọc theo dạng `VP<đời khung> <mật danh giáp>`: **VPII Tusker** là khung đời II khoác giáp Tusker. Quy ước đầy đủ ở [standards/naming.md](docs/vipla/standards/naming.md).

## Từ concept tới mô hình

<table>
<tr>
<td align="center" width="33%"><img src="docs/vipla/armors/Tusker/concept/vipla_space_s7002_v07_e8001.png" alt="Ảnh concept Tusker" height="380"></td>
<td align="center" width="33%"><img src="docs/vipla/armors/Tusker/vpii/renders/views/dung_yen_225.png" alt="Render VPII Tusker, tư thế nghỉ" height="380"></td>
<td align="center" width="33%"><img src="docs/vipla/armors/Tusker/vpii/renders/motion_demo.gif" alt="Mô phỏng chuyển động VPII Tusker" height="380"></td>
</tr>
<tr>
<td align="center"><b>1. Concept</b><br><sub>Ảnh 2D sinh bằng Qwen-Image</sub></td>
<td align="center"><b>2. Mô hình</b><br><sub>Khung và giáp sinh bằng mã, bản đang làm</sub></td>
<td align="center"><b>3. Chuyển động</b><br><sub>Mô phỏng tư thế, kiểm va chạm</sub></td>
</tr>
</table>

## Trạng thái

Số liệu theo [báo cáo ngày 2026-12-20](docs/vipla/research/2026-12-20-vpii-tusker-report.md), vòng 6. Hình render ở trên mới hơn báo cáo, nên có thể lệch nhẹ so với các số này.

| Hạng mục | Kết quả |
|---|---|
| Khung VPII | 25 khâu, 22 servo, 2 ổ xoay bị động, 267 lỗ bắt giáp lục giác |
| Mô phỏng chuyển động | 0 va chạm qua 290 tư thế |
| Giáp Tusker | 42 mảnh: 33 mảnh gắn bằng chốt, 9 mảnh tạm đánh dấu "cần keo" |
| Độ chính xác so với concept | **86,0 %**, trần của khung 93,5 %. Bản nháp không cần đạt 90 % mới in (đổi ngày 2026-12-24) |
| Kiểm tự động | 7/8 tiêu chí đạt |
| File in resin | Đã xếp bàn và cắt lớp: giáp 7 bàn, khung 3 bàn |
| In vật thật | **Chưa in** |

Kích thước servo, horn và trục ra hiện còn là giả định (`?`), chưa đo trên linh kiện thật.

## Quy trình

```mermaid
flowchart LR
    A["Concept 2D<br/>Qwen-Image"] --> B["Khối 3D<br/>Hunyuan3D"]
    B --> C["Bộ xương<br/>và khớp"]
    C --> D["Thân khâu<br/>và lỗ bắt giáp"]
    D --> E["Mô phỏng<br/>290 tư thế"]
    E --> F["Vỏ giáp<br/>và kiểm 8 tiêu chí"]
    F --> G["Đo độ giống<br/>concept"]
    G -- cần sửa --> C
    G --> H["Bản vẽ PDF<br/>và bàn in resin"]
```

Mỗi bước là một lệnh trong [docs/vipla/tools/](docs/vipla/tools/). Lệnh đầy đủ nằm ở Phụ lục A của báo cáo.

## Bản đồ kho

| Thư mục | Nội dung |
|---|---|
| [docs/vipla/](docs/vipla/README.md) | **Bộ tài liệu chuẩn**, tổ chức theo sản phẩm |
| ├ [standards/](docs/vipla/standards/) | Đặt tên, hệ toạ độ, đánh số chi tiết, mối ghép không vít, in resin |
| ├ [frames/VPII/](docs/vipla/frames/VPII/README.md) | Khung đời II, sinh từ concept, đang thiết kế |
| ├ [frames/VPI/](docs/vipla/frames/VPI/) | Khung đời I: STL, khớp, tư thế, tải servo |
| ├ [armors/Tusker/](docs/vipla/armors/Tusker/) | Giáp Tusker: concept, vỏ giáp, render, bàn in |
| ├ [tools/](docs/vipla/tools/) | Mã sinh khung, vỏ giáp, runner, bàn in resin, showreel |
| ├ [research/](docs/vipla/research/) | Báo cáo nghiên cứu theo ngày |
| ├ [platform/](docs/vipla/platform/) | Phân khúc, điều khiển qua app, printing farm (khung sườn) |
| └ [brand/](docs/vipla/brand/README.md) | Logo chính thức và cách dùng |
| [docs/R&D/](docs/R&D/README.md) | Nghiên cứu khung, giáp liên động, khớp; ý kiến hội đồng |
| [docs/superpowers/](docs/superpowers/) | Bản thiết kế và kế hoạch triển khai |
| `docs/khung_mkII/`, `docs/runner_kit/` | Tài liệu gốc, giữ để đối chiếu, không sửa |
| [env/](env/README.md) | Cách dựng môi trường chạy công cụ |

## Bắt đầu

Kho dùng **Git LFS** cho file nhị phân (STL, PNG, PDF, GLB…). Cần cài Git LFS trước khi clone, nếu không các file này chỉ là con trỏ vài dòng chữ.

```bash
git lfs install
git clone git@github.com:danny-exnodes/vipla.git
cd vipla
```

Dựng môi trường Python theo [env/README.md](env/README.md), rồi chạy công cụ:

```bash
source env/activate.sh
"$VIPLA_PY" docs/vipla/tools/frame/place_modules.py --vp docs/vipla/frames/VPII
```

Hai thứ không nằm trong kho vì dựng lại được:

- File lát cắt `.sl1` cho máy in resin: sinh lại từ `.stl` cùng thư mục bằng [tools/resin/](docs/vipla/tools/resin/README.md).
- Gói cài đặt, cache và mô hình trong `env/`.

## Quy ước

- Tên thư mục, file và định danh viết tiếng Anh. Nội dung viết tiếng Việt.
- Mỗi đời khung và mỗi bộ giáp là một thư mục độc lập. Đời mới thì tạo thư mục mới, không sửa đời cũ.
- Chỗ chưa biết ghi `?`. Không điền số đoán.
- Số liệu trong tài liệu lấy từ file dữ liệu, không gõ tay.

## Lưu ý

- Ảnh concept do AI sinh, chỉ là bản concept.
- Chưa tra cứu nhãn hiệu cho logo và các tên Vipla, VPI, VPII, Tusker (`?`).
- Kho chưa có giấy phép sử dụng (`?`).
