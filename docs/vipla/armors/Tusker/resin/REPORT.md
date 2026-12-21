# Báo cáo: quy trình in resin để ra giáp giống concept

Ngày 2026-12-19. Yêu cầu của Danny: cài công cụ cần thiết, nghiên cứu hoàn thiện quy trình sản xuất, in resin, bản in phải ra bộ giáp giống y concept.

## Tóm tắt

- **Quy trình đã chạy được từ đầu đến cuối bằng công cụ:** concept → khối 3D → nắn lên khung → vỏ có chốt → kiểm 134 tư thế → xếp bàn in resin → cắt lớp có giá đỡ tự động. Mỗi bước là một lệnh, kết quả lặp lại được.
- **Về hình dáng, đã có bản số giống concept:** khối 3D sinh từ ảnh concept được nắn lên khung VPI (cột 3 trong ảnh dưới) mang đúng dáng concept: vai rộng, ngực và bụng khối, chân to, hai ngà.
- **Nhưng mới 44,0 % bề mặt đó thành được mảnh in gắn chắc vào khung.** Phần còn lại vướng ba giới hạn của khung, không giải được ở phía giáp: không có điểm bắt, vỏ concept quá sát mặt lỗ, và ngân sách khối lượng servo ở chân.
- Vì vậy chưa thể nói bản in "giống y concept". Muốn đạt cần bạn quyết một trong các hướng ở mục 5.

![Các bước](renders/pipeline_v3.png)

Từ trái sang: concept đã chọn · khối 3D Hunyuan3D sinh từ concept · khối đó nắn lên khung VPI (mục tiêu) · các mảnh in thật gắn được lên khung.

## 1. Quy trình

| Bước | Công cụ | Kết quả lần này |
|---|---|---|
| Khối 3D từ concept | Hunyuan3D 2.1 trong ComfyUI (dự án film lab), octree 512 | Lưới toàn thân, sát concept. Pixal3D và cách "mặc giáp lên ảnh khung" cho kết quả kém hơn |
| Nắn lên khung | `tools/armor-shell/fit_concept.py` (mới) | Đặc hoá lưới, tìm mốc háng, nách, cổ; nắn từng chi theo trục chi của khung (giãn dài ×1,02 tay, ×1,11 chân, không giãn ngang); chia theo khâu |
| Vỏ, chốt, khe hở | `tools/armor-shell/make_shell.py`, chế độ `outer_mesh` (mới) | Thành vỏ đều 1,4 mm (chân 1,25) đo bằng khoảng cách thật; hồ sơ chốt cho resin (khe 0,2, lỗ sâu 3,0) |
| Kiểm | `verify_shell.py --wall 0.8,1.0,1.2`, `coverage.py` (mới) | Xem mục 2 |
| Bàn in | `tools/resin/resin_plates.py` (mới) + PrusaSlicer 2.9.8 | 11 bàn, 474,5 ml resin, ~19,1 giờ in (ước) |

Quy trình chi tiết, thông số thiết kế cho resin, hậu kỳ và an toàn: [`standards/resin-production.md`](../../../standards/resin-production.md).

**Công cụ đã cài, tất cả trong `env/` của dự án:** PrusaSlicer 2.9.8 và UVtools 7.2.1 (bản portable, `env/tools/`), rembg với mô hình tách nền (`env/models/`), scikit-image, fast-simplification. Cấu hình PrusaSlicer ghi vào `env/tools/prusaslicer-data`.

## 2. Kết quả lần chạy cuối (lần 3)

### Kiểm kỹ thuật

| # | Tiêu chí | Kết quả |
|---|---|---|
| 1 | Không va chạm qua 134 tư thế | ĐẠT |
| 2 | Không chốt nào ở lỗ bị quét | ĐẠT |
| 3 | Mỗi mảnh được giữ chắc (≥ 2 chốt hoặc chặn xoay) | ĐẠT |
| 4 | Chốt in nằm, runner vừa bàn in | ĐẠT |
| 5 | Kín nước; thành p1 ≥ 0.8, p5 ≥ 1, trung vị ≥ 1.2 mm | ĐẠT |
| 6 | File khung không đổi | ĐẠT |
| 8 | Các mảnh cùng khâu không chồng nhau | ĐẠT |
| 9 | Có hai ngà | ĐẠT |
| 10 | Khối lượng trong ngân sách, trọng tâm ngực ±15 mm | KHÔNG |

