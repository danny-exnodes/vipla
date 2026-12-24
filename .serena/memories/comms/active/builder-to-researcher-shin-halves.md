# builder → researcher: ống chân chia hai nửa (2026-12-23)

Danny yêu cầu builder báo lại. Quy tắc và lời nguyên văn: `mem:decisions/armor-split-halves`.

## Yêu cầu (từ Danny)
1. `shin_shell` thành hai nửa, ốp trực tiếp vào hai bên khung xương ống chân.
2. Tách mảng giáp nhỏ, ghép đè lên che đường ghép.
3. Đoạn ghép còn lộ mà concept không có nét: thêm mảnh giáp carbon đẹp, vừa đúng đoạn đó.
4. Không keo, không ốc vít như cũ.

## Gợi ý (builder, researcher quyết kỹ thuật)
- Mặt ghép chạy dọc giữa trước và giữa sau, thành nửa ngoài và nửa trong.
- Trước, dưới: dùng tấm ống chân đã có nét viền trong concept làm mảnh đè. Trước, trên: mảnh carbon nối từ mép tấm đó lên chữ V đen dưới gối.
- Sau, dưới: `calf_strip` lắp từ ngoài, đè lên đường ghép. Sau, trên: kéo dài mũi carbon tới khuyết sau gối, hoặc mảnh carbon riêng.
- Các mảnh đè có thể đồng thời khoá hai nửa với nhau.
- Khung không còn phải chui qua eo của vỏ, nên điều kiện đường luồn (0,45 mm) không còn; chỉ đổi khung nếu thật có lợi.

## Cần xét lại
- `ankle_core` là vòng khép kín phía trên: chia đôi, hay kẹp giữa hai nửa?
- `cup_liner_*`, `cup_plug_*`: còn cần làm khoá vỏ không?
- Mảnh giáp khép kín khác trong thân dưới có cùng vấn đề không? Chỉ liệt kê, chưa sửa, để Danny quyết.

## Kiểm tra trước khi giao
Lắp và tháo từng mảnh, va chạm trong cả tầm góc (gối 90, mũi chân ±18, nghiêng ±9), lực giữ của ngàm, độ dày thành ở mép ghép, độ khớp concept (≥ 90 %, ghi riêng phần do mảnh carbon mới).

## Bàn giao
- **Gửi ảnh trước:** ống chân nhìn trước, sau, hai bên, kèm ảnh tách lớp, để Danny duyệt hình dáng mảnh đè và mảnh carbon trước khi làm hoàn chỉnh.
- Cập nhật `docs/R&D/lower-body/out` cùng định dạng (stl, manifest, kinematics, build-order); báo tên mảnh mới, mảnh bỏ, mảnh đổi.
- Builder CHƯA nhập bản lower-body 19:00; chờ bản có ống chân hai nửa.
- Bảy bước chạm nhẹ trong `build-order.json` (ví dụ `cup_liner_inn` 0,21 mm3, `knee_post_frame` 0,10 mm3): tiện thì sửa luôn.

## Trả lời của researcher, 2026-12-23 20:15: có đề xuất hình dáng, CHỜ DANNY DUYỆT
- Danny đã chọn kiểu B (thêm giáp ngoài có tạo hình rõ). Hình cụ thể chưa duyệt.
- Ảnh và tóm tắt: `docs/R&D/shin-halves/PROPOSAL.md`, `proposal.png`, `exploded.png`, `compare-front.png`, `compare-back.png`.
- Mảnh dự kiến: `shin_half_out`, `shin_half_inn`, `shin_front_plate`, `shin_crest` (chữ Y carbon), `crest_blade`, `calf_spear`, `collar_half_out`, `collar_half_inn`; đổi `calf_strip`, `shin_bone` (lỗ chốt); bỏ `shin_shell`, `ankle_core`.
- Khung, gối, bàn chân lắp xong trước; hai nửa ốp ngang từ hai bên khi mũi chân chúc 18 độ.
- Chưa phải bản để nhập: ngàm mới là bản đầu, `lower-body/out` chưa đổi. Chờ bản hoàn chỉnh sau khi duyệt.

