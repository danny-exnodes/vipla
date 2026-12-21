# Tusker: kế hoạch hoàn thiện runner giáp

Trạng thái: đã thay bằng [bộ giáp vỏ sinh bằng mã](shell/REPORT.md) (runner thật ở `shell/runners/`). Bảng dưới là kế hoạch ban đầu, giữ để đối chiếu. Trước đó: **giáp giao diện** (tấm phẳng có chốt, sinh bằng mã) đã có runner và bản vẽ trong [`interface/`](interface/README.md). Vỏ giáp tạo dáng theo concept chưa dựng 3D, nên bảng mảnh ở mục 4 vẫn là dự kiến.

## 1. Đường đi từ concept tới runner

| Bước | Việc | Đầu ra | Công cụ | Trạng thái |
|---|---|---|---|---|
| 1 | Đưa concept đã duyệt vào bộ tài liệu | Ảnh các mặt, bảng màu | ComfyUI + Qwen | Xong: Danny chọn 2026-12-18, ba góc toàn thân ở `concept/tusker_final_views_v01.png` |
| 2 | Chia giáp thành mảnh theo khâu | Bảng mảnh (mục 4) | — | Nháp: 47 mảnh, 6 runner |
| 3 | Dựng 3D từng mảnh ở toạ độ lắp ráp | `assembly/*.stl` | Phần mềm dựng hình | Chưa làm |
| 4 | Gán mảnh vào khâu | `armor_map.json` | Soạn tay | Chưa làm |
| 5 | Kiểm tra va chạm và tầm quay | Báo cáo `kin_check.py --sweep` | `frames/VPI/kin_check.py` | Chưa chạy được (thiếu gói Python) |
| 6 | Cân khối lượng theo vùng | `armor_mass.json` | `?` chưa có công cụ | Chưa làm |
| 7 | Gán mảnh vào runner theo màu | `runner_spec.json` | Soạn tay | Mới có bản mẫu 3 mảnh |
| 8 | Xếp runner | `runners/<X>_runner.stl` | `runner.py` | Chưa chạy |
| 9 | Bản vẽ và hướng dẫn lắp | 3 file PDF | runner kit | Chưa chạy |
| 10 | In thử, lắp thử | Ghi chép in thử | Máy in | Chưa làm |

Bước 2 và 4 làm được ngay khi có concept; chúng quyết định số mảnh và số runner trước khi tốn công dựng hình.

## 2. Ràng buộc từ khung VPI

Số lỗ lấy từ `hardpoints.json`.

| Khâu | Lỗ chốt Ø3,1 | Lỗ mồi M2 | Ngân sách khối lượng |
|---|---|---|---|
| `chest` | 18 | 0 | 120 g chung cho ngực, lưng, đầu |
| `head` | 5 | 0 | (chung với ngực) |
| `neck` | 0 | 2 | (chung với ngực) |
| `abdomen` | 4 | 0 | `?` không có trong bảng ngân sách |
| `pelvis` | 16 | 0 | 150 g |
| `shyoke_R/L` | 0 | 2 | 40 g mỗi bên |
| `uarm_R/L` | 0 | 2 | 60 g mỗi bên, chung cả tay |
| `uarm2_R/L` | 5 | 0 | (chung cả tay) |
| `farm_R/L` | 12 | 0 | (chung cả tay) |
| `hand_R/L` | 18 | 0 | (chung cả tay) |
| `hipyoke_R/L` | 0 | 2 | `?` không có trong bảng ngân sách |
| `thigh_R/L` | 24 | 0 | 45 g mỗi bên, chung cả chân |
| `shin_R/L` | 21 | 0 | (chung cả chân) |
| `ankle_R/L` | 0 | 2 | (chung cả chân) |
| `foot_R/L` | 15 | 0 | (chung cả chân) |

Tổng ngân sách giáp: 560 g (2×40 + 2×60 + 120 + 2×45 + 150).

**Điểm vướng:** giáp vai đầu voi, mảnh đặc trưng nhất của Tusker và nặng tới 40 g, gắn vào `shyoke`, khâu chỉ có hai lỗ mồi vít M2 và không có lỗ chốt. Muốn giáp lắp không vít thì khung phải đổi các lỗ này thành lỗ chốt (yêu cầu R5 trong [CR-001](../../frames/VPI/change-requests/CR-001-screwless-joints.md)). Hai điểm bắt cũng là mức tối thiểu để chống xoay; nên xin thêm điểm thứ ba cho mảnh này.

