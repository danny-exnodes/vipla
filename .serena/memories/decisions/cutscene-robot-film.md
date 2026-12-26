# Phim ngắn robot "bảo vệ thành phố" (Danny, 2026-12-24)

**Danny hỏi:** "với em đủ khả năng dựng 1 đoạn cutscene với mẫu 3D robot đang có không? dài tầm 2 phút, cảnh robot được triệu hồi, lắp ghép rồi chiến đấu với đạo quân quái thú để bảo vệ thành phố".

**ĐÃ HUỶ (Danny, 25/12/2026, khoảng 11:00):** "video ko đạt, thôi bỏ đi em, vui lòng clean up toàn bộ những source liên quan đến video cutscene cảnh robot đánh với quái vật nhé". Danny chưa nói cụ thể chỗ nào không đạt. **Đừng làm tiếp phim này nếu Danny không yêu cầu lại.**
- **Đã xoá hẳn** (Danny cho phép, 25/12/2026): `env/cache/cutscene/` (12,9 GB), `docs/vipla/tools/cutscene/`, `docs/vipla/library/demo/cutscene-thu/`, kịch bản trong `docs/superpowers/specs/`, thư mục tạm `film2` (4,4 GB). Gồm cả clip múa võ và clip lắp ghép.
- Mọi đường dẫn tới các thư mục ấy ở phần dưới **không còn dùng được**. Đã gỡ khỏi GitHub ở commit `e2d8e72` (25/12/2026, Danny đồng ý); lịch sử git còn bản cũ ở commit `6dd3586` (16 tệp công cụ, chưa có phần H3). Mã chạy H3 và nâng 2K chưa từng commit nên đã mất; cần lại thì viết mới theo bài học dưới đây.
- Giữ lại: nhạc phim đã duyệt, thư viện tiếng động và hiệu ứng, bài học dưới đây (dùng cho video khác).

**Lịch sử, trước đó (24/12/2026, 21:20):** Danny chê bản Blender "như game con nít", rồi chê cả clip H3 đầu ("nhìn vẫn như đồ chơi"). Hướng hiện tại, đã thử được: **Blender dựng khối tạm đúng góc máy → Qwen vẽ lại trọn khung đầu thành ảnh phim → H3 diễn từ một khung đầu ấy → nâng 2K.** Danny xem clip phố 2 (H3, 2K) và nói: **"mức này tạm ổn, mặc dù người trên phố mặc đồ giống y nhau và biểu cảm mặt không thấy được"**; **chốt 24 hình/giây** (không dùng bản 60). Việc phải sửa theo lời ấy: người trên phố mỗi người một kiểu quần áo, tuổi, dáng; vài người gần máy thấy rõ mặt và nét sợ. **Cả phim 2 phút vẫn CHƯA được duyệt.** Cảnh lắp ghép: đan video 3D thật của mình với video H3 (ý Danny), chưa làm lại.
- Đã chạy trên máy (864×480, có video tham chiếu: 656 s; mặt nạ chỉ là hướng dẫn mạnh, không giữ nguyên từng điểm ảnh): H3 ref2va + node `MiniMaxH3ReferenceToVideo` nhận 9 ảnh và 3 video tham chiếu (24 hình/giây); `MiniMaxH3AddGuide` neo được cả đoạn 22 khung (nối tiếp từ cảnh Blender); `MiniMaxH3FunControlNetApply` nhận video độ sâu/nét và **mặt nạ** (vùng 1 vẽ lại, còn lại giữ). Mô hình đều có sẵn, kể cả `minimax_h3_fun_controlnet_union_pruned_int8_convrot` (bản 1; bản 2.0 tốt hơn nặng 4,53 GB, chưa tải). `comfy.py` của film-lab chưa có đầu vào video tham chiếu.
- Người khác đã thử khối tạm Blender → H3 (ai-muninn.com, phần 9): giữ vị trí, thứ tự che khuất, nhận dạng; lệch khoảng cách chính xác; mặt nhoè ở cảnh toàn thân, cảnh trung thì hết. Prompt phải nói chỉ lấy máy quay và dàn cảnh từ video, không lấy chất liệu xám.
- Thời gian đo ở đây: 5,17 s ở 1344×768, 20 bước, một khung đầu = 972–981 s (~16 phút).
- **Giấy phép trọng số H3:** phải ghi rõ nội dung do AI tạo; trừ vùng EU, Anh, Hàn, Mỹ và cấm cả việc trình chiếu kết quả ở đó. Đăng công khai (người ở đó xem được) là điểm phải làm rõ trước khi đăng: xin phép MiniMax hoặc dùng API.
- Kịch bản: `docs/superpowers/specs/2026-12-24-cutscene-bao-ve-thanh-pho.md`. Mã và lệnh chạy: `docs/vipla/tools/cutscene/README.md`.
- Đoạn thử: `docs/vipla/library/demo/cutscene-thu/vipla-phim-thu_nhat-chem.mp4` (cận mặt → bầy quái thú → nhát chém, khớp giây 96–102 của nhạc).