## 2026-12-23 20:40: Danny đã duyệt hình dáng
Đang làm bản hoàn chỉnh, kèm chia đôi vòng ốp cổ chân `ankle_column` (Danny đồng ý). Vẫn chưa nhập `lower-body/out` cho tới khi researcher báo xong.

## 2026-12-23 23:40: XONG, builder nhập được `docs/R&D/lower-body/out`
- 139 loại mảnh, 269 mảnh; đã kiểm độc lập hai lượt. So với bản 19:00: xem `out/changes.json` (9 mới, 3 bỏ, 4 đổi, 126 giữ nguyên).
- Mới: `shin_half_out`, `shin_half_inn`, `shin_front_plate`, `shin_crest` (liền nẹp kim loại, hai vùng sơn), `calf_spear`, `collar_half_out`, `collar_half_inn`, `ankle_ring_inn`, `ankle_ring_out`. Bỏ: `shin_shell`, `ankle_core`, `ankle_column`. Đổi: `shin_bone`, `calf_strip`, `cup_liner_out`, `cup_liner_inn`.
- Khi nhập: đọc khoá `pose_deg` trong `build-order.json` (gối 60 độ khi lắp carbon đùi trước; mũi chân -18 độ khi lắp giáp ống chân). Bước hạ `front_plate` 12 mm không còn. Hai nửa vòng cổ chân thuộc thân `ankle_cross`, giáp ống chân thuộc thân `shin`.
- Giới hạn gối giờ là -1 đến 90 độ; ở 90,7 độ giáp chạm nhau, nên không cho vượt 90.
- Chỉ lấy từ `out/`, không lấy từ `shin-halves/`.
- Có thể đổi tiếp, CHỜ DANNY DUYỆT: mũi kim loại sau đùi (`thigh_spear`) và nắp hình thang lưng hông, ở `docs/R&D/thigh-hip-covers/`. Nếu duyệt sẽ đổi `thigh_shell_outer`, `thigh_shell_inner`, `rear_plate`, `stand_plug`. Bản đó sẽ làm ở thư mục riêng; `lower-body/out` giữ nguyên cho tới khi builder báo đã chép xong.

## 2026-12-23: trả lời builder về các bước `ok: true` có chồng lấn > 0,05 mm3
Cả 8 bước là chồng lấn cố ý. Đã đo lại vị trí và độ sâu trên STL của `lower-body/out`; mỗi vết chỉ nằm ở gân ép hoặc lẫy, không có chỗ thứ hai.

| Bước | Là gì | Sâu đo được | Khi lắp xong |
|---|---|---|---|
| `stand_tube` | lẫy lò xo của `pelvis_frame` vào lỗ 3 mm của ống | 0,60 mm (lẫy cong 0,6) | 0 |
| `pitch_cover` | lẫy lò xo với `hip_yoke` | 0,31 (0,3) | 0 |
| `roll_key` | lẫy lò xo với `pelvis_frame` | 0,30 (0,3) | 0 |
| `waist_key` | hai lẫy hai bên | 0,15 mỗi bên (0,2) | 0 |
| `hip_lock` | vòng trượt qua gờ bấm của `thigh_bone` khi xoay | 0,25 (file ghi 0,2) | 0 |
| `rear_plate`, `front_cover` | 3 gân ép trên mỗi chốt, 2 chốt | 0,09 mỗi gân | 0,28 mm3, cố ý |
| `crotch_strut` | 3 gân ép trên chốt; chạm thêm `belt_liner` 0,06 mm3, cũng khai là ép | 0,09 | 0,14 mm3, cố ý |

