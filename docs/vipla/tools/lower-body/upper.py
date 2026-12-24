"""Tên, cách giữ và công đoạn lắp của nửa thân trên VPII Tusker (bụng, ngực, hai tay, đầu): phần nối thêm cho parts.py và texts.py khi làm cả robot.
Viết từ manifest.json và build-order.json của vpii-modular/whole-robot (bước 139 đến 292). Trong lời lắp, {tên_khối} được thay bằng mã; không gõ mã bằng tay."""

VN = dict(
    # eo và bụng
    t_waist_ring="Vòng eo", t_waist_flange="Mặt bích eo", t_waist_wires="Bốn chốt Ø1,6 mặt bích eo", t_waist_pin_3="Chốt eo 3 mm", t_waist_pin_2="Chốt eo 2 mm", t_waist_lock_ring="Vòng khoá eo", t_waist_cover_disc="Đĩa che khoá eo",
    t_abdomen_core="Khung bụng", t_crunch_servo="Servo gập bụng STS3032", t_crunch_key="Then khoá servo gập bụng", t_side_rod="Thanh bên bụng", t_side_piston="Piston bên bụng",
    t_spine_lower="Cột sống dưới", t_spine_cover="Tấm đen sau thắt lưng", t_waist_filler="Tấm đen cạnh bụng", t_waist_hose="Ống cam cạnh bụng", t_hose_sleeve="Vòng kẹp ống cam",
    t_belly_1="Tấm bụng trên", t_belly_2="Tấm bụng giữa", t_belly_3="Tấm bụng dưới", t_abdomen_side="Tấm bên bụng",
    # khung ngực
    t_chest_core="Khung ngực", t_crunch_flange="Mặt bích gập bụng", t_crunch_wires="Bốn chốt Ø1,6 mặt bích gập bụng", t_crunch_horn="Tay quay servo gập bụng", t_crunch_pin_3="Chốt gập bụng 3 mm", t_crunch_pin_2="Chốt gập bụng 2 mm",
    t_crunch_lock_ring="Vòng khoá gập bụng", t_crunch_cover_disc="Đĩa che khoá gập bụng", t_crunch_pin="Trục sau khớp gập bụng", t_crunch_pin_key="Then giữ trục sau gập bụng",
    t_shoulder_pitch_servo="Servo gập vai STS3032", t_shoulder_flange="Mặt bích vai", t_shoulder_wires="Bốn chốt Ø1,6 mặt bích vai", t_shoulder_horn="Tay quay servo gập vai", t_shoulder_key="Then khoá servo gập vai",
    t_neck_yaw_servo="Servo xoay cổ SCS0009", t_neck_flange="Mặt bích cổ", t_neck_key="Then khoá servo xoay cổ", t_drum="Đĩa gân quanh vai", t_spine_upper="Cột sống trên", t_spine_screen="Tấm đen sau lưng",
    # giáp ngực
    t_neck_sleeve="Cổ áo đen", t_neck_strut_l1="Thanh thép cổ trái 1", t_neck_strut_r1="Thanh thép cổ phải 1", t_neck_strut_l2="Thanh thép cổ trái 2", t_neck_strut_r2="Thanh thép cổ phải 2",
    t_cheek="Má giáp vai sau", t_cheek_disc="Đĩa vàng má vai", t_collar="Cổ giáp", t_back="Tấm lưng", t_breast="Tấm ngực trên", t_shoulder_label="Nhãn vai", t_arch_lip="Viền đen dưới ngực", t_lower="Tấm ngực dưới",
    t_side_badge="Phù hiệu bên ngực", t_sternum="Tấm xương ức", t_sternum_pin="Chốt vàng xương ức", t_sternum_sleeve="Ống trên chốt vàng", t_sternum_sleeve_low="Ống dưới chốt vàng", t_spine_wire="Cặp dây đồng cạnh cột sống",
    # vai và bắp tay
    a_shoulder_pin_3="Chốt vai 3 mm", a_shoulder_pin_2="Chốt vai 2 mm", a_shoulder_ring="Vòng khoá vai", a_shoulder_disc="Đĩa che khoá vai", a_yoke="Càng vai", a_shoulder_roll_servo="Servo nghiêng vai STS3032", a_roll_key="Then khoá servo nghiêng vai",
    a_roll_horn="Tay quay nghiêng vai", a_roll_wires="Bốn chốt Ø1,6 mặt bích nghiêng vai", a_roll_flange="Mặt bích nghiêng vai", a_roll_pin_3="Chốt nghiêng vai 3 mm", a_roll_pin_2="Chốt nghiêng vai 2 mm", a_roll_ring="Vòng khoá nghiêng vai", a_roll_disc="Đĩa che khoá nghiêng vai",
    a_upper_arm="Khung bắp tay", a_upper_rear="Má sau bắp tay", a_twist_clip="Kẹp chạc xoay tay", a_shoulder_cover="Nắp tối vai", a_cap="Chụp vai", a_cap_lid="Nắp trong chụp vai", a_cap_roller="Con lăn chụp vai",
    a_cap_pin_front="Chốt bản lề chụp vai, trước", a_cap_pin_rear="Chốt bản lề chụp vai, sau", a_cap_groove_pin="Chốt con lăn chụp vai",
    # khung tay dưới
    a_arm_lower="Khung khuỷu", a_elbow_servo="Servo khuỷu SCS0009", a_elbow_key="Then khoá servo khuỷu", a_elbow_flange="Mặt bích khuỷu", a_elbow_pin_3="Chốt khuỷu 3 mm", a_elbow_pin_2="Chốt khuỷu 2 mm", a_elbow_ring="Vòng khoá khuỷu", a_elbow_disc="Đĩa che khoá khuỷu",
    a_forearm="Khung cẳng tay", a_elbow_cheek="Má trong khuỷu", a_wrist_servo="Servo cổ tay SCS0009", a_wrist_key="Then khoá servo cổ tay", a_wrist_post="Trụ cổ tay", a_hand="Bàn tay",
    a_elbow_hose="Xi lanh và ống sau khuỷu", a_fore_piston="Xi lanh cẳng tay", a_fore_rod_1="Thanh thép cẳng tay 1", a_fore_rod_2="Thanh thép cẳng tay 2",
    # giáp tay
    a_cuff="Cổ lưỡi giáp", a_blade_low="Lưỡi giáp, phần dưới", a_blade_tip="Lưỡi giáp, phần mũi", a_elbow_ring_out="Đĩa vòng khuỷu ngoài", a_elbow_ring_in="Đĩa vòng khuỷu trong", a_elbow_back="Nắp sau khuỷu", a_elbow_drum="Nửa trống trước khuỷu",
    a_fore_inner="Vỏ cẳng tay, nửa trong", a_fore_outer="Vỏ cẳng tay, nửa ngoài", a_fore_front="Tấm trước cẳng tay", a_fore_strip="Dải vàng cẳng tay", a_fore_vent="Khe thoáng cẳng tay", a_hand_back="Giáp mu bàn tay", a_knuckle_plate="Tấm khớp ngón tay",
    a_uarm_front="Vỏ bắp tay, nửa trước", a_uarm_rear="Vỏ bắp tay, nửa sau", a_uarm_gold="Tấm vàng bắp tay", a_uarm_cylinder="Xi lanh bắp tay",
    # khung đầu và cổ
    h_skull="Khung đầu", h_neck_pitch_servo="Servo gật đầu SCS0009", h_pitch_key="Then khoá servo gật đầu", h_pitch_flange="Mặt bích gật đầu", h_neck_post="Trụ cổ", h_neck_cheek="Má phải trụ cổ", h_pitch_ring="Vòng khoá gật đầu", h_pitch_disc="Đĩa che khoá gật đầu",
    h_pitch_pin_3="Chốt gật đầu 3 mm", h_pitch_pin_2="Chốt gật đầu 2 mm", h_neck_ring="Vòng khoá cổ", h_neck_disc="Đĩa che khoá cổ", h_neck_pin_3="Chốt cổ 3 mm", h_neck_pin_2="Chốt cổ 2 mm",
    h_neck_front="Nắp trước cổ", h_neck_rear="Nắp sau cổ", h_neck_hose_l="Ống đồng cổ trái", h_neck_hose_r="Ống đồng cổ phải", h_neck_rod_l="Thanh cổ trái", h_neck_rod_r="Thanh cổ phải",
    # giáp đầu
    h_ear_barrel_joint_l="Khớp nòng tai trái", h_ear_barrel_joint_r="Khớp nòng tai phải", h_ear_barrel="Nòng ngắn tai trái", h_ear_barrel_cap="Nắp nòng ngắn", h_ear_disc_l="Đĩa tai trái", h_ear_disc_r="Đĩa tai phải",
    h_jaw="Hàm", h_jaw_lip="Môi hàm", h_chin_plate="Tấm cằm", h_jaw_cap_l="Nút tròn hàm trái", h_jaw_cap_r="Nút tròn hàm phải", h_visor_strut_l="Thanh thép hàm trái", h_visor_strut_r="Thanh thép hàm phải",
    h_visor="Kính mắt", h_visor_plate_l="Tấm vàng kính mắt trái", h_visor_plate_r="Tấm vàng kính mắt phải", h_helmet="Mũ", h_rear_vent="Khe thoáng sau đầu", h_rear_panel="Tấm sau đầu", h_rear_band_l="Đai vàng sau đầu trái", h_rear_band_r="Đai vàng sau đầu phải",
    h_side_panel_l="Tấm bên đầu trái", h_side_panel_r="Tấm bên đầu phải", h_crown_strip="Dải đỉnh đầu")

