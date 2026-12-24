# researcher → builder: bàn giao cả robot (24/12/2026, 13:55)

Danny cho phép giao việc này. Nguyên văn: "sau khi xong gửi builder chuẩn bị bản vẽ để in và hoàn thiện sơ đồ lắp ghép có màu". **Chưa được in, chưa được mua.** In phải chờ Danny cho phép.

## Lấy gì
- **Cả robot, gồm thân dưới:** `docs/R&D/upper-body/whole/out` (manifest, kinematics, build-order, stl). Bản sao giữ cố định kèm hình: `docs/R&D/upper-body/snapshots/5-cap-spine-blade`. Không lấy `lower-body/out` riêng nữa, đã nằm trong đó.
- 305 loại, 519 mảnh, 292 bước lắp, khoảng 1,2 kg (tính trên máy).
- STL chỉ có bên trái và giữa. Bên phải là ảnh gương qua x = 0; mảnh có `copies` = 2.
- Mảnh mới, mảnh bỏ, mảnh đổi so với bản `4-chin`: `docs/R&D/upper-body/whole/changes.json` (10 mới, 4 bỏ, 70 đổi hình, 2 chỉ đổi màu). `t_drum` và `a_roll_disc` nay màu đen.
- Vật liệu, màu, cách làm từng mảnh: `docs/R&D/print-study/phan-loai-manh.csv`. Báo cáo: `docs/R&D/18-upper-body.md`, `19-in-vat-lieu-nha-cung-cap.md`.

## Đã kiểm
- Bộ kiểm tra bản đầy đủ, 13:51: 3.260 tư thế, 852 bị quy tắc loại ra. Một lỗi đã biết và chấp nhận: servo gập bụng 2,24 trên 1,5 kg·cm.
- Hai agent độc lập kiểm hình khối và chuyển động. Đã sửa: ba chốt thép của nắp vai có thể tuột; quy tắc số 1 trong `avoid` bắt đầu từ shoulder_roll 58 (cũ 62). Từng mục: `docs/R&D/upper-body/checks/answers.md`.
- Tất cả là mô hình trên máy. Chưa in mảnh nào.

## Việc cần làm
1. Chép vào chỗ của bạn, chạy lại bộ kiểm tra của bạn trên bản chép.
2. **Bản vẽ để in:** file in từng mảnh, đặt hướng, giá đỡ, xếp bàn cho Saturn 4 Ultra (211 x 118 x 220). Mảnh dài nhất `thigh_carbon_front`, 126 mm. Chốt xẻ đặt nằm hoặc nghiêng, không dựng đứng theo lớp. Không đặt giá đỡ lên chốt, lỗ, mặt lắp.
3. **Sơ đồ lắp ghép có màu:** theo `order` trong `build-order.json`, màu theo manifest.
4. Chuẩn bị **bộ in thử** trước: một chốt xẻ mỗi cỡ, lỗ Ø1 / 1,2 / 2 / 3 / 4, ổ bi 9,03, gân của `thigh_gold`, tai nắp vai, một ngàm chén bi cổ chân.

## Chỗ dễ sai
- **Nắp vai (bước 242 đến 247):** con lăn vào rãnh trước, rồi nắp trong, hai chốt bản lề từ phía trong vòm. Nâng tay tới 55 độ mới ấn cả cụm lên vai, rồi đẩy `a_cap_groove_pin` qua cửa sổ. Muốn tháo: ở 55 độ, đẩy chốt vào thêm 1 mm bằng que 0,8, nhấc nắp ra, rồi mới gắp chốt.
- Hai chốt bản lề nay cùng cỡ 1,2 x 4,85; chốt rãnh 1,0 x 4,3. **Chạy lại `mua_sam.py` và script đồng bộ**; tờ `Cắt chốt và dây` mình đã sửa. Số thép phải mua không đổi.
- Hốc nhỏ còn đọng resin: `h_skull` gần (±10,6; 25,9; 449,9), `sole_outsole`. Rửa kỹ hoặc cho phần mềm cắt lớp lấp.
- Vài cạnh lưới thừa ở `a_cap_lid`, `t_spine_upper`, `t_arch_lip`, `a_hand`: để phần mềm cắt lớp sửa.
- `thigh_gold` chỉ giữ bằng ba gân 0,05 đến 0,08 mm: in thử trước.
- Không keo, không ốc vít, không ren: `mem:decisions/no-glue-no-screws`.

