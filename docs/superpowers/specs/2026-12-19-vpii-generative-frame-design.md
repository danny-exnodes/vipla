# Thiết kế: khung VPII sinh từ concept (khung + giáp đồng thiết kế)

Ngày 2026-12-19 · Người quyết: Danny · Người làm: Claude (nay chịu trách nhiệm cả khung, vì không còn bên nào giữ mã sinh khung VPI).

## 1. Vấn đề

Với khung VPI, giáp Tusker chỉ đạt tối đa ~81–83 % độ chính xác nhìn thấy so với concept; mốc để được in là 90 %. Nguyên nhân: khung lộ ra ngoài dáng concept (`docs/vipla/research/2026-12-19-fidelity-90.md`). Mã sinh khung VPI không có trong repo, nên khung mới phải sinh bằng mã của chính dự án. Theo quy ước đặt tên, đời khung mới là **VPII**.

## 2. Phát hiện quyết định hướng đi (đo 2026-12-19)

- Thân servo nhỏ hơn nhiều so với khung VPI đang bọc chúng:
  - STS3032: 23,2 × 12,1 × 28,5 mm, 20 g ([rcdrone](https://rcdrone.top/products/feetech-sts3032-servo-motor), [switch-science](https://www.switch-science.com/collections/%E3%83%AD%E3%83%9C%E3%83%86%E3%82%A3%E3%82%AF%E3%82%B9/products/8043)).
  - SCS0009: 23,2 × 12,1 × 25,25 mm ([seeed](https://www.seeedstudio.com/Feetech-SCS0009-Servo-p-6535.html)).
  - Bao khâu VPI ở tay và chân rộng 40–45 mm, nên phần lớn khối là giá chữ U và kết cấu, không phải servo.
- Khung VPI giữ nguyên thì muốn nằm trong concept, robot phải to ×1,3–1,9 (tay, bàn tay, bàn chân), không khả thi.
- Thử đặt một **hộp servo gọn** (thân servo + thành 1,5 mm) tại từng khớp, ở vị trí và hướng tốt nhất, trong concept co vào 3,5 mm (chỗ cho giáp):

| Khớp | Đặt đúng tâm khớp VPI | Cho tâm khớp dịch ≤ 16 mm |
|---|---|---|
| Hông (roll, pitch), eo, gập ngực, cổ (2 khớp) | 95–100 % | — |
| Gối | 76–80 % | 100 % |
| Vai pitch | 75 % | 100 % |
| Vai roll | 29 % | 87 % |
| Khuỷu | 29–30 % | 76–78 % |
| Cổ tay | 85–87 % | 93 % |
| Cổ chân roll | 92–93 % | — |
| Cổ chân pitch | 59–61 % | 62–63 % |

→ Đa số khớp đặt gọn được trong concept nếu tự chọn tâm khớp. Hai chỗ khó là cổ chân pitch và khuỷu: concept thon ở cổ chân và cẳng tay.

## 3. Hướng thiết kế

**Khung sinh từ concept, giáp và khung chia chung một bản phân đoạn.**

1. **Bộ xương concept:** tìm tâm khớp giải phẫu trên khối concept 3D (háng, gối, cổ chân, vai, khuỷu, cổ tay, eo, cổ), không dựa vào khung VPI.
2. **Mô-đun khớp chuẩn:** mỗi khớp là một mô-đun tham số gồm hộp servo bao sát thân servo, đĩa horn khoá hình, ổ bi đầu bị động. Mô-đun đặt theo trục khớp, tại vị trí và góc xoay tối ưu trong vùng được phép (concept co 3,5 mm).
3. **Thân khâu sinh tự động:** phần trong của đoạn concept thuộc khâu đó, co vào để chừa giáp, khoét rỗng nhẹ, nối các mô-đun khớp của khâu, trừ vùng quét của khâu khác qua mọi tư thế.
4. **Chỗ khó:**
   - Cổ chân pitch: đặt servo trong ống chân hoặc trong bốt, truyền bằng thanh đẩy.
   - Khuỷu: đặt servo trong bắp tay, đầu ra ở khuỷu.
   - Cách giải mỗi chỗ chọn theo số đo.
5. **Điểm bắt giáp:** lỗ chốt Ø3 chuẩn, đặt dưới từng mảnh giáp, kiểm không bị quét. Đây là chuẩn điểm cắm chung, kiểu Kotobukiya M.S.G.
6. **Đầu ra cùng định dạng với VPI:** `links/`, `envelopes/`, `joints.json`, `hardpoints.json`, `poses.json`. Toàn bộ chuỗi giáp hiện có (`make_shell.py`, `verify_shell.py`, `visual_accuracy_bl.py`, `resin_plates.py`) chạy được trên VPII mà không sửa.

## 4. Tiêu chí thành công

| # | Tiêu chí | Đo bằng |
|---|---|---|
| 1 | Độ chính xác nhìn thấy giáp + khung so với concept ≥ 90 % qua 134 tư thế | `visual_accuracy_bl.py` |
| 2 | Giữ 24 khớp, cùng loại servo, tầm quay không nhỏ hơn VPI (khớp nào phải giảm thì ghi rõ) | `joints.json` |
| 3 | Không va chạm khung–khung, giáp–khung, giáp–giáp ở 134 tư thế | `kin_check.py`, `verify_shell.py` |
| 4 | Khung in resin được: kín, một khối mỗi khâu, thành ≥ 1,0 mm | `resin_plates.py --parts-dir` + kiểm lưới |
| 5 | Mỗi mảnh giáp có ≥ 2 chốt bắt khung hoặc nối giáp | `verify_shell.py` |
| 6 | Servo, horn, ổ bi lắp được: hộp servo bao sát có khe theo dung sai resin | Mẫu thử in (khi được phép in) |

## 5. Ngoài phạm vi lần này

Mạch điện, đi dây, pin (chỉ chừa chỗ theo khối của VPI); firmware; phân khúc sản phẩm.

## 6. Rủi ro

- Tâm khớp dời so với VPI làm đổi mô-men trên servo; Danny cho giả định servo đáp ứng được.
- Truyền động thanh đẩy ở cổ chân làm cơ cấu phức tạp hơn.
- Hình học thân khâu sinh tự động có thể khó in hoặc yếu ở chỗ mỏng; phải kiểm thành ≥ 1,0 mm.
