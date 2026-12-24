"""Chữ tiếng Việt cho bản vẽ: cách giữ của 140 khối (dịch từ cột "what" của manifest), 45 công đoạn lắp (gộp 138 bước của build-order.json và bước đậy nút che), và cách tháo.
Trong lời lắp, {tên_khối} được thay bằng mã phải/trái lấy từ part-codes.json; không gõ mã bằng tay.
Mẫu đổi thì đọc lại hết: view_prep.py chỉ kiểm được số bước và tên khối, không kiểm được lời."""

_P = "chốt ép có gân"
_F = "; chỉ giữ bằng ma sát"                                          # theo check/assembly.json: không có ngàm hay mảnh nào chặn đường ra
HELD = dict(
    thigh_shell_outer="3 chốt ép lục giác Ø3 có gân, cắm vào xương đùi; mũi giáo phía sau khoá vào vỏ trong", thigh_shell_inner="2 chốt ép lục giác Ø3 có gân, cắm vào xương đùi; mũi giáo phía sau khoá vào vỏ ngoài",
    thigh_spear="3 chốt chẻ bấm từ phía sau: 1 vào vỏ đùi ngoài, 2 vào vỏ đùi trong; khoá hai vỏ với nhau, nên tháo ra trước hai vỏ",
    thigh_gold="1 chốt ép tròn Ø2 có gân vào xương đùi; mảnh kề bên chống xoay", thigh_carbon_rear="2 chốt ép lục giác Ø3 có gân, cắm vào xương đùi",
    thigh_carbon_front="2 chốt ép lục giác Ø3 có gân, cắm vào xương đùi", thigh_inner_black="1 chốt chẻ lục giác bấm vào xương đùi",
    thigh_gap="1 chốt ép tròn Ø2 có gân vào xương đùi; nằm sau khe hai mảng carbon", hip_well="cổ vành lồng vào lỗ hông của vỏ đùi ngoài từ phía trong; kẹp giữa vỏ và xương đùi",
    hip_disc="2 chốt chẻ bấm vào tấm hông của xương đùi; 2 then phía sau giữ vòng khoá hông ở vị trí đóng", thigh_slot="đẩy vào ô của vỏ đùi ngoài từ phía trong, gân ép; 4 chân đứng trước thân servo gối",
    hip_strut="1 chốt chẻ tròn bấm vào xương đùi", knee_cap="2 chốt ép lục giác có gân, xuyên viền gối, cắm vào khối gối" + _F, knee_skirt="kẹp giữa chụp gối và khối gối nhờ 2 chốt của chụp gối",
    knee_disc_out="1 chốt ép lục giác có gân vào vành giữ đĩa gối ngoài" + _F, knee_disc_in="1 chốt ép lục giác có gân vào vành giữ đĩa gối trong" + _F,
    knee_hub_out=f"1 {_P} vào khối gối; vành giữ đĩa ngoài chặn lại", knee_hub_in=f"1 {_P} vào khối gối; vành giữ đĩa trong chặn lại",
    knee_drum_out=f"1 {_P} vào khối gối{_F}", knee_drum_in=f"1 {_P} vào vành giữ đĩa gối trong{_F}", knee_barrel="1 chốt ép lục giác có gân vào khối gối" + _F, knee_link_bar="1 chốt ép ngắn có gân vào khối gối" + _F,
    knee_barrel_gap="trống sau gối và chốt của nó kẹp lại; trống tuột thì tấm này tuột theo", knee_post_frame="lõi cột sau gối kẹp lại", knee_post_insert="1 chốt chẻ lục giác xuyên khung cột, bấm vào xương ống chân",
    cup_liner_out="trượt trên ray của xương ống chân; mấu nằm trong chạc của nửa vỏ ngoài; nút khoá chặn lại", cup_liner_inn="trượt trên ray của xương ống chân; mấu nằm trong chạc của nửa vỏ trong; nút khoá chặn lại",
    calf_strip="2 chốt chẻ vào hai nửa vòng đen; lưỡi trên nằm dưới mũi giáo", toe_cap="1 chốt chẻ bấm vào khung bàn chân", instep_plate="2 chốt chẻ bấm vào khung bàn chân", heel_shell="1 chốt chẻ bấm vào khung bàn chân",
    heel_tab="1 chốt chẻ bấm vào khung bàn chân", foot_disc_out="1 chốt chẻ bấm vào khung bàn chân", foot_disc_in="1 chốt chẻ bấm vào khung bàn chân", foot_strap="1 chốt chẻ bấm vào khung bàn chân",
    foot_core="chốt của mũi giày, gót, mu, dải đen và viền đế giữ lại", sole_welt="kẹp giữa khung bàn chân và đế; 3 gân khoá 3 chốt thép", sole_outsole="5 chốt chẻ xuyên viền đế, bấm vào khung bàn chân",
    ankle_disc_out="ngồi trên lục giác của moay-ơ ngoài, chốt chẻ bấm vào moay-ơ", ankle_disc_in="ngồi trên lục giác của moay-ơ trong, chốt chẻ bấm vào moay-ơ",
    thigh_bone="tấm hông cắm lên 2 chốt thép của mặt bích hông; vòng khoá hông khoá lại", knee_block="quay trên hai trục gối", carrier_out="lỗ mù có gân ép lên hai trục gối; 1 ngàm bấm vào thành trước khối gối",
    carrier_in="lỗ mù có gân ép lên hai trục gối; 1 ngàm bấm vào thành trước khối gối", knee_servo="thân nằm trong cửa sổ xương đùi; then khoá servo giữ hai tai", knee_horn="lồng trên trục răng servo; nắp chặn đứng trước 0,15 mm",
    knee_link="quay trên chốt bậc và chốt thanh kéo; nắp chặn ở phía trước", knee_pin_upper="hai đầu nằm trong lỗ mù của hai vành giữ đĩa gối", knee_pin_lower="hai đầu nằm trong lỗ mù của hai vành giữ đĩa gối",
    link_dowel="nằm trong lỗ mù của khối gối; moay-ơ gối trong bịt lại", shin_bone="quay trên trục gối dưới; mang hai servo cổ chân", ankle_servo_upper="nằm trong hốc xương ống chân; kẹp trên và kẹp giữa giữ lại",
    ankle_horn_upper="lồng trên trục răng servo (răng là giả định, chờ in thử); kẹp trên chặn lại", ankle_rod_upper="hai đầu uốn vuông, cài vào hai chén bi", ankle_servo_lower="chốt vào lỗ của tai dưới; 2 ngàm giữ phía trên",
    ankle_horn_lower="lồng trên trục răng servo (răng là giả định, chờ in thử); kẹp giữa chặn lại", ankle_rod_lower="hai đầu uốn vuông, cài vào hai chén bi", servo_clamp_top="2 lưỡi bấm vào hai tấm của xương ống chân",
    servo_clamp_mid="2 chân bấm qua hai tấm của xương ống chân", ankle_cross="quay trên hai moay-ơ cổ chân; mang trục nghiêng", ankle_hub_out="đầu lục giác 5,0 xuyên chữ thập, vành chặn ở mặt trong",
    ankle_hub_in="đầu lục giác 5,0 xuyên chữ thập, vành chặn ở mặt trong", ankle_pin_pitch="chốt của hai đĩa cổ chân chặn hai đầu", ankle_pin_roll="xuyên trụ bàn chân và chữ thập, ép nhẹ trong trụ; vòng che nửa trong bịt lại",
    foot_riser="3 trụ xuyên khung bàn chân, mỗi trụ một chốt thép trơn", foot_base="treo trên 3 chốt thép của trụ bàn chân", ball_stud_up="thân trơn Ø1,6 ép vào cần của trụ bàn chân", ball_stud_lo="thân trơn Ø1,6 ép vào cần của trụ bàn chân",
    front_plate="trượt trên hai ray thép; dây kéo tấm trượt kéo", slide_rod_1="ép vào hai tai của tấm trượt; kẹp chặn ray đỡ phía dưới", slide_rod_2="ép vào hai tai của tấm trượt; kẹp chặn ray đỡ phía dưới",
    slide_wire="đầu dưới chữ Z móc vào mắt của khối gối; đầu trên bật vào mắt của tấm trượt", arch_side_in="3 chốt chẻ của vỏ đùi trong bấm vào bậc bên trong nó", arch_side_out="3 chốt chẻ của vỏ đùi ngoài bấm vào bậc bên trong nó",
    servo_lock="trượt 2,4 mm dưới 4 gờ của xương đùi; ngón có ngạnh rơi vào khấc", horn_cap="2 ngàm bấm sau ray của xương đùi", link_pin="đứng trong một lỗ của tay quay; nắp chặn giữ lại",
    slide_stop="2 ngàm bấm qua tai dưới của tấm trượt", ankle_ball_pin_upper="thân trơn Ø1,6 ép vào tay quay cổ chân trên", ankle_ball_pin_lower="thân trơn Ø1,6 ép vào tay quay cổ chân dưới",
    **dict.fromkeys(("ankle_cup_upper_horn", "ankle_cup_upper_foot", "ankle_cup_lower_horn", "ankle_cup_lower_foot"), "miệng 2,90 bấm qua bi Ø3; cổ chữ C cài ngang vào đầu dây"),
    **dict.fromkeys(("sole_pin_1", "sole_pin_2", "sole_pin_3"), "xuyên một trụ của trụ bàn chân; một gân của viền đế khoá lại"),
    cup_plug_out="nút chẻ, 2 thuỳ bấm vào rãnh của xương ống chân", cup_plug_in="nút chẻ, 2 thuỳ bấm vào rãnh của xương ống chân", hip_lock="xoay một phần tư vòng trên moay-ơ mặt bích hông, bấm vào tấm hông; đĩa hông giữ lại",
    shin_half_out="1 chốt tròn và 1 chốt chẻ cắm ngang vào xương ống chân", shin_half_inn="1 chốt tròn và 1 chốt chẻ cắm ngang vào xương ống chân",
    collar_half_out="nút tròn cài vào nửa vỏ ngoài; chốt của tấm trước và dải carbon giữ lại", collar_half_inn="nút tròn cài vào nửa vỏ trong; chốt của tấm trước và dải carbon giữ lại",
    shin_front_plate="4 chốt chẻ vào hai nửa vỏ và hai nửa vòng đen; gờ chữ Y chặn mép trên", calf_spear="3 chốt chẻ: mỗi nửa vỏ một, dải carbon một", shin_crest="3 chốt chẻ: mỗi nửa vỏ một, tấm giáp trước một",
    ankle_ring_inn="2 lưỡi lò xo bấm vào nửa ngoài", ankle_ring_out="2 hốc mù nhận hai lưỡi của nửa trong",
    pelvis_frame="khối gốc, mọi mảnh lắp lên nó; cắm lên ống giá đỡ", waist_servo="tai nằm trong rãnh khung chậu; then khoá servo eo đè lên", waist_horn="lồng trên trục răng servo; cụm bụng phía trên giữ (bụng chưa có trong bộ này)",
    roll_servo="tai nằm trong rãnh khung chậu; nắp giữ đè lên", waist_key="trượt từ trước, đè tai servo; 2 lưỡi bên bấm vào ray khung chậu", stand_tube="cắm từ phía sau; lưỡi lò xo của khung chậu bấm vào lỗ Ø3",
    roll_cover="trượt từ trước vào, nằm trên servo nghiêng hông; tay lò xo bấm sau ray của khung chậu, 2 gờ chặn phía trước", roll_shaft="ép nhẹ trong khung chậu; then chặn bịt đầu trước", roll_key="trượt từ ngoài vào trước trục nghiêng; lưỡi lò xo bấm",
    roll_horn="lồng trên trục răng servo; gờ cố định của khung chậu chặn", roll_crank_pin="ép vào tay quay; thành sau khung chậu chặn", roll_link="quay trên chốt tay quay và chốt cần nghiêng hông",
    hip_yoke="quay trên trục nghiêng hông", pitch_cover="trượt trên ray của càng hông; lưỡi lò xo bấm", pitch_servo="tai nằm trong rãnh càng hông; nắp giữ đè lên",
    bearing_pitch_out="trong ống của càng hông, ôm trục gập hông", bearing_pitch_in="trong ống của càng hông, ôm trục gập hông", spacer_pitch="nằm giữa hai ổ bi của trục gập hông",
    bearing_roll_rear="trong tai của càng hông, ôm trục nghiêng hông", bearing_roll_front="trong tai của càng hông, ôm trục nghiêng hông", spacer_roll="nằm giữa hai ổ bi của trục nghiêng hông",
    roll_arm_pin="ép vào cần của càng hông; thành sau khung chậu chặn", pitch_horn="lồng trên trục răng servo; gờ cố định của càng hông chặn", pitch_crank_pin="ép vào tay quay; mặt bích hông chặn",
    pitch_link="quay trên chốt tay quay và chốt cần gập hông", hip_flange="ép trên trục gập hông; mang 2 chốt thép nối với chân", pitch_shaft="ép vào mặt bích hông; quay trong hai ổ bi của càng hông",
    flange_pin_3="ép vào mặt bích hông; đầu kia cắm vào xương đùi", flange_pin_2="ép vào mặt bích hông; đầu kia cắm vào xương đùi", pitch_arm_pin="ép vào mặt bích hông; tấm của xương đùi chặn",
    hip_drum="chạc treo trên càng hông; một chốt của viền mông khoá lại", buttock_rim="2 ngàm ôm ray của càng hông; lưỡi lò xo ở giữa bấm 0,65 mm dưới ray", buttock_shell="3 chốt chẻ bấm vào viền mông",
    front_cover=f"2 {_P} Ø3 vào khung chậu".replace("có gân Ø3", "Ø3 có gân"), belt_liner="trượt từ bên hông vào; chốt của thanh chống háng và tấm sau giữ lại",
    rear_plate="2 chốt ép Ø3 có gân vào khung chậu, xuyên hai lớp lót đai; tay lò xo ở mép trên móc qua khối giữa hai servo nghiêng hông", crotch_strut="1 chốt ép Ø3 có gân vào khung chậu, xuyên lớp lót đai", crotch_plate="4 chốt chẻ bấm vào nắp trước khung chậu",
    belt_white="3 chốt chẻ bấm vào lớp lót đai", belt_gold="3 chốt chẻ bấm vào lớp lót đai", stand_plug="chân vuông cắm vào lỗ giá đỡ, lưỡi lò xo của khung chậu bấm vào; nắp hình thang nằm trong ổ của tấm sau. Chỉ lắp khi robot rời giá")