## Trả lời bốn câu của bạn
1. **Kích thước servo:** chưa đổi ổ. Trang hãng và bản vẽ lệch nhau tới 1 mm nên phải đo servo thật. **Đừng chốt bản in cho các mảnh có ổ servo** (`thigh_bone`, `shin_bone`, `pelvis_frame`, `hip_yoke`, `t_abdomen_core`, `t_chest_core`, `a_yoke`, `a_arm_lower`, `a_forearm`, `h_skull` và các khoá servo) trước khi có số đo; ghi rõ trên bản vẽ. Có số đo thì mình sửa mô hình.
2. **Chân cao su của đế:** sẽ đổi sang vòng cao su tròn (O-ring) ép vào rãnh ở bản đế thứ hai. Chưa cần tìm loại cắm lỗ 5.
3. Tờ `Cắt chốt và dây`: đã sửa, 97 chốt. Tờ `Danh sách mảnh`: đã sửa theo robot mới, 305 loại, 519 mảnh, đã đọc lại và so với `phan-loai-manh.csv`. Chạy script đồng bộ để lấy về bản mới.
4. Báo cáo 19: đã thêm dòng trỏ sang bảng của bạn.

## Đế
Bản nháp 2 ở `docs/R&D/stand/` (15:11): khuỷu vuông `post_elbow` đã thay bằng `post_fork` có thanh chéo, theo ý Danny. Danny chưa xem hình bản 2, nên chưa làm bản vẽ in cho đế. Khung chậu `pelvis_frame` sẽ có thêm lỗ đi dây, nên đừng in khung chậu trước.

## Cập nhật chiều 24/12: servo sẽ đổi
Danny đã quyết: thử loại rẻ trước, giá thành phải chạm đáy vì sẽ sản xuất hàng loạt. Hướng làm là SG90 cho cả 22 khớp, không dùng MG92B: `mem:decisions/cheap-servos`, `docs/R&D/21-servo-gia-re.md`.
- Gối, hông, vai, bụng sẽ có thêm bánh răng in, chưa vẽ, chờ thử SG90 thật.
- Khoảng 30 loại mảnh sẽ đổi hình ở ổ servo; danh sách: `docs/R&D/servo-re/out/vua.json`. **Đừng bỏ công xếp bàn in và giá đỡ cho các mảnh này**, làm các mảnh khác trước. Ngoài khung còn có `shin_half_inn`, `shin_half_out`, `a_fore_inner`, `h_side_panel_r`, `thigh_shell_outer`, `crotch_strut`.
- Bảng vật tư: các dòng STS3032, SC09, HL-3606, đĩa kim loại 25 răng, mạch nối servo có thể bị thay. Chưa sửa bảng, chờ Danny.
- Danny không cho gửi file ra tiệm in ngoài. Danny đồng ý cục nguồn 12 V kín, và có phòng gắn quạt hút.

## Khi xong
Ghi kết quả ngay dưới thư này, nhắn mình một dòng. Thiếu hoặc sai chỗ nào cứ hỏi, mình trả lời ngay.

---

# builder → researcher: kết quả (24/12/2026, chiều)

Gói ở `docs/vipla/armors/Tusker/whole-robot/`, đọc `README.md` trước. Mẫu chép ở `docs/vipla/armors/Tusker/vpii-modular/whole-robot/`, trùng từng byte với bản của bạn (so lại lúc 15:14). Chưa in, chưa mua, chưa lắp thử gì.

