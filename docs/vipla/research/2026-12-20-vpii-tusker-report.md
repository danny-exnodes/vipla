# Báo cáo: VPII Tusker, từ concept tới file in

Ngày 2026-12-20. Người làm: Claude. Người duyệt: Danny.

Yêu cầu: hoàn tất mô hình và bản vẽ, chạy mô phỏng chuyển động, gửi ảnh nhiều góc và chuyển động mẫu, kèm báo cáo đầy đủ quá trình nghiên cứu và quy trình sản xuất (concept → bản vẽ kỹ thuật → mesh sẵn sàng in).

## 1. Tóm tắt (cập nhật vòng 6, cùng ngày)

| Hạng mục | Kết quả |
|---|---|
| Khung VPII | **Dựng hoàn toàn bằng mã từ concept.** 25 khâu, 22 servo, 2 ổ xoay bị động, 33 bánh răng, 11 càng rời, 267 lỗ bắt giáp lục giác. Resin: 269,6 cm³ |
| Mô phỏng chuyển động khung | **0 va chạm** qua 290 tư thế: 134 tư thế mẫu cộng các tư thế xen giữa |
| Tầm quay | **23/24 khớp đủ tầm của các tư thế mẫu VPI.** Riêng vai phải giơ qua đầu còn −113° (gốc −150°), ảnh hưởng 19/134 khung động tác |
| Giáp Tusker | **42 mảnh, không bỏ mảnh nào.** 33 mảnh gắn bằng chốt; **9 mảnh chưa có chốt, tạm đánh dấu "cần keo"** chờ duyệt: bụng 2, vai 4, bắp tay trên 2, bàn tay trái sau 1 |
| Kiểm tự động | 7/8 tiêu chí đạt. Tiêu chí 3 (mỗi mảnh giữ chắc bằng chốt) chưa đạt vì 9 mảnh cần keo |
| Độ chính xác so với concept | **86,0 %** khi tính cả 9 mảnh dán keo; **79,7 %** khi chỉ tính mảnh có chốt. Chưa đạt mốc 90 %. Trần của khung VPII là 93,5 % |
| Sửa theo yêu cầu | **Bỏ cái móc vòng ở cằm.** Đây là lỗi của bước dựng 3D (Hunyuan3D biến mẩu ống ngắn ở cằm thành ống dài cong thành vòng). Đã bỏ khỏi khối concept chuẩn bằng mã (`skeleton.py`, `remove_chin_hook`, bỏ 3 cm³), rồi dựng lại toàn chuỗi |
| File in | Đã xếp bàn và cắt lớp có giá đỡ: giáp 7 bàn (868 ml, ~14,9 h), khung 3 bàn (526 ml, ~7,1 h). **Chưa in**, vì chưa qua mốc 90 % |
| Bản vẽ kỹ thuật | PDF 16 tờ A3: bản tổng thể, bảng khớp, danh mục từng chi tiết khung và giáp |

**Kết luận:**
- Khung sinh từ concept nâng trần độ chính xác từ 81 % (VPI) lên 93,5 %.
- Hiện đạt 86,0 % với 9 mảnh dán keo. Phần thiếu tới 90 % nằm ở:
  - chỗ gắn mảnh vai, bụng, bắp tay (để bỏ keo);
  - khe chừa cho chuyển động ở gối và vai.
- Theo đúng quy định, **chưa in vật thật**.

![Tám góc nhìn, tư thế nghỉ](../armors/Tusker/vpii/renders/views_sheet.png)

## 2. Quy trình sản xuất (toàn bộ)