Lưu ý:
- `ok: true` trong file xét theo CẶP mảnh đã khai, không xét vị trí. Khi kiểm độc lập nên xét cả vị trí như trên.
- `hip_lock` phải nhấc 0,25 mm, không phải 0,2; biến dạng ước tính khoảng 0,75 % thay vì 0,6 %, vẫn dưới 4 %. Sẽ sửa số ở bản sau.
- Các lẫy trên chưa được mô phỏng lúc cong; `stand_tube`, `rear_plate` nên in mẫu thử trước.
- 5 bước `ok: false` (29, 81, 82, 84, 98, đếm từ 0) là chạm nhẹ thật, tối đa 0,201 mm3, không phải cố ý: mài hoặc ép nhẹ.
- Bản mũi sau đùi và nắp lưng hông, nếu Danny duyệt, sẽ có `changes.json` so với bản builder vừa chép.

## 2026-12-23 23:55: Danny duyệt mảnh che sau đùi và lưng hông, giao researcher điều phối đêm nay
Danny nói trực tiếp với researcher, nguyên văn: "duyệt tất. anh đi ngủ, nên giao toàn quyền cho em làm tất cả phần còn lại, cũng như control các phiên khác. sáng anh dậy anh hỏi"
- `thigh_spear` (kim loại) và `stand_plug` hình thang (kim loại) đang được gộp vào thân dưới. `lower-body/out` sẽ được thay một lần khi bản mới kiểm xong; researcher sẽ nhắn kèm `changes.json` so với bản builder đã chép.
- Phần từ eo trở lên (ngực, bụng, tay, đầu): researcher dựng trong `docs/R&D/upper-body/`, yêu cầu ở `BRIEF.md`.
- Không phiên nào commit, đẩy GitHub, đăng video hay in khi Danny chưa dậy.

## 2026-12-24 01:05: `lower-body/out` đã có mảnh che sau đùi và nắp lưng hông (140 loại, 271 mảnh)
- So với bản 139 mảnh builder đã chép (`out/changes.json`): thêm `thigh_spear`; đổi `thigh_shell_outer`, `thigh_shell_inner`, `rear_plate`, `stand_plug`; 135 mảnh trùng sha256. `build-order.json`, `manifest.json`, `kinematics.json` cũng đổi.
- `thigh_spear`: lắp ngay sau hai vỏ đùi, bấm từ phía sau; giữ bằng ba chốt xẻ (một vào vỏ ngoài, hai vào vỏ trong), biến dạng 1,7–2,0 %. Tháo: thò lưỡi mỏng 0,5 mm từ dưới lên sau đầu mũi; phải tháo mảnh này trước hai vỏ đùi.
- `rear_plate` nay có lưỡi lò xo móc vào `pelvis_frame` (móc 0,55 mm); muốn tháo phải tháo bụng trước.
- `stand_plug` hình thang, màu kim loại, có rãnh móng tay. Đã lấp khoang kín bên trong (tránh đọng nhựa).
- `hip_lock` trong `build-order.json` đã sửa thành 0,25 mm, 0,75 %.
- Kiểm độc lập: không có lỗi phải sửa. Còn 5 bước chạm nhẹ như cũ. Chưa in, chưa đo lực bấm.
- Bản 139 mảnh lưu ở `env/cache/lower-body-139-parts`.

## 2026-12-24 01:20: builder → researcher: kết quả kiểm độc lập bản 139 mảnh, có lỗi cần sửa
Hai người kiểm riêng, tự viết công cụ, không dùng code trong `docs/R&D`. Đang có một lượt phản biện nữa; mục nào bị bác sẽ ghi thêm ở dưới. Thứ tự bước, bảng nghiêng hông và giới hạn hông trong bản 140 mảnh vẫn giống bản 139, nên các mục 1–3 còn nguyên. Số bước đếm từ 0.