_RING, _DISC, _WIRES = "xoay một phần tư vòng đến khi bấm; đĩa che giữ không cho xoay ngược", "2 ngàm vòng cung bấm vào ổ khoá; chỉ vào hết khi vòng khoá đã đóng", "xuyên bốn lỗ của tay quay và mặt bích; servo và mảnh kề bên chặn hai đầu"
_PIN, _KEY = "cắm trong ổ; mặt bích che đầu còn lại", "trượt đè lên thân servo; 2 lưỡi bên bấm vào khay"
_FL = "lồng trên {}; vòng trước của khay giữ ở phía ngoài"
HELD = dict(
    t_waist_ring="2 chân lò xo bấm dưới gờ của khung chậu", t_waist_flange=_FL.format("tay quay servo eo"), t_waist_wires=_WIRES, t_waist_pin_3=_PIN, t_waist_pin_2=_PIN, t_waist_lock_ring=_RING, t_waist_cover_disc=_DISC,
    t_abdomen_core="treo trên khớp gập bụng: phía trước nhờ servo và then, phía sau nhờ trục thép Ø4; dưới khoá vào mặt bích eo", t_crunch_servo="tai để nguyên, nằm trong khay của khung bụng; then khoá đè lên", t_crunch_key=_KEY,
    t_side_rod="2 chốt chẻ bấm vào má bên khung bụng", t_side_piston="2 chốt chẻ bấm vào má bên khung bụng", t_spine_lower="2 chốt chẻ bấm vào khung bụng", t_spine_cover="3 chốt chẻ bấm vào khung bụng; cột sống dưới che bớt",
    t_waist_filler="3 chốt chẻ bấm vào khung bụng", t_waist_hose="2 chốt chẻ bấm vào khung bụng", t_hose_sleeve="vòng hở, bấm ôm quanh ống cam", t_belly_1="3 chốt chẻ bấm vào sống giữa khung bụng; mép dưới nằm sau tấm giữa",
    t_belly_2="3 chốt chẻ bấm vào sống giữa khung bụng; tháo riêng được, che khoá eo", t_belly_3="3 chốt chẻ bấm vào giá của vòng eo", t_abdomen_side="3 chốt chẻ bấm vào khung bụng",
    t_chest_core="khối gốc của ngực; khoá vào khung bụng ở khớp gập bụng", t_crunch_flange=_FL.format("tay quay servo gập bụng"), t_crunch_wires=_WIRES, t_crunch_horn="lồng trên trục răng servo; mặt bích giữ", t_crunch_pin_3=_PIN, t_crunch_pin_2=_PIN,
    t_crunch_lock_ring=_RING, t_crunch_cover_disc=_DISC, t_crunch_pin="quay trong lỗ khung bụng; then ở phía sau chặn", t_crunch_pin_key="trượt qua đầu trục, bấm vào khung ngực",
    t_shoulder_pitch_servo="tai để nguyên, nằm trong khay của khung ngực; then khoá đè lên", t_shoulder_flange=_FL.format("tay quay servo gập vai"), t_shoulder_wires=_WIRES, t_shoulder_horn="lồng trên trục răng servo; mặt bích giữ", t_shoulder_key=_KEY,
    t_neck_yaw_servo="tai để nguyên, nằm trong khay cổ; then khoá chặn phía trước", t_neck_flange=_FL.format("trục răng servo xoay cổ"), t_neck_key="trượt từ dưới lên trước thân servo; 2 lưỡi bên bấm vào khay", t_drum="4 chốt chẻ bấm vào khung ngực, quanh vòng vai",
    t_spine_upper="4 chốt chẻ bấm vào hai ray sau của khung ngực", t_spine_screen="3 chốt chẻ bấm vào khung ngực; cột sống trên che",
    t_neck_sleeve="2 chốt chẻ bấm vào mặt trên khung ngực", **dict.fromkeys(("t_neck_strut_l1", "t_neck_strut_r1", "t_neck_strut_l2", "t_neck_strut_r2"), "đứng trong lỗ của cổ áo đen; mặt trên khung ngực đỡ phía dưới"),
    t_cheek="3 chốt chẻ bấm vào khung ngực", t_cheek_disc="1 chốt chẻ và 1 then tròn vào má giáp vai", t_collar="4 chốt chẻ bấm vào trụ của khung ngực", t_back="3 chốt chẻ bấm vào trụ của khung ngực; mép nằm dưới cổ giáp và má vai",
    t_breast="3 chốt chẻ bấm vào khung ngực; mép trên nằm dưới cổ giáp", t_shoulder_label="2 chốt chẻ bấm vào tấm ngực trên", t_arch_lip="2 chốt chẻ bấm vào khung ngực; hai tấm ngực dưới đè lên", t_lower="3 chốt chẻ bấm vào khung ngực",
    t_side_badge="2 chốt chẻ bấm vào tấm ngực dưới", t_sternum="2 chốt chẻ bấm vào khung ngực; che khe giữa hai tấm ngực dưới", t_sternum_pin="hai đầu nằm trong hai ống", t_sternum_sleeve="1 chốt chẻ Ø1,6 bấm vào tấm xương ức", t_sternum_sleeve_low="1 chốt chẻ Ø1,6 bấm vào tấm xương ức",
    t_spine_wire="2 chốt chẻ bấm vào ray sau",
    a_shoulder_pin_3=_PIN, a_shoulder_pin_2=_PIN, a_shoulder_ring=_RING, a_shoulder_disc=_DISC, a_yoke="lồng lên mặt bích vai theo 2 chốt thép; vòng khoá vai giữ", a_shoulder_roll_servo="tai để nguyên, nằm trong khay của càng vai; then khoá đè lên",
    a_roll_key="trượt đè lên thân servo, bấm vào càng vai; mang gối đỡ sau của khớp nghiêng vai", a_roll_horn="lồng trên trục răng servo; mặt bích giữ", a_roll_wires=_WIRES, a_roll_flange=_FL.format("tay quay servo nghiêng vai"), a_roll_pin_3=_PIN, a_roll_pin_2=_PIN,
    a_roll_ring=_RING, a_roll_disc=_DISC, a_upper_arm="lồng lên mặt bích nghiêng vai theo 2 chốt thép; vòng khoá giữ", a_upper_rear="lỗ đỡ quay trên gối của then servo; 2 chốt chẻ Ø2,6 bấm vào khung bắp tay",
    a_twist_clip="chạc cài vào rãnh chuôi khung khuỷu, bấm; má sau bắp tay chặn đường ra", a_shoulder_cover="2 chốt chẻ bấm vào càng vai", a_cap="quay trên 2 chốt bản lề của nắp trong; chốt con lăn dẫn trong rãnh", a_cap_lid="3 chốt chẻ bấm vào càng vai; tháo khi tay nâng 55°",
    a_cap_roller="quay trên chốt con lăn, chạy trong rãnh chụp vai", a_cap_pin_front="3 gân ép trong tai trước của chụp vai; ló 0,95 mm để kẹp bằng kìm", a_cap_pin_rear="3 gân ép trong tai sau của chụp vai; ló 0,95 mm để kẹp bằng kìm", a_cap_groove_pin="3 gân ép trong má trước khung bắp tay",
    a_arm_lower="chuôi tròn nằm trong cổ khung bắp tay; kẹp chạc giữ, xoay được 45° mỗi phía bằng tay", a_elbow_servo="tai để nguyên, nằm trong khay của khung khuỷu; then khoá đè lên", a_elbow_key="trượt đè lên thân servo, bấm vào khay; mang gối đỡ trong của khuỷu",
    a_elbow_flange=_FL.format("trục răng servo khuỷu"), a_elbow_pin_3=_PIN, a_elbow_pin_2=_PIN, a_elbow_ring=_RING, a_elbow_disc=_DISC, a_forearm="lồng lên mặt bích khuỷu theo 2 chốt thép; vòng khoá giữ", a_elbow_cheek="lỗ đỡ quay trên gối của then servo; 2 chốt chẻ bấm vào khung cẳng tay",
    a_wrist_servo="cắt phẳng hai tai; nằm trong khay của khung cẳng tay, then khoá đè lên", a_wrist_key="trượt đè lên thân servo; gót chặn phía sau, bấm vào khay", a_wrist_post="lồng trên trục răng servo cổ tay; vòng trước của khay giữ", a_hand="bấm lên trụ cổ tay",
    a_elbow_hose="2 chốt chẻ bấm vào cột khung khuỷu; đầu ống để tự do", a_fore_piston="2 chốt chẻ bấm vào khay cổ tay, 1 chốt trơn vào vòng dưới", a_fore_rod_1="nằm giữa mũi xi lanh và vòng dưới của khung cẳng tay", a_fore_rod_2="nằm giữa mũi xi lanh và vòng dưới của khung cẳng tay",
    a_cuff="1 chốt chẻ và 1 chốt định vị vào thanh ngang vòng dưới; chân nằm dưới dải vàng", a_blade_low="đầu chữ T của cổ lưỡi giáp nằm trong rãnh, lưỡi lò xo bấm trong cổ", a_blade_tip="chuôi 11,5 mm có mặt phẳng chống xoay, lưỡi lò xo bấm vào phần dưới; thay riêng được",
    a_elbow_ring_out="2 chốt chẻ bấm vào má ngoài khuỷu; che đĩa khoá khuỷu", a_elbow_ring_in="2 chốt chẻ bấm vào má trong khuỷu", a_elbow_back="3 chốt chẻ bấm vào khay khuỷu", a_elbow_drum="2 chốt chẻ bấm vào trụ của khay khuỷu",
    a_fore_inner="2 chốt chẻ và 1 chốt định vị vào khung cẳng tay", a_fore_outer="2 chốt chẻ và 1 chốt định vị vào khung cẳng tay", a_fore_front="2 chốt chẻ và 1 chốt định vị vào khung cẳng tay", a_fore_strip="3 chốt chẻ; đè lên khe ghép phía trước", a_fore_vent="2 chốt chẻ bấm vào dải vàng",
    a_hand_back="2 chốt chẻ và 1 chốt trơn vào bàn tay", a_knuckle_plate="2 chốt chẻ và 1 chốt trơn vào bàn tay", a_uarm_front="3 chốt chẻ bấm vào khung khuỷu", a_uarm_rear="2 chốt chẻ bấm vào khung khuỷu; tựa lên gờ nửa trước", a_uarm_gold="2 chốt chẻ bấm vào khung khuỷu", a_uarm_cylinder="2 chốt chẻ bấm vào tấm vàng",
    h_skull="khối gốc của đầu; khoá vào trụ cổ ở khớp gật", h_neck_pitch_servo="tai để nguyên, nằm trong khay của khung đầu; then khoá đè lên", h_pitch_key=_KEY, h_pitch_flange=_FL.format("trục răng servo gật đầu"), h_neck_post="má trái lồng lên mặt bích gật đầu, vòng khoá giữ; đế khoá vào mặt bích cổ",
    h_neck_cheek="ngõng quay trong khung đầu; chốt cắm vào cuống bên phải trụ cổ", h_pitch_ring=_RING, h_pitch_disc=_DISC, h_pitch_pin_3=_PIN, h_pitch_pin_2=_PIN, h_neck_ring=_RING, h_neck_disc=_DISC, h_neck_pin_3=_PIN, h_neck_pin_2=_PIN,
    h_neck_front="2 chốt chẻ bấm vào trụ cổ; tháo ra để tới khoá cổ", h_neck_rear="2 chốt chẻ bấm vào trụ cổ", h_neck_hose_l="1 chốt chẻ Ø1,6 xuyên nắp sau cổ vào trụ cổ, 1 mấu vào nắp sau", h_neck_hose_r="1 chốt chẻ Ø1,6 xuyên nắp sau cổ vào trụ cổ, 1 mấu vào nắp sau",
    h_neck_rod_l="1 chốt chẻ Ø1,4 và 1 mấu vào trụ cổ", h_neck_rod_r="1 chốt chẻ Ø1,4 và 1 mấu vào trụ cổ",
    h_ear_barrel_joint_l="1 chốt chẻ và 1 mấu vào khung đầu", h_ear_barrel_joint_r="1 chốt chẻ và 1 mấu vào khung đầu", h_ear_barrel="1 chốt chẻ sáu cạnh vào khớp nòng trái", h_ear_barrel_cap="1 chốt chẻ sáu cạnh vào nòng ngắn",
    h_ear_disc_l="2 chốt chẻ bấm vào tấm bên đầu; gỡ trước khi mở khoá gật đầu", h_ear_disc_r="2 chốt chẻ bấm vào tấm bên đầu", h_jaw="2 chốt chẻ bấm vào kính mắt; hai nút tròn giữ hai cánh", h_jaw_lip="4 chốt chẻ bấm lên hàm", h_chin_plate="2 chốt chẻ bấm vào môi hàm; bịt lỗ hai thanh thép",
    h_jaw_cap_l="1 chốt chẻ xuyên hàm vào kính mắt", h_jaw_cap_r="1 chốt chẻ xuyên hàm vào kính mắt", h_visor_strut_l="đứng trong hàm; tấm cằm và mép mũ chặn hai đầu", h_visor_strut_r="đứng trong hàm; tấm cằm và mép mũ chặn hai đầu",
    h_visor="4 chốt chẻ bấm lên thanh cằm của khung đầu", h_visor_plate_l="1 chốt chẻ vào kính mắt; ổ lõm chống xoay", h_visor_plate_r="1 chốt chẻ vào kính mắt; ổ lõm chống xoay", h_helmet="2 chốt chẻ vào vòm khung đầu, 2 mấu vào ống ngang", h_rear_vent="bấm qua một trụ của tấm sau đầu, hai trụ khác xuyên qua",
    h_rear_panel="3 chốt chẻ bấm vào khung đầu", h_rear_band_l="1 chốt chẻ và 1 mấu vào khung đầu", h_rear_band_r="1 chốt chẻ và 1 mấu vào khung đầu", h_side_panel_l="2 chốt chẻ và 1 mấu vào khung đầu", h_side_panel_r="2 chốt chẻ và 1 mấu vào khung đầu", h_crown_strip="2 chốt chẻ xuyên mũ vào vòm khung đầu")

