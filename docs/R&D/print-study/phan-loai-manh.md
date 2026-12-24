# Phân loại 305 loại mảnh theo cách làm

Bảng này do mã tạo ra từ [`phan-loai-manh.csv`](phan-loai-manh.csv) (`scripts/sua_phan_loai.py`), không sửa tay. Số liệu lấy từ mô hình máy tính ngày 24/12/2026. **Chưa in mảnh nào.** Giải thích từ và lời khuyên: [báo cáo 19](../19-in-vat-lieu-nha-cung-cap.md).

MSLA là cách in resin bằng màn hình. FDM là cách in sợi nhựa. Kích thước là khối bao nhỏ nhất, đơn vị mm. Thể tích là của một mảnh, chưa tính giá đỡ.

| Nhóm | Số loại | Số mảnh | Thể tích cả robot (cm3) |
|---|---|---|---|
| Resin ABS-like (R1) | 24 | 46 | 38,2 |
| Resin dai (R2) | 197 | 329 | 596,9 |
| In sợi nhựa (F) | 0 | 0 | 0 |
| Kim loại mua sẵn (M1) | 17 | 32 | 8,8 |
| Kim loại phải gia công (M2) | 54 | 90 | 7,4 |
| Servo (S) | 13 | 22 | 161,0 |
| **Cộng** | **305** | **519** | |

File trong thư mục `stl` chỉ có một bên. Mảnh có 2 bản ở chân, hông, tay thường là một trái, một phải: bên kia phải lật gương.

Mười loại mảnh đổi nhóm sau lượt kiểm chéo: `sole_welt` (F sang R2), `foot_core` (F sang R2), `hip_well` (F sang R1), `belt_liner` (R1 sang R2), `thigh_carbon_front` (R1 sang R2), `arch_side_in` (R1 sang R2), `arch_side_out` (R1 sang R2), `collar_half_out` (R1 sang R2), `collar_half_inn` (R1 sang R2), `hip_drum` (R1 sang R2).

Không còn mảnh nào có khe hẹp dưới 0,15 mm bên trong rộng từ 4,5 mm2 trở lên.

## Resin ABS-like (R1): 24 loại, 46 mảnh

Mảnh không uốn, không chịu lực servo. Resin ABS-like là đủ. Nếu chỉ dùng một loại resin thì in các mảnh này bằng resin dai luôn.

| Mảnh | Số | Cụm | Kích thước (mm) | cm3 | Cách làm | Đổi vật liệu được không | Lưu ý |
|---|---|---|---|---|---|---|---|
| `thigh_gold` | 2 | chân | 32,1 x 10,1 x 8,6 | 0,43 | MSLA lớp 0,05 mm; sơn vàng kim | Không nên FDM: chỉ giữ bằng một chốt Ø2, chốt này gãy theo lớp | gân ép chùng dần, thử một chốt trước |
| `thigh_carbon_rear` | 2 | chân | 64,4 x 31,9 x 31,8 | 2,85 | MSLA lớp 0,05 mm; sơn carbon tối | FDM được nhưng kém: đầu 0,4 hoặc 0,2 mm, PETG hoặc ABS, lớp 0,1. Xấu đi: thấy vân lớp, phải trét và chà; gân ép 0,05 mm không ra đúng, phải chỉnh tay từng chốt | gân ép chùng dần, thử một chốt trước |
| `thigh_gap` | 2 | chân | 24,1 x 9,6 x 4,8 | 0,15 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không nên FDM: mảnh quá nhỏ | gân ép chùng dần, thử một chốt trước |
| `hip_well` | 2 | chân | 33,2 x 31,5 x 6,0 | 0,96 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không nên FDM: phải mài thử từng cái, mà mỗi cái chỉ 0,96 cm3 | đổi từ F sang R1 sau lượt kiểm chéo; thứ tự lắp cho thấy chạm nhẹ với thigh_bone (0,05 mm3): thử khi lắp |
| `thigh_slot` | 2 | chân | 34,5 x 15,2 x 7,0 | 1,50 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM được nhưng kém: đầu 0,4 hoặc 0,2 mm, PETG hoặc ABS, lớp 0,1. Xấu đi: thấy vân lớp, phải trét và chà; gân ép 0,05 mm không ra đúng, phải chỉnh tay từng chốt | gân ép chùng dần, thử một chốt trước |
| `knee_cap` | 2 | chân | 37,2 x 26,6 x 11,5 | 1,73 | MSLA lớp 0,05 mm; sơn trắng bóng | FDM được nhưng kém: đầu 0,4 hoặc 0,2 mm, PETG hoặc ABS, lớp 0,1. Xấu đi: thấy vân lớp, phải trét và chà; gân ép 0,05 mm không ra đúng, phải chỉnh tay từng chốt | gân ép chùng dần, thử một chốt trước |
| `knee_skirt` | 2 | chân | 50,9 x 33,2 x 17,4 | 3,09 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM được nhưng kém: đầu 0,2 mm, PETG hoặc ABS, lớp 0,1. Xấu đi: thấy vân lớp, phải trét và chà; khe 0,3 mm tới mảnh chạy dễ bị cạ |  |
| `knee_disc_out` | 2 | chân | 25,5 x 25,5 x 7,2 | 0,89 | MSLA lớp 0,05 mm; sơn xám kim loại | Không nên FDM: nhiều thành dưới 0,6 mm hoặc mặt lắp sát dưới 0,1 mm | gân ép chùng dần, thử một chốt trước |
| `knee_disc_in` | 2 | chân | 25,0 x 25,0 x 7,5 | 0,86 | MSLA lớp 0,05 mm; sơn xám kim loại | Không nên FDM: nhiều thành dưới 0,6 mm hoặc mặt lắp sát dưới 0,1 mm | gân ép chùng dần, thử một chốt trước |
| `knee_hub_out` | 2 | chân | 28,1 x 24,5 x 6,3 | 0,41 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM được nhưng kém: đầu 0,2 mm, PETG hoặc ABS, lớp 0,1. Xấu đi: thấy vân lớp, phải trét và chà; gân ép 0,05 mm không ra đúng, phải chỉnh tay từng chốt | gân ép chùng dần, thử một chốt trước |
| `knee_hub_in` | 2 | chân | 26,2 x 25,8 x 6,7 | 0,21 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không nên FDM: chỉ giữ bằng một chốt Ø2, chốt này gãy theo lớp | gân ép chùng dần, thử một chốt trước |
| `knee_drum_out` | 2 | chân | 18,0 x 5,8 x 3,5 | 0,07 | MSLA lớp 0,05 mm; sơn xám kim loại | Không nên FDM: mảnh quá nhỏ | gân ép chùng dần, thử một chốt trước; có chỗ mỏng còn 0,24 mm (ngưỡng 2 % mỏng nhất): báo builder xem lại |
| `knee_drum_in` | 2 | chân | 16,7 x 7,4 x 2,5 | 0,07 | MSLA lớp 0,05 mm; sơn xám kim loại | Không nên FDM: mảnh quá nhỏ | gân ép chùng dần, thử một chốt trước |
| `knee_barrel` | 2 | chân | 15,6 x 9,3 x 8,3 | 0,24 | MSLA lớp 0,05 mm; sơn xám kim loại | Không nên FDM: mảnh quá nhỏ | gân ép chùng dần, thử một chốt trước |
| `knee_link_bar` | 2 | chân | 10,9 x 5,2 x 2,5 | 0,04 | MSLA lớp 0,05 mm; sơn xám kim loại | Không nên FDM: mảnh quá nhỏ | gân ép chùng dần, thử một chốt trước |
| `knee_barrel_gap` | 2 | chân | 15,6 x 15,2 x 1,0 | 0,17 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không nên FDM: mảnh quá nhỏ |  |
| `knee_post_frame` | 2 | chân | 23,0 x 16,0 x 2,3 | 0,36 | MSLA lớp 0,05 mm; sơn xám kim loại | Không nên FDM: mảnh quá nhỏ |  |
| `cup_liner_out` | 2 | chân | 24,1 x 24,1 x 7,5 | 0,61 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không nên FDM: mảnh quá nhỏ |  |
| `cup_liner_inn` | 2 | chân | 22,9 x 22,8 x 8,1 | 0,57 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không nên FDM: mảnh quá nhỏ |  |
| `ankle_ring_out` | 2 | chân | 32,0 x 20,4 x 5,2 | 0,94 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM được nhưng kém: đầu 0,4 hoặc 0,2 mm, PETG hoặc ABS, lớp 0,1. Xấu đi: thấy vân lớp, phải trét và chà; mép mỏng bị sứt |  |
| `front_cover` | 1 | hông | 47,3 x 44,4 x 25,3 | 4,22 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM được nhưng kém: đầu 0,4 hoặc 0,2 mm, PETG hoặc ABS, lớp 0,1. Xấu đi: thấy vân lớp, phải trét và chà; gân ép 0,05 mm không ra đúng, phải chỉnh tay từng chốt | gân ép chùng dần, thử một chốt trước |
| `crotch_strut` | 2 | hông | 24,4 x 14,4 x 8,5 | 0,39 | MSLA lớp 0,05 mm; sơn xám kim loại | Không nên FDM: mảnh quá nhỏ | gân ép chùng dần, thử một chốt trước |
| `stand_plug` | 1 | hông | 20,0 x 17,5 x 12,2 | 0,73 | MSLA lớp 0,05 mm; khuất, không cần sơn | Không nên FDM: mảnh quá nhỏ |  |
| `t_sternum_pin` | 2 | thân | 16,7 x 2,6 x 2,6 | 0,08 | MSLA lớp 0,05 mm; sơn vàng kim | Được: tiện đồng thau theo bản vẽ, thân Ø2,6, hai đầu Ø1,5 dài khoảng 1,5, tổng 16,7. Thanh trơn Ø2,5 không lắp được |  |