### Khối lượng (resin 1,15 g/cm³)

| Vùng | Giáp (g) | Ngân sách (g) | |
|---|---|---|---|
| Vai phải | 0 | 40 | đạt |
| Vai trái | 0 | 40 | đạt |
| Tay phải | 20,7 | 60 | đạt |
| Tay trái | 20,3 | 60 | đạt |
| Ngực, lưng, đầu | 30,6 | 120 | đạt |
| Chân phải | 52,4 | 45 | **vượt** |
| Chân trái | 52,0 | 45 | **vượt** |
| Hông | 35,3 | 150 | đạt |
| Bụng (ngoài bảng ngân sách) | 1,7 | — |  |

### Độ phủ concept

Tỉ lệ bề mặt khối concept-trên-khung được mảnh in thật tái hiện (sai lệch ≤ 1,5 mm):

| Vùng | Phủ |
|---|---|
| chân dưới (0–140) | 46,6 % |
| đùi (140–250) | 66,6 % |
| hông, bụng (250–320) | 45,9 % |
| ngực, tay (320–410) | 22,8 % |
| đầu (410+) | 13,0 % |
| **Toàn thân** | **44,0 %** |

### Ba lần chạy

| Lần | Thay đổi | Mảnh giữ | Phủ | Vấn đề |
|---|---|---|---|---|
| 1 | Chốt như bản FDM, thành 1,4 | 22 | 44,5 % | Ngực không gắn được (vỏ quá sát lỗ); chân 56–58 g |
| 2 | Chốt resin ngắn hơn, chân 1,1 | 23 | 50,4 % | Hai đùi chạm nhau; 6 mảnh một chốt tự xoay; thành chân mỏng 0,74 mm |
| 3 | Sửa thứ tự khoét trái/phải, bỏ mảnh tự xoay, chân 1,25 | 17 | 44,0 % | Đạt mọi tiêu chí trừ khối lượng chân và trọng tâm ngực |

Lần 3 phủ ít hơn lần 2 vì các mảnh chỉ có một chốt và xoay được (mũ, bụng, cẳng tay trước) bị bỏ hẳn: chúng không gắn chắc được, giữ lại là sai.

### Bàn in (máy tính thử: MSLA 16K, 211,68 × 118,37 mm)

| Bàn | Màu | Số chi tiết | Resin (ml) | Giờ (ước) |
|---|---|---|---|---|
| plate_01 | T | 1 | 80,7 | 2,89 |
| plate_02 | T | 1 | 83,0 | 3,37 |
| plate_03 | T | 1 | 31,1 | 1,74 |
| plate_04 | T | 1 | 39,7 | 1,68 |
| plate_05 | T | 1 | 28,6 | 1,75 |
| plate_06 | T | 3 | 75,7 | 1,71 |
| plate_07 | T | 2 | 39,7 | 1,58 |
| plate_08 | T | 2 | 29,0 | 1,23 |
| plate_09 | T | 73 | 38,7 | 1,51 |
| plate_10 | T | 6 | 1,2 | 0,3 |
| plate_11 | C | 3 | 27,1 | 1,35 |

Mỗi bàn có `plate_NN.stl`, `plate_NN.sl1` (đã có giá đỡ) và sơ đồ `plate_NN.png`. Thời gian là ước lượng cho máy nâng hạ thường.

## 3. Vì sao chưa giống y concept