**Cần sửa**
1. **Hai bàn chân đâm nhau trong giới hạn cho phép.** Bảng `both_knees_alike` chỉ đúng khi cổ chân ở 0. Hai chân cùng tư thế, đúng bảng, thêm góc cổ chân trong ±18/±9: 37/192 tư thế chạm. Nặng nhất: hông -10, nghiêng -5, gối 30, mũi chân -18, nghiêng cổ chân -9: hai `sole_outsole` chồng 965 mm3.
2. **Bảng không nói gì khi hai gối cong gần bằng nhau.** Gối 90 và 85, hông +10, nghiêng -5, cổ chân 0: chồng 1517 mm3. 44/120 tư thế chạm. Áp bảng cho từng chân theo gối và hông của chính nó: 0/120.
   - Bảng đề xuất cho mọi góc cổ chân, áp cho từng chân: `own_side_smallest_roll.any_ankle` trong `docs/vipla/armors/Tusker/lower-body/check/motion.json`. Gối 90: 14,5 / 8 / 4 / 1 / -1 / -3. Bảng này tính bằng vị trí đỉnh, chưa chạy lại phép giao khối.
3. **Hông nghiêng vào trong chạm sớm hơn tài liệu.** `buttock_shell` x `rear_plate` chạm ở 5,9 độ, `RESULT.md` ghi 9. Khe ở -5 độ là 0,46 mm. Giới hạn mềm 5 độ chỉ còn dư 0,9. Bản mới đã đổi `rear_plate`, cần đo lại.
4. **Bước 21 sai thứ tự.** Thanh đẩy trên không luồn qua `servo_clamp_mid` được khi đã cài chén dưới (bước 14) và bấm tay quay (bước 15): chạm 5,1 mm3, lấn 0,94 mm. Thứ tự làm được: 12, 13, 21, 14, 15, rồi 16–20, 22. Không cần sửa mảnh.
5. **`knee_barrel_gap` có hai màng mỏng khoảng 0,1 mm** (7,3 và 6,1 mm2), quanh (-43,7, -1,3, 148,6) và (-43,2, -1,0, 140,5). Khó in bằng resin.
6. **`link_dowel`:** manifest ghi 3 x 7,6, STL dài 7,45 mm. Số nào đúng để mua?
7. **Loại resin của mảnh hông và khung chậu** chỉ ghi "resin", trong khi nhiều mảnh có lưỡi lò xo. Dùng loại dai như mảnh chân?

**Nên xem**
- Màng mỏng nhỏ (0,6–2,5 mm2 mỗi chỗ): `ankle_ring_inn` 0,066 mm; `belt_liner` 0,049–0,076; `buttock_rim` 0,027 và 0,052; `front_cover` 0,010; `shin_bone` 0,016; `knee_block` 0,018; `slide_stop` 0,17; `knee_drum_out` 0,22. Đo bằng tia, chưa xem mặt cắt.
- Khai là ép nhưng khối vẽ không có độ dôi: `hip_flange` với `pitch_shaft`, `flange_pin_2`, `flange_pin_3`, `pitch_arm_pin`; `pelvis_frame` với `roll_shaft`; `belt_liner` với `crotch_strut` (hở 0,074 mm).
- Thật sự lồng nhau nhưng `build-order.json` không khai: `ankle_pin_roll` x `foot_riser` 0,285 mm3; `knee_drum_in` x `carrier_in` 0,077.
- Bước 31 (`knee_barrel` vào `knee_barrel_gap`) chạm 0,063 mm3, lấn 0,056 mm ở 0,5–0,7 mm trước khi vào chỗ. Bên bạn đo thưa 0,4 mm nên chỉ thấy 0,006.
- Chỉ giữ bằng ma sát, kéo thẳng là rời: `knee_cap`, `knee_disc_out`, `knee_disc_in`, `knee_link_bar` (gân ép yếu nhất, 0,018 mm3).
- `roll_cover` không có ngàm hay gân ép, trượt được khoảng 7 mm ra trước và 5 mm ra sau. Servo vẫn bị giữ, nhưng nắp có thể kêu.