## Resin dai (R2): 197 loại, 329 mảnh

Mảnh có chốt xẻ, lưỡi lò xo, móc, vòng khoá, ổ servo, hoặc mảnh dài và mỏng. Cần resin dai: kéo giãn từ 20 % mới đứt.

| Mảnh | Số | Cụm | Kích thước (mm) | cm3 | Cách làm | Đổi vật liệu được không | Lưu ý |
|---|---|---|---|---|---|---|---|
| `thigh_shell_outer` | 2 | chân | 116,3 x 62,1 x 30,4 | 10,90 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3,43 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp; gân ép chùng dần, thử một chốt trước |
| `thigh_shell_inner` | 2 | chân | 46,8 x 30,1 x 17,0 | 1,74 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3,43 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp; gân ép chùng dần, thử một chốt trước |
| `thigh_carbon_front` | 2 | chân | 125,9 x 50,9 x 31,3 | 3,54 | MSLA lớp 0,05 mm; sơn carbon tối | Không FDM: phần mảnh gãy theo lớp | gân ép chùng dần, thử một chốt trước; đổi từ R1 sang R2 sau lượt kiểm chéo |
| `thigh_inner_black` | 2 | chân | 57,3 x 36,5 x 28,6 | 2,60 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `hip_disc` | 2 | chân | 25,4 x 25,4 x 8,3 | 1,44 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `hip_strut` | 2 | chân | 21,9 x 10,3 x 7,5 | 0,52 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `knee_post_insert` | 2 | chân | 19,4 x 6,7 x 5,4 | 0,12 | MSLA lớp 0,05 mm; sơn kim loại sáng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `calf_strip` | 2 | chân | 66,7 x 14,3 x 8,6 | 0,70 | MSLA lớp 0,05 mm; sơn carbon tối | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `toe_cap` | 2 | chân | 35,8 x 33,8 x 15,4 | 1,81 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3,44 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `instep_plate` | 2 | chân | 33,8 x 24,6 x 23,1 | 1,75 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3,44 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `heel_shell` | 2 | chân | 29,3 x 26,7 x 24,8 | 1,36 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3,44 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `heel_tab` | 2 | chân | 11,2 x 8,5 x 7,7 | 0,18 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3,17 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `foot_disc_out` | 2 | chân | 8,0 x 8,0 x 5,5 | 0,12 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3,88 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `foot_disc_in` | 2 | chân | 7,8 x 7,8 x 7,6 | 0,12 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3,63 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `foot_strap` | 2 | chân | 33,3 x 21,2 x 7,7 | 0,50 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3,17 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `foot_core` | 2 | chân | 77,5 x 30,7 x 30,2 | 4,47 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: vỏ cong nhìn thấy, phải đỡ bên trong, để lại vết và vân lớp | đổi từ F sang R2 sau lượt kiểm chéo |
| `sole_welt` | 2 | chân | 81,8 x 36,0 x 5,9 | 2,23 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: bậc của lớp in sợi lớn hơn khe, năm chốt đế sẽ không bấm được | đo ba gờ khoá chốt thép; đổi từ F sang R2 sau lượt kiểm chéo |
| `sole_outsole` | 2 | chân | 81,6 x 35,8 x 9,2 | 7,13 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3,67 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `ankle_disc_out` | 2 | chân | 22,8 x 22,8 x 5,4 | 0,95 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3,45 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `ankle_disc_in` | 2 | chân | 22,5 x 22,5 x 6,2 | 1,27 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `thigh_bone` | 2 | chân | 112,8 x 46,6 x 42,5 | 19,39 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM chỉ để thử hình và lắp khô: đầu 0,2 mm, PETG. Không dùng thật: lỗ chốt, ổ servo và ổ trượt cần 0,02 đến 0,1 mm | tính tay: tấm hông chịu khoảng 43 MPa khi servo dang hông kẹt, 6 MPa khi giữ; resin dai giả định gãy ở 35 đến 45: phải giới hạn mô men bằng phần mềm |
| `knee_block` | 2 | chân | 29,4 x 25,3 x 25,1 | 4,83 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lỗ và ổ cần 0,02 đến 0,1 mm |  |
| `carrier_out` | 2 | chân | 20,3 x 19,9 x 9,7 | 1,18 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: móc, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | gân ép chùng dần, thử một chốt trước |
| `carrier_in` | 2 | chân | 20,1 x 20,1 x 9,2 | 1,13 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: móc, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | gân ép chùng dần, thử một chốt trước |
| `shin_bone` | 2 | chân | 118,0 x 35,1 x 23,6 | 13,00 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM chỉ để thử hình và lắp khô: đầu 0,2 mm, PETG. Không dùng thật: lỗ chốt, ổ servo và ổ trượt cần 0,02 đến 0,1 mm | khi servo hông kẹt và chân bị bẻ ngang: báo cáo cũ tính 69 MPa, người kiểm tính tay 19 đến 39 MPa, resin dai giả định gãy ở 35 đến 45: phải giới hạn mô men bằng phần mềm |
| `ankle_horn_upper` | 2 | chân | 14,5 x 7,0 x 3,0 | 0,15 | MSLA lớp 0,03 mm; khuất, không cần sơn | Dự phòng: ép moayơ của một đĩa 20 răng mua riêng vào tay quay; răng chịu 122 N khi servo kẹt (9 MPa nếu cả 20 răng ăn, 34 MPa nếu chỉ 5 răng) | răng then hoa là giả định: in spline-test-bar trước; tài liệu hãng ghi SCS0009 không kèm phụ kiện; ảnh gói SC09 có đĩa nhựa |
| `ankle_horn_lower` | 2 | chân | 14,5 x 7,0 x 3,0 | 0,15 | MSLA lớp 0,03 mm; khuất, không cần sơn | Dự phòng: ép moayơ của một đĩa 20 răng mua riêng vào tay quay; răng chịu 122 N khi servo kẹt (9 MPa nếu cả 20 răng ăn, 34 MPa nếu chỉ 5 răng) | răng then hoa là giả định: in spline-test-bar trước; tài liệu hãng ghi SCS0009 không kèm phụ kiện; ảnh gói SC09 có đĩa nhựa |
| `servo_clamp_top` | 2 | chân | 13,4 x 9,5 x 8,4 | 0,30 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lưỡi lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `servo_clamp_mid` | 2 | chân | 24,2 x 16,5 x 14,5 | 1,19 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chân gài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `ankle_cross` | 2 | chân | 14,4 x 12,8 x 10,0 | 0,71 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lỗ và ổ cần 0,02 đến 0,1 mm |  |
| `ankle_hub_out` | 2 | chân | 7,2 x 6,6 x 6,2 | 0,10 | MSLA lớp 0,05 mm; khuất, không cần sơn | Nên làm đồng thau (thứ tự 1, bản kê mảnh đã cho phép): bạc quay quanh trục thép, thành chỉ 0,9 đến 1,1 mm | rãnh nhận chốt xẻ nằm trong lỗ 3,1, chỗ đó thành còn khoảng 0,7 mm: hỏi xưởng có tiện được không |
| `ankle_hub_in` | 2 | chân | 7,2 x 7,2 x 6,2 | 0,11 | MSLA lớp 0,05 mm; khuất, không cần sơn | Nên làm đồng thau (thứ tự 1, bản kê mảnh đã cho phép): bạc quay quanh trục thép, thành chỉ 0,9 đến 1,1 mm | rãnh nhận chốt xẻ nằm trong lỗ 3,1, chỗ đó thành còn khoảng 0,7 mm: hỏi xưởng có tiện được không |
| `foot_riser` | 2 | chân | 27,8 x 21,3 x 13,6 | 2,02 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lỗ và ổ cần 0,02 đến 0,1 mm |  |
| `foot_base` | 2 | chân | 71,9 x 24,3 x 21,0 | 6,44 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM chỉ để thử hình và lắp khô: đầu 0,2 mm, PETG. Không dùng thật: lỗ chốt, ổ servo và ổ trượt cần 0,02 đến 0,1 mm |  |
| `front_plate` | 2 | chân | 30,4 x 23,6 x 13,2 | 0,74 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lỗ và ổ cần 0,02 đến 0,1 mm |  |
| `arch_side_in` | 2 | chân | 49,0 x 20,4 x 13,8 | 1,01 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: phần mảnh gãy theo lớp | đổi từ R1 sang R2 sau lượt kiểm chéo |
| `arch_side_out` | 2 | chân | 40,9 x 14,8 x 12,2 | 0,42 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: phần mảnh gãy theo lớp | đổi từ R1 sang R2 sau lượt kiểm chéo |
| `servo_lock` | 2 | chân | 29,9 x 19,7 x 1,9 | 0,40 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: ngón cài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | mép chịu 7 đến 13 N khi giữ, 28 đến 55 N khi servo kẹt |
| `horn_cap` | 2 | chân | 31,3 x 12,8 x 11,7 | 1,17 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: móc, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `slide_stop` | 2 | chân | 8,7 x 6,3 x 4,1 | 0,11 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: móc, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `ankle_cup_upper_horn` | 2 | chân | 8,9 x 4,4 x 2,8 | 0,04 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Được: POM (manifest cho phép) hoặc đầu khớp bi Ø3 của xe RC nếu vừa bi và vừa dây 1,2; không FDM | uốn 3,4 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo |
| `ankle_cup_upper_foot` | 2 | chân | 8,9 x 4,4 x 2,9 | 0,04 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Được: POM (manifest cho phép) hoặc đầu khớp bi Ø3 của xe RC nếu vừa bi và vừa dây 1,2; không FDM | uốn 3,4 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo |
| `ankle_cup_lower_horn` | 2 | chân | 8,9 x 4,4 x 3,0 | 0,04 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Được: POM (manifest cho phép) hoặc đầu khớp bi Ø3 của xe RC nếu vừa bi và vừa dây 1,2; không FDM | uốn 3,4 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo |
| `ankle_cup_lower_foot` | 2 | chân | 8,9 x 4,4 x 2,9 | 0,04 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Được: POM (manifest cho phép) hoặc đầu khớp bi Ø3 của xe RC nếu vừa bi và vừa dây 1,2; không FDM | uốn 3,4 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo |
| `cup_plug_out` | 2 | chân | 7,6 x 3,8 x 3,8 | 0,04 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: nút xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `cup_plug_in` | 2 | chân | 7,6 x 3,8 x 3,8 | 0,04 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: nút xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `hip_lock` | 2 | chân | 14,8 x 14,8 x 2,8 | 0,23 | MSLA lớp 0,05 mm; khuất, không cần sơn | Không FDM: nấc bấm, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `shin_half_out` | 2 | chân | 92,6 x 44,9 x 21,5 | 4,70 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `shin_half_inn` | 2 | chân | 93,6 x 47,0 x 26,0 | 5,66 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `collar_half_out` | 2 | chân | 40,9 x 28,6 x 10,9 | 1,22 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: phần mảnh gãy theo lớp | đổi từ R1 sang R2 sau lượt kiểm chéo |
| `collar_half_inn` | 2 | chân | 36,8 x 31,4 x 16,4 | 1,77 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: phần mảnh gãy theo lớp | đổi từ R1 sang R2 sau lượt kiểm chéo |
| `shin_front_plate` | 2 | chân | 60,0 x 31,5 x 17,5 | 2,44 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `calf_spear` | 2 | chân | 23,1 x 9,6 x 5,1 | 0,19 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3,42 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `shin_crest` | 2 | chân | 43,8 x 28,0 x 8,4 | 0,46 | MSLA lớp 0,05 mm; sơn carbon tối | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3,29 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `ankle_ring_inn` | 2 | chân | 31,8 x 20,0 x 14,6 | 1,29 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lưỡi lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `thigh_spear` | 2 | chân | 26,2 x 9,4 x 7,3 | 0,20 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `pelvis_frame` | 1 | hông | 73,8 x 60,5 x 39,7 | 21,07 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM chỉ để thử hình và lắp khô: đầu 0,2 mm, PETG. Không dùng thật: lỗ chốt, ổ servo và ổ trượt cần 0,02 đến 0,1 mm | doa lỗ trục 3,98 trước khi ép |
| `waist_key` | 1 | hông | 15,1 x 4,7 x 1,4 | 0,09 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lưỡi lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `roll_cover` | 2 | hông | 25,6 x 21,0 x 1,9 | 0,57 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: tay lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `roll_key` | 2 | hông | 7,7 x 6,5 x 1,2 | 0,05 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lưỡi lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `hip_yoke` | 2 | hông | 42,8 x 34,0 x 30,9 | 5,31 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM chỉ để thử hình và lắp khô: đầu 0,2 mm, PETG. Không dùng thật: lỗ chốt, ổ servo và ổ trượt cần 0,02 đến 0,1 mm | doa lỗ chốt 1,98 trước khi ép; ổ bi vẽ 9,03 cho ổ bi 9,00: in thử, doa nhẹ nếu chặt, không ép mạnh |
| `pitch_cover` | 2 | hông | 26,4 x 25,7 x 1,5 | 0,96 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lưỡi lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `spacer_pitch` | 2 | hông | 9,9 x 8,8 x 8,8 | 0,28 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Nên làm (thứ tự 3): nhôm hoặc đồng tiện Ø8,8, lỗ 6,4, dài 9,9 | mặt đầu chỉ nên tì lên vòng ngoài của ổ bi: đo ổ bi thật |
| `spacer_roll` | 2 | hông | 13,1 x 8,8 x 8,8 | 0,37 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Nên làm (thứ tự 3): nhôm hoặc đồng tiện Ø8,8, lỗ 6,4, dài 13,1 | mặt đầu chỉ nên tì lên vòng ngoài của ổ bi: đo ổ bi thật |
| `hip_flange` | 2 | hông | 32,7 x 27,2 x 23,9 | 2,53 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Nên làm nhôm phay CNC (thứ tự 2): giữ 1,68 kg cm, khi servo kẹt 9,1 kg cm và 50 N trên chốt; hai chốt và trục chỉ ép trong nhựa | doa lỗ 3,98, 2,98 và 1,98 trước khi ép chốt; trái và phải đối xứng gương: đặt phay hai bản vẽ, mỗi bên một cái |
| `hip_drum` | 2 | hông | 34,0 x 19,1 x 18,2 | 1,09 | MSLA lớp 0,05 mm; sơn kim loại sáng | Không FDM: phần mảnh gãy theo lớp | đổi từ R1 sang R2 sau lượt kiểm chéo |
| `buttock_rim` | 2 | hông | 54,5 x 30,1 x 28,3 | 1,80 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: lưỡi lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `buttock_shell` | 2 | hông | 60,1 x 26,9 x 13,0 | 1,97 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3,09 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `belt_liner` | 2 | hông | 77,2 x 43,9 x 27,0 | 1,89 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lỗ nhận chốt bấm sẽ nứt theo lớp | đổi từ R1 sang R2 sau lượt kiểm chéo |
| `rear_plate` | 1 | hông | 50,4 x 40,9 x 17,1 | 1,91 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: tay lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | gân ép chùng dần, thử một chốt trước |
| `crotch_plate` | 1 | hông | 52,0 x 34,7 x 15,5 | 1,57 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3,23 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `belt_white` | 2 | hông | 62,0 x 25,9 x 11,5 | 0,80 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `belt_gold` | 2 | hông | 63,2 x 21,4 x 13,9 | 0,76 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3,16 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_waist_ring` | 1 | thân | 57,1 x 47,4 x 16,8 | 2,64 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM chỉ để thử hình và lắp khô: đầu 0,2 mm, PETG. Không dùng thật: lỗ chốt, ổ servo và ổ trượt cần 0,02 đến 0,1 mm |  |
| `t_waist_flange` | 1 | thân | 24,0 x 24,0 x 6,5 | 1,03 | MSLA lớp 0,05 mm; sơn xám kim loại | Nếu t_crunch_flange bằng nhôm tốt hơn thì làm luôn: bốn loại mặt bích này cùng kích thước, một bản vẽ |  |
| `t_waist_lock_ring` | 1 | thân | 13,1 x 13,1 x 2,0 | 0,13 | MSLA lớp 0,05 mm; khuất, không cần sơn | Không FDM: ngón cài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `t_waist_cover_disc` | 1 | thân | 13,1 x 13,1 x 2,1 | 0,16 | MSLA lớp 0,05 mm; khuất, không cần sơn | Không FDM: ngón cài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `t_crunch_flange` | 1 | thân | 24,0 x 24,0 x 6,6 | 1,03 | MSLA lớp 0,05 mm; khuất, không cần sơn | Có thể làm nhôm phay CNC (thứ tự 4), để chống chùng; không chữa được việc servo gập bụng quá tải: tải lớn nhất 2,23 kg cm, 13 N mỗi chốt, 26 N khi servo kẹt; nhựa chịu lực lâu sẽ chùng |  |
| `t_crunch_lock_ring` | 1 | thân | 13,1 x 13,1 x 2,0 | 0,13 | MSLA lớp 0,05 mm; khuất, không cần sơn | Không FDM: ngón cài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `t_crunch_cover_disc` | 1 | thân | 13,1 x 13,1 x 2,1 | 0,16 | MSLA lớp 0,05 mm; khuất, không cần sơn | Không FDM: ngón cài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `t_shoulder_flange` | 2 | thân | 24,0 x 24,0 x 6,5 | 1,03 | MSLA lớp 0,05 mm; khuất, không cần sơn | Nếu t_crunch_flange bằng nhôm tốt hơn thì làm luôn: bốn loại mặt bích này cùng kích thước, một bản vẽ |  |
| `t_neck_flange` | 1 | thân | 23,0 x 23,0 x 6,0 | 1,14 | MSLA lớp 0,03 mm; khuất, không cần sơn | Dự phòng: ép moayơ của một đĩa 20 răng mua riêng vào lỗ, vì răng in chưa thử | răng then hoa là giả định: in spline-test-bar trước; tài liệu hãng ghi SCS0009 không kèm phụ kiện; ảnh gói SC09 có đĩa nhựa |
| `t_abdomen_core` | 1 | thân | 65,9 x 58,2 x 46,9 | 15,40 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM chỉ để thử hình và lắp khô: đầu 0,2 mm, PETG. Không dùng thật: lỗ chốt, ổ servo và ổ trượt cần 0,02 đến 0,1 mm |  |
| `t_chest_core` | 1 | thân | 96,4 x 91,3 x 79,1 | 34,26 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM chỉ để thử hình và lắp khô: đầu 0,2 mm, PETG. Không dùng thật: lỗ chốt, ổ servo và ổ trượt cần 0,02 đến 0,1 mm | file có vài mẩu lưới rời gần như bằng 0: cho phần mềm cắt lớp sửa |
| `t_crunch_key` | 1 | thân | 25,3 x 19,7 x 1,2 | 0,56 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lưỡi lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `t_crunch_pin_key` | 1 | thân | 9,0 x 7,7 x 1,2 | 0,07 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lưỡi lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `t_shoulder_key` | 2 | thân | 25,3 x 19,7 x 1,2 | 0,56 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lưỡi lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `t_neck_key` | 1 | thân | 16,0 x 14,4 x 1,2 | 0,24 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lưỡi lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `t_drum` | 2 | thân | 48,2 x 41,7 x 6,6 | 1,74 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_spine_upper` | 1 | thân | 74,2 x 28,7 x 20,1 | 2,41 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp; file có vài mẩu lưới rời gần như bằng 0: cho phần mềm cắt lớp sửa |
| `t_spine_lower` | 1 | thân | 48,3 x 24,9 x 24,9 | 1,29 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_side_rod` | 2 | thân | 25,1 x 7,7 x 3,8 | 0,17 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_side_piston` | 2 | thân | 27,7 x 8,0 x 3,8 | 0,23 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_neck_sleeve` | 1 | thân | 42,9 x 37,5 x 24,4 | 2,67 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_cheek` | 2 | thân | 68,8 x 65,9 x 11,5 | 3,12 | MSLA lớp 0,05 mm; sơn carbon tối | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_cheek_disc` | 2 | thân | 7,6 x 7,6 x 6,3 | 0,12 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_collar` | 1 | thân | 87,8 x 49,3 x 22,7 | 2,69 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_back` | 2 | thân | 81,1 x 37,3 x 22,0 | 2,76 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_waist_filler` | 2 | thân | 54,2 x 22,5 x 8,8 | 0,95 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_waist_hose` | 2 | thân | 35,1 x 8,2 x 5,5 | 0,22 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_hose_sleeve` | 2 | thân | 11,4 x 4,8 x 4,6 | 0,12 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: vòng hở, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `t_belly_3` | 1 | thân | 32,6 x 28,6 x 8,9 | 1,09 | MSLA lớp 0,05 mm; sơn carbon tối | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_belly_1` | 1 | thân | 42,8 x 29,2 x 13,3 | 1,61 | MSLA lớp 0,05 mm; sơn carbon tối | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_belly_2` | 1 | thân | 37,3 x 13,4 x 11,8 | 0,76 | MSLA lớp 0,05 mm; sơn carbon tối | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_abdomen_side` | 2 | thân | 63,6 x 31,2 x 15,9 | 1,69 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_breast` | 2 | thân | 57,1 x 43,3 x 11,5 | 2,77 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_shoulder_label` | 2 | thân | 16,6 x 4,4 x 4,1 | 0,08 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_arch_lip` | 1 | thân | 58,0 x 34,1 x 11,2 | 0,59 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_lower` | 2 | thân | 92,1 x 41,9 x 41,9 | 3,96 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_side_badge` | 2 | thân | 33,4 x 13,6 x 5,0 | 0,42 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | uốn 3 %, sát giới hạn 4 %: in mẫu thử trước, ít tháo; đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_sternum` | 1 | thân | 48,7 x 10,7 x 10,7 | 0,60 | MSLA lớp 0,05 mm; sơn carbon tối | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_sternum_sleeve` | 2 | thân | 6,6 x 5,6 x 3,3 | 0,05 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_sternum_sleeve_low` | 2 | thân | 6,5 x 5,6 x 3,3 | 0,05 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_spine_cover` | 1 | thân | 53,4 x 37,2 x 15,2 | 2,21 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_spine_screen` | 1 | thân | 55,7 x 24,5 x 7,0 | 0,92 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `t_spine_wire` | 2 | thân | 51,1 x 20,8 x 7,6 | 0,23 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_shoulder_ring` | 2 | tay | 13,1 x 13,1 x 2,0 | 0,13 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: ngón cài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `a_shoulder_disc` | 2 | tay | 13,1 x 13,1 x 2,2 | 0,16 | MSLA lớp 0,05 mm; khuất, không cần sơn | Không FDM: ngón cài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `a_yoke` | 2 | tay | 42,9 x 37,0 x 34,8 | 9,05 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM chỉ để thử hình và lắp khô: đầu 0,2 mm, PETG. Không dùng thật: lỗ chốt, ổ servo và ổ trượt cần 0,02 đến 0,1 mm |  |
| `a_roll_key` | 2 | tay | 25,8 x 25,3 x 11,0 | 0,84 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lưỡi lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | nhựa cọ nhựa: bôi mỡ PTFE |
| `a_roll_flange` | 2 | tay | 24,0 x 24,0 x 6,5 | 1,03 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Nếu t_crunch_flange bằng nhôm tốt hơn thì làm luôn: bốn loại mặt bích này cùng kích thước, một bản vẽ |  |
| `a_roll_ring` | 2 | tay | 13,1 x 13,1 x 2,0 | 0,13 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: ngón cài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `a_roll_disc` | 2 | tay | 13,1 x 13,1 x 2,2 | 0,16 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: ngón cài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `a_upper_arm` | 2 | tay | 55,1 x 24,3 x 24,2 | 4,61 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM chỉ để thử hình và lắp khô: đầu 0,2 mm, PETG. Không dùng thật: lỗ chốt, ổ servo và ổ trượt cần 0,02 đến 0,1 mm |  |
| `a_upper_rear` | 2 | tay | 35,4 x 15,2 x 7,5 | 0,87 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp; nhựa cọ nhựa: bôi mỡ PTFE |
| `a_twist_clip` | 2 | tay | 17,0 x 13,2 x 1,2 | 0,15 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: nấc bấm, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `a_arm_lower` | 2 | tay | 59,9 x 30,5 x 24,5 | 8,74 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM chỉ để thử hình và lắp khô: đầu 0,2 mm, PETG. Không dùng thật: lỗ chốt, ổ servo và ổ trượt cần 0,02 đến 0,1 mm |  |
| `a_elbow_key` | 2 | tay | 25,6 x 22,5 x 10,5 | 0,74 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lưỡi lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | nhựa cọ nhựa: bôi mỡ PTFE |
| `a_elbow_flange` | 2 | tay | 23,0 x 23,0 x 6,1 | 1,14 | MSLA lớp 0,03 mm; in màu đen, không cần sơn | Dự phòng: ép moayơ của một đĩa 20 răng mua riêng vào lỗ, vì răng in chưa thử | răng then hoa là giả định: in spline-test-bar trước; tài liệu hãng ghi SCS0009 không kèm phụ kiện; ảnh gói SC09 có đĩa nhựa |
| `a_elbow_ring` | 2 | tay | 12,1 x 12,1 x 2,1 | 0,11 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: ngón cài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `a_elbow_disc` | 2 | tay | 12,1 x 12,1 x 2,2 | 0,14 | MSLA lớp 0,05 mm; khuất, không cần sơn | Không FDM: ngón cài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `a_forearm` | 2 | tay | 89,6 x 38,7 x 24,4 | 7,04 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM chỉ để thử hình và lắp khô: đầu 0,2 mm, PETG. Không dùng thật: lỗ chốt, ổ servo và ổ trượt cần 0,02 đến 0,1 mm |  |
| `a_elbow_cheek` | 2 | tay | 25,2 x 16,8 x 7,1 | 0,62 | MSLA lớp 0,05 mm; sơn màu thép | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp; nhựa cọ nhựa: bôi mỡ PTFE |
| `a_wrist_key` | 2 | tay | 25,6 x 17,3 x 3,8 | 0,54 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lưỡi lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `a_wrist_post` | 2 | tay | 46,5 x 17,2 x 17,2 | 3,67 | MSLA lớp 0,03 mm; in màu đen, không cần sơn | Dự phòng: ép moayơ của một đĩa 20 răng mua riêng vào lỗ, vì răng in chưa thử | răng then hoa là giả định: in spline-test-bar trước; tài liệu hãng ghi SCS0009 không kèm phụ kiện; ảnh gói SC09 có đĩa nhựa |
| `a_hand` | 2 | tay | 64,3 x 36,3 x 23,4 | 9,21 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM chỉ để thử hình và lắp khô: đầu 0,2 mm, PETG. Không dùng thật: lỗ chốt, ổ servo và ổ trượt cần 0,02 đến 0,1 mm | file có vài mẩu lưới rời gần như bằng 0: cho phần mềm cắt lớp sửa |
| `a_cuff` | 2 | tay | 22,1 x 11,3 x 9,9 | 0,42 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_blade_low` | 2 | tay | 103,4 x 11,2 x 10,1 | 2,62 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: lưỡi lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | ruột rỗng, hở hai đầu: rửa sạch resin bên trong |
| `a_blade_tip` | 2 | tay | 104,2 x 11,5 x 8,5 | 2,14 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: lưỡi lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | ruột rỗng, hở ở đầu nối: rửa sạch resin bên trong |
| `a_shoulder_cover` | 2 | tay | 20,0 x 7,4 x 4,0 | 0,12 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_elbow_ring_out` | 2 | tay | 22,7 x 22,7 x 6,8 | 0,59 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_elbow_ring_in` | 2 | tay | 16,8 x 16,8 x 5,1 | 0,33 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_elbow_back` | 2 | tay | 31,0 x 19,7 x 6,6 | 0,81 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_elbow_drum` | 2 | tay | 21,1 x 19,2 x 5,6 | 0,54 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_fore_inner` | 2 | tay | 72,0 x 28,8 x 12,6 | 2,08 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_fore_outer` | 2 | tay | 76,5 x 26,6 x 8,5 | 1,56 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_fore_front` | 2 | tay | 43,2 x 20,4 x 8,1 | 0,83 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_fore_strip` | 2 | tay | 64,7 x 19,3 x 10,0 | 1,15 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_fore_vent` | 2 | tay | 26,7 x 11,4 x 6,3 | 0,41 | MSLA lớp 0,05 mm; sơn carbon tối | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_hand_back` | 2 | tay | 26,5 x 23,9 x 10,5 | 0,66 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_knuckle_plate` | 2 | tay | 24,1 x 8,3 x 7,1 | 0,24 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_elbow_hose` | 2 | tay | 44,9 x 7,8 x 7,3 | 0,34 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_fore_piston` | 2 | tay | 58,3 x 10,9 x 9,0 | 0,99 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_cap` | 2 | tay | 57,0 x 53,5 x 29,5 | 5,08 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: lỗ và ổ cần 0,02 đến 0,1 mm |  |
| `a_cap_lid` | 2 | tay | 45,8 x 33,6 x 17,2 | 2,20 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp; file có vài mẩu lưới rời gần như bằng 0: cho phần mềm cắt lớp sửa |
| `a_cap_roller` | 2 | tay | 2,4 x 2,4 x 0,6 | 0,00 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lỗ và ổ cần 0,02 đến 0,1 mm |  |
| `a_uarm_front` | 2 | tay | 42,8 x 38,0 x 25,7 | 2,66 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_uarm_rear` | 2 | tay | 35,0 x 20,7 x 8,5 | 0,67 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_uarm_gold` | 2 | tay | 26,0 x 20,5 x 8,9 | 0,58 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `a_uarm_cylinder` | 2 | tay | 25,8 x 6,8 x 6,2 | 0,34 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_skull` | 1 | đầu | 55,1 x 40,9 x 34,1 | 9,78 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | FDM chỉ để thử hình và lắp khô: đầu 0,2 mm, PETG. Không dùng thật: lỗ chốt, ổ servo và ổ trượt cần 0,02 đến 0,1 mm |  |
| `h_pitch_key` | 1 | đầu | 25,6 x 16,0 x 1,2 | 0,46 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lưỡi lò xo, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `h_pitch_flange` | 1 | đầu | 23,0 x 23,0 x 6,1 | 1,14 | MSLA lớp 0,03 mm; in màu đen, không cần sơn | Dự phòng: ép moayơ của một đĩa 20 răng mua riêng vào lỗ, vì răng in chưa thử | răng then hoa là giả định: in spline-test-bar trước; tài liệu hãng ghi SCS0009 không kèm phụ kiện; ảnh gói SC09 có đĩa nhựa |
| `h_neck_post` | 1 | đầu | 47,3 x 27,9 x 26,0 | 4,35 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: lỗ và ổ cần 0,02 đến 0,1 mm |  |
| `h_neck_cheek` | 1 | đầu | 38,3 x 21,2 x 9,9 | 1,56 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp; nhựa cọ nhựa: bôi mỡ PTFE |
| `h_pitch_ring` | 1 | đầu | 12,1 x 12,1 x 2,1 | 0,11 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: ngón cài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `h_pitch_disc` | 1 | đầu | 12,1 x 12,1 x 2,2 | 0,14 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: ngón cài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `h_neck_ring` | 1 | đầu | 12,1 x 12,1 x 2,0 | 0,11 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: ngón cài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `h_neck_disc` | 1 | đầu | 12,1 x 12,1 x 2,1 | 0,14 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: ngón cài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `h_ear_barrel_joint_l` | 1 | đầu | 11,6 x 10,0 x 9,4 | 0,39 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_ear_barrel_joint_r` | 1 | đầu | 10,1 x 10,0 x 9,9 | 0,43 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_ear_barrel` | 1 | đầu | 13,1 x 9,5 x 9,5 | 0,43 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_ear_barrel_cap` | 1 | đầu | 11,1 x 9,7 x 9,7 | 0,38 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_ear_disc_l` | 1 | đầu | 20,7 x 20,7 x 7,5 | 0,83 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_ear_disc_r` | 1 | đầu | 20,7 x 20,7 x 7,5 | 0,76 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_jaw` | 1 | đầu | 40,9 x 35,3 x 17,5 | 1,14 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_jaw_lip` | 1 | đầu | 37,0 x 28,9 x 7,0 | 0,55 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_chin_plate` | 1 | đầu | 17,4 x 7,6 x 4,1 | 0,22 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_jaw_cap_l` | 1 | đầu | 6,4 x 5,5 x 4,8 | 0,03 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_jaw_cap_r` | 1 | đầu | 6,4 x 5,5 x 4,8 | 0,03 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_neck_front` | 1 | đầu | 21,7 x 14,7 x 8,9 | 0,44 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_neck_rear` | 1 | đầu | 19,4 x 14,7 x 8,7 | 0,33 | MSLA lớp 0,05 mm; sơn carbon tối | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_neck_hose_l` | 1 | đầu | 14,7 x 5,2 x 2,1 | 0,04 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_neck_hose_r` | 1 | đầu | 15,0 x 4,9 x 2,1 | 0,04 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_neck_rod_l` | 1 | đầu | 10,7 x 4,2 x 1,6 | 0,02 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_neck_rod_r` | 1 | đầu | 10,6 x 4,2 x 1,6 | 0,02 | MSLA lớp 0,05 mm; sơn xám kim loại | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_visor` | 1 | đầu | 35,3 x 26,0 x 18,1 | 1,57 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_visor_plate_l` | 1 | đầu | 5,9 x 4,0 x 2,6 | 0,02 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_visor_plate_r` | 1 | đầu | 5,9 x 3,9 x 2,6 | 0,02 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_helmet` | 1 | đầu | 66,7 x 41,0 x 30,7 | 5,33 | MSLA lớp 0,05 mm; sơn trắng bóng | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_rear_vent` | 1 | đầu | 20,6 x 18,4 x 4,4 | 0,13 | MSLA lớp 0,05 mm; in màu đen, không cần sơn | Không FDM: chân gài, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp |  |
| `h_rear_panel` | 1 | đầu | 34,3 x 29,9 x 10,9 | 1,32 | MSLA lớp 0,05 mm; sơn carbon tối | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_rear_band_l` | 1 | đầu | 12,4 x 10,9 x 5,6 | 0,10 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_rear_band_r` | 1 | đầu | 11,5 x 5,8 x 5,5 | 0,04 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_side_panel_l` | 1 | đầu | 41,3 x 33,7 x 11,1 | 1,13 | MSLA lớp 0,05 mm; sơn carbon tối | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_side_panel_r` | 1 | đầu | 41,6 x 33,1 x 11,1 | 0,96 | MSLA lớp 0,05 mm; sơn carbon tối | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |
| `h_crown_strip` | 1 | đầu | 41,7 x 20,1 x 10,6 | 0,97 | MSLA lớp 0,05 mm; sơn vàng kim | Không FDM: chốt xẻ, độ ngàm chỉ khoảng 0,1 đến 0,3 mm, và gãy theo lớp | đặt chốt xẻ nằm hoặc nghiêng, không dựng đứng theo lớp |

## In sợi nhựa (F): 0 loại, 0 mảnh

Không có mảnh nào. Ba mảnh trước đây xếp vào nhóm này (foot_core, sole_welt, hip_well) đã chuyển sang resin sau khi đo lại khe hở.

## Kim loại mua sẵn (M1): 17 loại, 32 mảnh

Mua về dùng ngay, hoặc chỉ mài lại đầu.

| Mảnh | Số | Cụm | Kích thước (mm) | Vật liệu | Cách làm | Lưu ý |
|---|---|---|---|---|---|---|
| `knee_horn` | 2 | chân | 18,0 x 18,0 x 4,5 | nhôm hoặc thép (theo servo) | mua sẵn: đĩa kim loại Ø18 x 2 của STS3032 | chốt Ø1,6 ép vào một lỗ có sẵn trên vòng Ø12 của đĩa (lỗ ren M2, lõi khoảng 1,57 đến 1,68: thử chốt 1,6 trên đĩa thật); bản vẽ của hãng: đĩa Ø18 x 2, moayơ Ø7, cao 4,5, tám lỗ M2 trên vòng Ø12, then 25 răng Ø4,95; một loại đĩa cho cả 12 chỗ; hỏi người bán bằng văn bản có kèm đĩa kim loại không |
| `knee_pin_upper` | 2 | chân | Ø3 x 25 | thép không gỉ hoặc thép chốt | mua sẵn: chốt trơn | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; chốt mua về dài có thể lệch vài phần mười mm: đo và mài |
| `knee_pin_lower` | 2 | chân | Ø3 x 25 | thép không gỉ hoặc thép chốt | mua sẵn: chốt trơn | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; chốt mua về dài có thể lệch vài phần mười mm: đo và mài |
| `sole_pin_1` | 2 | chân | Ø2 x 6 | thép không gỉ hoặc thép chốt | mua sẵn: chốt trơn | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; chốt mua về dài có thể lệch vài phần mười mm: đo và mài |
| `sole_pin_2` | 2 | chân | Ø2 x 6 | thép không gỉ hoặc thép chốt | mua sẵn: chốt trơn | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; chốt mua về dài có thể lệch vài phần mười mm: đo và mài |
| `sole_pin_3` | 2 | chân | Ø2 x 6 | thép không gỉ hoặc thép chốt | mua sẵn: chốt trơn | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; chốt mua về dài có thể lệch vài phần mười mm: đo và mài |
| `waist_horn` | 1 | hông | 18,0 x 18,0 x 2,0 | nhôm hoặc thép (theo servo) | mua sẵn: đĩa kim loại Ø18 x 2 của STS3032 | bốn chốt Ø1,6 xuyên bốn lỗ có sẵn trên vòng Ø12 (lỗ ren M2, lõi khoảng 1,57 đến 1,68: thử chốt 1,6 trên đĩa thật), mô hình chưa khoét bốn lỗ này; bản vẽ của hãng: đĩa Ø18 x 2, moayơ Ø7, cao 4,5, tám lỗ M2 trên vòng Ø12, then 25 răng Ø4,95; một loại đĩa cho cả 12 chỗ; hỏi người bán bằng văn bản có kèm đĩa kim loại không |
| `roll_horn` | 2 | hông | 18,0 x 18,0 x 2,0 | nhôm hoặc thép (theo servo) | mua sẵn: đĩa kim loại Ø18 x 2 của STS3032 | chốt Ø1,6 ép vào một lỗ có sẵn trên vòng Ø12 của đĩa (lỗ ren M2, lõi khoảng 1,57 đến 1,68: thử chốt 1,6 trên đĩa thật); bản vẽ của hãng: đĩa Ø18 x 2, moayơ Ø7, cao 4,5, tám lỗ M2 trên vòng Ø12, then 25 răng Ø4,95; một loại đĩa cho cả 12 chỗ; hỏi người bán bằng văn bản có kèm đĩa kim loại không |
| `bearing_pitch_out` | 2 | hông | Ø9,0 x 4,0, lỗ Ø4 | thép ổ bi | mua sẵn: ổ bi 684ZZ 4 x 9 x 4 | trục Ø4 phải là loại h6 hoặc g6, không dùng chốt m6 (quá chặt trong lỗ ổ bi) |
| `bearing_pitch_in` | 2 | hông | Ø9,0 x 4,0, lỗ Ø4 | thép ổ bi | mua sẵn: ổ bi 684ZZ 4 x 9 x 4 | trục Ø4 phải là loại h6 hoặc g6, không dùng chốt m6 (quá chặt trong lỗ ổ bi) |
| `bearing_roll_rear` | 2 | hông | Ø9,0 x 4,0, lỗ Ø4 | thép ổ bi | mua sẵn: ổ bi 684ZZ 4 x 9 x 4 | trục Ø4 phải là loại h6 hoặc g6, không dùng chốt m6 (quá chặt trong lỗ ổ bi) |
| `bearing_roll_front` | 2 | hông | Ø9,0 x 4,0, lỗ Ø4 | thép ổ bi | mua sẵn: ổ bi 684ZZ 4 x 9 x 4 | trục Ø4 phải là loại h6 hoặc g6, không dùng chốt m6 (quá chặt trong lỗ ổ bi) |
| `pitch_horn` | 2 | hông | 18,0 x 18,0 x 2,0 | nhôm hoặc thép (theo servo) | mua sẵn: đĩa kim loại Ø18 x 2 của STS3032 | chốt Ø1,6 ép vào một lỗ có sẵn trên vòng Ø12 của đĩa (lỗ ren M2, lõi khoảng 1,57 đến 1,68: thử chốt 1,6 trên đĩa thật); bản vẽ của hãng: đĩa Ø18 x 2, moayơ Ø7, cao 4,5, tám lỗ M2 trên vòng Ø12, then 25 răng Ø4,95; một loại đĩa cho cả 12 chỗ; hỏi người bán bằng văn bản có kèm đĩa kim loại không |
| `flange_pin_3` | 2 | hông | Ø3 x 10 | thép không gỉ hoặc thép chốt | mua sẵn: chốt trơn | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; chốt mua về dài có thể lệch vài phần mười mm: đo và mài |
| `t_crunch_horn` | 1 | thân | 18,0 x 18,0 x 4,5 | nhôm hoặc thép (theo servo) | mua sẵn: đĩa kim loại Ø18 x 2 của STS3032 | bốn chốt Ø1,6 xuyên bốn lỗ có sẵn trên vòng Ø12 (lỗ ren M2, lõi khoảng 1,57 đến 1,68: thử chốt 1,6 trên đĩa thật); bản vẽ của hãng: đĩa Ø18 x 2, moayơ Ø7, cao 4,5, tám lỗ M2 trên vòng Ø12, then 25 răng Ø4,95; một loại đĩa cho cả 12 chỗ; hỏi người bán bằng văn bản có kèm đĩa kim loại không |
| `t_shoulder_horn` | 2 | thân | 18,0 x 18,0 x 4,5 | nhôm hoặc thép (theo servo) | mua sẵn: đĩa kim loại Ø18 x 2 của STS3032 | bốn chốt Ø1,6 xuyên bốn lỗ có sẵn trên vòng Ø12 (lỗ ren M2, lõi khoảng 1,57 đến 1,68: thử chốt 1,6 trên đĩa thật); bản vẽ của hãng: đĩa Ø18 x 2, moayơ Ø7, cao 4,5, tám lỗ M2 trên vòng Ø12, then 25 răng Ø4,95; một loại đĩa cho cả 12 chỗ; hỏi người bán bằng văn bản có kèm đĩa kim loại không |
| `a_roll_horn` | 2 | tay | 18,0 x 18,0 x 4,5 | nhôm hoặc thép (theo servo) | mua sẵn: đĩa kim loại Ø18 x 2 của STS3032 | bốn chốt Ø1,6 xuyên bốn lỗ có sẵn trên vòng Ø12 (lỗ ren M2, lõi khoảng 1,57 đến 1,68: thử chốt 1,6 trên đĩa thật); bản vẽ của hãng: đĩa Ø18 x 2, moayơ Ø7, cao 4,5, tám lỗ M2 trên vòng Ø12, then 25 răng Ø4,95; một loại đĩa cho cả 12 chỗ; hỏi người bán bằng văn bản có kèm đĩa kim loại không |

## Kim loại phải gia công (M2): 54 loại, 90 mảnh

Phải cắt, uốn, khoan hoặc tiện theo kích thước.

| Mảnh | Số | Cụm | Kích thước (mm) | Vật liệu | Cách làm | Lưu ý |
|---|---|---|---|---|---|---|
| `knee_link` | 2 | chân | 46,3 x 6,0 x 1,5 | thép không gỉ hoặc đồng thau, nhuộm đen | cắt laser hoặc phay tấm 1,5 mm, khoan hai lỗ 3,1 | lỗ khoan sau khi cắt laser, khoảng cách tâm ± 0,05 |
| `link_dowel` | 2 | chân | Ø3 x 7,6 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø3 x 8 rồi mài ngắn |
| `ankle_rod_upper` | 2 | chân | Ø1,2 x 78,1 (dài duỗi) | thép lò xo | cắt và uốn dây Ø1,2 | hai đầu bẻ vuông chỉ thò khoảng 0,9 mm khỏi dây: uốn dài rồi mài ngắn, uốn tay dễ gãy; khoảng cách bi ± 0,1 vì không có chỗ chỉnh; 1 cái bên trái và 1 cái bên phải, đối xứng gương; hai đầu uốn lệch hướng nhau khoảng 90 độ |
| `ankle_rod_lower` | 2 | chân | Ø1,2 x 55,3 (dài duỗi) | thép lò xo | cắt và uốn dây Ø1,2 | hai đầu bẻ vuông chỉ thò khoảng 0,9 mm khỏi dây: uốn dài rồi mài ngắn, uốn tay dễ gãy; khoảng cách bi ± 0,1 vì không có chỗ chỉnh; 1 cái bên trái và 1 cái bên phải, đối xứng gương; hai đầu uốn lệch hướng nhau khoảng 94 độ |
| `ankle_pin_pitch` | 2 | chân | Ø3 x 13,4 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø3 x 15 rồi mài ngắn |
| `ankle_pin_roll` | 2 | chân | Ø3 x 12,1 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø3 x 15 rồi mài ngắn |
| `ball_stud_up` | 2 | chân | bi Ø3,0, chân Ø1,6, dài 5,9 | thép | tiện theo bản vẽ (hoặc bi xe RC đúng cỡ nếu tìm được) | chưa tìm nguồn; chỉ giữ bằng ép, có thể tuột dần; bi RC thường có ren hoặc cỡ khác, phải so với bản vẽ |
| `ball_stud_lo` | 2 | chân | bi Ø3,0, chân Ø1,6, dài 5,8 | thép | tiện theo bản vẽ (hoặc bi xe RC đúng cỡ nếu tìm được) | chưa tìm nguồn; chỉ giữ bằng ép, có thể tuột dần; bi RC thường có ren hoặc cỡ khác, phải so với bản vẽ |
| `slide_rod_1` | 2 | chân | Ø1,5 x 24,8 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø1,5 x 25 rồi mài ngắn |
| `slide_rod_2` | 2 | chân | Ø1,5 x 24,8 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø1,5 x 25 rồi mài ngắn |
| `slide_wire` | 2 | chân | Ø1,0 x 21,0 (dài duỗi) | thép lò xo | cắt và uốn dây Ø1,0 | đầu dưới uốn chữ Z; làm đồ gá uốn; 1 cái bên trái và 1 cái bên phải, đối xứng gương; hai đầu uốn lệch hướng nhau khoảng 34 độ |
| `link_pin` | 2 | chân | Ø3,0 / Ø1,56 x 3,76 | thép tôi | tiện hoặc mài bậc từ chốt Ø3 | phần Ø1,56 dài 2 mm; đo lỗ đĩa servo thật rồi mới tiện |
| `ankle_ball_pin_upper` | 2 | chân | bi Ø3,0, chân Ø1,6, dài 5,7 | thép | tiện theo bản vẽ (hoặc bi xe RC đúng cỡ nếu tìm được) | chưa tìm nguồn; chỉ giữ bằng ép, có thể tuột dần; bi RC thường có ren hoặc cỡ khác, phải so với bản vẽ |
| `ankle_ball_pin_lower` | 2 | chân | bi Ø3,0, chân Ø1,6, dài 5,7 | thép | tiện theo bản vẽ (hoặc bi xe RC đúng cỡ nếu tìm được) | chưa tìm nguồn; chỉ giữ bằng ép, có thể tuột dần; bi RC thường có ren hoặc cỡ khác, phải so với bản vẽ |
| `stand_tube` | 1 | giá đỡ | 10 x 10 x 1, trong mô hình dài 57,9 | thép không gỉ hoặc nhôm | cắt ống vuông, khoan một lỗ Ø3 | chiều dài thật chưa có vì giá đỡ chưa thiết kế; mới giả định đoạn cắm |
| `roll_shaft` | 2 | hông | Ø4 x 31 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h6 (0 / -0,008), dài +0 / -0,1; tốt nhất là trục mài h6, chưa thấy nơi bán; cách dễ: mua chốt inox h8 Ø4 x 35 rồi cắt, có thể lỏng trong ổ bi tới khoảng 0,02; không dùng chốt m6, quá chặt trong ổ bi 684ZZ |
| `roll_crank_pin` | 2 | hông | Ø1,6 x 7,3 | thép tôi hoặc dây đàn piano | cắt từ thanh hoặc dây trơn, vê mép | dung sai Ø 0 / -0,02, dài +0 / -0,1; Ø1,6 và Ø1,2 không có trong dãy chốt định vị thường (1; 1,5; 2; 2,5; 3; 4): cắt từ dây |
| `roll_link` | 2 | hông | 21,0 x 4,4 x 2,4 | thép không gỉ | cắt laser hoặc phay tấm 2,4 mm, khoan một lỗ 1,6 và một lỗ 2,0 | tấm 2,4 không phải cỡ thường gặp: mài từ 2,5 hoặc hỏi builder đổi sang 2,5; lỗ vẽ đúng bằng chốt, khe 0: khoan 1,65 và 2,05 |
| `roll_arm_pin` | 2 | hông | Ø2 x 5,6 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø2 x 6 rồi mài ngắn |
| `pitch_crank_pin` | 2 | hông | Ø1,6 x 6,9 | thép tôi hoặc dây đàn piano | cắt từ thanh hoặc dây trơn, vê mép | dung sai Ø 0 / -0,02, dài +0 / -0,1; Ø1,6 và Ø1,2 không có trong dãy chốt định vị thường (1; 1,5; 2; 2,5; 3; 4): cắt từ dây |
| `pitch_link` | 2 | hông | 19,4 x 4,4 x 2,4 | thép không gỉ | cắt laser hoặc phay tấm 2,4 mm, khoan một lỗ 1,6 và một lỗ 2,0 | tấm 2,4 không phải cỡ thường gặp: mài từ 2,5 hoặc hỏi builder đổi sang 2,5; lỗ vẽ đúng bằng chốt, khe 0: khoan 1,65 và 2,05 |
| `pitch_shaft` | 2 | hông | Ø4 x 32 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h6 (0 / -0,008), dài +0 / -0,1; tốt nhất là trục mài h6, chưa thấy nơi bán; cách dễ: mua chốt inox h8 Ø4 x 35 rồi cắt, có thể lỏng trong ổ bi tới khoảng 0,02; không dùng chốt m6, quá chặt trong ổ bi 684ZZ |
| `flange_pin_2` | 2 | hông | Ø2 x 6,2 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø2 x 8 rồi mài ngắn |
| `pitch_arm_pin` | 2 | hông | Ø2 x 5,45 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø2 x 6 rồi mài ngắn |
| `t_waist_wires` | 1 | thân | Ø1,6 x 6,6 (4 chốt) | thép tôi hoặc dây đàn piano | cắt từ thanh hoặc dây trơn, vê mép | dung sai Ø 0 / -0,02, dài +0 / -0,1; bộ 4 chốt trong một file; Ø1,6 và Ø1,2 không có trong dãy chốt định vị thường (1; 1,5; 2; 2,5; 3; 4): cắt từ dây |
| `t_waist_pin_3` | 1 | thân | Ø3 x 3,85 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø3 x 4 rồi mài ngắn |
| `t_waist_pin_2` | 1 | thân | Ø2 x 3,85 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø2 x 4 rồi mài ngắn |
| `t_crunch_wires` | 1 | thân | Ø1,6 x 6,6 (4 chốt) | thép tôi hoặc dây đàn piano | cắt từ thanh hoặc dây trơn, vê mép | dung sai Ø 0 / -0,02, dài +0 / -0,1; bộ 4 chốt trong một file; Ø1,6 và Ø1,2 không có trong dãy chốt định vị thường (1; 1,5; 2; 2,5; 3; 4): cắt từ dây |
| `t_crunch_pin_3` | 1 | thân | Ø3 x 3,85 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø3 x 4 rồi mài ngắn |
| `t_crunch_pin_2` | 1 | thân | Ø2 x 3,85 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø2 x 4 rồi mài ngắn |
| `t_shoulder_wires` | 2 | thân | Ø1,6 x 6,6 (4 chốt) | thép tôi hoặc dây đàn piano | cắt từ thanh hoặc dây trơn, vê mép | dung sai Ø 0 / -0,02, dài +0 / -0,1; bộ 4 chốt trong một file; Ø1,6 và Ø1,2 không có trong dãy chốt định vị thường (1; 1,5; 2; 2,5; 3; 4): cắt từ dây |
| `t_crunch_pin` | 1 | thân | Ø4 x 7 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø4 x 8 rồi mài ngắn |
| `t_neck_strut_l1` | 1 | thân | Ø1,2 x 19,3 | thép không gỉ hoặc thép chốt | cắt từ thanh hoặc dây trơn, vê mép | dung sai Ø ± 0,03, dài +0 / -0,1; Ø1,6 và Ø1,2 không có trong dãy chốt định vị thường (1; 1,5; 2; 2,5; 3; 4): cắt từ dây |
| `t_neck_strut_r1` | 1 | thân | Ø1,2 x 19,3 | thép không gỉ hoặc thép chốt | cắt từ thanh hoặc dây trơn, vê mép | dung sai Ø ± 0,03, dài +0 / -0,1; Ø1,6 và Ø1,2 không có trong dãy chốt định vị thường (1; 1,5; 2; 2,5; 3; 4): cắt từ dây |
| `t_neck_strut_l2` | 1 | thân | Ø1,2 x 19,3 | thép không gỉ hoặc thép chốt | cắt từ thanh hoặc dây trơn, vê mép | dung sai Ø ± 0,03, dài +0 / -0,1; Ø1,6 và Ø1,2 không có trong dãy chốt định vị thường (1; 1,5; 2; 2,5; 3; 4): cắt từ dây |
| `t_neck_strut_r2` | 1 | thân | Ø1,2 x 19,3 | thép không gỉ hoặc thép chốt | cắt từ thanh hoặc dây trơn, vê mép | dung sai Ø ± 0,03, dài +0 / -0,1; Ø1,6 và Ø1,2 không có trong dãy chốt định vị thường (1; 1,5; 2; 2,5; 3; 4): cắt từ dây |
| `a_shoulder_pin_3` | 2 | tay | Ø3 x 3,85 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø3 x 4 rồi mài ngắn |
| `a_shoulder_pin_2` | 2 | tay | Ø2 x 3,85 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø2 x 4 rồi mài ngắn |
| `a_roll_wires` | 2 | tay | Ø1,6 x 6,6 (4 chốt) | thép tôi hoặc dây đàn piano | cắt từ thanh hoặc dây trơn, vê mép | dung sai Ø 0 / -0,02, dài +0 / -0,1; bộ 4 chốt trong một file; Ø1,6 và Ø1,2 không có trong dãy chốt định vị thường (1; 1,5; 2; 2,5; 3; 4): cắt từ dây |
| `a_roll_pin_3` | 2 | tay | Ø3 x 3,85 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø3 x 4 rồi mài ngắn |
| `a_roll_pin_2` | 2 | tay | Ø2 x 3,85 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø2 x 4 rồi mài ngắn |
| `a_elbow_pin_3` | 2 | tay | Ø3 x 4,5 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø3 x 5 rồi mài ngắn |
| `a_elbow_pin_2` | 2 | tay | Ø2 x 4,5 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø2 x 5 rồi mài ngắn |
| `a_fore_rod_1` | 2 | tay | Ø1,6 x 21,9 | thép không gỉ hoặc thép chốt | cắt từ thanh hoặc dây trơn, vê mép | dung sai Ø ± 0,03, dài +0 / -0,1; Ø1,6 và Ø1,2 không có trong dãy chốt định vị thường (1; 1,5; 2; 2,5; 3; 4): cắt từ dây |
| `a_fore_rod_2` | 2 | tay | Ø1,6 x 21,9 | thép không gỉ hoặc thép chốt | cắt từ thanh hoặc dây trơn, vê mép | dung sai Ø ± 0,03, dài +0 / -0,1; Ø1,6 và Ø1,2 không có trong dãy chốt định vị thường (1; 1,5; 2; 2,5; 3; 4): cắt từ dây |
| `a_cap_pin_front` | 2 | tay | Ø1,2 x 4,85 | thép không gỉ hoặc thép chốt | cắt từ thanh hoặc dây trơn, vê mép | dung sai Ø 0 / -0,02, dài +0 / -0,1; Ø1,6 và Ø1,2 không có trong dãy chốt định vị thường (1; 1,5; 2; 2,5; 3; 4): cắt từ dây |
| `a_cap_pin_rear` | 2 | tay | Ø1,2 x 4,85 | thép không gỉ hoặc thép chốt | cắt từ thanh hoặc dây trơn, vê mép | dung sai Ø 0 / -0,02, dài +0 / -0,1; Ø1,6 và Ø1,2 không có trong dãy chốt định vị thường (1; 1,5; 2; 2,5; 3; 4): cắt từ dây |
| `a_cap_groove_pin` | 2 | tay | Ø1 x 4,3 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø1 x 5 rồi mài ngắn |
| `h_pitch_pin_3` | 1 | đầu | Ø3 x 4,5 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø3 x 5 rồi mài ngắn |
| `h_pitch_pin_2` | 1 | đầu | Ø2 x 4,5 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø2 x 5 rồi mài ngắn |
| `h_neck_pin_3` | 1 | đầu | Ø3 x 4,5 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø3 x 5 rồi mài ngắn |
| `h_neck_pin_2` | 1 | đầu | Ø2 x 4,5 | thép không gỉ hoặc thép chốt | cắt từ thanh trơn, vê mép (không ren) | dung sai Ø h8 (0 / -0,014 đến -0,018) hoặc m6, dài +0 / -0,1; cách dễ: mua chốt Ø2 x 5 rồi mài ngắn |
| `h_visor_strut_l` | 1 | đầu | Ø1,2 x 13,4 | thép không gỉ hoặc thép chốt | cắt từ thanh hoặc dây trơn, vê mép | dung sai Ø ± 0,03, dài +0 / -0,1; Ø1,6 và Ø1,2 không có trong dãy chốt định vị thường (1; 1,5; 2; 2,5; 3; 4): cắt từ dây |
| `h_visor_strut_r` | 1 | đầu | Ø1,2 x 13,4 | thép không gỉ hoặc thép chốt | cắt từ thanh hoặc dây trơn, vê mép | dung sai Ø ± 0,03, dài +0 / -0,1; Ø1,6 và Ø1,2 không có trong dãy chốt định vị thường (1; 1,5; 2; 2,5; 3; 4): cắt từ dây |

## Servo (S): 13 loại, 22 mảnh

22 servo, trong đó 6 cái SCS0009 phải cắt tai (không phải 8).

| Mảnh | Số | Cụm | Kích thước (mm) | Vật liệu | Cách làm | Lưu ý |
|---|---|---|---|---|---|---|
| `knee_servo` | 2 | chân | 32,7 x 31,4 x 12,0 | servo Feetech STS3032 | mua sẵn, để nguyên | chạy 6 V; ở 4,8 V gối chỉ còn hệ số 1,04 |
| `ankle_servo_upper` | 2 | chân | 28,5 x 23,4 x 12,1 | servo Feetech SCS0009 | mua sẵn, cắt cả hai tai sát vỏ | cắt tai là không hoàn tác và mất bảo hành; đo servo thật và in ổ thử trước khi cắt. đếm răng và đo then hoa trước khi in các chi tiết có răng |
| `ankle_servo_lower` | 2 | chân | 28,5 x 28,0 x 12,2 | servo Feetech SCS0009 | mua sẵn, cắt một tai trên sát vỏ, giữ tai dưới | cắt tai là không hoàn tác và mất bảo hành; đo servo thật và in ổ thử trước khi cắt. đếm răng và đo then hoa trước khi in các chi tiết có răng |
| `waist_servo` | 1 | hông | 32,0 x 31,2 x 12,0 | servo Feetech STS3032 | mua sẵn, để nguyên | chạy 6 V; ở 4,8 V gối chỉ còn hệ số 1,04 |
| `roll_servo` | 2 | hông | 32,0 x 31,2 x 12,0 | servo Feetech STS3032 | mua sẵn, để nguyên | chạy 6 V; ở 4,8 V gối chỉ còn hệ số 1,04 |
| `pitch_servo` | 2 | hông | 32,0 x 31,2 x 12,0 | servo Feetech STS3032 | mua sẵn, để nguyên | chạy 6 V; ở 4,8 V gối chỉ còn hệ số 1,04 |
| `t_crunch_servo` | 1 | thân | 32,0 x 31,9 x 12,0 | servo Feetech STS3032 | mua sẵn, để nguyên | chạy 6 V; ở 4,8 V gối chỉ còn hệ số 1,04; tải lớn nhất 2,23 kg cm, vượt định mức lâu dài 1,5: cân nhắc HL-3606-C001 cùng kích thước, và giới hạn tư thế bằng phần mềm |
| `t_shoulder_pitch_servo` | 2 | thân | 32,0 x 31,9 x 12,0 | servo Feetech STS3032 | mua sẵn, để nguyên | chạy 6 V; ở 4,8 V gối chỉ còn hệ số 1,04 |
| `t_neck_yaw_servo` | 1 | thân | 32,5 x 28,5 x 12,1 | servo Feetech SCS0009 | mua sẵn, để nguyên | đếm răng và đo then hoa trước khi in các chi tiết có răng |
| `a_shoulder_roll_servo` | 2 | tay | 32,0 x 31,9 x 12,0 | servo Feetech STS3032 | mua sẵn, để nguyên | chạy 6 V; ở 4,8 V gối chỉ còn hệ số 1,04 |
| `a_elbow_servo` | 2 | tay | 32,5 x 28,5 x 12,1 | servo Feetech SCS0009 | mua sẵn, để nguyên | đếm răng và đo then hoa trước khi in các chi tiết có răng |
| `a_wrist_servo` | 2 | tay | 28,5 x 23,4 x 12,1 | servo Feetech SCS0009 | mua sẵn, cắt cả hai tai sát vỏ | cắt tai là không hoàn tác và mất bảo hành; đo servo thật và in ổ thử trước khi cắt. đếm răng và đo then hoa trước khi in các chi tiết có răng |
| `h_neck_pitch_servo` | 1 | đầu | 32,5 x 28,4 x 12,1 | servo Feetech SCS0009 | mua sẵn, để nguyên | đếm răng và đo then hoa trước khi in các chi tiết có răng |
