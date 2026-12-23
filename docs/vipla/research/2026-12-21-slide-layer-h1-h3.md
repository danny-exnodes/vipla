# Lớp trượt tịnh tiến: số liệu H1, H2, H3 (2026-12-21)

Theo `docs/R&D/04-owner-decisions-and-revised-direction.md` §3.4 và §5. Danny cho phép H1, H2, H3, H6 (2026-12-21). Chỉ tính toán, **không sửa hình học**. Bộ giáp được đo là bản hiện tại trong `armors/Tusker/vpii` (độ khớp concept 83,2 %, verify 8/8).

## H3. Tỉ lệ khung lộ (tiêu chí số một theo mục tiêu "che phủ toàn bộ khung")

Công cụ mới `tools/armor-shell/exposure_bl.py` (Blender). Bắn tia song song 8 hướng, nâng 15°, lưới 2 mm; tia lộ khung khi vật chạm đầu tiên là khung (khâu, càng rời, bánh răng). 134 tư thế của `frames/VPII/poses.json`, 4 giây mỗi tư thế.

| Đại lượng | Bản hiện tại | Ngưỡng gợi ý (04 §3.5, chưa được Danny chốt) |
|---|---|---|
| Lộ khung, tư thế đứng | **8,95 %** (lưới 1 mm: 8,97 %) | ≤ 2 % |
| Lộ khung, tư thế xấu nhất | **9,9 %** (`cui_tay_truoc`) | ≤ 8 % |
| Trung bình 134 tư thế | 8,8 % | |

Lộ khung gần như không đổi theo tư thế: chỗ hở chủ yếu có sẵn ở tư thế đứng, chưa phải do gập. Khâu lộ nhiều nhất (bình quân, % tổng tia): giá vai `shyoke` 1,8 (gồm thanh càng chìa lên trên vai), cẳng tay `farm` 1,4 (cổ tay, khuỷu), bắp tay `uarm` 0,95, ống chân `shin` 0,64 (càng gối), bàn chân 0,29 (càng cổ chân). Ảnh: `armors/Tusker/vpii/exposure/exposure_dung_yen.png`, `exposure_cui_tay_truoc.png` (đỏ = khung lộ). Số liệu: `exposure_83pct.json`.

## H1. Độ sâu từ mặt concept tới bao khung

`tools/frame/slide_layer_calc.py` → `frames/VPII/slide_layer_calc.md`. Chỉ tính trên mặt ngoài concept.

| Khâu (bên phải) | p5 | p50 | % diện tích ≥ 2,45 mm (trượt + module) | ≥ 3,4 (hai vỏ lồng) | ≥ 3,9 (ba lớp + trụ chốt) |
|---|---|---|---|---|---|
| Đùi | 4,1 | 10,3 | 99,7 % | 97,3 % | 95,7 % |
| Bắp tay dưới (`uarm2`) | 7,1 | 14,7 | 100 % | 100 % | 100 % |
| Bắp tay trên (`uarm`) | 3,4 | 7,9 | 98,9 % | 94,8 % | 91,0 % |
| Hông | 5,0 | 15,9 | 98,0 % | 97,2 % | 96,9 % |
| Ống chân (gối) | 1,6 | 8,8 | 89,6 % | 81,9 % | 78,6 % |

**Kết luận H1:** ở bốn vùng Danny chọn, độ sâu đủ cho lớp trượt + module trên gần hết diện tích. Độ sâu không phải điểm nghẽn; ống chân chật nhất.

## H2. Hành trình cần nếu chỉ tịnh tiến

Ở mỗi tư thế: độ dịch nhỏ nhất dọc khâu (ra xa khớp) để mặt concept của khâu mang lớp trượt, trong vùng 30–40 mm quanh khớp, không lọt vào khối concept của khâu bên kia. Sai số nền 0,5–1 mm ở tư thế đứng.

| Lớp trượt | Hành trình lớn nhất | Theo góc khớp chính (lớn nhất trong mỗi dải 15°) |
|---|---|---|
| Đầu trên đùi lùi về gối (tránh hông) | **4 mm** | 0–15°: 1,5–3 · 30°: 3,5 · 60°: 4 |
| Bắp tay trên lùi xuống (tránh giá vai) | **5,5 mm** | ≤ 75°: 1,5 · 90–102°: 5,5 |
| Ống chân lùi xuống (tránh đùi khi gập gối) | 21,5 mm | 15°: 11 · 30°: 7 · 45–90°: 20–21 |
| Đầu dưới đùi lùi về hông (tránh ống chân) | > 40 mm | 0°: 7 · 15°: 19 · 30°: 27 · ≥ 45°: > 40 |
| Bắp tay dưới lùi về vai (tránh cẳng tay khi gập khuỷu) | > 40 mm | 15°: 14 · 30°: 19 · 60°: 28,5 · 90°: > 40 |

**Kết luận H2:**
- Tịnh tiến **giải được ở hông/đầu trên đùi (≤ 4 mm) và vai/bắp tay trên (≤ 5,5 mm)**. Hành trình nhỏ, hợp phương án A (vấu đẩy + lò xo hồi).
- Ở **gối và khuỷu**, va chạm mép là va chạm quay: hành trình tăng gần như tuyến tính theo góc gập và vượt cả chiều dài vùng khớp từ khoảng 45°. Lớp trượt tịnh tiến chỉ xử lý được 15–30° đầu (7–19 mm). Phần gập sâu vẫn cần lớp đồng trục / mảnh nửa góc (đã có ở gối) cộng nắp trượt sau gối kiểu JP5025033B1 (hành trình cần ~10–20 mm theo bảng trên).
- Số liệu đo trên concept trơn, chưa trừ phần giáp sẽ bị khoét; là cận trên.

## Hướng đề xuất cho vòng dựng tới (chờ Danny)

1. **Che khung lộ ở tư thế đứng trước** (H3 8,95 % → mục tiêu ≤ 2 %): thanh càng vai chìa lên trên vai, cổ tay, khuỷu, càng gối, càng cổ chân, cổ. Phần lớn là chỗ lộ tĩnh, xử lý bằng module che cố định.
2. Lớp trượt tịnh tiến ở hông (đầu trên đùi) và vai/bắp tay trên: hành trình ≤ 6 mm.
3. Gối và khuỷu: giữ lớp đồng trục, thêm nắp trượt sau gối (hành trình 10–20 mm, phương án A).
4. Mẫu một chân H5 theo các số trên (chỉ dựng file, chưa in).