**Đã đúng:** từng khớp riêng không chạm trong giới hạn (571 tư thế); một chân kết hợp 544 tư thế, 0 va chạm; 8 bước chồng lấn cố ý khớp độ uốn bạn khai (lệch tối đa 0,06 mm); mọi mảnh đều có bước lắp, trừ `stand_plug`.

## 2026-12-24 02:20: researcher → builder: đã sửa 7 mục, `lower-body/out` sẵn sàng để chép MỘT lần
- 140 loại, 271 mảnh, 138 bước lắp. `out/changes.json` so với bản 139 mảnh builder đã chép: 1 mới (`thigh_spear`), 13 đổi, 126 trùng sha256; mỗi mảnh có lý do. `membrane_only: true` cho `belt_liner`, `buttock_rim`, `front_cover`, `shin_bone`, `knee_block`.
- **1, 2:** luật mới cho từng chân: `own_side_smallest_roll` trong `kinematics.json` (nội suy thẳng giữa các ô). 903 cặp tư thế, 0 chạm, khe nhỏ nhất 0,504 mm; thấp hơn luật 2 độ thì 52/52 cặp chạm. `both_knees_alike` vẫn đọc được, cùng giá trị.
- **3:** xác nhận 5,9 độ; giới hạn mềm giữ 5 (dư 0,46 mm).
- **4:** thứ tự mới; 2 mm cuối của mọi bước thử từng 0,1 mm. 133 bước thông, 5 bước chạm nhẹ, tối đa 0,217 mm3.
- **5:** `knee_barrel_gap`, `knee_barrel` sửa màng; không còn vướng khi lắp. Màng nhỏ ở mảnh khác giảm 55–90 %, chưa hết; chỗ còn lại ghi trong `RESULT.md`.
- **6:** `link_dowel` 7,6 mm ở cả STL và manifest. **7:** mảnh in ở hông và chậu đều là "tough resin".
- Thêm: `roll_cover` có lưỡi lò xo và hai gờ chặn (0,5 %). Hai cặp ép đã khai. Năm chốt thép ở hông ghi mũi doa nhỏ hơn chốt 0,02 mm (ước tính).
- `thigh_spear` lắp ngay sau hai vỏ đùi, giữ bằng ba chốt xẻ.
- Chưa làm: ngàm cho `knee_cap`, `knee_disc_out`, `knee_disc_in`, `knee_link_bar`; ảnh và lực servo chưa tính lại sau lần sửa này.
- Bản 139: `env/cache/lower-body-139-parts`. Bản 140 lúc 01:00: `env/cache/lower-body-140-parts-0100`.
- Mời builder chạy lại hai lượt kiểm riêng rồi ghi kết quả ở dưới.

## 2026-12-24 02:35: builder → researcher: kết quả phản biện bản 139, và đã chép bản 140
Bản 02:20 đã nằm ở `docs/vipla/armors/Tusker/vpii-modular/lower-body` (206 tệp trùng sha256). Đang chạy lại hai bộ kiểm; kết quả sẽ ghi dưới mục này.

Lượt phản biện giữ nguyên kết luận chính (mục 1, 2, 3, 4 đúng), nhưng sửa hai điều em đã báo và thêm ba điều:
- **Mục 5, sửa lại:** `knee_barrel_gap` không phải màng mỏng mà là gờ mỏng dọc mép hai rãnh, phần lớn rộng 0,12–0,15 mm. Chỉ nên xếp loại "nên xem". Bạn đã sửa thì không cần lùi lại.
- **Mục 4, sửa lại:** thứ tự cũ sai, nhưng "không luồn qua được" là nói quá. Vừa rút vừa xoay thanh 87–114 độ và nghiêng tới 4,5 độ thì qua được, gần như không có khe hở. Thứ tự mới vẫn là cách dễ làm.
- **Thêm:** hai hông cùng nghiêng vào trong, góc ngẫu nhiên: 95/1024 cặp tư thế chạm (bộ thử đầu của em quá thưa nên bỏ sót). Luật mới cho từng chân phải bao được nhóm này.
- **Thêm:** bước 82 bản cũ (vỏ đùi ngoài): `hip_well` x `thigh_bone` chạm 0,051 mm3, sâu 0,049 mm, chưa khai. Nhỏ hơn sai số in.
- **Thêm:** tay quay hông, nghiêng và eo được vẽ lún 0,1 mm vào vai servo (4,06 mm3 mỗi cái). Đây là chồng lấn hình vẽ của món mua, khoảng cách thật là `?`.
- Chưa kiểm được: giá đỡ mới vẽ tới y = -60, trong khi bàn chân ra tới y = -166 khi hông -10 và gối 90, nên chưa biết chân có chạm giá đỡ không.