## Vì sao clip H3 đầu tiên vẫn "như đồ chơi" (Danny chê, 24/12/2026 tối)
Danny gợi ý H3 nhận khung đầu và cuối, Qwen vẽ khung từ previs; sau đó gửi thêm repo hướng dẫn `github.com/tuyenhm68/HMT-Official` (thư mục `002-minimax-h3-guide`), bản tóm tắt tiếng Việt từ hướng dẫn chính thức của MiniMax.
- **Đo được:** H3 chép gần nguyên khung neo (SSIM 0,71–0,77). Khung neo có robot Blender dán lại, giáp phẳng, sạch → clip cũng vậy. Máy quay cao ~5 m, cách ~47 m, thấy trọn cả hai con = góc chụp mô hình trên bàn. Cú chém 0,25 giây, cú ngã 0,5 giây = tốc độ của người, nhanh ~4 lần so với robot 28 m. Xe do Qwen vẽ sai cỡ.
- **Nguồn nói:** 864×480 chỉ là cỡ nháp, cỡ gốc 1344×768. Hệ H3 đầy đủ có 3 khâu: Context-IR (viết lại lời, MiniMax gọi là "critical"), H3-Base, Regenerate-2K; bản mở chỉ có H3-Base, nên clip 2K trên mạng không phải chuẩn so cho bản chạy tại máy. Vì vậy phải tự viết lời đủ dày thay Context-IR.
- **Luật viết lời H3:** khung đầu (I2V) 3 trường, dòng đầu nguyên văn, thân bài nhắc `<Picture 1>` và tả lại thứ cần giữ, rồi diễn biến theo thời gian, ~400–450 từ (mẫu chính thức). Máy quay = kiểu + biên độ + tốc độ ("pushes in with small amplitude at slow speed", "shakes slightly"). Tham chiếu (ref2va) 6 khối, `detailed_description` 350–500 từ; ảnh concept khai thành `<Subject N>` chỉ lấy nhận dạng; video previs khai "chỉ lấy máy quay và nhịp" (`weak_reference`). Không viết "smooth", "clean"; không liệt kê thứ cấm.
- **Cảnh khổng lồ:** máy đặt ở chỗ người thật đứng được, có người/xe đúng cỡ, vật che tiền cảnh, nét sâu (không xoá phông), robot chuyển động chậm còn người chạy tốc độ thường, mỗi clip một động tác.
- **Đã thử A/B (24/12/2026):** một khung đầu vẽ từ ảnh concept bằng Qwen, H3 tự diễn, 1344×768, 20 bước, cùng hạt 7. Lời ngắn (`h3/pho-day-dien.txt`, 245 từ): người chạy sai hướng, xe biến thành xe cảnh sát, mây giả. Lời theo hướng dẫn (`-2.txt`, 476 từ): đủ diễn biến, đúng hướng, xe giữ nguyên. Lỗi có sẵn trong khung đầu (vệt mực trên giáp) thì clip giữ nguyên → soát khung đầu trước.
- **2K tại máy (Danny nhắc: đã từng làm bằng ComfyUI):** `h3/nang2k.py` theo quy trình W13 của Danny, FlashVSR v1.1 ×2 → 2048×1152, tuỳ chọn RIFE 60 hình/giây. Đo: H3 981 s + 2K cả hai bản 329 s cho một clip 5,17 s. Nét hơn rõ khi so cạnh nhau; không sửa được lỗi của clip gốc.
- Clip gần cảnh mình nhất trên mạng làm bằng H3 Max (dịch vụ trả phí), không phải chuẩn so cho bản chạy tại máy.