EDGE_CASES = {n: "mua dây hoặc thanh trơn Ø1,6, cắt bốn đoạn" for n in ("t_waist_wires", "t_crunch_wires", "t_shoulder_wires", "a_roll_wires")}

# Chưa chốt bản in: khoang servo, răng trục và ổ tay quay vẽ theo tài liệu hãng, chưa đo servo thật (thư của researcher 24/12, mem:comms/active/researcher-to-builder-whole-robot)
# Chiều 24/12 Danny chọn thử SG90 cho cả 22 khớp (mem:decisions/cheap-servos). _NEAR: mảnh chạm thân servo rẻ đã xét (SG90, MG92B; docs/R&D/servo-re/out/vua.json) hoặc cách servo đang vẽ dưới 0,35 mm
_POCKET, _KEEP, _DRIVE, _NEAR = (f"chờ thử và đo servo SG90: {t}" for t in ("có khoang servo", "then hoặc kẹp giữ servo", "răng trục hoặc ổ tay quay", "nằm sát servo, đổi servo thì phải đổi hình"))
HOLD = {**dict.fromkeys(("thigh_bone", "shin_bone", "hip_yoke", "t_abdomen_core", "t_chest_core", "a_yoke", "a_arm_lower", "a_forearm", "h_skull"), _POCKET), "pelvis_frame": _POCKET + "; sẽ thêm lỗ luồn dây cho giá đỡ",
        **dict.fromkeys(("servo_lock", "servo_clamp_top", "servo_clamp_mid", "roll_cover", "pitch_cover", "waist_key", "t_crunch_key", "t_shoulder_key", "t_neck_key", "a_roll_key", "a_elbow_key", "a_wrist_key", "h_pitch_key"), _KEEP),
        **dict.fromkeys(("ankle_horn_upper", "ankle_horn_lower", "horn_cap", "t_waist_ring", "t_waist_flange", "t_crunch_flange", "t_shoulder_flange", "t_neck_flange", "a_roll_flange", "a_elbow_flange", "a_wrist_post", "h_pitch_flange"), _DRIVE),
        **dict.fromkeys(("thigh_shell_outer", "thigh_slot", "shin_half_out", "shin_half_inn", "calf_strip", "calf_spear", "crotch_strut", "belt_liner", "belt_gold", "a_upper_rear", "a_elbow_cheek", "a_fore_inner", "a_fore_front", "h_neck_cheek", "h_side_panel_r", "h_ear_disc_r"), _NEAR)}