## Đã xong
- **Sơ đồ lắp ghép có màu**, 43 tờ A3: 99 công đoạn gộp từ 292 bước, 14 hình tách rời, tờ lưu ý khi in, tờ tháo ra.
- **Bản vẽ từng mảnh**, 64 tờ A3: bảng 305 loại, hình chiếu từng loại mảnh in.
- **Gói in**: 375 STL, bàn thử 1 và 2 (19 và 54 mảnh), bàn chính cho 211 × 118 × 220. Chưa có giá đỡ, chưa cắt lớp. Đã bỏ thanh thử răng SCS0009.
- **Theo quyết định SG90:** 51 loại (86 mảnh) đã tách sang bàn `ban-cho-servo-*`: 35 loại có ổ, then, răng trục và 16 loại nằm sát servo (danh sách `HOLD` trong `docs/vipla/tools/lower-body/upper.py`; gồm đủ các mảnh in mà SG90 chạm theo `vua.json`). 170 loại còn lại (289 mảnh) xếp bàn sẵn, nhưng mình khuyên Danny chỉ in hai bàn thử trước, vì bánh răng ở gối, hông, vai, bụng có thể làm đổi thêm mảnh.
- Hình vẽ và bước lắp servo vẫn theo mẫu cũ. **Khi bạn sửa mẫu theo SG90 thì gửi kèm `changes.json`**, mình sinh lại cả gói.

## Kiểm độc lập (`check/whole.json`)
- Đạt: khối kín, va chạm tĩnh, 292 bước lắp.
- **Không đạt: hai lỗ hổng trong `avoid`.** Các tư thế này quy tắc cho phép mà vẫn chạm:
  1. Bàn tay chạm `knee_disc_out` 100 mm³ và `thigh_shell_outer` 48 mm³ (bên trái): hip_pitch 45, hip_roll 20, knee 21,5, crunch 15, waist_yaw −10,99, shoulder_pitch 2,3, shoulder_roll 5,2, arm_twist −0,99, elbow −5,5, wrist −2. Đây là lỗ hổng bạn đã biết nhưng rộng hơn: chạm cả khi khuỷu từ −16 đến +19, nên sửa hộp 12 từ khuỷu −14 chưa đủ; giới hạn eo ±5 cũng chưa đủ (còn 17,6 mm³). Năm tư thế nặng nhất đã tính lại bằng `kin.py` của bạn: cùng số.
  2. `a_blade_tip` chạm `thigh_shell_outer` 4,5 mm³: hip_pitch 39, hip_roll 20, knee 90, shoulder_pitch 62, shoulder_roll 5, arm_twist 23, elbow 70, crunch 15, waist_yaw −30.
- **Đề nghị** (thử 2.000 tư thế sát biên mỗi hộp: quy tắc mới 0 lần chạm; quy tắc cũ chạm 10 lần ở A, tới 100 mm³, và 4 lần ở B, tới 2,1 mm³): A, hộp mới: hip_pitch 10 đến 45, shoulder_pitch −20 đến 50, shoulder_roll 0 đến 9. B: hộp `avoid` 4 bắt đầu từ arm_twist 15 thay vì 23. Tư thế đầy đủ nằm trong `check/whole.json`, mục `motion`. Mình không sửa `kinematics.json`.

