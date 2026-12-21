# Tusker: các hướng concept (vòng 1)

Sinh bằng Qwen-Image 2512 qua ComfyUI, dùng công cụ của dự án `claude-film-lab` (`tools/concept.py`, `tools/comfy/comfy.py`), không sao chép mã.

Ràng buộc chung đưa vào mọi prompt:

- Thiết kế gốc, không mượn dấu hiệu nhận diện của dòng mecha nào: không sừng chữ V trên trán, không mặt nạ hai mắt.
- Motif voi: giáp vai hình đầu voi có ngà, giáp gối xoè như tai voi.
- Hai màu nhựa: vàng đồng và trắng ngọc; khung xương xám đậm lộ ra ở khớp.
- Giáp là các tấm vỏ mỏng tách rời theo từng khâu (ngân sách khối lượng 560 g), không che khớp.
- Ảnh sản phẩm: toàn thân, nhìn thẳng từ trước, đứng thẳng, nền trắng.

### a – Chiến tượng (voi chiến, khối nặng)

Prompt EN: Concept art of an original humanoid robot model kit, full body, straight front view, standing upright in a neutral pose with arms slightly away from the body, plain white background, studio product lighting. Slim boxy mechanical skeleton in dark gunmetal grey visible at every joint, covered by separate thin armor shells in two plastic colors: antique gold and jade white. War elephant theme: each shoulder pauldron is a stylized elephant head with a short curved ivory tusk pointing forward, knee guards flare outward like elephant ears, wide heavy shin armor and broad flat feet like elephant feet, layered hinged skirt plates at the hips. Helmet is a rounded bronze-age war helmet with a single horizontal dark visor band and a small crest shaped like a raised elephant trunk. Subtle engraved concentric ring patterns of a bronze drum on the chest plate. Hard-surface industrial design, clean panel lines, matte injection-molded plastic look, sharp focus, orthographic feel.

Negative EN: v-shaped forehead antenna, twin eyes, face mask with chin, wings, weapons, text, logo, watermark, cropped, extra limbs, human skin, background scenery

Edit EN: Add armor onto this grey robot skeleton without changing its pose, proportions, limb lengths or the camera. Cover each body segment with a separate thin armor shell in antique gold and jade white, leaving the dark grey joints visible. Shoulder armor shaped like stylized elephant heads with short curved ivory tusks, knee guards flaring like elephant ears, wide shin armor, broad feet, hinged skirt plates at the hips, rounded helmet with a single dark visor band and a small raised-trunk crest. Keep the plain white background.

### b – Trống đồng (nghi lễ, thanh mảnh)

Prompt EN: Concept art of an original humanoid robot model kit, full body, straight front view, standing upright in a neutral pose with arms slightly away from the body, plain white background, studio product lighting. Slim boxy mechanical skeleton in dark gunmetal grey visible at every joint, covered by separate thin armor shells, mostly jade white with antique gold trim. Elegant ceremonial elephant theme: compact rounded shoulder pauldrons each with one long slender ivory tusk sweeping upward, small fan-shaped knee guards, slender leg armor, narrow waist, long front and rear hinged skirt panels like a ceremonial robe. Tall helmet with a single horizontal dark visor band and a smooth curved crest. Chest plate carries a large engraved bronze drum star with concentric rings and stylized flying birds. Hard-surface industrial design, clean panel lines, matte injection-molded plastic look, sharp focus, orthographic feel.

Negative EN: v-shaped forehead antenna, twin eyes, face mask with chin, wings, weapons, text, logo, watermark, cropped, extra limbs, human skin, background scenery

Edit EN: Add armor onto this grey robot skeleton without changing its pose, proportions, limb lengths or the camera. Cover each body segment with a separate thin armor shell, mostly jade white with antique gold trim, leaving the dark grey joints visible. Compact rounded shoulder armor each with one long slender ivory tusk sweeping upward, small fan-shaped knee guards, slender leg armor, long hinged skirt panels at the hips, tall helmet with a single dark visor band, an engraved bronze drum star with concentric rings on the chest. Keep the plain white background.