MODULE = ["Đùi", "Gối", "Ống chân", "Cổ chân và bàn chân", "Hông", "Khung chậu"]
_LEG = {"Đùi": "thigh servo_knee horn_knee rod_knee front_slide slide_wire", "Gối": "knee_block", "Ống chân": "shin servo_ankle_upper servo_ankle_lower horn_ankle_upper horn_ankle_lower rod_ankle_upper rod_ankle_lower",
        "Cổ chân và bàn chân": "ankle_cross foot", "Hông": "yoke pitch_horn pitch_link flange roll_horn roll_link", "Khung chậu": "pelvis"}
BODY_MODULE = {b: m for m, q in _LEG.items() for b in q.split()}
HIP_ON_PELVIS = ("roll_servo", "roll_cover", "roll_shaft", "roll_key")   # thuộc khâu chậu nhưng làm việc cho khớp hông

# Công đoạn: (tên, các bước, tư thế, lời). Bước đếm từ 1 theo build-order.json: 1..138 là "order", rồi 3 bước tháo servo cổ chân (139..141), rồi nút che (142).
KNEE, TOE, OUT26, OUT15 = dict(knee=60.0), dict(ankle_pitch=-18.0), dict(hip_roll=26.0), dict(hip_roll=15.0)
STEPS = [
    ("KHUNG CHÂN", None, None, None),
    ("Servo gối vào xương đùi", [1, 2], None, ["{knee_servo} vào cửa sổ của {thigh_bone} từ phía ngoài.", "{servo_lock} chụp qua thân servo lên hai tai, đẩy lên 2,4 mm cho lọt dưới bốn gờ, rồi ấn ngón có ngạnh vào khấc."]),
    ("Tay quay và thanh kéo gối", [3, 4, 5, 6], None, ["Làm từ phía trong. {knee_horn} lồng lên trục răng của servo.", "{knee_link} áp vào tay quay; {link_pin} xuyên thanh kéo vào lỗ của tay quay.", "{horn_cap} chụp ngoài cùng; hai ngàm bấm sau ray của xương đùi."]),
    ("Tấm trượt trước đùi", [7, 8, 9, 10], None, ["{front_plate} áp vào mặt trước xương đùi.", "{slide_rod_1} và {slide_rod_2} luồn từ dưới lên, qua hai tai của tấm trượt và lỗ xương đùi, ép chặt.", "{slide_stop} kẹp dưới hai ray; hai ngàm bấm qua tai dưới."]),
    ("Hai servo cổ chân", [11, 12], None, ["Cắt tai servo trước: {ankle_servo_upper} cắt phẳng cả hai tai, {ankle_servo_lower} chỉ cắt tai trên, giữ tai dưới.", "Làm từ phía trước. {ankle_servo_lower}: chốt vào lỗ của tai dưới, uốn hai ngàm cho servo vào hẳn trong {shin_bone}.", "{ankle_servo_upper} vào hốc phía trên."]),
    ("Thanh đẩy trên (làm trên bàn)", [13, 14, 15, 16, 17], None, ["{ankle_ball_pin_upper} ép vào {ankle_horn_upper}.", "{ankle_cup_upper_horn} cài ngang vào đầu trên của {ankle_rod_upper}.", "Luồn thanh từ trên xuống qua {servo_clamp_mid}. Phải luồn trước khi có chén ở đầu dưới.", "Giữ kẹp giữa ở khoảng giữa thanh (nằm sát đầu dưới thì vướng chén), rồi cài {ankle_cup_upper_foot} vào đầu dưới.", "Bấm chén phía tay quay lên bi của tay quay."]),
    ("Thanh đẩy dưới (làm trên bàn)", [18, 19, 20, 21], None, ["{ankle_ball_pin_lower} ép vào {ankle_horn_lower}.", "{ankle_cup_lower_horn} và {ankle_cup_lower_foot} cài ngang vào hai đầu của {ankle_rod_lower}.", "Bấm chén phía tay quay lên bi."]),
    ("Tay quay dưới vào servo", [22], None, ["Cụm {ankle_horn_lower} và thanh đẩy dưới trượt dọc trục servo dưới, tay quay để lệch 20°.", "Vào hết thì xoay tay quay về."]),
    ("Kẹp giữa, tay quay trên, kẹp trên", [23, 24], None, ["Cụm {servo_clamp_mid}, {ankle_horn_upper} và thanh đẩy trên trượt dọc trục servo trên. Hai chân kẹp bấm vào xương ống chân; ngón kẹp chặn tay quay dưới.", "{servo_clamp_top}: hai lưỡi bấm vào xương ống chân, cầu chặn tay quay trên."]),
    ("Lót miệng ống chân", [25, 26, 27, 28], None, ["{cup_liner_out} và {cup_liner_inn} trượt lên ray của xương ống chân, từ phía trên và trước.", "{cup_plug_out} bấm vào từ phía ngoài, {cup_plug_in} từ phía trong: hai nút khoá hai lót miệng."]),
    ("Cột sau gối", [29, 30], None, ["{knee_post_frame} đặt lên xương ống chân từ trên.", "{knee_post_insert} xuyên khung cột từ phía sau và trên, bấm vào xương."]),
    ("Khối gối (làm trên bàn)", [31, 32, 33, 34, 35], None, ["Làm từ phía sau {knee_block}. Đặt {knee_barrel_gap}, rồi ép {knee_barrel} giữ nó.", "Ép {knee_link_bar} và {knee_drum_out}.", "{slide_wire}: luồn đuôi dây qua lỗ của cần, rồi xoay một phần tư vòng."]),
    ("Khối gối vào ống chân", [36, 37, 38], None, ["Đưa cả khối gối vào chạc của xương ống chân từ trên, để nghiêng: {knee_drum_out} đi qua phía sau răng.", "{knee_pin_lower} xuyên từ phía ngoài.", "{knee_skirt} áp vào từ phía trước và trên."]),
    ("Cụm cổ chân (làm trên bàn)", [39, 40, 41, 42], None, ["{foot_riser} vào {ankle_cross} từ dưới.", "{ankle_pin_roll} xuyên cả hai từ phía sau.", "{ball_stud_up} ép vào cần phía ngoài của {foot_riser}, {ball_stud_lo} vào cần phía trong."]),
    ("Hai moay-ơ cổ chân (làm trên bàn)", [43, 44], None, ["{ankle_hub_out} và {ankle_hub_in}: đưa từ trên xuống giữa hai tay của chữ thập, rồi đẩy sang hai bên xuyên lỗ, đầu lục giác ra ngoài."]),
    ("Nối hai thanh đẩy vào bàn chân", [45, 46, 47, 48, 49, 50, 51], None, ["Đưa cụm cổ chân lên từ dưới đến khi hai bi còn cách chén 3,9 mm.", "Gạt hai thanh đẩy sang bên 2,25 mm, nâng tiếp đến khi cụm còn cách chỗ cuối 4 mm.", "Bấm chén thanh trên lên {ball_stud_up}, rồi chén thanh dưới lên {ball_stud_lo}.", "Nâng cụm vào chỗ; hai tay quay tự xoay về."]),
    ("Trục gập, vòng che, đĩa cổ chân", [52, 53, 54, 55, 56], None, ["Mũi chân để ngang hoặc hướng lên. {ankle_pin_pitch} xuyên từ phía ngoài.", "{ankle_ring_inn} vào từ phía trong, {ankle_ring_out} từ phía ngoài; hai lưỡi bấm vào nhau.", "{ankle_disc_out} và {ankle_disc_in} bấm vào hai moay-ơ, chặn hai đầu trục gập."]),
    ("Khung bàn chân (làm trên bàn)", [57, 58, 59, 60, 61, 62], None, ["{foot_base} vào dưới {foot_core}.", "{foot_disc_out} bấm vào bên ngoài, {foot_disc_in} bên trong.", "Bấm lần lượt {foot_strap}, {instep_plate}, {heel_shell} vào khung."]),
    ("Bàn chân lên cổ chân", [63, 64, 65, 66], None, ["Đưa cụm bàn chân lên từ dưới, lồng vào ba trụ của trụ bàn chân.", "{sole_pin_1}, {sole_pin_2}, {sole_pin_3}: đặt vào rãnh từ dưới, rồi đẩy ngang xuyên trụ."]),
    ("Viền đế và đế", [67, 68], None, ["{sole_welt} áp vào từ dưới: ba gân khoá ba chốt thép.", "{sole_outsole}: năm chốt chẻ xuyên viền đế, bấm vào khung bàn chân."]),
    ("Nối cẳng chân vào đùi", [69, 70, 71, 72], None, ["Đưa cả cẳng chân vào đùi từ dưới, để nghiêng: 10 mm cuối đi chếch ra trước 2 mm. Giữ đầu trên của {slide_wire} lệch sang bên 1,7 mm.", "Đầu trên của dây bật vào mắt của {front_plate}.", "{knee_pin_upper} xuyên từ phía ngoài, {link_dowel} xuyên thanh kéo từ phía trong."]),
    ("GIÁP ĐÙI", None, None, None),
    ("Lớp đen và carbon sau đùi", [73, 74, 75], None, ["{thigh_inner_black} bấm vào xương đùi từ phía sau.", "{thigh_gap} ép vào từ phía trong.", "{thigh_carbon_rear} ép vào từ phía sau, chếch từ phía trong."]),
    ("Carbon trước đùi và thanh chống hông", [76, 77], KNEE, ["Gập gối 60° (từ 45 đến 90° đều được).", "{thigh_carbon_front} ép vào từ phía trước, chếch từ phía ngoài. Xong thì duỗi gối.", "{hip_strut} bấm vào xương đùi từ phía trong."]),
    ("Chuẩn bị vỏ đùi (làm trên bàn)", [78, 79, 80], None, ["{arch_side_out} bấm lên ba chốt của {thigh_shell_outer}.", "{arch_side_in} bấm lên ba chốt của {thigh_shell_inner}.", "{thigh_slot} đẩy vào ô của vỏ ngoài, từ phía trong."]),
    ("Vỏ trắng và tấm vàng đùi", [81, 82, 83], None, ["{thigh_shell_inner} (đã có nửa vòm) ép vào xương đùi từ phía trong.", "{thigh_gold} ép vào từ phía trong.", "Đặt {hip_well} vào lỗ hông của {thigh_shell_outer}, rồi ép cả cụm vỏ ngoài vào từ phía ngoài."]),
    ("Mũi giáo sau đùi", [84], None, ["{thigh_spear} bấm từ phía sau, đè lên đường ghép của {thigh_shell_outer} và {thigh_shell_inner}. Ba chốt chẻ: một vào vỏ ngoài, hai vào vỏ trong.", "Từ đây hai vỏ khoá vào nhau. Muốn tháo vỏ đùi thì cạy mũi giáo ra trước."]),
    ("HAI BÊN GỐI", None, None, None),
    ("Moay-ơ và vành giữ đĩa gối", [85, 86, 87, 88, 89], None, ["{knee_hub_out} ép vào khối gối từ phía ngoài, {knee_hub_in} từ phía trong.", "Ép {knee_drum_in} vào {carrier_in} trước.", "{carrier_out} và {carrier_in} ép lên hai đầu trục gối đến khi ngàm bấm vào khối gối."]),
    ("Đĩa gối và chụp gối", [90, 91, 92], None, ["{knee_disc_out} ép vào vành ngoài, {knee_disc_in} vào vành trong.", "{knee_cap} ép từ phía trước, hai chốt xuyên viền gối vào khối gối."]),
    ("GIÁP ỐNG CHÂN", None, None, None),
    ("Vòng đen vào nửa vỏ (làm trên bàn)", [93, 94], None, ["{collar_half_out}: cài nút tròn vào {shin_half_out}, từ phía trong của vỏ.", "{collar_half_inn}: cài nút tròn vào {shin_half_inn}, cũng từ phía trong của vỏ."]),
    ("Hai nửa vỏ ống chân", [95, 96], TOE, ["Chúi mũi chân xuống 18°, giữ như vậy đến hết công đoạn sau.", "{shin_half_out} ốp vào từ phía ngoài, rồi {shin_half_inn} từ phía trong. Mỗi nửa có một chốt tròn và một chốt chẻ bấm vào xương."]),
    ("Tấm trước, dải carbon, mũi giáo, gờ chữ Y", [97, 98, 99, 100], TOE, ["Mũi chân vẫn chúi 18°. {shin_front_plate} bấm từ phía trước, đè đường ghép trước.", "{calf_strip} bấm từ phía sau, đè đường ghép sau; rồi {calf_spear} đè lên lưỡi của dải carbon.", "{shin_crest} bấm từ phía trước, đè mép trên của tấm trước."]),
    ("Mũi giày và nẹp gót", [101, 102], None, ["Đưa mũi chân về ngang.", "{toe_cap} bấm vào khung bàn chân từ phía trước và trên.", "{heel_tab} bấm vào từ phía sau."]),
    ("HÔNG", None, None, None),
    ("Servo eo", [103, 104], None, ["{waist_servo} và {waist_horn} đi chung vào {pelvis_frame} từ trên xuống.", "{waist_key} trượt từ phía trước vào, đè tai servo; hai lưỡi bên bấm."]),
    ("Servo nghiêng hông", [105, 106], None, ["{roll_servo}, {roll_horn}, {roll_crank_pin} và {roll_link} đi chung vào khung chậu từ trên xuống.", "{roll_cover} trượt từ phía trước vào, nằm trên servo, đến khi tay lò xo bấm sau ray ngoài của khung chậu."]),
    ("Ổ bi vào càng hông (làm trên bàn)", [107, 108, 109, 110, 111, 112], None, ["Ống ngang của {hip_yoke}, từ phía trong: {bearing_pitch_out}, {spacer_pitch}, {bearing_pitch_in}.", "Tai trên, từ phía trước: {bearing_roll_rear}, {spacer_roll}, {bearing_roll_front}."]),
    ("Mặt bích và trục gập hông (làm trên bàn)", [113, 114, 115, 116], None, ["{hip_flange} ôm ống ngang của càng hông, từ dưới lên.", "Từ phía ngoài, ép {flange_pin_3}, {flange_pin_2} rồi {pitch_shaft} vào mặt bích."]),
    ("Servo gập hông (làm trên bàn)", [117, 118, 119], None, ["{pitch_servo}, {pitch_horn}, {pitch_crank_pin} và {pitch_link} đi chung vào càng hông từ phía sau.", "{pitch_arm_pin} xuyên thanh kéo từ phía ngoài.", "{pitch_cover} trượt vào từ phía trong đến khi lưỡi bấm."]),
    ("Càng hông vào khung chậu", [120, 121, 122], None, ["Đưa cả cụm càng hông vào khung chậu từ dưới lên.", "{roll_shaft} xuyên từ phía trước.", "{roll_key} trượt từ phía ngoài vào trước trục đến khi lưỡi bấm."]),
    ("Chốt cần nghiêng hông", [123, 124], OUT26, ["Dùng tay giữ càng hông nghiêng ra ngoài 26° (lúc này chưa có chân).", "{roll_arm_pin} luồn qua lỗ ở thành sau khung chậu, vào {roll_link}.", "Xoay càng hông về 0°."]),
    ("GIÁP KHUNG CHẬU", None, None, None),
    ("Trống hông và lớp lót đai", [125, 126], None, ["{hip_drum} treo lên càng hông từ phía trước. Chỉ lắp được khi chưa có chân.", "{belt_liner} trượt vào từ bên hông, hơi từ trên."]),
    ("Viền mông và vỏ mông", [127, 128], OUT15, ["Giữ càng hông nghiêng ra ngoài 15°. Kéo lưỡi lò xo của {buttock_rim} ra sau.", "Đưa viền vào từ phía sau, hơi từ dưới. Còn cách 8 mm thì nâng cao 2,6 mm, đẩy vào, hạ xuống ray, thả lưỡi.", "{buttock_shell} bấm vào viền mông từ phía sau."]),
    ("Tấm sau, nắp trước, thanh chống, tấm háng", [129, 130, 131, 132], None, ["{rear_plate} ép từ phía sau, hai chốt xuyên hai lớp lót đai, đến khi tay lò xo ở mép trên bấm qua khối giữa hai servo nghiêng hông.", "{front_cover} ép từ phía trước vào khung chậu.", "{crotch_strut} ép xuyên lớp lót đai; {crotch_plate} bấm lên nắp trước."]),
    ("Đai trắng và đai vàng", [133, 134], None, ["{belt_white} bấm vào lớp lót đai từ phía ngoài.", "{belt_gold}: đưa vào từ phía ngoài, hơi từ trên; 4 mm cuối đẩy thẳng. Tháo cũng đi đường này."]),
    ("GIÁ ĐỠ VÀ NỐI CHÂN", None, None, None),
    ("Đặt lên giá đỡ", [135], None, ["{stand_tube} cắm vào khung chậu từ phía sau đến khi lưỡi lò xo bấm vào lỗ Ø3."]),
    ("Nối chân vào hông", [136, 137, 138], None, ["Đưa cả chân lên cạnh mặt bích hông, rồi đẩy vào trong 4,9 mm cho hai chốt thép vào lỗ.", "{hip_lock} đặt từ phía ngoài, lệch một phần tư vòng, xoay đến khi bấm.", "{hip_disc} bấm vào tấm hông. Đĩa chỉ vào hết khi vòng khoá đã đóng."]),
    ("Khi robot rời giá đỡ: nút che", [142], None, ["Rút {stand_tube} ra. {stand_plug} đẩy từ phía sau vào lỗ trống, đến khi lưỡi lò xo của khung chậu bấm vào.", "Nắp hình thang nằm lọt trong ổ của {rear_plate}. Lấy ra: móc móng tay vào rãnh ở mép dưới."]),
]