```mermaid
flowchart TD
    A["1. Concept 2D<br/>Qwen-Image (ComfyUI, film lab)"] --> B["2. Khối 3D concept<br/>Hunyuan3D 2.1, octree 512"]
    B --> C["3. Đặt chuẩn + bộ xương<br/>skeleton.py"]
    C --> D["4. Đặt mô-đun khớp<br/>modules.py · place_modules.py"]
    D --> E["5. Chia concept theo khâu<br/>segment.py"]
    E --> F["6. Dựng thân khâu + lỗ bắt giáp<br/>build_frame.py"]
    F --> G["7. Mô phỏng 290 tư thế<br/>frame_check.py (thu tầm nếu chạm)"]
    G --> H["8. Vùng cấm + vỏ giáp<br/>keepout.py · make_shell.py"]
    H --> I["9. Kiểm nghiệm thu<br/>verify_shell.py (8 tiêu chí)"]
    I --> J{"10. Độ chính xác nhìn thấy<br/>≥ 90 %?"}
    J -- chưa --> D
    J -- đạt --> K["11. Bản vẽ kỹ thuật PDF<br/>drawings.py"]
    K --> L["12. Xếp bàn in + cắt lớp<br/>resin_plates.py + PrusaSlicer"]
    L --> M["13. In resin, rửa, chiếu UV,<br/>lắp servo / bánh răng / chốt"]
```

Mỗi bước là một lệnh, chạy lại cho cùng kết quả. Mọi công cụ nằm trong `en-gunpla/env/`. Lệnh đầy đủ ở Phụ lục A.

| Bước | Công cụ | Đầu ra | Thời gian máy |
|---|---|---|---|
| 1 | Qwen-Image 2512 (film lab) | `armors/Tusker/concept/vipla_space_s7002_v07_e8001*.png` | phút |
| 2 | Hunyuan3D 2.1 | `armors/Tusker/sculpt/mesh_concept_hy_s7.glb` | ~5 phút |
| 3 | `tools/frame/skeleton.py` | `frames/VPII/concept.stl`, `skeleton.json` | <1 phút |
| 4 | `tools/frame/place_modules.py` | `joints.json`, `modules_fit.md` | ~2 phút |
| 5 | `tools/frame/segment.py` | `segments/*.stl` | ~1 phút |
| 6 | `tools/frame/build_frame.py` | `links/`, `envelopes/`, `parts/`, `hardpoints.json` | ~5 phút |
| 7 | `tools/frame/frame_check.py` | `frame_check*.json`, `poses.json` (bản thu tầm) | ~2 phút |
| 8 | `tools/armor-shell/keepout.py`, `make_shell.py` | `armors/Tusker/vpii/assembly/*.stl` | ~5 + 65 phút |
| 9 | `verify_shell.py` | `verify.json` | ~3 phút |
| 10 | `visual_accuracy_bl.py` (Blender) | `accuracy/*.json`, bản đồ khớp | ~20 giây |
| 11 | `tools/frame/drawings.py` | `frames/VPII/drawings/VPII_Tusker_drawings.pdf` | ~1 phút |
| 12 | `tools/resin/resin_plates.py` | `plates/plate_NN.stl`, `.sl1`, `.png` | ~4 phút mỗi bộ |

## 3. Concept

1. **Đặt tên và chuẩn tài liệu:**
   - khung VPI/VPII ("VP" = Vipla, số La Mã = đời khung);
   - giáp **Tusker**;
   - tránh mọi tên Gundam/Gunpla/HG/MG (`standards/naming.md`).
2. **Sinh concept bằng Qwen qua ComfyUI** (dùng lại công cụ của film lab, không viết lại). Bài học qua nhiều vòng (`armors/Tusker/concept/ledger.csv`):
   - prompt không được có chữ sinh học (voi, ngà, tai), vì lần đầu Qwen đưa cả đầu voi thật vào;
   - phải tránh đầu kiểu Gundam;
   - không ép prompt quá chặt, vì ép chặt thì concept xấu.
3. **Bản chọn:** `vipla_space_s7002_v07_e8001`. Robot không gian trắng bóng, bụng carbon đen, viền vàng, hai ngà dài như kiếm dọc cẳng tay.
4. **Dựng khối 3D:** thử Pixal3D và Hunyuan3D. Hunyuan3D 2.1 (octree 512, ảnh đã tách nền) cho khối sát concept nhất.
   - **Giới hạn quan trọng:** khối 3D này mất gần hết chi tiết cơ khí của concept (khe, đĩa khớp, mép giáp). Bề mặt ra dạng "cơ bắp" trơn, xem ảnh ở mục 1.
   - Độ chính xác 81,7 % là so với **khối 3D này**, không phải so với ảnh 2D. Muốn giáp giống ảnh concept hơn, cần thêm bước tạc lại chi tiết cơ khí lên khối 3D (mục 9.4).