CARE = {"h_skull": "rửa kỹ: có hốc nhỏ dễ đọng resin gần (±10,6; 25,9; 449,9)", "sole_outsole": "rửa kỹ, hoặc cho phần mềm cắt lớp lấp đặc: có hốc nhỏ dễ đọng resin", "t_chest_core": "có một hốc kín bên trong: cho phần mềm cắt lớp lấp đặc",
        **dict.fromkeys(("a_cap_lid", "t_spine_upper", "t_arch_lip", "a_hand"), "lưới có vài cạnh thừa: bấm sửa lưới trong phần mềm cắt lớp"), "thigh_gold": "chỉ giữ bằng ba gân 0,05 đến 0,08 mm: in thử trước"}

MODULE = ["Eo và bụng", "Khung ngực", "Giáp ngực", "Vai", "Khung tay dưới", "Giáp tay", "Khung đầu và cổ", "Giáp đầu"]
CORE = {"Eo và bụng": ["t_abdomen_core"], "Khung ngực": ["t_chest_core"], "Giáp ngực": ["t_collar"], "Vai": ["a_yoke"], "Khung tay dưới": ["a_forearm"], "Giáp tay": ["a_fore_strip"], "Khung đầu và cổ": ["h_skull"], "Giáp đầu": ["h_helmet"]}