## Vẽ khung đầu bằng Qwen: bài học (24/12/2026, 21:20)
- **Chỉ đưa ảnh concept rồi tả dáng bằng lời thì hỏng:** ba khung chém thử (`khung-a/b/c.txt`, 24 bước, ~175 s mỗi khung) ra robot khoanh tay, cổ quái mọc từ thân robot, quái thành rồng cổ dài, robot chỉ to bằng người. Hình đẹp nhưng sai việc.
- **Đưa khối tạm Blender đúng góc máy làm ảnh chính** (`phim.py … D … --h3=previs --i=<khung> --may=x,y,z,nhìn x,y,z,ống`, ~8 s), concept và quái là ảnh tham chiếu: dáng robot, kiếm, quái và chỗ đứng giữ đúng, phố thành phố thật. Lời: `h3/khung-chem.txt`.
- Khối tạm không có xe và người thì Qwen tự vẽ, **sai cỡ khoảng năm lần** → robot 28 m trông như 6 m. Đã thêm xe, người, cột điện, dây điện đúng cỡ thật vào khối tạm (`phim.py`, nhánh `previs`, cảnh D; 1 đơn vị = 6 m). Bản nhanh 8 bước vẫn bỏ qua khối ấy, vẽ người to; bản 24 bước cfg 4 chưa kết luận.
- Bản nhanh 8 bước (lightning) hay tự thêm mắt đèn sáng, kiếm phát sáng, vệt máu lên robot; không có lời cấm (negative) để chặn. Dùng để dò bố cục, không dùng làm khung cuối.
- Góc máy cảnh chém đang dùng: ngang tầm mắt người `-5.4,-1.2,0.27,0.5,1.3,2.5,20`, thấy trọn robot và quái. Hai góc gần hơn bị che mặt hoặc cắt mất đầu.
- Sửa một khung sẵn có (`khung-pho.txt`) thì ăn: hết vệt mực trên giáp, robot giữ nguyên dáng; nhưng tự thêm núi xanh sau lưng và người vẫn chạy lẫn hai hướng.

## Bài học khi dựng cả phim (đêm 24 rạng 25/12/2026)
- **Soát bằng mắt lạ trước khi coi là xong.** Ba người soát độc lập xem bảng ảnh đánh số khung tìm ra những lỗi người dựng đã quen mắt: đầu robot ráp hai lần, cú quỳ không ai nhận ra là quỳ, quái biến mất 54 giây liền, nhát kiếm cuối không ăn nhập với cảnh sừng rơi.
- **Khung hỏng đơn lẻ:** Cycles giữ dữ liệu giữa các khung nên đôi khi một mảng giáp đen đúng một khung. Tìm bằng `khung_loi.py`, chữa bằng cách dựng lại riêng khung ấy với `VIPLA_KHONG_GIU=1`. Mảnh tối đang bay qua cũng bị báo: phải xem ảnh trước khi dựng lại.
- **Mối nguy phải còn trên màn hình trong lúc ráp robot:** chen vài nhịp đàn quái (24–36 khung) giữa các cảnh lắp và cảnh võ.
- **Kiếm và sừng phải nằm chung một khung hình** ở đúng lúc chạm thì nhát chém mới tin được: phông là clip H3 quái đổ, robot Blender đứng trước, canh khung sừng rời trùng khung lưỡi kiếm đi qua (`lap/catsung.json`).
- **Quỳ, đứng dậy:** phải giải khớp thật (`quy.py`), hạ người vài xăng-ti-mét thì không ai thấy; cần mặt đường ướt (`san`) và nước bắn để thấy sức nặng.
- **Mưa treo:** giọt tròn khúc xạ. Vệt mưa đứng yên vẫn trông như đang rơi.
- **Đòn đánh phải đứng ngay trước hậu quả của nó.** Hai cú sừng nằm trước lúc chúa quái xuất hiện thì cú quỵ ngã thành vô cớ; chuyển ra sau là hiểu, không phải dựng thêm.
- **Cảnh nhìn từ sau lưng robot nên có đàn quái làm phông** (`lap/lung.json`, phông `bay.mp4`): vừa giữ mối nguy, vừa nói robot đang nhìn gì.
- **Cảnh cận nối nhau phải cùng bên tay:** `dunglen` lật trái phải (`lat`) để khớp `quygoi` và `layda`.
- **Một món đồ chỉ rơi một lần:** sừng rơi trong `catsung` thì cắt sớm, để clip rộng cho thấy cú rơi.
- **Vật lạ trong clip H3** (đốm đen bay) xoá được bằng cách vẽ đè theo vùng trước khi dùng làm phông, không cần chạy lại H3.

## Danny đã quyết
- **24 hình/giây** cho phim (24/12/2026, sau khi so hai bản 2K 24 và 60). Người trên phố phải khác nhau về quần áo và thấy được biểu cảm.
- "nên có vài cảnh cận để thêm chất điện ảnh": **được dùng vài cảnh cận** trong phim này (ngoại lệ của `mem:decisions/video-and-machine-rules`). Cảnh toàn thân vẫn phải thấy đủ robot, chữ không đè robot.
- Nhạc: **bản 4 đã duyệt**, xem `mem:decisions/postfx-sound-and-vfx`.

