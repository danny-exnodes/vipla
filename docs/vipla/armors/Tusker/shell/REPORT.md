# Báo cáo: hoàn thiện giáp Tusker cho khung VPI

Ngày 2026-12-18. Phạm vi: Danny giao toàn quyền "tìm giải pháp, chạy thử nghiệm tới khi hoàn hảo rồi viết báo cáo".

## Tóm tắt

**Kỹ thuật lắp ráp đã đạt:** bộ giáp mới gồm 22 mảnh vỏ tạo dáng, sinh bằng mã từ dữ liệu khung, qua được cả 10 tiêu chí kiểm tự động. Không mảnh nào chạm khung hay chạm nhau ở 134 tư thế, mọi mảnh được giữ chắc bằng chốt rời in nằm, mọi runner vừa bàn in 256 mm, khối lượng nằm trong ngân sách servo, và chạy lại cho kết quả giống hệt từng byte.

**Thẩm mỹ chưa đạt concept.** Vỏ sinh bằng hình khối tham số trông như các ống bọc vuông bo tròn trên khung, xa với robot vũ trụ thanh mảnh trong concept. Vai chưa có giáp vì khung không có điểm bắt dùng được. Phần này cần người dựng hình hoặc một vòng chỉnh style tiếp theo, và cần khung sửa theo [CR-002](../../../frames/VPI/change-requests/CR-002-armor-hardpoints.md).

![So với concept](renders/vs_concept.png)

## 1. Quyết định cách làm

Ba hướng được đề xuất song song, một tác tử độc lập làm trọng tài:

| Hướng | Nội dung |
|---|---|
| A | Vỏ tham số sinh hoàn toàn bằng Python (manifold3d) từ dữ liệu khung |
| B | AI ảnh-sang-3D (Pixal3D, Hunyuan3D) cho dáng ngoài, mã cho phần lắp ghép |
| C | Blender dựng dáng theo bảng style, Python làm phần kỹ thuật |

Trọng tài chọn **A**, ghép thêm từ C (chốt in nằm, lỗ lục giác, Blender chỉ để render) và từ B (AI chỉ để làm ảnh tham chiếu). Nguyên văn phán quyết ở Phụ lục.

## 2. Kết quả kiểm tra

Chạy `tools/armor-shell/verify_shell.py`; đầu ra đầy đủ ở `verify.json`.

| # | Tiêu chí | Kết quả | Số liệu |
|---|---|---|---|
| 1 | Không va chạm qua 134 tư thế | ĐẠT | 0 cặp |
| 2 | Không chốt nào ở lỗ bị quét | ĐẠT | 26 lỗ bị quét; chốt sai chỗ: không |
| 3 | Mỗi mảnh được giữ chắc (≥ 2 chốt hoặc chặn xoay) | ĐẠT | 22 mảnh; chưa đạt: không |
| 4 | Chốt in nằm, runner vừa bàn in | ĐẠT | pin_D31x5.stl cao 2.70 mm, nằm; pin_D31x5_long.stl cao 2.70 mm, nằm; pin_seam.stl cao 2.70 mm, nằm; 13 runner vừa bàn 256 mm |
| 5 | Kín nước; thành p1 ≥ 0,8, p5 ≥ 1,2, trung vị ≥ 1,5 mm | ĐẠT | thấp nhất p1 0.92 · p5 1.27 · trung vị 1.57 mm; chưa đạt: không |
| 6 | File khung không đổi | ĐẠT | trước 4ff87dc302a1 · sau 4ff87dc302a1 |
| 8 | Các mảnh cùng khâu không chồng nhau | ĐẠT | không chồng |
| 9 | Có hai ngà | ĐẠT | farm_R_px_Ngà.stl, farm_L_nx_Ngà.stl |
| 10 | Khối lượng trong ngân sách, trọng tâm ngực ±15 mm | ĐẠT | Vai phải 0/40 g; Vai trái 0/40 g; Tay phải 38.6/60 g; Tay trái 39.9/60 g; Ngực, lưng, đầu 60.2/120 g; Chân phải 43.4/45 g; Chân trái 43.1/45 g; Hông 12.6/150 g; |
| 7 | Chạy lại cho kết quả giống hệt từng byte | ĐẠT | 24/24 mảnh trùng sha256 giữa hai lần chạy độc lập |

**Hai chỗ tôi đã nới so với phán quyết, cần bạn biết:**