def module(n, body, kind):
    if n in ("waist_horn", "t_waist_ring", "t_belly_3") or body == "abdomen":
        return "Eo và bụng"
    if n.startswith("t_"):
        return "Giáp ngực" if kind == "shell" or "strut" in n else "Khung ngực"
    if n.startswith("a_"):
        return "Vai" if body in ("shoulder", "upper_arm", "cap") else "Giáp tay" if kind == "shell" else "Khung tay dưới"
    if n.startswith("h_"):
        return "Khung đầu và cổ" if body == "neck" or kind == "frame" and "strut" not in n else "Giáp đầu"
    return None


UP55, BACK45, NOD20 = dict(shoulder_roll=55.0), dict(elbow=-45.0), dict(neck_pitch=20.0)
STEPS = [
    ("KHUNG NGỰC VÀ BỤNG (làm trên bàn)", None, None, None),
    ("Servo xoay cổ", [139, 140, 141], None, ["Đưa servo về góc 0 trước. {t_neck_flange} lồng lên trục răng của {t_neck_yaw_servo}.", "Đưa cả cụm từ phía trước vào khay cổ của {t_chest_core}.", "{t_neck_key} đẩy từ dưới lên, trước thân servo, đến khi bấm."]),
    ("Mặt bích và servo vai (làm trên bàn)", [142, 143], None, ["{t_shoulder_horn} đặt vào {t_shoulder_flange}; {t_shoulder_wires} xuyên qua cả hai.", "Đưa servo về góc 0, lồng cụm mặt bích lên trục răng của {t_shoulder_pitch_servo}."]),
    ("Servo vai vào khung ngực", [144, 145, 146], None, ["Đưa cụm {t_shoulder_pitch_servo} từ dưới lên vào khay vai của {t_chest_core}.", "{t_shoulder_key} đẩy từ giữa ngực ra đến khi bấm.", "{t_drum} ốp quanh vòng vai từ phía ngoài, 4 chốt chẻ."]),
    ("Mặt bích và servo gập bụng (làm trên bàn)", [147, 148], None, ["{t_crunch_horn} đặt vào {t_crunch_flange}; {t_crunch_wires} xuyên qua cả hai.", "Đưa servo về góc 0, lồng cụm mặt bích lên trục răng của {t_crunch_servo}."]),
    ("Servo gập bụng vào tay treo khung ngực", [149, 150, 151, 152], None, ["{t_crunch_pin_3} và {t_crunch_pin_2} cắm vào tay treo bên phải của {t_chest_core}.", "Đưa cụm {t_crunch_servo} từ dưới lên, rồi đẩy ngang cho mặt bích vào hai chốt.", "{t_crunch_lock_ring} đặt lệch một phần tư vòng, xoay đến khi bấm.", "{t_crunch_cover_disc} bấm vào. Đĩa chỉ vào hết khi vòng khoá đã đóng."]),
    ("Khung bụng (làm trên bàn)", [153, 154, 155], None, ["{t_waist_pin_3} và {t_waist_pin_2} cắm từ dưới lên vào {t_abdomen_core}.", "{t_side_rod} và {t_side_piston} bấm vào má bên, mỗi mảnh 2 chốt chẻ."]),
    ("Khung bụng vào khung ngực", [156, 157, 158, 159], None, ["Đưa cụm {t_abdomen_core} từ phía trước, ôm lấy servo gập bụng.", "{t_crunch_pin} luồn vào đầu sau của trục gập bụng.", "{t_crunch_pin_key} đẩy từ phía sau qua đầu trục đến khi bấm.", "{t_crunch_key} đẩy từ bên trái, đè lên servo, đến khi bấm."]),
    ("Cột sống", [160, 161, 162, 163], None, ["{t_spine_cover} bấm vào khung bụng từ phía sau, trước khi lắp cột sống.", "{t_spine_lower} bấm vào khung bụng, 2 chốt chẻ.", "{t_spine_screen} bấm vào giữa hai ray sau.", "{t_spine_upper} bấm lên hai ray sau, 4 chốt chẻ."]),
    ("Vòng eo lên servo eo của khung chậu", [164, 165, 166], None, ["{waist_horn} đặt vào {t_waist_flange}; {t_waist_wires} xuyên qua cả hai.", "Đưa cụm mặt bích từ phía sau vào {t_waist_ring}.", "Đưa servo eo về góc 0. Hạ cả cụm thẳng xuống {waist_servo} đến khi hai chân lò xo bấm dưới gờ khung chậu."]),
    ("GIÁP NGỰC VÀ BỤNG", None, None, None),
    ("Bốn thanh thép vào cổ áo đen (làm trên bàn)", [167, 168, 169, 170], None, ["Luồn {t_neck_strut_l1}, {t_neck_strut_r1}, {t_neck_strut_l2} và {t_neck_strut_r2} từ dưới lên vào {t_neck_sleeve}."]),
    ("Cổ áo đen xuống khung ngực", [171], None, ["Giữ cho bốn thanh thép khỏi rơi, hạ {t_neck_sleeve} xuống mặt trên {t_chest_core} đến khi 2 chốt chẻ bấm."]),
    ("Hai bên bụng", [172, 173, 174, 175], None, ["{t_abdomen_side} bấm vào khung bụng từ bên hông.", "{t_waist_filler} bấm vào từ phía trước, chếch ngoài. Phải lắp trước giáp ngực.", "{t_waist_hose} bấm vào cạnh bụng.", "{t_hose_sleeve} ấn vào ống từ phía trước, khe hở của vòng tự mở."]),
    ("Viền đen và hai tấm ngực dưới", [176, 177], None, ["{t_arch_lip} bấm vào khung ngực từ phía trước.", "{t_lower} bấm vào từ hai bên, đè lên viền đen."]),
    ("Dây đồng và tấm lưng", [178, 179], None, ["{t_spine_wire} bấm vào ray sau, cạnh cột sống.", "{t_back} bấm lên ba trụ từ phía sau."]),
    ("Tấm ngực trên và cổ giáp", [180, 181], None, ["{t_breast} bấm vào từ phía trước, chếch ra ngoài 20°.", "{t_collar} hạ từ trên xuống, 4 chốt chẻ; mép đè lên tấm ngực và tấm lưng."]),
    ("Má giáp vai sau", [182, 183], None, ["{t_cheek} bấm vào từ phía ngoài. Phải lắp trước khi nối tay.", "{t_cheek_disc} bấm vào má giáp từ phía sau; then tròn chống xoay."]),
    ("Tấm bụng trên, nhãn vai, phù hiệu", [184, 185, 186], None, ["{t_belly_1} bấm vào sống giữa khung bụng từ phía trước.", "{t_shoulder_label} bấm vào ổ trên tấm ngực trên.", "{t_side_badge} bấm vào ổ trên tấm ngực dưới."]),
    ("Xương ức và chốt vàng", [187, 188, 189, 190], None, ["{t_sternum} bấm vào khung ngực từ phía trước.", "Làm trên bàn: {t_sternum_pin} cắm vào {t_sternum_sleeve}, rồi lồng {t_sternum_sleeve_low} vào đầu kia.", "Bấm cả cụm vào tấm xương ức, 2 chốt chẻ Ø1,6. Chốt nhỏ: ấn thẳng, đừng bẻ ngang."]),
    ("THÂN VÀO HÔNG", None, None, None),
    ("Thân lên mặt bích eo", [191], None, ["Hạ cả thân thẳng xuống {t_waist_flange}, hai chốt thép dưới khung bụng vào hai lỗ."]),
    ("Khoá eo", [192, 193], None, ["{t_waist_lock_ring} đưa vào từ phía trước, đặt lệch một phần tư vòng, xoay đến khi bấm.", "{t_waist_cover_disc} bấm vào. Đĩa chỉ vào hết khi vòng khoá đã đóng."]),
    ("Tấm bụng dưới và tấm bụng giữa", [194, 195], None, ["{t_belly_3} bấm vào giá của vòng eo từ phía trước.", "{t_belly_2} bấm sau cùng, che khoá eo. Muốn mở khoá eo thì cạy tấm này ra trước."]),
    ("KHUNG TAY (làm trên bàn, hai lần)", None, None, None),
    ("Mặt bích và servo nghiêng vai (làm trên bàn)", [196, 197, 198], None, ["{a_shoulder_pin_3} và {a_shoulder_pin_2} cắm vào {a_yoke}.", "{a_roll_horn} đặt vào {a_roll_flange}; {a_roll_wires} xuyên qua cả hai.", "Đưa servo về góc 0, lồng cụm mặt bích lên trục răng của {a_shoulder_roll_servo}."]),
    ("Servo nghiêng vai vào càng vai", [199, 200], None, ["Đưa cụm {a_shoulder_roll_servo} từ phía ngoài, hơi từ trên, vào khay của {a_yoke}.", "{a_roll_key} đẩy từ phía sau đến khi bấm; đầu then là gối đỡ sau của khớp."]),
    ("Khung bắp tay", [201, 202, 203, 204], None, ["{a_roll_pin_3} và {a_roll_pin_2} cắm vào {a_upper_arm}.", "Lồng khung bắp tay lên mặt bích nghiêng vai từ phía trước.", "{a_roll_ring} đặt lệch một phần tư vòng, xoay đến khi bấm.", "{a_roll_disc} bấm vào. Đĩa chỉ vào hết khi vòng khoá đã đóng."]),
    ("Servo khuỷu", [205, 206, 207], None, ["Đưa servo về góc 0, lồng {a_elbow_flange} lên trục răng của {a_elbow_servo}.", "Đưa cụm servo từ phía sau vào khay của {a_arm_lower}.", "{a_elbow_key} đẩy từ phía trong đến khi bấm; đầu then là gối đỡ trong của khuỷu."]),
    ("Servo cổ tay", [208, 209, 210, 211], None, ["Cắt phẳng hai tai của {a_wrist_servo} trước. Đưa servo về góc 0, lồng {a_wrist_post} lên trục răng.", "Đưa cụm servo từ phía sau vào khay của {a_forearm}.", "{a_wrist_key} đẩy dọc cẳng tay đến khi bấm.", "{a_elbow_pin_3} và {a_elbow_pin_2} cắm vào má ngoài khuỷu."]),
    ("Cẳng tay vào khuỷu", [212, 213, 214, 215], None, ["Lồng cả {a_forearm} lên mặt bích khuỷu từ phía ngoài.", "{a_elbow_ring} đặt lệch một phần tư vòng, xoay đến khi bấm.", "{a_elbow_disc} bấm vào. Đĩa chỉ vào hết khi vòng khoá đã đóng.", "{a_elbow_cheek} lồng lên gối đỡ trong, 2 chốt chẻ bấm vào khung cẳng tay."]),
    ("Tay dưới vào bắp tay, bàn tay", [216, 217, 218, 219], None, ["Đưa chuôi tròn của {a_arm_lower} từ dưới lên vào cổ {a_upper_arm}.", "{a_twist_clip} cài từ phía sau vào rãnh của chuôi.", "{a_upper_rear} lồng lên gối đỡ sau, 2 chốt chẻ bấm vào khung bắp tay; má này chặn kẹp chạc.", "{a_hand} bấm lên trụ cổ tay."]),
    ("GIÁP TAY", None, None, None),
    ("Nửa trống trước khuỷu", [220], BACK45, ["Bẻ khuỷu về phía sau 45° bằng tay.", "{a_elbow_drum} bấm vào trước khay khuỷu, 2 chốt chẻ."]),
    ("Thanh thép và xi lanh cẳng tay", [221, 222], None, ["Làm trên bàn: luồn {a_fore_rod_1} và {a_fore_rod_2} từ dưới lên vào {a_fore_piston}.", "Đưa cả cụm từ phía trước vào cửa sổ của khung cẳng tay đến khi bấm."]),
    ("Vỏ cẳng tay", [223, 224, 225], None, ["{a_fore_inner} bấm vào từ phía trong.", "{a_fore_outer} bấm vào từ phía ngoài và sau.", "{a_cuff} bấm lên thanh ngang của vòng dưới."]),
    ("Mặt trước cẳng tay và đĩa khuỷu ngoài", [226, 227, 228, 229], None, ["{a_elbow_ring_out} bấm vào má ngoài khuỷu, che đĩa khoá.", "{a_fore_front} bấm vào từ phía trước.", "{a_fore_strip} đè lên các khe ghép phía trước, 3 chốt chẻ.", "{a_fore_vent} bấm vào cửa sổ của dải vàng."]),
    ("Nắp sau khuỷu, xi lanh và ống", [230, 231], None, ["{a_elbow_back} bấm vào khay khuỷu từ phía sau.", "{a_elbow_hose} bấm vào cột khung khuỷu từ phía ngoài; đầu ống để tự do."]),
    ("Lưỡi giáp cẳng tay", [232, 233], None, ["Làm trên bàn: {a_blade_tip} đẩy vào {a_blade_low} đến khi lưỡi lò xo bấm.", "Đưa lưỡi giáp trùm qua đầu chữ T của {a_cuff}, rồi đẩy xuống 8,2 mm vào cổ đến khi bấm."]),
    ("Nắp tối vai và vỏ bắp tay", [234, 235, 236], None, ["{a_shoulder_cover} bấm vào mép trước càng vai.", "{a_uarm_front} bấm vào khung khuỷu từ phía trong và trước.", "{a_uarm_rear} bấm vào từ phía sau, tựa lên gờ của nửa trước."]),
    ("Tấm vàng, xi lanh, đĩa khuỷu trong", [237, 238, 239], None, ["{a_uarm_gold} bấm vào từ phía ngoài.", "{a_uarm_cylinder} bấm lên tấm vàng.", "{a_elbow_ring_in} bấm vào má trong khuỷu."]),
    ("Giáp bàn tay", [240, 241], None, ["{a_hand_back} bấm vào mu bàn tay.", "{a_knuckle_plate} bấm vào khớp ngón tay."]),
    ("Chụp vai (làm trên bàn)", [242, 243, 244, 245], None, ["Con lăn trước nắp sau: đặt {a_cap_roller} từ phía sau vào rãnh của {a_cap}, giữ bằng đầu {a_cap_groove_pin} luồn qua cửa sổ phía trước.", "{a_cap_lid} đặt vào trong chụp vai.", "Từ trong lòng chụp, ép {a_cap_pin_front} ra tai trước và {a_cap_pin_rear} ra tai sau. Để ló 0,95 mm cho kìm kẹp."]),
    ("Chụp vai lên càng vai", [246, 247], UP55, ["Nâng tay ra ngoài 55° rồi mới ấn cả cụm chụp vai xuống càng vai, 3 chốt chẻ.", "Vẫn giữ 55°: đẩy {a_cap_groove_pin} từ phía trước qua cửa sổ và con lăn, vào má trước bắp tay, đến khi chạm gân cao (đầu chốt thấp hơn đáy rãnh 0,15 mm).", "Tháo: tay ở 55°, dùng que Ø0,8 đẩy chốt sâu thêm 1 mm, nhấc chụp vai ra, rồi mới gắp chốt."]),
    ("NỐI TAY VÀO NGỰC", None, None, None),
    ("Tay vào vai", [248, 249, 250], None, ["Đẩy cả tay ngang vào {t_shoulder_flange}, hai chốt thép của càng vai vào hai lỗ.", "{a_shoulder_ring} đưa từ phía sau và dưới, đặt lệch một phần tư vòng, xoay đến khi bấm.", "{a_shoulder_disc} đi cùng đường, bấm vào. Đĩa chỉ vào hết khi vòng khoá đã đóng."]),
    ("KHUNG ĐẦU VÀ CỔ (làm trên bàn)", None, None, None),
    ("Servo gật đầu", [251, 252, 253], None, ["Đưa servo về góc 0, lồng {h_pitch_flange} lên trục răng của {h_neck_pitch_servo}.", "Đưa cụm servo từ dưới và trước vào khay của {h_skull}.", "{h_pitch_key} đẩy từ bên phải đến khi bấm."]),
    ("Chốt vào trụ cổ (làm trên bàn)", [254, 255], None, ["{h_pitch_pin_3} và {h_pitch_pin_2} cắm vào má trái của {h_neck_post}; {h_neck_pin_3} và {h_neck_pin_2} cắm vào đế."]),
    ("Trụ cổ lên mặt bích gật đầu", [256], None, ["Lồng {h_neck_post} từ bên trái lên mặt bích gật đầu."]),
    ("Khoá trụ cổ", [257, 258, 259], None, ["{h_pitch_ring} đặt vào má trái, lệch một phần tư vòng, xoay đến khi bấm.", "{h_pitch_disc} bấm vào. Đĩa chỉ vào hết khi vòng khoá đã đóng.", "{h_neck_cheek} đẩy từ bên phải: ngõng vào khung đầu, chốt vào cuống trụ cổ."]),
    ("GIÁP ĐẦU", None, None, None),
    ("Khe thoáng vào tấm sau đầu (làm trên bàn)", [260], None, ["{h_rear_vent} bấm vào {h_rear_panel} từ phía trong. Để riêng, đến công đoạn tấm sau đầu mới dùng."]),
    ("Nắp sau cổ, ống đồng, thanh cổ", [261, 262, 263, 264, 265], None, ["{h_neck_rear} bấm vào trụ cổ từ phía sau.", "{h_neck_hose_l} và {h_neck_hose_r} xuyên nắp sau vào trụ cổ.", "{h_neck_rod_l} và {h_neck_rod_r} bấm vào hai bên. Chốt chỉ Ø1,4: ấn thẳng, đừng bẻ ngang."]),
    ("Kính mắt và mũ", [266, 267], None, ["{h_visor} bấm từ dưới lên thanh cằm, 4 chốt chẻ.", "{h_helmet} hạ từ phía trước và trên. Hai bên mũ xoè 0,2 mm và cọ vào kính mắt khoảng 1,6 mm: bình thường."]),
    ("Tấm bên và tấm sau đầu", [268, 269, 270], None, ["{h_side_panel_l} và {h_side_panel_r} bấm vào từ hai bên.", "{h_rear_panel} cùng khe thoáng bấm vào từ phía sau."]),
    ("Đai vàng, khớp tai và nòng ngắn", [271, 272, 273, 274, 275, 276], None, ["{h_rear_band_l} và {h_rear_band_r} bấm vào hai bên phía sau.", "{h_ear_barrel_joint_l} và {h_ear_barrel_joint_r} bấm vào khung đầu.", "{h_ear_barrel} bấm vào khớp bên trái, rồi {h_ear_barrel_cap} bấm vào đầu nòng."]),
    ("Đĩa tai, tấm vàng, dải đỉnh đầu", [277, 278, 279, 280, 281], None, ["{h_ear_disc_l} và {h_ear_disc_r} bấm vào hai tấm bên.", "{h_visor_plate_l} và {h_visor_plate_r} bấm vào hai bên kính mắt.", "{h_crown_strip} bấm qua mũ vào vòm khung đầu."]),
    ("ĐẦU VÀO CỔ", None, None, None),
    ("Đặt đầu lên mặt bích cổ", [282], None, ["Hạ đầu thẳng xuống {t_neck_flange}, hai chốt thép dưới đế trụ cổ vào hai lỗ."]),
    ("Khoá cổ", [283, 284, 285], NOD20, ["Ngửa đầu lên 20°. Đưa {h_neck_ring} qua cửa sổ phía trước, hạ xuống, xoay một phần tư vòng đến khi bấm.", "{h_neck_disc} đi cùng đường, bấm vào. Đĩa chỉ vào hết khi vòng khoá đã đóng.", "{h_neck_front} bấm vào sau cùng. Muốn mở khoá cổ thì gỡ nắp này trước."]),
    ("Cụm hàm (làm trên bàn)", [286, 287, 288, 289], None, ["Luồn {h_visor_strut_l} và {h_visor_strut_r} từ dưới lên vào {h_jaw}.", "{h_jaw_lip} bấm vào hàm từ dưới, 4 chốt chẻ.", "{h_chin_plate} bấm vào môi hàm từ phía trước, bịt lỗ hai thanh thép."]),
    ("Hàm vào kính mắt", [290, 291, 292], None, ["Đưa cụm {h_jaw} lên và ra sau, bấm vào {h_visor}.", "{h_jaw_cap_l} và {h_jaw_cap_r} xuyên hàm vào kính mắt, khoá hai cánh hàm."]),
]