- **Miệng robot (`h_visor`) là miếng giáp che màu kính đen, không phát sáng.** Bản thử đầu tự thêm ánh sáng ở miệng, Danny bảo sai. Mã: `kinh_den()` trong `canh.py`, kiểu thật cũng gọi hàm này.
- "trong demo cảnh thành phố chưa thật, màu sắc, ánh sáng và chất liệu nhìn vẫn còn rất nhựa" → dùng **kiểu thật** (`phim.py … --that`, `that.py`, `hau_ky.py`).

## Vì sao trông như nhựa và cách chữa
- Sơn đều màu, đều bóng → cạnh mòn, bụi khe, vệt nước, xước, độ bóng đổi theo chỗ (độ lồi lõm tính sẵn cho từng đỉnh, `do_cong()`).
- Đèn phụ nhỏ, đậm màu cam xanh → đèn to, nhạt màu, để phản chiếu đúng vật lý; `tach_den()` cho đèn phụ chỉ rọi robot và quái, nếu không thì mặt đường trắng loá.
- Nhà là hộp chấm sáng → mặt tiền từ ảnh Qwen-Image sinh tại máy (`nha.sh`), chỉ phát sáng ở chỗ ảnh thật sự có đèn; tỉ lệ 1 đơn vị = 6 m, robot cao cỡ 28 m.
- Sương thể tích đều → sương theo độ sâu ở hậu kỳ, lấy chính ánh lửa và cửa sổ nhoè ra làm màu sương.
- Bỏ khói sương thể tích thì **Cycles + OptiX chạy được**; đây là lý do lần trước tưởng Cycles quá chậm.

## Đã chứng minh bằng thử nghiệm
- Mẫu robot (`docs/R&D/upper-body/whole/out`) dùng thẳng được: 519 khối, 61 khâu, vật liệu trong `tools/lower-body/bl_scene.py`; giảm 8,0 → 2,1 triệu tam giác vẫn đẹp ở Full HD, kể cả cận mặt.
- Chuyển động: `motion.py` giải khung chính thành 180 tư thế; bàn chân trượt ≤ 0,1 mm, không khớp nào vượt giới hạn.
- Lửa: mô phỏng Mantaflow rồi chiếu thành chuỗi ảnh (`fire_sim.py`, 65 s); render lửa thể tích trực tiếp chỉ thấy khói.
- Quái thú, thành phố, khói dựng hoàn toàn bằng mã, không tải mẫu ngoài.
- Thời gian: kiểu cũ (EEVEE) 180 khung ~1,5 phút; **kiểu thật (Cycles, 40 mẫu, hai tiến trình) 180 khung ~10 phút**, cộng ~1 phút hậu kỳ. Cả phim 3 800 khung ước tính 3,5–4 giờ máy. Tắt `use_light_tree` nhanh gấp đôi mà hình không khác.

## Bẫy đã gặp
- Da quái phải dùng toạ độ `Generated` (lúc chưa cử động); dùng `Object` thì vảy trôi trên da khi quái chạy.
- Ảnh Qwen làm mặt tiền: hay ra góc phối cảnh, phải xem bằng mắt; ảnh mặt đường không dùng được nên đường nhựa làm bằng nhiễu. `comfy.py` không cho ghi ra ổ C.
- Nút `VectorTransform` của Blender 5.3 có cổng ẩn ở vị trí 0: nối bằng tên `inputs["Vector"]`.
- Khung PNG cả phim ~11 GB: render từng cảnh, nén ngay, xoá khung.
- Đèn vuông lộ hình trên mây và mặt đường ướt: dùng đèn tròn, `volume_factor` 0.
- Chuỗi ảnh lửa lệch bằng `frame_start`, không dùng `frame_offset` (vượt số ảnh ra ô hồng). Vệt sáng dùng `BLENDED`, không `DITHERED`.
- Tia lửa đặt trước mũi kiếm; đặt giữa lưỡi thì che mặt robot. Nhãn chữ để góc trên phải.
- Ngón tay là một khối, tay không giơ quá 90°, đùi nhấc 45°: dựng đòn đánh bằng kiếm cẳng tay.

## Còn thiếu
- Quái thú chưa có tiếng gầm (thư viện chưa có mẫu).
- Trước khi dựng cả phim: Danny duyệt → viết kế hoạch → bàn với builder.