| Giới hạn | Số liệu | Vùng bị ảnh hưởng |
|---|---|---|
| **Khung không có điểm bắt dùng được** | Vai, khớp hông, cổ, cổ chân, bắp tay trên chỉ có lỗ mồi M2 bị quét hoặc bị che; lưng bị che 23 mm; mũ không đủ chỗ cho chốt nối | Vai, cổ, khớp hông, cổ chân, lưng, mũ |
| **Vỏ concept quá sát mặt lỗ** | Concept ôm sát khung ở bắp tay, cẳng tay trước, bàn chân: khoảng từ mặt lỗ tới mặt ngoài dưới 3,8 mm, không đủ cho trụ đỡ chốt | Bắp tay, bàn chân, nửa trước cẳng tay |
| **Ngân sách khối lượng servo** | Chân dày như concept: 52 g mỗi chân ở thành 1,25 mm, ngân sách 45 g | Chân |
| **Trọng tâm ngực** | Chỉ còn giáp ngực trước: trọng tâm lệch 21 mm, giới hạn 15 mm | Ngực |

Cả bốn đều là giới hạn của khung (vị trí lỗ, servo), không chỉnh được bằng thông số giáp.

## 4. Những gì đã chắc chắn dùng được

- Khối concept-trên-khung (`sculpt/fit2/concept_on_frame.stl`) là bản số đúng dáng concept, đúng toạ độ khung: dùng được làm chuẩn cho mọi vòng sau.
- Chuỗi công cụ resin chạy thật: từ STL ra file in có giá đỡ, lượng resin, thời gian.
- 17 mảnh hiện có (ngực trước, hông trước, đùi, ống chân, cẳng tay sau, bàn tay, hai ngà, một mảnh bụng) đạt mọi kiểm kỹ thuật trừ khối lượng chân.

## 5. Cần bạn quyết

1. **Sửa khung** (khuyên làm): mở rộng CR-002, thêm lỗ chốt có trụ nhô ra ở vai, bắp tay, cổ, khớp hông, cổ chân, lưng, đầu, để vỏ concept với tới được. Đây là cách duy nhất để phủ gần hết concept mà vẫn lắp không keo.
2. **Khối lượng chân:** chọn một trong ba
   - dùng servo mạnh hơn ở hông và gối (sửa khung);
   - thành chân 1,0 mm bằng resin dai (giòn hơn, cần in thử);
   - chấp nhận chân thon hơn concept.
3. **Hướng nghiên cứu tiếp, không cần sửa khung:** vỏ "ôm khâu", hai nửa vỏ kẹp quanh khâu và khoá vào nhau, giữ bằng hình dạng khâu thay cho lỗ chốt. Cách này có thể gắn thêm vai, cổ, khớp hông, cổ chân. Chưa làm.
4. **Máy in và resin:** cho tôi biết máy resin của farm (hoặc dự kiến mua) để thay thông số máy tính thử, và loại resin cho vỏ và cho chốt.

## Phụ lục: chạy lại

```bash
source env/activate.sh
"$VIPLA_PY" docs/vipla/tools/armor-shell/fit_concept.py --frame docs/vipla/frames/VPI --mesh docs/vipla/armors/Tusker/sculpt/mesh_concept_hy_s7.glb --out docs/vipla/armors/Tusker/sculpt/fit2 --pitch 0.5
"$VIPLA_PY" docs/vipla/tools/armor-shell/make_shell.py --frame docs/vipla/frames/VPI --style docs/vipla/armors/Tusker/resin/style.json --keepout docs/vipla/armors/Tusker/shell/keepout --out docs/vipla/armors/Tusker/resin   # ~80 phút
cd docs/vipla/armors/Tusker/resin
"$VIPLA_PY" ../../../tools/armor-shell/verify_shell.py --frame ../../../frames/VPI --armor . --wall 0.8,1.0,1.2
"$VIPLA_PY" ../../../tools/armor-shell/coverage.py --target ../sculpt/fit2/concept_on_frame.stl --armor .
```

`make_shell.py` mất ~80 phút với giáp phủ kín (bước khoét chéo giữa các khâu chiếm phần lớn): cần tối ưu nếu chạy nhiều vòng.


---

# Cập nhật 2026-12-19 (vòng 4): vỏ ôm khâu, giả định servo và máy in