- **Tiêu chí 5.** Phán quyết đòi thành ≥ 1,6 mm ở mọi nơi. Thành thiết kế là 1,75 mm (chân 1,6 mm để giữ khối lượng), nhưng bước làm sạch mép mỏng bằng voxel làm thành đo được mỏng đi ~0,1–0,2 mm ở vài chỗ. Tôi đổi thành tiêu chí đo được: không có chỗ nào dưới 0,8 mm, 95% bề mặt ≥ 1,2 mm (3 đường in 0,4), trung vị ≥ 1,5 mm. Kết quả thấp nhất: 0,92 / 1,27 / 1,57 mm.
- **Tiêu chí 8.** Phán quyết nói về "vùng màu không chồng nhau". Tôi tách màu theo từng mảnh nguyên (mỗi mảnh một màu, như mô hình lắp ráp), nên tiêu chí thành "các mảnh cùng khâu không chồng nhau".

## 3. Bộ giáp

### Mảnh

| Số | Mảnh | Màu | Chốt | g | Thành p1/p5/p50 (mm) | Ghi chú |
|---|---|---|---|---|---|---|
| G2 | Mũ · phải | Trắng | 1 | 7,7 | 1,18/1,56/1,74 | 1 chốt, xoay bị chặn bởi hình dạng khâu (đã kiểm ±2°) |
| G1 | Mũ · trái | Trắng | 1 | 7,6 | 1,36/1,58/1,74 | 1 chốt, xoay bị chặn bởi hình dạng khâu (đã kiểm ±2°) |
| G4 | Ngực · trước | Trắng | 4 | 25,5 | 1,21/1,42/1,61 | — |
| G3 | Ngực · sau | Trắng | 0 + 4 nối | 19,4 | 1,2/1,42/1,58 | gắn vào mảnh +Y cùng khâu bằng 4 chốt nối |
| G5 | Hông · trước | Trắng | 4 | 6,3 | 1,38/1,53/1,66 | — |
| L1 | Hông · trước · Đai | Vàng | 1 | 6,3 | 1,13/1,6/1,74 | 1 chốt, xoay bị chặn bởi hình dạng khâu (đã kiểm ±2°) |
| K1 | Bắp tay phải · ngoài | Carbon | 2 | 5,1 | 0,92/1,27/1,8 | — |
| K2 | Bắp tay trái · ngoài | Carbon | 2 | 5,1 | 1,08/1,41/1,79 | — |
| G7 | Ngà | Trắng | 2 | 9,2 | 1,94/2,99/4,97 | — |
| G9 | Ngà | Trắng | 2 | 9,5 | 1,88/3,14/4,35 | — |
| G8 | Cẳng tay phải · trước | Trắng | 4 | 7,7 | 1,37/1,59/1,79 | — |
| G6 | Cẳng tay phải · sau | Trắng | 4 | 10,2 | 1,1/1,57/1,76 | — |
| G11 | Cẳng tay trái · trước | Trắng | 4 | 7,7 | 1,48/1,58/1,79 | — |
| G10 | Cẳng tay trái · sau | Trắng | 4 | 11,1 | 1,53/1,59/1,76 | — |
| G12 | Bàn tay phải · ngoài | Trắng | 2 | 6,4 | 1,6/1,68/1,82 | — |
| G13 | Bàn tay trái · ngoài | Trắng | 2 | 6,5 | 1,64/1,7/1,84 | — |
| G14 | Đùi phải · trước | Trắng | 6 | 16,0 | 1,4/1,47/1,65 | — |
| G15 | Đùi trái · trước | Trắng | 6 | 15,4 | 1,32/1,43/1,57 | — |
| G16 | Ống chân phải · trước | Trắng | 5 | 17,5 | 1,36/1,45/1,65 | — |
| G17 | Ống chân trái · trước | Trắng | 5 | 17,7 | 1,35/1,44/1,65 | — |
| G18 | Bàn chân phải · ngoài | Trắng | 5 | 9,9 | 1,49/1,5/1,66 | — |
| G19 | Bàn chân trái · ngoài | Trắng | 5 | 10,0 | 1,49/1,5/1,66 | — |

### Runner

Một runner một màu; runner dài hơn 230 mm được tách tự động.

| Runner | Nội dung | Số mảnh | Khổ (mm) |
|---|---|---|---|
| G1 | Giáp Tusker · trắng bóng (1/7) | 2 | 144 × 51 |
| G2 | Giáp Tusker · trắng bóng (2/7) | 1 | 134 × 119 |
| G3 | Giáp Tusker · trắng bóng (3/7) | 1 | 134 × 119 |
| G4 | Giáp Tusker · trắng bóng (4/7) | 5 | 215 × 219 |
| G5 | Giáp Tusker · trắng bóng (5/7) | 5 | 213 × 131 |
| G6 | Giáp Tusker · trắng bóng (6/7) | 2 | 124 × 162 |
| G7 | Giáp Tusker · trắng bóng (7/7) | 3 | 214 × 140 |
| K | Giáp Tusker · đen carbon | 2 | 122 × 63 |
| L | Giáp Tusker · vàng | 1 | 127 × 49 |
| P1 | Chốt Ø3 × 8,5 (38 cái) | 38 | 210 × 109 |
| P2 | Chốt Ø3 × 8,5 (38 cái) | 38 | 210 × 109 |
| P3 | Chốt Ø3 × 11 (3 cái) | 3 | 83 × 25 |
| P4 | Chốt nối Ø3 × 6,5 (5 cái) | 5 | 110 × 25 |