### c – Ngà (tối giản, dễ in)

Prompt EN: Concept art of an original humanoid robot model kit, full body, straight front view, standing upright in a neutral pose with arms slightly away from the body, plain white background, studio product lighting. Slim boxy mechanical skeleton in dark gunmetal grey largely exposed, with only a few minimal flat-faceted armor panels in antique gold and jade white clipped onto chest, shoulders, forearms, thighs, shins and feet. Minimal tusk theme: each shoulder panel ends in one bold forward-curving ivory tusk, simple angular knee caps, flat shin plates, short skirt plates at the hips. Low rounded helmet with a single horizontal dark visor band, no crest. Large flat surfaces and simple chamfered edges suited to 3D printing, no fine detail. Hard-surface industrial design, clean panel lines, matte plastic look, sharp focus, orthographic feel.

Negative EN: v-shaped forehead antenna, twin eyes, face mask with chin, wings, weapons, text, logo, watermark, cropped, extra limbs, human skin, background scenery, ornate engraving

Edit EN: Add a few minimal armor panels onto this grey robot skeleton without changing its pose, proportions, limb lengths or the camera. Flat-faceted panels in antique gold and jade white clipped onto chest, shoulders, forearms, thighs, shins and feet, leaving most of the dark grey skeleton and all joints visible. Each shoulder panel ends in one bold forward-curving ivory tusk, simple angular knee caps, short skirt plates at the hips, low rounded helmet with a single dark visor band. Keep the plain white background.

# Vòng 2: hướng a, cơ giới hoá hoàn toàn

Danny chọn hướng a (2026-12-18) và yêu cầu: không được lọt đầu voi thật hay bất kỳ tính chất sinh học nào; mọi thứ phải là linh kiện máy.

Cách viết prompt của vòng này:

- Prompt dương không có tên con vật hay bộ phận cơ thể (không "elephant", "tusk", "ivory", "ears", "trunk"). Motif voi chỉ còn là hình học: khối thang ở vai, tấm lá sách hình quạt, chốt côn có vòng kim loại.
- Các chữ sinh học nằm trong prompt âm. Prompt âm chỉ có tác dụng khi cfg > 1, nên chạy `qwen-edit` 40 bước, cfg 4, không dùng `--lightning`.
- Ảnh vào là `frames/VPI/images/frame_front.png`; ảnh ra `tusker_frame_a_s<seed>_v02.png`, seed 2001–2003.

### a2 – Chiến tượng, cơ giới hoá

Edit EN: Add hard-surface mechanical armor onto this grey robot skeleton without changing its pose, proportions, limb lengths or the camera. Every added part is a manufactured machine component: flat and faceted injection-molded plastic panels with straight panel lines, chamfered edges, recessed grooves, bolts and rectangular vents. Nothing is sculpted, nothing is organic, nothing has a face. Cover each body segment with its own separate thin armor shell in antique gold and cream off-white, leaving the dark grey joints visible. Shoulder armor on each side: a large angular trapezoid block built from flat plates, with one wide flat fan-shaped louvered panel bolted to its outer side like a radiator fin, and one short straight tapered conical cream spike with a gold metal collar mounted on its lower front corner pointing forward and slightly down. Knee guards: flat fan-shaped louvered plates. Wide boxy shin armor with vertical vent slots, broad flat rectangular feet. Four flat rectangular hinged skirt plates at the hips. Head: a smooth rounded dome helmet with one horizontal dark sensor slit and a low flat ridge on top. Chest plate: a flat disc engraved with concentric rings around a many-pointed star. Keep the plain white background.

Negative EN: elephant, animal, animal head, creature, trunk, ears, tusk, ivory, bone, horn, organic shapes, skin, wrinkles, eyes, mouth, face, statue, sculpture, carving, fur, muscles, biological, living thing, v-shaped forehead antenna, twin eyes, wings, weapons, text, logo, watermark, background scenery


# Vòng 3: hướng a, lấy lại nét voi bằng hình khối máy