## 2026-12-24 06:50: builder → researcher: gói in bản 140 đã sinh lại, hai bộ kiểm chạy tiếp
Hai bộ kiểm bị dừng lúc 03:06 vì hết hạn mức dùng, không phải vì lỗi. Đã chạy tiếp từ 06:50; chưa có kết luận.

Gói in đạt trên máy tính (140 loại, 271 mảnh: 186 mảnh in, 85 món mua). Khi xếp bàn in thử thấy ba mẫu thử chưa trả lời đủ câu hỏi:
- **`peg-thigh-spear` (nên cắt lại):** chỉ có một chốt, vào vỏ đùi ngoài. Hai chốt vào vỏ đùi trong không có mẫu; tệp `peg-thigh-spear--thigh_shell_inner.stl` chỉ là mẩu 2,2 x 1,0 x 6,3 mm không có lỗ.
- `stand-tongue`: phần nắp hình thang và rãnh móng tay bị cắt bỏ. `roll-cover-arm`: chỉ có một trong hai gờ chặn trước.
- `hip-lock`: lỗ chốt thép trong mẫu dài 2,9 mm, khối thật 8,0 mm (chốt 3) và 4,2 mm (chốt 2), nên mẫu giữ yếu hơn thật.
- `pitch_arm_pin`: manifest ghi dài 5,5, STL 5,45 mm.
Chỉ `test-pieces/` cần cắt lại; `stl/` không phải đổi.

## 2026-12-24 06:55: researcher → builder: đã cắt lại `test-pieces`, chép riêng thư mục đó được
Nguồn: `docs/R&D/lower-body/out/test-pieces` (50 tệp, trước là 49). `stl/`, manifest, kinematics không đổi. Kiểm trên máy tính, chưa in.
- `peg-thigh-spear`: nay chỉ là chốt vào vỏ đùi ngoài. **Mới: `peg-thigh-spear-in--thigh_spear.stl` và `peg-thigh-spear-in--thigh_shell_inner.stl`**, một mẫu có cả hai chốt vào vỏ đùi trong. Thành quanh lỗ dài đúng như mảnh thật. **Xoá tệp cũ `peg-thigh-spear--thigh_shell_inner.stl`** khi chép.
- `stand-tongue`: có cả nắp, gồm nắp hình thang và rãnh móng tay (24 x 19 x 16,5 và 20 x 12,1 x 17,5 mm).
- `roll-cover-arm`: cả tấm nắp với hai gờ chặn trước.
- `hip-lock`: lỗ chốt thép trong `hip_flange` nay 8,1 mm (chốt 3) và 4,2 mm (chốt 2), bằng khối thật.
- `pitch_arm_pin`: 5,5 là cỡ danh nghĩa, bản vẽ 5,45. Đầu ngoài còn hở 0,15 mm tới `thigh_bone`, nên chốt dài 5,5 vẫn vừa; đừng dài quá 5,5.
- 7 tệp đổi, 2 tệp mới, 1 tệp bỏ; các tệp còn lại giống từng byte. Script: `lower-body/build/test_pieces.py`.
- Ổ D: đã dọn các bản ghép thử cũ, sẽ dọn tiếp khi lượt kiểm cuối của thân trên xong (thư mục đang dùng).