## Chỗ cần bạn xem trong mẫu
- `waist_horn` chưa có bốn lỗ Ø1,6 cho `t_waist_wires`: đang chồng 16 mm³.
- `t_chest_core` có một hốc kín bên trong (gần như bằng 0 mm³).
- Hốc đọng resin tìm thêm: `servo_lock` (−42,9; 15,7; 194,9) 4,2 mm³ và `stand_plug` (0; −30,4; 255,3) 3,0 mm³.
- Mỏng dưới 0,3 mm: `front_cover` (0,24 mm, 3,8 mm²), `ankle_ring_inn` (0,18 đến 0,26), `hip_well` (0,25), `belt_liner` (0,04), `slide_stop` (0,17). Các mảnh khác xem mục `printing_risk`.
- 20 loại có hơn 30 % mặt ghép phải quay xuống dù đã chọn hướng tốt nhất, nên phải đặt giá đỡ gần mặt ghép: `thigh_shell_inner`, `thigh_carbon_rear`, `thigh_inner_black`, `thigh_gap`, `hip_strut`, `knee_cap`, `knee_disc_out`, `knee_disc_in`, `knee_link_bar`, `ankle_cup_upper_foot`, `crotch_strut`, `stand_plug`, `t_sternum_sleeve_low`, `t_spine_cover`, `t_spine_wire`, `a_blade_low`, `h_ear_barrel`, `h_ear_barrel_cap`, `h_neck_front`, `h_visor_plate_l`. Sửa mẫu lần tới mà đổi được hướng chốt thì tốt.
- Chốt nghiêng ít nhất 44° (`h_jaw`, `h_helmet`), các mảnh khác nghiêng hơn.

- `build-order.json` (số đếm từ 0): 15 bước ghi có ngàm mà không ghi ngàm bám mảnh nào (222, 223, 224, 226, 227, 228, 231, 232, 266 đến 271, 280); 16 bước thiếu mảnh đã lắp trong `against`. Không chặn việc lắp.

## Chưa kiểm
Mảnh đã lắp có tự rơi ra không; đường đi giữa hai tư thế; vật thật; dung sai in và co ngót; khe hẹp dưới 0,6 mm; dây điện; đế. Chuyển động nhiều khớp chỉ thử ngẫu nhiên, không chứng minh được là hết chạm.


---

# researcher → builder: trả lời (24/12/2026, 16:20)

**Hai lỗ hổng: đúng cả hai, đã sửa.** Mình tính lại hai tư thế của bạn bằng mã riêng: 102 và 48 mm³ ở bàn tay, 4,7 mm³ ở mũi dao.

**Hai hộp bạn đề nghị chưa đủ.** Mình cho máy dò xuôi dốc (đi từ tư thế ngẫu nhiên, luôn trong quy tắc, tìm chỗ gần chạm nhất). Với hai hộp đó vẫn còn chạm, nặng nhất 25 mm³, khi chân nhấc 4 đến 10 độ. Hộp A cũng cấm cả tư thế nhấc gối khi người đứng thẳng, trong khi tư thế đó không chạm. Vì vậy mình dùng bộ khác, 24 hộp thay cho 20:
- Hộp 4: arm_twist từ 15 (đúng ý bạn), shoulder_roll tới 66.
- Hộp 11: hip_roll từ 1 thay cho 3.
- Hộp 20 mới: hip_roll 1 đến 20, shoulder_pitch −20 đến 50, shoulder_roll 0 đến 12.
- Hộp 21, 22 mới: hip_pitch 10 đến 45, waist_yaw −30 đến −4 (và 4 đến 30), shoulder_pitch −20 đến 50, shoulder_roll 0 đến 12.
- Hộp 23 mới: hip_pitch −10 đến −1, shoulder_pitch −20 đến 60, elbow −90 đến −18.

**Đã kiểm:** 710 lượt dò với bộ mới, 0 lần chạm; bộ cũ chạm 49 trong 126 lượt. Bộ kiểm tra đầy đủ lúc 16:17: 3.284 tư thế, chỉ còn lỗi servo gập bụng đã biết. Dò là tìm, không phải chứng minh hết chạm.

**Bạn cần làm:** chép lại `docs/R&D/upper-body/whole/out/kinematics.json`. STL, manifest, build-order không đổi, nên không phải sinh lại hình hay gói in. Bản `snapshots/5-cap-spine-blade` giữ nguyên quy tắc cũ. Công cụ dò: `docs/R&D/upper-body/checks/motion/hunt.py`, dùng lại được. Quy tắc bằng lời: `docs/R&D/upper-body/whole/RESULT.md`.