## 4. Nghiên cứu: vì sao phải làm khung mới

Chi tiết ở `research/2026-12-19-fidelity-90.md` và `standards/armor-design-methods.md`.

- Giáp trên khung VPI đạt tối đa **81 %** độ chính xác, kể cả khi gắn được mọi mảnh. Nguyên nhân là khung VPI lộ ra ngoài dáng concept ở vai, bắp tay, bàn tay, bàn chân.
- Các hãng mô hình (Bandai, các hãng khung hợp kim) **thiết kế khung và giáp cùng nhau**.
- Vipla đi thêm một bước: **sinh khung bằng mã từ chính khối concept**, để khung luôn nằm gọn trong giáp. Theo những gì đã tìm hiểu, chưa có hãng nào công bố làm tự động chuỗi này.

## 5. Khung VPII

![Khung VPII](../frames/VPII/frame_sheet.png)

### 5.1 Bộ xương và mô-đun khớp

- **Bộ xương:** `skeleton.py` tìm tâm háng, gối, cổ chân, vai, khuỷu, cổ tay, eo, cổ từ các chỗ thắt của khối concept. Lệch đối xứng trái/phải ≤ 1,5 mm (riêng cổ tay 12,8 mm; khung lấy bên phải rồi soi gương sang trái).
- **Servo** (kích thước theo nơi bán):
  - STS3032: 23,2 × 12,1 × 28,5 mm, 12 cái (hông, gối, eo, gập ngực, vai);
  - SCS0009: 23,2 × 12,1 × 25,25 mm, 10 cái (cổ chân, cổ, khuỷu, cổ tay).
  - Vị trí trục ra, đường kính horn và ổ đỡ là **giả định**, phải đo lại khi có hàng.
- **Ba kiểu mô-đun:**

| Kiểu | Dùng ở | Cách làm |
|---|---|---|
| `direct`: servo tại khớp | 13 khớp (hông, eo, gập ngực, cổ quay, vai, cổ chân nghiêng) | Hộp servo ở khâu cha. Khâu con ôm bằng giá chữ U, càng phía ổ đỡ in rời để lắp sau khi bỏ servo vào hộp |
| `remote`: servo dời vào khâu dày hơn | 9 khớp (gối, cổ chân gập, cúi đầu, khuỷu, cổ tay) | Bản lề gọn rộng 14 mm, truyền bằng chuỗi bánh răng thẳng m0,5 z24 tỉ số 1, giữ nguyên tầm quay của servo. Cổ tay dùng trục nối dọc cẳng tay |
| `passive`: ổ xoay có ma sát | 2 khớp xoay bắp tay | Không servo, xoay bằng tay |

- **Đặt mô-đun** (`place_modules.py`):
  - tìm vị trí và góc của mô-đun trong khối concept co vào 2,0 mm (chỗ cho vỏ giáp 1,4 + khe 0,3);
  - tránh khối quét của các khớp cùng nhánh trong tầm góc của tư thế mẫu;
  - khớp khó được đặt trước, sau đó chạy 2 lượt đặt lại.
- **Kết quả đặt:** 24/24 khớp vừa ≥ 95 % (`frames/VPII/modules_fit.md`).

### 5.2 Ba quyết định thiết kế (cần Danny duyệt)

1. **Khớp xoay bắp tay thành ổ xoay bị động, nên còn 22 servo thay vì 24.**
   - Cánh tay concept chỉ dài ~58 mm từ tâm vai tới khuỷu. Ba servo nối tiếp (vai nghiêng, xoay bắp tay, khuỷu) không đặt được mà vẫn quay được.
   - Mọi cách thử đều làm khuỷu kẹt (tầm chỉ còn ±5°): dời servo, đổi vị trí khớp, quét tầm.
   - Phương án khác: dùng servo nhỏ hơn cho khớp này (`?` chưa có thông số).
