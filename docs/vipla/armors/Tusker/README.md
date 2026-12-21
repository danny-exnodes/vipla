# Giáp Tusker

Bộ giáp đầu tiên cho khung VPI. Tên cũ của bộ giáp trong tài liệu gốc là Bà Triệu.

Trạng thái: **đã chọn concept** (Danny, 2026-12-18). Vỏ giáp sinh bằng mã đã đạt mọi tiêu chí lắp ráp tự động; thẩm mỹ chưa đạt concept. Xem [báo cáo](shell/REPORT.md).

![Ba góc nhìn](concept/tusker_final_views_v01.png)

## Concept

- Robot hiện đại kiểu hàng không vũ trụ: vỏ giáp trắng láng bóng, sợi carbon đen, viền vàng; cơ khí, cáp và khớp lộ giữa các vỏ.
- Điểm nhận diện: hai ngà dài như hai thanh kiếm, gắn ở cổ tay, chạy dọc mặt ngoài cánh tay.
- Đầu là mũ trơn với cụm cảm biến, không có mặt.
- Ảnh gốc: `concept/vipla_space_s7002_v07_e8001.png`. Các vòng thử và prompt: `concept/DESIGN-OPTIONS.md`, `concept/round*.json`.
- Soát theo [chuẩn tránh giống thiết kế hãng khác](../../standards/design-distinctiveness.md): không ăng-ten, không sừng chữ V, không mặt, không ba lô.

## Ràng buộc từ khung VPI

- Khối lượng tối đa theo vùng: bảng "Ngân sách khối lượng giáp" trong [../../frames/VPI/README.md](../../frames/VPI/README.md).
- Váy giáp trước và sau phải có bản lề bị động.
- Gắn vào điểm bắt giáp trong `frames/VPI/hardpoints.json`: chốt Ø3 in liền vào lỗ `D3.1x5`, hoặc vít M2×6 tự ren vào lỗ mồi.
- Khớp gập ngực của khung đã sát giới hạn servo khi chưa có giáp, nên giáp ngực, lưng và đầu cần nhẹ nhất có thể.

## File

| File | Nội dung |
|---|---|
| [resin/](resin/REPORT.md) | **Bản in resin theo concept (2026-12-19):** khối concept nắn lên khung, 17 mảnh gắn được, phủ 44 % concept, bàn in có giá đỡ. Báo cáo nêu giới hạn và quyết định cần có |
| [sculpt/](sculpt/) | Khối 3D concept (Hunyuan3D), ảnh mặc giáp, khối concept-trên-khung `fit2/` |
| [shell/](shell/REPORT.md) | **Bộ giáp hiện hành:** 22 mảnh vỏ, chốt rời, 13 runner, bản vẽ và hướng dẫn lắp PDF, kết quả kiểm |
| [interface/](interface/README.md) | Giáp giao diện: 67 tấm phẳng có chốt khớp lỗ của khung, hai ngà, runner và bản vẽ PDF. Sinh bằng mã, đã kiểm va chạm |
| [runner-plan.md](runner-plan.md) | Kế hoạch hoàn thiện runner: các bước, ràng buộc từ khung, quy tắc chia mảnh |
| `runner_spec.example.json` | Spec runner mẫu (3 mảnh, 2 runner) để thử công cụ. Các STL nó trỏ tới chưa tồn tại |

## Cần làm

| Mục | Trạng thái |
|---|---|
| Bản concept đã duyệt (ảnh, bảng màu) | ? (chưa đưa vào bộ tài liệu) |
| STL giáp ở toạ độ lắp ráp, trong `assembly/` | Chưa có |
| `armor_map.json`: mảnh nào gắn vào khâu nào | Chưa có |
| `runner_spec.json` đầy đủ | Chưa có |
| Kết quả `kin_check.py` (va chạm, tầm quay còn lại) | Chưa chạy |
| Khối lượng từng vùng so với ngân sách | Chưa có |
| Bản vẽ runner, bản vẽ từng mảnh, hướng dẫn lắp (PDF) | Chưa có |

Quy trình tạo các file này: [../../tools/runner-kit/README.md](../../tools/runner-kit/README.md).