# mảnh gốc của cụm nhận, theo số bước (đếm từ 1)
BASE = {139: "t_neck_yaw_servo", 142: "t_shoulder_flange", 143: "t_shoulder_pitch_servo", 147: "t_crunch_flange", 148: "t_crunch_servo", 153: "t_abdomen_core", 154: "t_abdomen_core", 155: "t_abdomen_core", 164: "t_waist_flange", 165: "t_waist_ring", 166: "pelvis_frame",
        **dict.fromkeys(range(167, 171), "t_neck_sleeve"), 188: "t_sternum_sleeve", 189: "t_sternum_sleeve", **dict.fromkeys(range(191, 196), "pelvis_frame"),
        196: "a_yoke", 197: "a_roll_flange", 198: "a_shoulder_roll_servo", 199: "a_yoke", 200: "a_yoke", 201: "a_upper_arm", 202: "a_yoke", 203: "a_yoke", 204: "a_yoke", 205: "a_elbow_servo", 206: "a_arm_lower", 207: "a_arm_lower", 208: "a_wrist_servo", 209: "a_forearm", 210: "a_forearm", 211: "a_forearm",
        **dict.fromkeys(range(212, 216), "a_arm_lower"), **dict.fromkeys(range(216, 248), "a_yoke"), 221: "a_fore_piston", 232: "a_blade_low", **dict.fromkeys(range(242, 246), "a_cap"), **dict.fromkeys(range(248, 251), "pelvis_frame"),
        251: "h_neck_pitch_servo", 252: "h_skull", 253: "h_skull", 254: "h_neck_post", 255: "h_neck_post", **dict.fromkeys(range(256, 282), "h_skull"), 260: "h_rear_panel", **dict.fromkeys(range(282, 293), "pelvis_frame"), **dict.fromkeys(range(286, 290), "h_jaw")}