2. **Khuỷu: servo đặt trong cẳng tay, truyền bằng bánh răng.** Giá chữ U của servo đặt tại khớp quá to so với tay concept.
3. **Vai phải giơ qua đầu giới hạn −113° (gốc −150°).** Vượt mức này, giá chữ U của vai chạm phần khung bắp tay.

### 5.3 Thân khâu và lỗ bắt giáp

- **Chia khâu** (`segment.py`): mỗi điểm của concept thuộc "xương" gần nhất, có trọng số theo độ to của chi. Thân giữa được cắt ngang tại eo, gập ngực, cổ. Kết quả là 21 đoạn, cũng là mặt ngoài của các mảnh giáp (`segments_sheet.png`).
- **Thân khâu** (`build_frame.py`) = các phần mô-đun của khâu + thanh nối Ø10 (thân giữa Ø12) theo cây khung ngắn nhất. Thanh nối:
  - tự vòng qua mô-đun của khâu khác và cung quay của giá chữ U;
  - được khoét theo khối quét của khâu khác ở mọi tư thế, nhưng chỉ khi khâu vẫn liền một khối;
  - được cắt để không lộ ra ngoài concept co 1,8 mm.
- **Lỗ bắt giáp:**
  - 267 cột Ø7, đầu cột cách mặt giáp 8,5 mm, có lỗ **lục giác** 3,1 mm sâu 5 mm;
  - chốt rời lục giác cắm vào lỗ lục giác nên không xoay được, một chốt đã đủ giữ một mảnh nhỏ;
  - đây là chuẩn điểm cắm chung của hãng.
- **Đối xứng:** bên trái là ảnh gương của bên phải ở mọi bước.

### 5.4 Mô phỏng chuyển động

- **Bộ tư thế:** 134 tư thế mẫu của VPI (11 tư thế tĩnh + 123 khung động tác), cộng các tư thế xen giữa, tổng 290. Các tư thế xen giữa đảm bảo khung không chạm cả khi đang đi giữa hai tư thế.
- **Kết quả:** khung–khung **0 va chạm**. Giáp–khung và giáp–giáp **0 va chạm** (`kin_check.py` qua 134 tư thế).
- **Tầm dùng đạt được:** xem bảng ở tờ 1 của bản vẽ. Chỉ `sh_roll_R` giảm.

| Chuỗi chuyển động mẫu | File |
|---|---|
| Lần lượt các tư thế: tay trước, dang tay, giơ tay vẫy, cúi người, ngả sau, đá chân, nhấc gối, dạng chân, cúi đầu | `armors/Tusker/vpii/renders/motion_demo.gif` |
| Chuỗi động tác (123 khung) | `armors/Tusker/vpii/renders/motion_dance.gif` |
| Ảnh từng tư thế tĩnh, 2 góc | `armors/Tusker/vpii/renders/poses/`, bảng tổng: `poses_sheet.png` |

![Các tư thế](../armors/Tusker/vpii/renders/poses_sheet.png)

## 6. Giáp Tusker trên VPII

`make_shell.py` lấy mặt ngoài là đoạn concept của từng khâu, thành 1,4 mm, khe với khung 0,3 mm. Sau đó:
- tách mảnh theo hướng lắp;
- dựng trụ đỡ chốt tới lỗ của khung;
- khoét chéo giữa giáp các khâu theo vùng quét mọi tư thế.