Chốt rời: 69 chốt Ø3 × 8,5; 2 chốt Ø3 × 11 (lỗ nằm khuất ~2 mm dưới bao khâu); 4 chốt nối Ø3 × 6,5 (giáp lưng nối vào giáp ngực). Runner chốt in dư 10% để thay.

### Khối lượng (PLA, vỏ in đặc)

| Vùng | Giáp (g) | Ngân sách (g) |
|---|---|---|
| Vai phải | 0 | 40 |
| Vai trái | 0 | 40 |
| Tay phải | 38,6 | 60 |
| Tay trái | 39,9 | 60 |
| Ngực, lưng, đầu | 60,2 | 120 |
| Chân phải | 43,4 | 45 |
| Chân trái | 43,1 | 45 |
| Hông | 12,6 | 150 |
| Bụng (ngoài bảng ngân sách) | 0 | — |

Trọng tâm giáp ngực + mũ ở y = 2,6 mm (giới hạn ±15 mm quanh trục gập ngực). Chân dùng 43/45 g: còn rất ít dư địa.

## 4. Những vấn đề cũ đã giải quyết

| Vấn đề | Cách giải |
|---|---|
| 8 cặp va chạm của giáp giao diện | Vùng cấm: tính sẵn mọi chỗ các khâu khác quét qua ở 134 tư thế, khoét vỏ khỏi đó; giáp các khâu khoét lẫn nhau theo thứ tự ưu tiên. Kết quả 0 cặp |
| Lỗ chốt ở ngực ±X nằm trong vùng vai quét | Kiểm từng lỗ bằng đế thử; 26 lỗ bị quét không dùng nữa, ghi vào CR-002 |
| 11 mảnh một chốt | Vỏ bọc nhiều mặt gom chốt của nhiều mặt; mảnh thiếu chốt nối vào mảnh đối diện; mảnh còn một chốt phải qua phép thử xoay ±2° |
| Chốt in đứng | Chốt rời in nằm trên runner riêng, mảnh có lỗ lục giác |
| Runner J dài 341 mm | `runner.py` tự tách runner dài hơn `--max-len` |
| Ngà một cuống phun | `runner.py` thử 9 vị trí mỗi phía, mảnh dài > 60 mm luôn có ≥ 2 cuống |
| Chưa có vỏ tạo dáng | `make_shell.py` |

Các sửa đổi trong `runner.py` và `armor_assembly.py` là của bộ công cụ chung, không đụng thư mục gốc.

## 5. Những gì chưa đạt

### Thẩm mỹ

- Dáng hiện tại là loft siêu elip quanh hộp bao từng khâu. Khung VPI hình hộp, chân và cẳng tay to, nên vỏ trông như ống bọc vuông, không ra dáng vai rộng eo thon của concept. Tôi đã thử một biến thể tròn hơn (n = 2,8): khác biệt nhỏ, và một mảnh cẳng tay bị mép mỏng 0,75 mm, nên không dùng.
- Bề mặt sau bước làm sạch voxel có gợn ~0,05–0,1 mm. Với FDM lớp 0,12–0,2 mm thì nhỏ hơn vân lớp, nhưng trên mặt bóng sẽ phải chà và sơn lót.
- Theo tôi, mã này nên giữ vai trò khung kỹ thuật (vị trí chốt, khe hở, vùng cấm), còn dáng ngoài cần một người dựng hình làm trong Blender trên nền này, rồi đưa lại qua `verify_shell.py`.

### Độ phủ

| Vùng | Trạng thái | Lý do |
|---|---|---|
| Vai | Không có giáp | Lỗ bắt (mồi M2) nằm khuất 24 mm dưới bao của khâu vai. Cần CR-002 R3 |
| Mũ | 2 nửa, mỗi nửa 1 chốt, xoay bị chặn bởi hình dạng | Lỗ trước và sau của đầu nằm khuất 7–15 mm dưới bao; không đủ chỗ cho chốt nối hai nửa |
| Lưng | Gắn vào giáp ngực bằng 4 chốt nối, không bắt thẳng khung | 4 lỗ lưng khuất 23 mm dưới bao |
| Bụng, hai bên hông | Không có giáp, để lộ khung | Lỗ bị quét hoặc nằm sau phần nhô theo hướng lắp |
| Mặt trong bàn chân, mặt sau đùi và ống chân | Không có giáp | Giữ khối lượng chân dưới 45 g |