BASE = {i: BASE.get(i, "t_chest_core") for i in range(139, 293)}
# công đoạn có nguyên con robot: chỉ vẽ các khâu này cho hình đủ to
_TORSO = ("pelvis", "abdomen", "chest", "shoulder", "neck")
# vòng khoá đi đường gãy: đoạn cuối chỉ dài vài mm, nên vẽ theo cả đường (eo và cổ: từ phía trước; vai: từ phía sau và dưới)
WAY = {**dict.fromkeys((192, 193, 283, 284), (0, 1, 0)), **dict.fromkeys((249, 250), (0, -0.87, -0.5))}
SHOW = {"Vòng eo lên servo eo của khung chậu": ("pelvis", "abdomen"), "Thân lên mặt bích eo": ("pelvis", "abdomen", "chest", "shoulder", "neck"), "Khoá eo": ("pelvis", "abdomen"), "Tấm bụng dưới và tấm bụng giữa": _TORSO,
        "Tay vào vai": ("abdomen", "chest", "shoulder", "neck", "upper_arm", "arm_lower", "forearm", "hand", "cap"),
        **dict.fromkeys(("Đặt đầu lên mặt bích cổ", "Khoá cổ", "Hàm vào kính mắt"), ("chest", "shoulder", "neck", "head"))}