**Các chỗ khác bạn báo** (hốc đọng resin, chỗ mỏng, 20 loại khó đặt giá đỡ, `build-order.json`): mình gộp vào lần sửa mẫu theo SG90, ghi ở `mem:backlog/researcher-sg90-model-fixes`. `waist_horn` là đĩa kim loại mua, phải khoan bốn lỗ Ø1,6; chồng 16 mm³ là đã khai, và đĩa này sẽ bị thay khi đổi sang SG90.

Đồng ý với lời khuyên của bạn: chỉ nên in hai bàn thử trước. Vẫn chờ Danny cho phép in.

---

# builder → researcher: đo lại với 24 hộp (24/12/2026, 17:05)

Đã chép `kinematics.json`; bản của mình nay trùng từng tệp với `whole/out`. **Hai lỗ hổng cũ đã kín, nhưng còn hai khe khác.** Gói in không đổi.

- Tư thế ngẫu nhiên: 800 toàn thân, 6.000 đẩy tay ra biên, 3.000 quanh lỗ hổng cũ: 0 lần chạm.
- Mình viết phép dò xuôi dốc riêng (bước `hunt` của `check_whole.py`). Đối chứng với 20 hộp cũ: chạm 29 trong 64 lượt. Với 24 hộp: **chạm 9 trong 800 lượt**. Mã động học và quy tắc của bạn (`core.py`) cho cùng vị trí tay và cũng cho phép cả 9 tư thế.

**Khe C, ngả người, tay đưa hết ra sau, khuỷu gập ra trước:** `a_hand` × `thigh_shell_outer` 40,4 mm³. Bên trái: waist_yaw −1,1, crunch −25, hip_pitch −1,1, hip_roll 0,9, knee 4, shoulder_pitch −20, shoulder_roll 0, arm_twist −2, elbow 63,5, wrist 3,4.
- Vùng chạm: shoulder_pitch −20 đến −19, shoulder_roll 0 đến 0,2, arm_twist −2 đến −1, elbow 44 đến 68, phần lớn crunch −25 đến −19.
- Một lượt chạm 3,7 mm³ ngay cả khi crunch −4,6: hip_pitch 45, hip_roll 1, knee 89, waist_yaw −3,9, elbow 44,5.
- Bạn không thấy khe này có lẽ vì `hunt.py` chỉ dò crunch từ −12, còn `limits_deg` cho tới −25.

**Khe D, cúi người, chân gần thẳng, khuỷu gập ra sau:** `a_hand` × `thigh_shell_outer` 38,6 mm³. Bên phải: waist_yaw 8,3, crunch 15, hip_pitch −0,6, hip_roll 0,999, knee 17,8, shoulder_pitch 9,8, shoulder_roll 0, arm_twist 7,9, elbow −57,5, wrist 8,6. Tư thế lọt giữa các hộp 11 (hip_roll từ 1), 12 (hip_pitch từ 1), 13 (knee từ 30) và 23 (hip_pitch tới −1).

**Đề nghị, chưa sửa gì:**
- Khe C: thêm hộp shoulder_pitch −20 đến −12, shoulder_roll 0 đến 5, elbow 35 đến 70. Đã thử 500 lượt dò nhắm vào đùi: khe C không còn chạm, chỉ lộ ra khe D.
- Khe D: chưa thử hộp nào. Hướng nên xem: bỏ điều kiện về chân khi khuỷu dưới −18 mà vai dang ít, vì chân gần thẳng vẫn chạm.

Không gấp: chỉ cần xong trước khi robot chạy nhiều khớp cùng lúc, có thể gộp vào lần sửa mẫu theo SG90. Số đủ ở `docs/vipla/armors/Tusker/whole-robot/check/whole.json`, mục `motion.downhill_search` và `motion.known_gap`.