Danny duyệt CR-002, giao nghiên cứu vỏ "ôm khâu", và cho giả định: servo đáp ứng được khối lượng và cử động; đã có máy in phù hợp nhất.

## Đã làm

| Việc | Kết quả |
|---|---|
| CR-002 | Đánh dấu **đã duyệt**. Chưa gửi: tôi không có kênh tới bên sinh khung (`?` người gửi) |
| Vỏ ôm khâu | `make_shell.py` thêm chế độ `clamshell`: hai nửa vỏ cùng thiếu chốt bắt khung vẫn được nối bằng chốt nối (Ø3, hoặc Ø2 khi chật), rồi **phép thử kẹp**: dịch ±1 mm theo 3 trục và xoay ±2° quanh 3 trục, lần nào cũng phải chạm khâu. Không qua thì bỏ |
| Khối rời | Mảnh có khối rời không mang chốt (sẽ rơi ra khi lắp) giờ bị cắt bỏ khối đó, có ghi lại |
| Giả định servo | Khối lượng chuyển sang chỉ báo (`mass_budget: advisory`); thành vỏ 1,4 mm mọi nơi, khe hở với khung 0,3 mm |
| Giả định máy in | Hồ sơ máy MSLA khổ lớn `printers/msla-ideal-298x164.ini` (298 × 164 × 300 mm, ~20 µm). Máy cụ thể vẫn là `?` |
| In khung | Cắt lớp 25 khâu của khung: 3 bàn, 1025,5 ml resin (kể cả giá đỡ), ~7,4 giờ. Lỗi file khung ghi ở [CR-003](../../../frames/VPI/change-requests/CR-003-frame-printability.md) |

## Kết quả giáp vòng 4

- 20 mảnh gắn chắc; đạt 9/9 tiêu chí kiểm tự động (khối lượng chỉ báo). Tiêu chí lặp lại từng byte chưa chạy lại cho vòng này.
- **Phủ concept: 47,3 %** (vòng 3: 44,0 %). Theo vùng: chân dưới (0–140) 47,4 %, đùi (140–250) 64,2 %, hông, bụng (250–320) 44,4 %, ngực, tay (320–410) 26,6 %, đầu (410+) 64,2 %.
- Bàn in giáp trên máy khổ lớn: 5 bàn, 513,0 ml, ~9,4 giờ (máy 211 × 118 mm cần 11 bàn).

![Vòng 4](renders/pipeline_v4.png)

## Vỏ ôm khâu giúp được bao nhiêu

Ít hơn mong đợi: chỉ thêm bắp tay trên trái và hai nửa mũ. Lý do các mảnh còn bị bỏ (32 mảnh):

| Lý do | Số mảnh |
|---|---|
| Vỏ concept quá sát mặt lỗ, không đủ chỗ cho trụ chốt | 11 |
| Không đủ chỗ đặt chốt nối giữa hai nửa (vỏ mỏng sát khâu) | 9 |
| Khâu không có lỗ bắt dùng được | 7 |
| Nối được nhưng không bị kẹp (bụng: trượt và xoay tự do) | 2 |
| Một chốt, tự xoay | 2 |
| Bao của khâu che trụ chốt | 1 |

Nhận định: hình khối concept ôm quá sát khung VPI ở vai, tay, cổ, cổ chân, bàn chân. Không còn chỗ cho cả trụ chốt lẫn chốt nối. Vì vậy, kể cả với vỏ ôm khâu, phần còn thiếu chỉ mở được khi khung có lỗ bắt nhô ra (CR-002 R7, R8).

## Còn lại để đạt "bản in hoàn hảo"

1. **Gửi CR-002 và CR-003** cho bên sinh khung, nhận khung mới, chạy lại toàn chuỗi (lệnh ở Phụ lục).
2. **Hoặc nới concept ra khỏi khung:** cho phép khối concept to hơn ~4 mm quanh các vùng sát khung. Dáng sẽ hơi đầy hơn concept, nhưng có chỗ cho chốt mà không cần sửa khung.
3. **In thử vật thật:** mẫu dung sai chốt bằng resin, một bàn khung, một bàn giáp.