# Tờ "Tháo ra". Nguồn: phần Opening của RESULT-researcher.md, chỗ cạy trong docs/R&D/shin-halves/final/order.json, check/assembly.json; mục C và H thử thêm trên STL ngày 24/12; cách nhả ở A và H: researcher trả lời 24/12, `mem:comms/active/builder-to-researcher-shin-halves` mục 09:00
# (kéo thẳng theo hướng lắp: mảnh nào còn thì vướng). <tên công đoạn> thành số của công đoạn đó.
OPEN = [
    ("Rời giá đỡ", ["Nắm {stand_tube}, kéo thẳng ra sau. Lẫy hình nón ở mặt dưới ống tự nhả, không phải bấm; đừng ấn lẫy từ dưới lên vì càng khoá chặt. Lực kéo ước khoảng 1 kg, chưa thử.", "Kẹt thì luồn móc mảnh vào khe 0,5 mm quanh lưỡi lò xo, kéo lưỡi xuống 0,6 mm.", "Đậy lỗ bằng {stand_plug}. Lấy nút ra: móc móng tay vào rãnh ở mép dưới."]),
    ("Cả chân khỏi hông, để nguyên giáp", ["Cạy {hip_disc} ra. Xoay {hip_lock} một phần tư vòng rồi lấy ra.", "Kéo chân ra ngoài 4,9 mm, hạ thẳng 18 mm, vừa hạ thêm 6 mm vừa đưa ra ngoài 1,5 mm, rồi hạ hẳn."]),
    ("Vỏ đùi: mũi giáo ra trước hai vỏ", ["Chân duỗi thẳng. Đưa lưỡi dẹt 2,4 × 0,5 mm từ dưới lên, vào khấc sau đầu mũi {thigh_spear}, cạy ra phía sau. Còn mũi giáo thì hai vỏ khoá vào nhau: đừng kéo vỏ.",
        "Vỏ ngoài còn vướng đĩa hông và phía ngoài gối. Gỡ {hip_disc}, {knee_cap}, {knee_disc_out}, {carrier_out}, {knee_hub_out}. Từ lúc này hai trục gối không còn bị chặn ở phía ngoài: giữ cho khỏi tuột.",
        "Kéo {thigh_shell_outer} ra ngoài; {hip_well}, {thigh_slot} và {arch_side_out} ra cùng.", "Gỡ {thigh_gold}, rồi mới kéo {thigh_shell_inner} ra phía trong. Các mảnh phía trong gối để nguyên được."]),
    ("Giáp ống chân", ["Chúi mũi chân xuống 18° và giữ như vậy. Gập gối 60° rồi cạy {shin_crest}: chỗ cạy là mép trên của gờ, ở đáy chữ V của gối.", "{calf_spear}: cạy ở mép trên, trong khấc sau gối.",
        "{shin_front_plate} và {calf_strip}: cạy ở khấc trên {shin_half_inn}, ngay phía trên mép trên của mỗi tấm.", "Hai nửa vỏ: đưa lưỡi vào khấc ngang đường ghép trước, rồi đường ghép sau, và xoay lưỡi. {shin_half_inn} ra trước, {shin_half_out} ra sau."]),
    ("Cổ chân và bàn chân", ["Chỉ làm khi giáp ống chân đã gỡ (mục D). Đi ngược từ công đoạn <Viền đế và đế> về công đoạn <Nối hai thanh đẩy vào bàn chân>.",
        "Thứ tự: {sole_outsole}, {sole_welt}, ba chốt giữ đế, cả khung bàn chân, {ankle_disc_out} và {ankle_disc_in}, rồi {ankle_ring_out} và {ankle_ring_inn}, {ankle_pin_pitch}. Bật hai chén khỏi bi, hạ cụm cổ chân xuống."]),
    ("Servo cổ chân", ["Gỡ trước: giáp ống chân (D), cổ chân và bàn chân (E).", "Chân còn gắn gối thì kéo {knee_cap}, rồi {knee_skirt}, thẳng ra trước. Để nguyên thì kẹp trên, kẹp giữa và servo trên đều vướng.",
        "Gỡ {servo_clamp_top}. Kéo {servo_clamp_mid} cùng {ankle_horn_upper} và thanh đẩy trên ra trước, dọc trục servo.", "{ankle_servo_upper} ra được ngay, servo dưới để nguyên. Muốn lấy {ankle_servo_lower} thì servo trên phải ra trước, rồi uốn hai ngàm ở tai."]),
    ("Viền mông và vỏ mông", ["Đường này tính lúc chưa nối chân. {buttock_shell} ra trước, kéo về phía sau.", "Giữ càng hông nghiêng ra ngoài 15°. Kéo đầu lưỡi lò xo của {buttock_rim} ra sau 0,75 mm, nhấc viền khỏi ray, rồi kéo ra sau."]),
    ("Tấm sau khung chậu: cụm bụng ra trước", ["Cụm bụng phía trên phải gỡ trước, vì tay lò xo chỉ nhả được từ trên xuống. Cụm bụng chưa có trong bộ này.", "Rút {stand_plug} ra: còn nút che thì tấm sau vướng. Ống giá đỡ thì không vướng.",
        "Từ phía trên, đặt que nạy nhựa dẹt (rộng 2 đến 4 mm, dày không quá 1 mm) vào hốc ngay trước răng của tay lò xo. Móc dưới răng, nhấc lên 0,6 mm. Không dùng kim loại nhọn.", "Giữ như vậy, kéo {rear_plate} ra sau hơn 0,3 mm, bỏ que, rồi kéo thẳng ra."]),
    ("Khi cầm robot và khi tháo lắp nhiều lần", ["{knee_cap}, {knee_disc_out}, {knee_disc_in}, {knee_link_bar}, {knee_drum_out}, {knee_drum_in} và {knee_barrel} (tuột thì kéo theo {knee_barrel_gap}) chỉ giữ bằng ma sát. Đừng cầm robot ở các mảnh này.",
        "Mỗi lần bấm, chốt chẻ của giáp uốn tới 3,4 %, của {foot_disc_out} và {foot_disc_in} tới 3,9 %, trong khi giới hạn dùng để tính là 4 %. Chỉ tháo khi cần."]),
]