| Vòng | Thay đổi | Mảnh giữ / bỏ | Độ chính xác |
|---|---|---|---|
| 1 | Bản đầu trên VPII | 22 / 22 | 62,3 % |
| 2 | Cột dài hơn (đầu cột cách mặt 8,5 mm), thêm lỗ; bàn chân một mảnh; bàn tay, bắp tay dưới tách trước/sau | 24 / 18 | 72,3 % |
| **3 (chọn)** | Lỗ lục giác: một chốt khoá được xoay; vỏ ôm khâu có chốt bắt khung được giữ | **37 / 5** | **81,7 %** |
| 4 | Vai và bắp tay trên thành một mảnh rút ra ngoài | 35 / 3 | 80,2 % (kém hơn, không dùng) |
| 5 | Bỏ móc cằm; thanh khung không lộ ra (kéo đầu mút vào trong, đi vòng); giá chữ U phạt phần lộ ra ngoài concept | 33 / 9 | 79,7 % |
| **6 (hiện tại)** | Như vòng 5, mảnh chưa có chốt được giữ, đánh dấu "cần keo" (`style.json: allow_glue`) | **42 / 0** (9 cần keo) | **86,0 %** (chỉ mảnh có chốt: 79,7 %) |

Độ chính xác tính trên 8 hướng nhìn, lệch ≤ 2 mm mới tính là khớp, không tính hai ngà (concept 3D không có ngà để so). Có tính ngà: 80,9 %.

**Kiểm nghiệm thu vòng 6:** tiêu chí 3 KHÔNG đạt vì 9 mảnh cần keo; các tiêu chí khác đạt như bảng dưới (số của vòng 3).

**Kiểm nghiệm thu vòng 3** (`armors/Tusker/vpii/verify.json`):

| # | Tiêu chí | Kết quả |
|---|---|---|
| 1 | Không va chạm qua 134 tư thế | ĐẠT |
| 2 | Không chốt nào ở lỗ bị quét | ĐẠT |
| 3 | Mỗi mảnh giữ chắc (≥ 2 chốt, chặn xoay, hoặc chốt lục giác) | ĐẠT |
| 4 | Chốt in nằm | ĐẠT |
| 5 | Kín nước; thành p1 ≥ 0,8, p5 ≥ 1,0, trung vị ≥ 1,2 mm | ĐẠT (3 mảnh cổ/vai được làm sạch thêm, ghi trong `shell_report.json`) |
| 8 | Mảnh cùng khâu không chồng nhau | ĐẠT |
| 9 | Có hai ngà | ĐẠT |
| 10 | Trọng tâm ngực ±15 mm | ĐẠT (y = 2,6 mm). Khối lượng chỉ báo, theo giả định servo đủ khoẻ |

**Khối lượng giáp vòng 6:** tổng ~356 g (chân 2 × 54–55 g, hông 66,5 g, ngực + đầu 69,6 g, tay 2 × 46 g, vai 2 × 3,5 g, bụng 11,5 g). Vòng 3: tổng ~337 g (resin 1,15 g/cm³). Phân bổ: chân 2 × 53 g, hông 65 g, ngực + đầu 68 g, tay 2 × ~42 g, bụng 11 g.

## 7. Bản vẽ kỹ thuật

`frames/VPII/drawings/VPII_Tusker_drawings.pdf`, 16 tờ A3, chiếu góc thứ nhất, đơn vị mm. Mọi số lấy từ file lưới:
- **tờ 1:** bản tổng thể 3 hình chiếu, bảng 24 khớp (servo, kiểu mô-đun, tầm dùng), kích thước bao theo concept đã bỏ móc cằm;
- **tờ 2–8:** từng chi tiết khung (25 khâu, càng rời, một mẫu bánh răng), mỗi chi tiết có hình chiếu đứng/cạnh/bằng, kích thước bao, thể tích, khối lượng, số lỗ chốt;
- **tờ 9–16:** 37 mảnh giáp + 2 ngà.

**Danh mục vật tư (BOM) chính:**

| Vật tư | Số lượng | Ghi chú |
|---|---|---|
| Servo STS3032 | 12 | |
| Servo SCS0009 | 10 | |
| Bánh răng m0,5 z24 dày 3,6 mm (in resin) | 33 | |
| Trục thép Ø2 cho bánh răng | 33 | `?` chiều dài theo hộp |
| Trục thép Ø3 cổ tay | 2 | `?` |
| Chốt lục giác 3,0 × 7,5 (in resin) | 70 + 8 dự phòng | |
| Chốt lục giác dài | 2 + 1 | |
| Chốt nối Ø2 × 4,5 | 12 + 2 | |
| Vòng O-ring tạo ma sát cho ổ xoay bắp tay | 2 | `?` cỡ chưa chốt |