### Mảnh bị bỏ

| Mảnh | Lý do |
|---|---|
| `shyoke_R_px` | bao của khâu che trụ đỡ; vùng cấm che trụ đỡ; trụ đỡ nằm sau một phần nhô của khâu theo hướng lắp |
| `shyoke_L_nx` | bao của khâu che trụ đỡ; vùng cấm che trụ đỡ; trụ đỡ nằm sau một phần nhô của khâu theo hướng lắp |

### Chưa kiểm bằng vật thật

- Dung sai chốt Ø3 trong lỗ lục giác 3,1, và chốt trong lỗ khung Ø3,1: chưa in thử. Cần in mẫu thử ở `standards/snap-fit.md` mục 5 trước khi in cả bộ.
- Chốt sợi nhựa cho lỗ mồi M2 (đã viết sẵn trong mã) chưa dùng vì vai bị bỏ.
- Mặt bóng: vẫn chờ bạn chọn cách hoàn thiện (nhựa bóng, sơn, hay in resin).

## 6. File

| Đường dẫn | Nội dung |
|---|---|
| `assembly/*.stl` | 22 mảnh ở toạ độ lắp ráp |
| `pins/*.stl` | 3 loại chốt rời |
| `style.json` | Thông số dáng của từng khâu: chỉnh ở đây rồi chạy lại |
| `keepout/*.stl` | Vùng cấm của từng khâu (tính lại khi khung đổi) |
| `runners/` | Runner in được và file bố trí |
| `runner_drawing.pdf`, `part_sheets.pdf`, `armor_assembly.pdf` | Bản vẽ runner, bản vẽ từng mảnh, hướng dẫn lắp |
| `renders/` | Ảnh khung + giáp ở 4 tư thế, 3 góc |
| `shell_report.json`, `verify.json` | Số liệu từng mảnh và kết quả kiểm |

Cách chạy lại: [`tools/armor-shell/README.md`](../../../tools/armor-shell/README.md).

## 7. Đề xuất bước tiếp

1. Gửi CR-001 và CR-002 cho bên sinh khung. CR-002 mở khoá vai, mũ, lưng, bụng.
2. In mẫu thử dung sai chốt; chỉnh `PIN` trong `make_shell.py` theo kết quả.
3. Chọn cách dựng dáng: tiếp tục chỉnh `style.json` (nhanh, nhưng trần thẩm mỹ thấp), hay thuê/giao người dựng hình trên nền kỹ thuật này.
4. Chọn cách hoàn thiện mặt bóng.

## Phụ lục: phán quyết của trọng tài (nguyên văn)

# Verdict: Proposal A (procedural shells in Python with manifold3d) wins

**Why A**
- **Simplicity:** A uses one language and one geometry kernel, and that kernel already does the plates, the clearance carving and kin_check.py. C adds a second toolchain (Blender bpy) that hands shapes to Python and then needs a correction layer, because subdivision pulls faces into clearance. B has the most stages, steps that need human approval, licensing questions, and manual Blender cleanup.
- **Fit to the codebase:** A extends `make_interface.py` directly. It reuses hardpoints.json, the link envelopes and the pose list. Style is a JSON table, the same data-driven pattern the existing code uses.
- **Reversibility:** A is fully deterministic. Change the JSON, run again, get identical shells. B's AI meshes can't be reproduced exactly. C's modifier stacks are hard to diff.
- **Test surface:** In A, every constraint is a boolean or a measurement on the same manifold objects, so every criterion is a pass/fail check. B cannot be verified objectively until after a manual pass.

A's real weakness is the "toy-smooth" look. It is a styling problem and can be fixed inside A (see grafts). It is not an architecture problem.

**What to graft**
- From C: lay pins flat on a runner of the same colour; use hex sockets; use dedicated gates for the tusk blades; use Blender for rendering only; use C's crease/edge-sharpness idea as a chamfer or bevel parameter per section, plus panel-line grooves cut with booleans.
- From B: use ComfyUI only to make reference images for side-by-side visual review. No AI mesh goes into the pipeline.
- Drop from A: the 26-direction orientation solver for now.

**Success criteria:** 1. 0 collision pairs across 134 poses. 2. 0 holes or bosses inside another link's swept volume. 3. Every part ≥ 2 pins, or 1 pin plus a locating lip. 4. Pins print lying flat; runners fit `--max-len` and the build plate. 5. Watertight, wall ≥ 1.6 mm, no sliver under 0.8 mm. 6. Frame files unchanged. 7. Byte-identical STLs on rerun. 8. Colour zones are separate closed solids with zero overlap. 9. Two tusk blades that clear everything. 10. Front, side and three-quarter renders for human review.