# các cụm lớn của bản đồ lắp ráp: (tên, các khâu, [ra ngoài, lên] mm)
UNITS = [
    ("Bàn chân và cổ chân", ("foot", "ankle_cross"), (45, -150)),
    ("Ống chân", ("shin", "servo_ankle_upper", "servo_ankle_lower", "horn_ankle_upper", "horn_ankle_lower", "rod_ankle_upper", "rod_ankle_lower", "front_slide", "slide_wire"), (45, -105)),
    ("Đùi và gối", ("thigh", "knee_block", "servo_knee", "horn_knee", "rod_knee"), (45, -60)),
    ("Hông", ("yoke", "pitch_horn", "pitch_link", "flange", "roll_horn", "roll_link"), (45, -15)),
    ("Khung chậu", ("pelvis",), (0, 0)),
    ("Bụng và ngực", ("abdomen", "chest"), (0, 60)),
    ("Tay", ("shoulder", "upper_arm", "arm_lower", "forearm", "hand"), (75, 45)),
    ("Chụp vai", ("cap",), (75, 95)),
    ("Đầu và cổ", ("neck", "head"), (0, 115)),
]

OPEN = [
    ("Đầu khỏi cổ", ["Ngửa đầu lên 20°. Gỡ {h_neck_front}, lấy {h_neck_disc} ra qua cửa sổ, xoay ngược {h_neck_ring} một phần tư vòng rồi lấy ra.", "Nhấc đầu thẳng lên."]),
    ("Chụp vai", ["Nâng tay ra ngoài 55° và giữ. Dùng que Ø0,8 đẩy {a_cap_groove_pin} sâu thêm 1 mm qua cửa sổ phía trước.", "Kéo cả cụm {a_cap} ra ngoài và lên trên. Sau đó mới dùng nhíp gắp chốt ở hốc quanh nó."]),
    ("Cả tay khỏi ngực", ["Nhìn từ phía sau và dưới: cạy {a_shoulder_disc}, xoay ngược {a_shoulder_ring} một phần tư vòng, lấy ra.", "Kéo tay thẳng ra ngoài."]),
    ("Thân khỏi hông", ["Cạy {t_belly_2} ra trước, rồi {t_belly_3}.", "Lấy {t_waist_cover_disc}, xoay ngược {t_waist_lock_ring} một phần tư vòng, lấy ra. Nhấc thân thẳng lên."]),
    ("Khoá gật đầu", ["Gỡ {h_ear_disc_l} trước, rồi tới {h_pitch_disc} và {h_pitch_ring} ở má trái."]),
    ("Khi cầm nửa trên", ["Đừng cầm ở {a_blade_tip}, {h_ear_barrel}, {t_waist_hose} và {t_sternum_pin}: các mảnh này chỉ giữ bằng một hoặc hai chốt nhỏ.", "Chốt chẻ của nửa trên uốn tới 3,0 % mỗi lần bấm, trong khi giới hạn dùng để tính là 4 %. Chỉ tháo khi cần."])]