## 8. File sẵn sàng in (chưa in)

Máy tính thử: MSLA khổ 298 × 164 mm (`tools/resin/printers/msla-ideal-298x164.ini`). Máy thật của farm vẫn là `?`. Mỗi bàn có `plate_NN.stl`, `plate_NN.sl1` (đã có giá đỡ cây) và sơ đồ `plate_NN.png`.

| Bộ | Bàn | Resin | Thời gian (ước) | Thư mục |
|---|---|---|---|---|
| Giáp (trắng T, carbon C) | 7 | 867,7 ml | 14,9 h | `armors/Tusker/vpii/plates/` |
| Khung + càng rời + bánh răng | 3 | 526,0 ml | 7,1 h | `frames/VPII/print/plates/` |

Lưới từng chi tiết (STL, toạ độ lắp ráp):
- khung: `frames/VPII/links/`, `frames/VPII/parts/`;
- giáp: `armors/Tusker/vpii/assembly/`;
- chốt: `armors/Tusker/vpii/pins/`.

**Chưa in:** theo yêu cầu của Danny, chỉ in khi bản vẽ đạt ≥ 90 %. Bản này đạt 86,0 % (có 9 mảnh dán keo).

## 9. Còn lại để đạt ≥ 90 % (sau vòng 6)

Trần là 93,5 %. Hiện đạt 86,0 %, tính cả mảnh dán keo.

1. **Khe khoét chéo giữa giáp các khâu ở gối, vai, hông.** Đây là phần mất lớn nhất còn lại, ước 4–6 điểm.
   - Nguyên nhân: giáp khâu sau bị khoét theo vùng quét của giáp khâu trước ở mọi tư thế, nên quanh khớp có khe hở lớn.
   - Cách sửa theo các hãng mô hình: **giáp liên động**, tức mảnh nhỏ gắn ở khớp, trượt hoặc lật theo góc khớp (chụp gối, vai). Cần thêm loại mảnh mới vào `make_shell.py`.
2. **Bỏ keo ở 9 mảnh.**
   - Bụng: thêm cột bắt giáp từ hộp servo eo ra mặt trước và sau.
   - Vai: cột từ giá chữ U vai nghiêng lên mặt vai.
   - Bắp tay trên, bàn tay trái sau: tương tự.
   - Cách làm: sinh cột theo vị trí từng mảnh (biết trước hướng tách mảnh), thay cho lấy mẫu đều. Không làm đổi % nhưng đạt tiêu chí 3.
3. **Phần khung còn lộ:**
   - đỉnh vai (giá chữ U của vai nghiêng nhô lên ~1,6 cm³ mỗi bên);
   - mặt trong cổ chân;
   - đáy bàn chân (hộp servo cổ chân nghiêng thấp hơn đế).
   - Cách sửa: hạ giá chữ U vai, đổi hướng hộp servo cổ chân. Ước +1–2 điểm.
4. **Tạc lại chi tiết cơ khí của concept 2D** lên khối 3D: khe, đĩa khớp, mặt nạ, mép giáp. Bước dựng 3D đã làm mất các chi tiết này, móc cằm vừa sửa là một ví dụ. Không đổi %, nhưng làm bản in giống ảnh concept hơn.
5. **Đo thật và in mẫu thử kỹ thuật:** servo, horn, khớp gối có bánh răng, chốt lục giác.

## 10. Rủi ro và giả định

