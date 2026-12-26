# Quy trình sản xuất giáp bằng in resin (MSLA)

Danny chọn in resin cho giáp (2026-12-19). Khung xương vẫn theo tài liệu khung; tài liệu này chỉ áp dụng cho giáp. Các số liệu có dấu `?` chưa chốt; số liệu đo được ghi nguồn.

## 1. Chuỗi công việc

```mermaid
flowchart LR
    A["Concept 2D<br/>Qwen-Image"] --> B["Khối 3D concept<br/>Hunyuan3D 2.1"]
    B --> C["Nắn lên khung<br/>fit_concept.py"]
    C --> D["Vỏ + chốt + khe hở<br/>make_shell.py"]
    D --> E{"verify_shell.py<br/>10 tiêu chí"}
    E -- KHÔNG --> D
    E -- ĐẠT --> F["Xếp bàn in + giá đỡ<br/>resin_plates.py + PrusaSlicer"]
    F --> G["In MSLA"]
    G --> H["Rửa · sấy UV · gỡ đỡ"]
    H --> I["Chà · sơn lót · sơn bóng"]
    I --> J["Lắp thử trên khung<br/>kiểm 134 tư thế"]
```

| Bước | Công cụ | Đầu ra | Kiểm |
|---|---|---|---|
| Concept | ComfyUI + Qwen-Image (dự án film lab) | Ảnh concept được duyệt | Người duyệt: Danny; soát `design-distinctiveness.md` |
| Khối 3D | ComfyUI + Hunyuan3D 2.1 | GLB toàn thân | Nhìn 4 góc |
| Nắn lên khung | `tools/armor-shell/fit_concept.py` | Khối concept trên khung, chia theo khâu | Ảnh chồng khung |
| Vỏ | `tools/armor-shell/make_shell.py` | STL từng mảnh, chốt rời | `verify_shell.py` |
| Bàn in | `tools/resin/resin_plates.py` + PrusaSlicer 2.9.8 (chế độ SLA) | `plate_NN.sl1`, sơ đồ bàn, lượng resin, thời gian | Lỗi cắt lớp = 0 |
| Chuyển định dạng máy | Chitubox hoặc phần mềm của Elegoo, đọc bàn STL đã có giá đỡ | `.goo` cho Elegoo Saturn 4 Ultra 16K. File cắt cho bản 12K không dùng được | Lớp đầu chạm bàn, tắt giá đỡ tự động |

Mọi công cụ nằm trong `env/` của dự án: PrusaSlicer và UVtools bản portable ở `env/tools/`, dữ liệu cấu hình của PrusaSlicer ở `env/tools/prusaslicer-data` (`--datadir`), mô hình tách nền ở `env/models/`.

## 2. Thông số thiết kế cho resin

| Thông số | Giá trị | Lý do |
|---|---|---|
| Thành vỏ thiết kế | 1,4 mm | Resin in mỏng tốt hơn FDM; 1,4 mm đủ cứng cho vỏ ~100 mm và còn chỗ chà |
| Thành tối thiểu đo được | ≥ 0,8 mm (p1), ≥ 1,0 mm (p5) | Dưới 0,8 mm resin giòn, dễ vỡ khi gỡ đỡ |
| Khe hở với khung | 0,3 mm (bộ Tusker VPII, `style.json` từng khâu); mặc định trong mã 0,6 mm | Khe tĩnh giữa mặt trong vỏ và bao khâu (bao đã có khe của khung). Chưa in thử (2026-12-21) |
| Khe giữa hai mảnh ghép | 0,1 mm (`SEAM` trong make_shell.py) | Khe giữa hai nửa vỏ cùng khâu |
| Khe đầu trụ chốt – mặt khung | 0,2 mm (`style.json` → `pins.gap`) | Không phải khe lắp chốt |
| Khe lắp chốt | 0,05 mm mỗi phía (lỗ lục giác 3,1, chốt 3,0) | Nguồn tham khảo cho MSLA: 0,05 giữ chặt, 0,06 quay được, 0,07 lỏng (docs/R&D/sources). Cần in mẫu thử |
| Chốt | Ø3 × 8,5 / 11 / 6,5, in resin dai (ABS-like hoặc tough) | Resin thường giòn, chốt dễ gãy khi lắp |
| Lỗ chốt trong giáp | Lục giác, khoảng cách cạnh đối 3,1 mm | Cần in mẫu thử: resin nở do phơi sáng thừa có thể làm lỗ chặt hơn ~0,05 mm |
| Bề mặt | Gợn ≤ ~0,1 mm sau bước làm sạch voxel | Nhỏ hơn lớp sơn lót; resin in lớp 0,05 mm |