## 3. Quy tắc chia mảnh

1. Mỗi mảnh gắn vào đúng một khâu. Mảnh vắt qua khớp phải tách đôi hoặc có bản lề.
2. Mỗi mảnh có ít nhất hai chốt Ø3 vào lỗ `D3.1x5`. Chốt in nằm ngang hoặc là chốt rời, theo [chuẩn mối ghép](../../standards/snap-fit.md).
3. Mỗi mảnh một màu. Chi tiết khác màu là mảnh riêng, ghép bằng chốt.
4. Giáp ôm quanh một khâu (ống quyển, đùi, cẳng tay) tách thành nửa trước và nửa sau.
5. Mảnh phải có một mặt đặt được xuống bàn in mà không cần support ở mặt nhìn thấy.
6. Váy giáp trước và sau có bản lề bị động, trục là đoạn sợi nhựa Ø1,75.
7. Bên trái là ảnh gương của bên phải, trừ khi concept cố ý bất đối xứng.

## 4. Bảng mảnh (nháp)

Lập theo concept Danny chọn ngày 2026-12-18: `concept/vipla_space_s7002_v07_e8001.png`, ba góc nhìn toàn thân ở `concept/tusker_final_views_v01.png`. Chưa có mảnh nào được dựng 3D, nên số mảnh và điểm bắt là dự kiến.

Ba màu nhựa: trắng bóng (T), đen carbon (C), vàng (V).

| Vùng | Mảnh | Khâu | Màu | Số mảnh | Ghi chú |
|---|---|---|---|---|---|
| Đầu | Mũ trước, mũ sau | `head` | T | 2 | 5 lỗ chốt |
| Đầu | Hộp cảm biến (mặt trước và hai đĩa bên) | `head` | C | 1 | Ghép vào mũ trước |
| Đầu | Dải đỉnh mũ | `head` | V | 1 | Ghép vào mũ |
| Ngực | Giáp ngực trước, giáp lưng | `chest` | T | 2 | 18 lỗ chốt |
| Ngực | Cột sống lộ | `chest` | C | 1 | Ghép vào rãnh giữa giáp lưng |
| Bụng | Tấm bụng nhiều đốt | `abdomen` | C | 1 | 4 lỗ chốt |
| Hông | Tấm hông trước, tấm hông sau | `pelvis` | T | 2 | 16 lỗ chốt cho cả vùng |
| Hông | Đai hông | `pelvis` | V | 1 | |
| Vai (mỗi bên) | Vòm vai | `shyoke` | T | 2 | Khâu này chỉ có 2 lỗ mồi M2: chờ CR-001 R5 |
| Tay (mỗi bên) | Bắp tay trước, bắp tay sau | `uarm2` | T | 4 | 5 lỗ chốt |
| Tay (mỗi bên) | Cẳng tay trước, cẳng tay sau | `farm` | T | 4 | 12 lỗ chốt |
| Tay (mỗi bên) | Dải cẳng tay | `farm` | V | 2 | Ghép vào cẳng tay |
| Tay (mỗi bên) | Ngà (lưỡi dài) | `farm` | T | 2 | Xem điểm cần kiểm bên dưới |
| Tay (mỗi bên) | Vòng kẹp ngà ở cổ tay | `farm` | V | 2 | Giữ gốc ngà |
| Tay (mỗi bên) | Giáp mu bàn tay | `hand` | T | 2 | 18 lỗ chốt |
| Chân (mỗi bên) | Đùi trước, đùi sau | `thigh` | T | 4 | 24 lỗ chốt |
| Chân (mỗi bên) | Đĩa hông | `thigh` | C | 2 | Ghép vào giáp đùi |
| Chân (mỗi bên) | Chụp gối | `shin` | T | 2 | 21 lỗ chốt cho gối và ống chân |
| Chân (mỗi bên) | Ống chân trước, ống chân sau | `shin` | T | 4 | |
| Chân (mỗi bên) | Mũi bàn chân, gót bàn chân | `foot` | T | 4 | 15 lỗ chốt |
| Chân (mỗi bên) | Đĩa cổ chân | `foot` | C | 2 | Ghép vào gót |
| | **Tổng** | | | **47** | T 34 · C 7 · V 6 |