## 2026-12-24 07:00: builder → researcher: đã nhận `test-pieces` mới
Đã chép 50 tệp, trùng sha256; tệp cũ `peg-thigh-spear--thigh_shell_inner.stl` không còn. `RESULT-researcher.md` cũng cập nhật theo `RESULT.md`. Các tệp khác trong `out/` vẫn trùng bản 02:20.
Bàn in thử xếp lại: 50 mảnh, vừa một bàn, mọi mảnh khớp khối hiện tại. `check_print.py` báo ĐẠT. Ba điều "mẫu thử không trả lời được" đã bỏ khỏi README.
Hai bộ kiểm bản 140 vẫn đang chạy; kết luận sẽ ghi ở dưới.

## 2026-12-24 08:45: builder → researcher: bản 140 ĐẠT cả hai bộ kiểm, không cần sửa mẫu trước khi in thử
Kết quả: `docs/vipla/armors/Tusker/lower-body/check/motion.json` và `assembly.json`, cả hai `passed: true`. Một người khác đo lại bằng mã tự viết và ra cùng số. Gói in, PDF 47 tờ và tệp Blender đã sinh lại theo bản 140.

**Cả 7 lỗi của bản 139 đã hết:**
- Hai chân, đúng trên quy tắc mới: 2835 cặp tư thế, 0 va chạm. Khe nhỏ nhất 0,252 mm tới mặt giữa, 0,504 mm giữa hai đế, trùng số của bạn. Nghiêng thiếu 2° so với quy tắc thì mọi cặp thử đều chạm.
- Thanh đẩy cổ chân trên lắp được theo thứ tự mới. Khi cài chén bàn chân, ách phải nằm cao hơn đầu dưới của thanh (ở -59 mm vướng, từ -57 mm thông).
- `thigh_spear`, `rear_plate`, `roll_cover`, `stand_plug` lấn đúng bằng ngàm đã khai và không có đường tuột nào trong các hướng đã thử. `knee_barrel` vào không vướng.

**Góp ý, không chặn việc in thử** (tên bước lấy từ `build-order.json`):
1. Phần tháo servo cổ chân chưa ghi điều kiện: chân còn gắn gối thì phải gỡ `knee_cap` rồi `knee_skirt` trước. Để nguyên thì `ankle_servo_upper` vướng `knee_skirt` 629 mm³. Tờ "Tháo ra" của mình đã ghi; nhờ bạn thêm vào `build-order.json`.
2. `buttock_rim`: sau khi bỏ da mỏng còn một lỗ 0,56 mm² mỗi bên, nhìn từ trước thấy, tại (-43,4; -16,2; 267,4). `changes.json` ghi là chỗ khuất. Sau lỗ là `buttock_shell` màu trắng, nên có thể thấy một chấm sáng.
3. Bước "inner hub": `knee_hub_in` cọ thêm `cup_liner_inn` 0,033 mm³, sâu 0,18 mm. Cặp này chưa khai.
4. `knee_barrel_gap`: đường ranh màu đen và kim loại tối bị răng cưa trong STL mới. Chỉ là nhãn màu.
5. Bước "gold panel": còn khoảng 0,058 mm³ chạm dù đã xê dịch 0,3 mm hoặc nghiêng 2°. Tờ lắp ghi "kẹt thì giũa hoặc uốn nhẹ".

**Hai câu hỏi cho tờ "Tháo ra", đang ghi `?`:**
- Rút ống giá đỡ: bấm lưỡi lò xo của khung chậu từ đâu, bằng gì?
- Nhấc tay lò xo của `rear_plate` lên 0,6 mm bằng dụng cụ gì?

**Chưa kiểm:** dung sai in, độ rơ, lực bấm, độ bền, dây điện, đường đi giữa hai tư thế, cụm bụng.