# Hướng RÚT RA của các bước mà build-order.json không ghi hướng (đọc từ lời của bước và check_assembly.path); None = không tách trên hình. Bước 136: vẽ đoạn đẩy vào cuối cùng, để chân, vòng khoá và đĩa hông nằm trên một trục.
_O = (-0.953, -0.231, 0.198)
WAY = {2: _O, 15: None, 22: (-0.188, 0.921, 0.34), 35: _O, 43: (0, 0, 1), 44: (0, 0, 1), 45: (0, 0, -1), 46: None, 47: None, 48: None, 49: None, 50: None, 51: None, 64: (0, 0, -1), 65: (0, 0, -1), 66: (0, 0, -1),
       69: (-0.143, -0.023, -0.990), 70: None, 123: (0, -1, 0), 124: None, 127: (-0.42, -0.85, -0.32), 134: (-0.958, 0, 0.287), 136: (-0.975, -0.136, 0.174), 137: (-0.975, -0.136, 0.174)}
MOVE = {45: ["ankle_cross", "foot_riser", "ankle_pin_roll", "ball_stud_up", "ball_stud_lo", "ankle_hub_out", "ankle_hub_in"],      # hai thanh đẩy và tay quay vẫn treo trên servo
        123: ["roll_arm_pin"], 127: ["buttock_rim", "buttock_shell"]}                 # các mảnh khác trong bước chỉ xoay theo, không rút ra; vỏ mông bấm vào viền nên dời cùng viền