| Giả định / rủi ro | Ảnh hưởng | Trạng thái |
|---|---|---|
| Servo đủ khoẻ (Danny cho giả định) | Gối, hông chịu ~53 g giáp mỗi chân + khung | Giả định |
| Kích thước horn, trục ra, ổ đỡ servo | Hốc servo, đĩa horn | `?` phải đo |
| Độ rơ chuỗi bánh răng m0,5 resin | Cổ chân gập (8 bánh) | `?` phải in thử |
| Dung sai resin (khe 0,15 hốc servo, 0,2 chốt) | Lắp ráp | `?` phải in thử |
| Máy in và loại resin của farm | Thời gian, resin | `?` |
| Đường dây điện, pin, mạch | Chưa chừa chỗ ở VPII | Ngoài phạm vi lần này |

## Phụ lục A. Chạy lại toàn bộ

```bash
source env/activate.sh
V=docs/vipla; F=$V/frames/VPII; A=$V/armors/Tusker/vpii
"$VIPLA_PY" $V/tools/frame/skeleton.py --mesh $V/armors/Tusker/sculpt/mesh_concept_hy_s7.glb --out $F
"$VIPLA_PY" $V/tools/frame/place_modules.py --vp $F
"$VIPLA_PY" $V/tools/frame/segment.py --vp $F
rm -f $F/poses.json
"$VIPLA_PY" $V/tools/frame/build_frame.py --vp $F --vpi $V/frames/VPI
"$VIPLA_PY" $V/tools/frame/frame_check.py --frame $F --poses $F/poses_vpi.json --dense --clamp-out $F/poses.json --out $F/frame_check_vpi.json
"$VIPLA_PY" $V/tools/frame/frame_check.py --frame $F --dense --out $F/frame_check.json
"$VIPLA_PY" $V/tools/armor-shell/keepout.py --frame $F --out $A/keepout
"$VIPLA_PY" $V/tools/armor-shell/make_shell.py --frame $F --style $A/style.json --keepout $A/keepout --out $A   # ~65 phút
(cd $A && "$VIPLA_PY" ../../../tools/armor-shell/verify_shell.py --frame ../../../frames/VPII --armor . --wall 0.8,1.0,1.2)
"$FILM_BLENDER" -b --python $V/tools/armor-shell/visual_accuracy_bl.py -- --target <tuyệt đối>/concept.stl --real @<danh sách STL> --out <kết quả.json>
"$VIPLA_PY" $V/tools/frame/drawings.py --frame $F --armor $A --images <3 ảnh> --out $F/drawings
"$VIPLA_PY" $V/tools/resin/resin_plates.py --armor $A --printer $V/tools/resin/printers/msla-ideal-298x164.ini --out $A/plates --slicer <prusa-slicer-console.exe> --datadir <env/tools/prusaslicer-data>
```

Lưu ý: vòng 3 của giáp được dựng trên khung trước khi thêm bước cắt thanh lộ ra (`CLIP`). Bước cắt này làm mất 4 lỗ (`foot_*.+Y.1`, `hand_*.+Y.1`), không mảnh giáp nào dùng các lỗ đó. Đã kiểm lại va chạm và 8 tiêu chí trên khung đã cắt.

## Phụ lục B. Chỉ mục file

| Nội dung | Đường dẫn |
|---|---|
| Concept đã chọn | `armors/Tusker/concept/vipla_space_s7002_v07_e8001_full.png` |
| Khối 3D concept, đích so sánh | `frames/VPII/concept.stl` |
| Khung: khâu in, bao, chi tiết rời, bánh răng | `frames/VPII/links/`, `envelopes/`, `parts/` |
| Khung: khớp, lỗ, tư thế | `frames/VPII/joints.json`, `hardpoints.json`, `poses.json`, `poses_vpi.json` |
| Ảnh khung | `frames/VPII/frame_sheet.png`, `modules_sheet.png`, `segments_sheet.png` |
| Giáp | `armors/Tusker/vpii/assembly/`, `shell_report.json`, `verify.json` |
| Độ chính xác | `armors/Tusker/vpii/accuracy/` |
| Ảnh, chuyển động | `armors/Tusker/vpii/renders/` |
| Bản vẽ | `frames/VPII/drawings/VPII_Tusker_drawings.pdf` |
| Bàn in | `armors/Tusker/vpii/plates/`, `frames/VPII/print/plates/` |