Chưa có giáp cho `neck`, `uarm`, `hipyoke`, `ankle`: bốn khâu này chỉ có lỗ mồi vít M2 và nằm sát khớp.

Điểm cần kiểm khi dựng 3D:

- **Ngà.** Trong concept, ngà gắn ở cổ tay và chạy ngược lên quá vai. Theo kích thước khâu của khung (cẳng tay 84 mm, hai đoạn bắp tay 55 và 64 mm), lưỡi dài cỡ 200 mm: sát bề rộng runner 220 mm, mảnh và dài nên dễ cong vênh khi in và dễ gãy. Ngà cứng theo cẳng tay, nên khi gập khuỷu nó quét qua vùng vai và đầu: phải chạy `kin_check.py --sweep`. Khối lượng của nó tính vào ngân sách 60 g mỗi tay và nằm xa vai.
- **Bề mặt láng bóng.** Vỏ cong bóng là điểm đẹp của concept và cũng là thứ FDM làm kém nhất: mặt cong lộ vân lớp. Cần chọn một cách: nhựa bóng (silk) và chấp nhận vân, xử lý sau in (chà, sơn lót, sơn bóng), hoặc in vỏ bằng máy resin. Lựa chọn này quyết định quy trình của farm.
- **Bụng.** Concept vẽ bụng dạng múi; khi dựng sẽ làm thành các đốt giáp xếp lớp.
- **Dáng.** Concept vai rộng, eo thon; khung VPI dạng hộp. Vỏ giáp phải đủ dày ở vai và ngực để tạo dáng, trong ngân sách 120 g cho ngực, lưng, đầu.

## 5. Phân runner (nháp)

| Runner | Màu | Nội dung | Số mảnh |
|---|---|---|---|
| G | Trắng bóng | Đầu và thân: mũ ×2, ngực trước, lưng, hông ×2, vòm vai ×2 | 8 |
| H | Trắng bóng | Hai tay: bắp tay ×4, cẳng tay ×4, mu bàn tay ×2 | 10 |
| J | Trắng bóng | Hai chân: đùi ×4, chụp gối ×2, ống chân ×4, bàn chân ×4 | 14 |
| K | Đen carbon | Hộp cảm biến, cột sống, bụng, đĩa hông ×2, đĩa cổ chân ×2 | 7 |
| L | Vàng | Dải đỉnh mũ, đai hông, dải cẳng tay ×2, vòng kẹp ngà ×2 | 6 |
| M | Trắng bóng | Ngà ×2 | 2 |

Ngà nằm riêng runner M vì dài và cần hướng in riêng (nằm phẳng). Mã màu nhựa cụ thể: `?`.

Quy tắc xếp:

- Nhóm theo màu trước, rồi theo vùng cơ thể. Bên phải đánh số trước, bên trái ngay sau.
- Runner rộng tối đa 220 mm. Chiều dài tối đa theo bàn in của farm: `?`.
- Một runner là một lần in một màu, nên số runner gần bằng số lượt máy cho một bộ. Ít runner lớn thì ít lượt thao tác; nhiều runner nhỏ thì in hỏng mất ít hơn. Chọn theo tỉ lệ in hỏng thực tế của farm: `?`.

## 6. Câu hỏi mở

| Câu hỏi | Trả lời |
|---|---|
| File concept giáp nằm ở đâu, dạng gì (ảnh, 3D) | Ảnh sinh bằng Qwen qua ComfyUI, trong `concept/`; bản chọn: `vipla_space_s7002_v07_e8001.png` |
| Ai dựng 3D giáp, bằng phần mềm nào | ? |
| Bảng màu đầy đủ | Trắng bóng, đen carbon, vàng; mã màu nhựa `?` |
| Kích thước bàn in của máy sẽ dùng | ? |
| Độ dày vỏ giáp mục tiêu | ? |
| Giáp cho `abdomen` và `hipyoke` được bao nhiêu gam | ? |