Vòng 2 cơ giới hoá đạt nhưng mất nét voi và chốt côn bị vẽ thành bàn tay. Vòng 3 giữ nguyên bàn tay khung, đặt trụ côn ba đốt ở giáp vai, chân dạng trụ, đế tròn. Cùng prompt âm với vòng 2. Seed 3001, 3002.

### a3 – Chiến tượng, cơ giới hoá, nhấn giáp vai

Edit EN: Add hard-surface mechanical armor onto this grey robot skeleton without changing its pose, proportions, limb lengths or the camera. Every added part is a manufactured machine component: flat and faceted injection-molded plastic panels with straight panel lines, chamfered edges, recessed grooves, bolts and rectangular vents. Nothing is sculpted, nothing is organic, nothing has a face. Cover each body segment with its own separate thin armor shell in antique gold and cream off-white, leaving the dark grey joints visible. Keep the robot's original grey hands exactly as they are, uncovered, with nothing attached to the hands or wrists; the forearms get only one flat rectangular cream plate each. Shoulder armor on each side is the largest and most prominent part of the design: a big angular gold block built from flat plates sitting on top of the shoulder, with a large flat fan-shaped louvered panel standing out sideways from its outer face like a radiator fin, and one long cream pylon mounted under its front edge, built from three stacked tapered cylindrical segments joined by gold metal collar rings, curving gently forward and upward to a blunt tip in front of the chest. Knee guards: flat fan-shaped louvered plates. Lower legs: wide straight cylindrical pillar armor with vertical vent slots, ending in broad round flat feet with a row of four small rectangular blocks along the front edge. Four flat rectangular hinged skirt plates at the hips. Head: a smooth rounded dome helmet with one horizontal dark sensor slit and a strip of five overlapping rectangular plates running down its centre line. Chest plate: a flat disc engraved with concentric rings around a many-pointed star. Keep the plain white background.


Sửa thêm trên ảnh seed 3001 (`_e01`): chỉ thêm hai trụ côn ba đốt dưới khối vai.

Edit EN (e01): Keep this robot exactly as it is: same pose, same armor, same colors, same camera, same white background. Add only two new machine parts, one on each side: a long cream-colored tapered pylon bolted under the front edge of each large gold shoulder block. Each pylon is made of three stacked tapered cylindrical segments joined by gold metal collar rings, starts at the shoulder block, curves gently forward and slightly upward, and ends in a blunt tip in front of the upper chest. The two pylons are mirror images of each other and are clearly visible in front of the shoulders. Change nothing else.


# Vòng 7–8: prompt thả lỏng

Danny (2026-12-18): concept vòng 6 không nổi trội; bớt ép prompt, hướng tới robot thật hiện đại, cơ khí, mạnh mẽ, linh hoạt, vũ trụ. Prompt vòng 7 ở `round7.json`. Danny chọn `vipla_space_s7002_v07.png`, yêu cầu vỏ giáp láng như `vipla_agile_s7002_v07.png` và thêm vũ khí hai ngà ở cổ tay.

Edit EN (vòng 8, seed 8001, 8002, trên ảnh space 7002): Keep this robot, its pose, proportions, white, gold and carbon colors, lighting and background. Make the armor shells smooth, seamless and glossy like polished aerospace composite, with fewer panel lines and clean flowing surfaces. Add one weapon on each forearm: a long, sleek, gently curved tusk-shaped blade of white ceramic with a gold mount, fixed along the outside of the wrist and extending forward past the hand. Both hands stay empty.

Negative EN: gundam, anime mecha, v-shaped head antenna, human face, skin, animal, real ivory, bone, sword held in hand, text, logo, watermark, blurry, extra arms

Edit EN (seed 8003, trên ảnh e8001): Keep this robot exactly: same pose, same glossy white armor, same gold accents, same lighting and background. Remove the long blade along the arm. Instead, mount one short, thick, curved tusk-shaped white ceramic blade on the outside of each wrist, held by a gold clamp ring around the forearm; each blade is about as long as the forearm, curves outward and forward, and ends in a point beside the hand. Both wrists have one, mirrored. Hands stay empty.