## 3. Hướng in và giá đỡ

- **Mặt ngoài (mặt bóng) quay lên, mặt trong (phía khung) quay xuống**, rồi nghiêng 30°. Giá đỡ mọc ở mặt trong nên vết chân đỡ không nằm trên mặt nhìn thấy; nghiêng giảm diện tích bóc lớp.
- Vỏ là mảnh hở (không kín), nên không có bẫy resin; nhưng mặt lõm úp xuống có thể hút chân không khi bóc lớp. Bộ cả robot kiểm bằng `tools/lower-body/check_supports.py` (UVtools dò đảo, chỗ hút, chỗ đọng resin).
- Giá đỡ dạng cây, đầu chạm 0,4 mm, nâng vật 5 mm khỏi đế, có đế (pad).
- Bộ cả robot Tusker không dùng giá đỡ tự động mà dùng `tools/lower-body/supports.py`: chân đỡ tránh mặt ghép lấy từ mẫu lắp ráp, chỗ không tránh được thì ghi vào `supports.csv` để người in gọt.
- Lớp 0,05 mm. Thời gian phơi sáng cho cặp Saturn 4 Ultra và Jamghe ABS Art Engineer: `?`, phải tìm bằng phép thử Resin Calibration có sẵn trong máy. Số để bắt đầu thử trên bản 16K, do Meme 3D công bố: đen 2,6 giây, trắng 2,1 giây, 5 lớp đáy 50 giây; cách tìm số đúng bằng bàn `in-thu-0-phoi-sang` nằm trong sách `VPII-Tusker-print-guide.pdf`. Giá trị trong `printers/*.ini` chỉ để tính thử.

## 4. Hậu kỳ

1. Rửa (IPA hoặc resin rửa nước) 2–3 phút, để khô.
2. Sấy UV khi còn gắn giá đỡ (ít cong vênh), thời gian theo resin: `?`.
3. Gỡ giá đỡ, chà điểm chân đỡ ở mặt trong.
4. Mặt bóng: sơn lót xám → chà ướt 800–1000 → sơn màu (trắng, đen, vàng kim) → sơn bóng. Vùng màu theo concept: trắng (vỏ chính), đen carbon (bụng, bắp tay, bàn tay, khớp), vàng (dải và vòng). Màu in sẵn hay sơn: `?`.

## 5. An toàn

Resin lỏng gây kích ứng da và hô hấp: găng nitrile, kính, phòng thông gió; resin thừa và nước rửa phải sấy UV cho đông cứng trước khi bỏ. Farm cần quy định riêng về lưu kho và xử lý chất thải: `?`.

## 6. Còn phải chốt

| Mục | Trạng thái |
|---|---|
| Máy in resin | Đã chốt 25/12/2026: Elegoo Saturn 4 Ultra 16K, vùng in 211,68 × 118,37 × 220 mm |
| Loại resin cho vỏ và cho chốt | Đã chốt 25/12/2026: Jamghe ABS Art Engineer (giãn đứt 35 % theo nhà bán). Khác loại "Jamghe ABS-Like" chỉ giãn 5,9 %, giòn |
| Thông số phơi sáng | ? (cần in thử bảng phơi sáng) |
| Dung sai chốt trong lỗ lục giác | ? (cần in mẫu thử `snap-fit.md` mục 5 bằng resin) |
| In màu sẵn hay sơn | ? |