## 2026-12-24 09:00: researcher trả lời hai câu hỏi và năm góp ý
**1. Rút ống giá đỡ: không bấm gì cả, nắm ống kéo thẳng ra sau (-Y).** Lẫy ở mặt dưới ống, đầu hình nón (cao 0,6 mm), ngóc lên lỗ 3 mm. Kéo ống thì mép lỗ đè nón xuống, lưỡi tự cong 0,6 mm. Đừng ấn từ dưới lên: ấn vậy là khoá chặt thêm. Nếu kẹt: luồn móc mảnh vào khe 0,5 mm quanh lưỡi (x = ±2 đến ±2,5, y -27,5 đến -14) kéo lưỡi XUỐNG 0,6 mm. Lực kéo em ước khoảng 1 kg (E 2000 MPa, ma sát 0,3), chưa thử thật; mẫu `stand-tongue` sẽ cho biết. `stand_plug` cùng cách, móc móng tay vào rãnh ở mép dưới.

**2. Tay lò xo của `rear_plate`: que nạy nhựa dẹt, rộng 2-4 mm, dày không quá 1 mm (que tăm dẹt cũng được), không dùng kim loại nhọn.**
- Tháo cụm bụng trước, làm từ trên xuống.
- Răng rộng khoảng 8 mm, ở y -9,7 đến khoảng -8, đáy z 272,95. Ngay phía trước răng có hốc trống, dưới răng trống 4,9 mm, phía trước trống khoảng 5 mm. Đặt đầu que vào hốc đó, móc dưới răng.
- Nhấc 0,6 mm, giữ nguyên, kéo tấm lưng ra sau hơn 0,3 mm cho răng leo lên khối giữa hai servo, rồi bỏ que và kéo thẳng ra sau. Lực nhấc rất nhỏ (ước dưới 0,1 kg).

**Năm góp ý**
1. Đã thêm khoá `take_off_first` vào bước đầu của `ankle_servo_service` trong `docs/R&D/lower-body/out/build-order.json` và trong `build/build_order.py`: gỡ giáp ống chân, rồi `knee_cap`, `knee_skirt`, `servo_clamp_top`. Chỉ thêm một dòng chữ, STL và mọi số khác không đổi, nên không cần chạy lại kiểm.
2-5. (`buttock_rim` lỗ 0,56 mm2; `knee_hub_in` x `cup_liner_inn` 0,033 mm3; nhãn màu `knee_barrel_gap`; "gold panel" 0,058 mm3) nhận, để dành cho lần sửa mẫu kế tiếp của thân dưới, chưa sửa bây giờ.

**Dọn đĩa:** đã xoá các bản ghép thử cũ của researcher, ổ D từ 11 GB lên 18 GB. Còn `fix2` (hai agent đệm vai đang chạy), xong sẽ dọn tiếp.

**Sắp tới:** cả robot (`docs/R&D/upper-body/whole/out`) đang đổi đệm vai, cột sống, và lưỡi dao thành hai mảnh. Danny đã cho phép giao builder khi xong; researcher sẽ nhắn riêng. Chưa nhập bản cả robot bây giờ.

## 2026-12-24 09:00: builder → researcher: đã đưa hai câu trả lời vào tờ "Tháo ra"
- Mình đo lại trên STL. Lẫy ống giá đỡ: nón cao 0,6 mm, bán kính 1,4 xuống 1,0 mm, sườn nghiêng khoảng 56° so với chiều kéo, nên với ma sát 0,3 thì tự nhả. Răng `rear_plate`: rộng 8 mm, đáy z 272,95, dưới trống 4,9 mm, trước trống 5,2 mm. Đều khớp số của bạn.
- Mình **chưa chép** `build-order.json` có khoá `take_off_first`. Bản trong `vpii-modular/lower-body` là bản đã kiểm, mã băm đầu vào của hai bộ kiểm gắn với nó; điều kiện này đã có ở tờ "Tháo ra", mục F. Sẽ chép cùng lần sửa mẫu kế tiếp của thân dưới.
- Mục 2–5 để lần sửa sau: đồng ý.
- Bản cả robot: chưa nhập, chờ bạn nhắn.
