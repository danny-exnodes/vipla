# Hậu kỳ video: nhạc, tiếng động, hiệu ứng hình (2026-12-24)

Danny giao content-creator tự nghiên cứu và làm riêng phần này. Thư viện mẫu đã chốt: `docs/vipla/library/README.md`. Công cụ: `docs/vipla/tools/postfx/`. **Tai Danny là người chấm cuối cùng: agent không nghe được, chỉ đo.**

## Mô hình âm thanh chạy tại máy (giấy phép đọc từ Hugging Face ngày 24/12)

| Mô hình | Cỡ | Giấy phép | Kết luận |
|---|---|---|---|
| ACE-Step 1.5 turbo | 6,3 GB | MIT | **đang dùng cho nhạc**; 42 s nhạc sinh trong ~6 s GPU |
| Stable Audio 3 small-sfx | 3,5 GB | Stability Community (miễn phí khi doanh thu < 1 triệu USD/năm) | **đang dùng cho tiếng động**; 120 mẫu trong khoảng 1–2 phút |
| CLAP larger_clap_general | 0,8 GB | Apache-2.0 | chấm độ khớp lời mô tả |
| MiniMax Music 3 (int8) | 11,9 GB | MiniMax-Music3 Community License: thương mại được (xin phép riêng khi doanh thu > 20 triệu USD/năm); **video công khai phải ghi rõ nhạc do AI tạo** | **đang dùng cho nhạc phim** từ 24/12: giữ đúng giọng Rê thứ 17/17 bản, không tự hát, nhịp đều; yếu ở dải trầm nên phải phối thêm bè trầm |
| ACE-Step 1.5 XL SFT | 12,8 GB | MIT | đã cài 25/12/2026, xem mục riêng bên dưới |
| Stable Audio 3 medium; MOSS-SoundEffect | 9–17 GB | Stability; Apache-2.0 | chưa thử: thiếu ổ đĩa |
| YuE2, MMAudio | | CC BY-NC | **không dùng**: cấm thương mại |

Tải bằng `get_models.py` (kiểm sha256, tự dừng nếu ổ D còn dưới 6 GB). Chạy thẳng bằng thư viện của ComfyUI, không cần mở máy chủ: `source docs/vipla/tools/postfx/env.sh` rồi `"$PFX_PY" …`.

## Cách làm nhạc khớp hình
1. Tìm lưới nhịp từ mốc hình trước, không sửa hình: logo dùng 138,46 BPM (1 phách = 13 khung), cú khớp và chữ A đều rơi đầu ô nhịp.
2. Sinh nhiều bản dài 28–42 s (đã sinh 48 bản khác nhau), `listen.py` xếp hạng theo đoạn "nén rồi nổ", `spec.py` vẽ phổ để so bằng mắt.
3. Co giãn về đúng nhịp, đặt điểm nổ trúng khung, thêm trống, trầm, kèn bằng mã (`mixkit.py`).
4. Hạ phần trước 4–5 dB và **lặng nửa phách ngay trước cú nổ**; thiếu bước này thì cú nổ chỉ to hơn đoạn dâng ~3 dB, nghe phẳng.
5. Chốt −14 LUFS, đỉnh thật ≤ −1 dBFS.

## Gu của Danny và cách làm tiếng trầm (24/12, nghe demo lần một)
- Danny chọn **bản B (hùng tráng)**, khen hiệu ứng hình và âm thanh, nhưng chê **thiếu Bass trầm, nhiều Treble, chưa ngầu**; muốn có một đoạn nhạc OST phối hẳn hoi.
- Nguyên nhân đo được: tiếng trầm cũ nằm dưới 45 Hz nên loa điện thoại, laptop không phát được; đoạn ráp giáp gần như trống ở 45–90 Hz; sub Rê 36,7 Hz chỏi với trống 40–42 Hz có sẵn trong bản sinh.
- Cách chữa: bè trầm riêng đi theo nốt gốc của hoà âm (`mixkit.growl`), dồn năng lượng vào 45–180 Hz và có hài âm chẵn; cắt phần dưới của bản sinh; tiếng động hạ giọng kim loại 4 nửa cung, bớt tia lửa, nhiễu hình 5–7 dB (`logo_mix.py`).
- Mốc cân bằng đang dùng cho bản trộn (dB so với tổng): 45–90 Hz khoảng −3, 90–180 Hz khoảng −5 đến −8, 2–6 kHz dưới −19.

## Phối nhạc phim (OST)
`ost_listen.py` xếp hạng bản dài → `ost_map.py` tìm ô nhịp và nốt gốc → `ost_build.py` xếp lại ô nhịp theo bản phối JSON, thêm trầm, trống lớn, lặng trước cú nổ, cú kết, xuất cả từng thành phần. Bản sinh trôi nhịp tới 180 ms mỗi phút nên phải kéo nhịp theo từng 4 ô.
Mẹo MiniMax: lời mô tả đủ ba phần Global Metadata / Vocal Details / Arrangement; câu nhịp ghi `bpm is …`; mỗi đoạn một thẻ [Instrumental]; sinh 4 bản một lượt (`viet_bai` trong `audio_gen.py`) nhanh gấp ~3 lần sinh lẻ.

**Kết quả 24/12 (chờ Danny nghe):** `library/music/ost/vipla-ost_co-may-thuc-giac.wav` (84,7 s, Rê thứ, 138,46 BPM; mở – dồn – chủ đề – cao trào – nghỉ – cao trào cuối – kết), bốn bè rời ở `ost/thanh-phan/`, 6 bản sinh gốc ở `ost/nguon/`. Cảnh logo có thêm bản **B2** (bản B thêm trầm) và **C** (cắt từ OST). Phối lại: sửa `tools/postfx/requests/phoi-ost.json` hoặc `phoi-logo-c.json`, chạy `ost_build.py` với `library/music/ost/nguon`, rồi `ost_library.py thanh-pham`, `library_index.py`.

Bài học khi phối:
- **Trầm và trống cùng dải dưới 120 Hz lệch pha thì triệt tiêu nhau đúng lúc gõ** (đo được hụt tới ~10 dB trong 30 ms đầu cú kết). Chữa: dưới 120 Hz cho trầm né trống 14 dB, tấn công 1 ms, nhả 70 ms.
- Cú kết đứng sau câu dồn trống thì không bật; hút hơi 0,11 s ngay trước cú kết (khoá `hut`) làm cú kết nổi hơn đoạn trước ~20 dB.
- Bè thêm vào phải kiểm chỏi nốt với bản sinh (`choi` trong `ost_build.py`): nốt gốc máy đoán có thể sai.
- Nhạc cụ trong bản sinh kiểm bằng CLAP: `theme_s21` đoạn chủ đề nghe giống synth hơn dàn nhạc nên chỉ lấy đoạn dâng và cú kết; thân bài lấy `forge_s13`, cao trào lấy `theme_s24`.

## Nhạc phim bài hai: một mạch, hùng vĩ (24/12)
Danny nghe OST đầu: "tạm ổn, nhưng những đoạn chuyển chưa mượt, nghe như tắt nhạc mở bài khác. cần 1 cái chất gì đó hùng vĩ hơn"; bảo tham khảo Iron Man, Avengers, Final Fantasy, Gundam. **Chờ Danny nghe bài mới** `library/music/ost/vipla-ost_nguoi-gac-thanh-pho.wav` (127 s, 120 BPM, Rê thứ, chủ đề cuối nâng lên Mi). Mã: `tools/postfx/ost_saga.py`, dựng lại ~45 s từ `library/music/ost/nguon`.
- **Nguyên nhân nghe đứt:** ghép các bản sinh khác nhau sát mép, lặng nửa phách, hoà âm đứng yên một nốt Rê.
- **Cách chữa, dùng cho mọi bài sau:** một mạch dây và hợp xướng tự soạn chạy từ đầu tới cuối; bản AI chỉ là chất liệu, gối nhau 1–4 ô nhịp; hợp âm đi rộng (i–iv–III–VII, i–VI–iv–VII); câu dồn trống bắc qua mọi chỗ chuyển; đoạn "nguy" mỏng đi nhưng không tắt; một chủ đề trở lại cao hơn một giọng ở cuối. Không dùng khoảng lặng trước cú nổ cho nhạc dài (cách đó chỉ hợp cảnh logo ngắn).
- **MiniMax không viết nổi 2 phút liền:** ép tối thiểu 116 s (`it_nhat`) thì 4/4 bản gần như im từ giây 50–92. Bản dài phải tự soạn khung rồi đặt bản sinh vào. Giải mã > 80 s phải chia ô 30 s (đã làm trong `audio_gen.py`), nếu không RAM lên 38 GB.
- Đo bằng `ost_flow.py`: chỗ hụt tiếng lớn nhất 4 dB (bài cũ 9 dB); CLAP "hùng tráng" 0,28 (cũ 0,19), "hợp xướng" 0,24 (cũ 0,10), "điện tử" 0,22 (cũ 0,13, tức bè tổng hợp vẫn hơi lộ chất máy: tăng lớp `nhac` thì giảm).
- Tham khảo kỹ thuật (không chép giai điệu): "Portals" của Silvestri là một mạch xây dần (https://motionpictures.org/?p=35921); Avengers Sol thứ sang Mi thứ (https://www.hooktheory.com/theorytab/view/alan-silvestri/the-avengers); Iron Man lấy nhịp máy làm chủ đề (https://en.wikipedia.org/wiki/Iron_Man_(soundtrack)); Final Fantasy ghép hợp xướng với dàn nhạc (https://finalfantasy.fandom.com/wiki/Liberi_Fatali); trận đánh ồn thì chừa chỗ, không chồng thêm tiếng (https://designingsound.org/2007/07/10/interview-with-chris-boyes/).

### ĐÃ CHỐT: nhạc phim "Người gác thành phố" là bản 4 (Danny duyệt tối 24/12/2026: "duyệt bản ost 4 này nha")
Tệp chính thức: `docs/vipla/library/music/ost/vipla-ost_nguoi-gac-thanh-pho.wav` (127 s, 120 BPM) cùng `_moc.json`. Dựng lại: `ost_saga.py` không thêm cờ. Muốn đổi bài này phải hỏi Danny. Công thức trống của bản 4 là chuẩn cho nhạc cao trào về sau. Đăng công khai thì ghi nhạc có phần do AI tạo.

### Bản 2, 3, 4 của bài hai: trống cao trào (24/12, tối)
- Bản 1: "nhạc mới đỉnh, đúng ý anh", xin thêm bass và "thùng thùng". Bản 2: "làm lại khá hay" nhưng trống hơi chát, như một trống đơn. **Bản 3 bị chê**: "tệ hơn hẳn bản 2, tiếng trống bị đứt quãng, âm lượng nhỏ không nghe ra được. bản 2 đúng ý rồi, chỉ cần chỉnh cho âm trống đoạn cao trào vang và dày hơn", gợi ý thêm lớp âm và nhạc cụ. Bản 4 chồng thêm lên bản 2 và được duyệt ngay lần nghe đầu.
- **Vì sao bản 3 hỏng:** bịt tiếng ngân (`bit()`) và cho các bè lùi 7–8 dB trước mỗi cú làm trống nghe ngắt; năng lượng dồn xuống 20–90 Hz nên loa nhỏ không phát ra. Số đo lúc đó (cú nhấn nổi, dải trầm) vẫn đẹp mà tai thì chê: **đừng tin một con số "độ nổi", phải đo cả trống so với nhạc ở loa nhỏ và độ hở giữa hai cú** (`ost_dan.py`).
- **Luật rút ra:** không bao giờ bịt tiếng ngân của trống; thân trống phải có 90–500 Hz; sửa thì chồng thêm lên bản Danny đã ưng, không viết lại.
- **Bản 4 = bản 2 nguyên vẹn + bè `hoa`** (`lop_hoa` trong `ost_saga.py`; chạy `--ban2` thì ra đúng bản 2, đã kiểm trùng khít): bốn trống lệch nhau 8–22 ms hai bên, tốp trống da, timpani theo hợp âm, tuba – trombone – kèn cor thấp, cello – contrebasse, giọng nam hô, trống nhỏ chạy nối; nén song song; vang phòng 0,9 s cộng sảnh 4,4 s.
- Đo ở đoạn chiến đấu, bản 2 → 3 → 4: trống so với các bè khác 1,2 → 2,9 → **4,7** LU; ở loa điện thoại −3,1 → −4,9 → **0,2** LU; hở giữa hai cú −13,1 → −6,8 → −10,3 dB; cú nhấn nổi ở loa lớn 5,0 → 4,7 → 4,3 dB, ở điện thoại 3,4 → 2,8 → 3,4 dB.
- Nguồn tham khảo phối khí: chồng nhiều cỡ trống, không cho hai trống gõ trùng khít (https://www.musicradar.com/how-to/how-to-program-a-pounding-cinematic-drum-part); chia trống to, vừa, nhỏ theo dải tần (https://www.ujam.com/tutorials/epic-drums-for-video-game-and-film-soundtracks/); nén song song (https://blog.landr.com/mixing-drums); gấp đôi nhịp bằng timpani và dây trầm như "Mars" của Holst (https://www.soundonsound.com/techniques/sampled-orchestra-part7).
- MiniMax sinh riêng tiếng trống không dùng được (4 bản: sai nhịp, 90–150 BPM thay vì 120, năng lượng dồn vào 500 Hz–2 kHz): trống tự tổng hợp.
- Nhạc cảnh logo: Danny chọn bản C (`vipla-logo-sting_v2.mp4`). **Từ 25/12/2026 video logo không còn trong máy** (Danny cho xoá): cả v1 và bản C (tên `logo-cutscene_demo_c-ost.mp4`) lưu ở thư mục `VIPLA` trên Drive.

## Suno (Danny muốn thử, 25/12/2026; chưa tạo bài nào)
- "Người gác thành phố" bản 4 vẫn là nhạc chính thức cho tới khi Danny nghe và chọn bài khác.
- Đọc trên suno.com ngày 25/12/2026: gói miễn phí chỉ có v6-mini, không tải về, không dùng thương mại. Pro 10 USD/tháng có v6.1, 2.500 credit, 20 lượt tải/tháng, được dùng thương mại; gói tự gia hạn. Chỉ bài **tải về qua kênh của Suno theo lượt tải của gói** mới được dùng thương mại; quyền đó giữ nguyên sau khi huỷ gói. Remix do người khác làm từ bài của mình thì không ai được dùng thương mại: tắt quyền remix.
- Điều khoản cấm robot, scraping, ghi âm lại bài đang phát: **không điều khiển trang suno.com bằng script**. Kênh chính thức cho agent là máy chủ MCP của Suno (https://help.suno.com/en/articles/14551425), Danny tự đăng nhập. Chưa rõ kênh này có tải tệp được không.
- Tệp tải lên cho Suno quyền dùng rất rộng: không tải OST lên khi Danny chưa đồng ý.
- Khách "enterprise" phải liên hệ bộ phận bán hàng; điều khoản không định nghĩa rõ.
- Lời mô tả: `tools/postfx/requests/suno-ost.json`, ba hướng A (sát OST 4), B (hybrid có câu nhạc dễ nhớ), C (trống hội, cồng chiêng, đàn bầu).

## ACE-Step 1.5 XL (Danny giao tìm hiểu, cài và học, 25/12/2026)
- **Kết quả 25/12/2026:** Danny chốt "ost ko đổi nhé" cho tập 3: giữ OST bản 4, không dùng bản nào trong ba bản thử. Danny không nói lý do, đừng suy ra ACE-Step kém.
- **Đã cài:** bản XL SFT bf16 + bộ lập dàn ý 0.6B + mã hoá lời 0.6B + VAE = 12,83 GB trong `env/models/audio` (`get_models.py ace-xl`, đã khớp sha256). Mã MIT, thẻ mô hình ghi được dùng nhạc cho thương mại; README của hãng đề nghị ghi rõ có AI. Chạy: máy `"engine": "ace-xl"` trong `audio_gen.py`, qua `gpu_run.py`; dùng khoảng 15,5/16,3 GB VRAM nên không chạy chung việc GPU khác. Bài 127 giây mất khoảng 38 giây (25 bước).
- **Kết luận: không hơn MiniMax về mọi mặt.** ACE hơn ở nhịp (29/30 bản dài giữ 120 BPM, MiniMax 0/12), độ dài đúng, tốc độ (MiniMax khoảng 197 giây mỗi bài kể cả khâu viết) và **chơi lại được nhạc của mình**. MiniMax hơn ở giọng Rê thứ (bậc ba thứ trội 10/12, ACE 5/30), hợp xướng, độ lên xuống (LRA 16,8 so với 2,9). So sánh chưa cân: MiniMax chạy bản int8 với một lời mô tả có ghi chuỗi hợp âm, 8/12 bản bị ép dài; ACE chạy bf16 và được thử nhiều cấu hình.
- **Cách dùng đúng:** tự soạn giai điệu, hợp âm, trống; đưa bè không trống làm `ref`, `denoise` 0,5 (sát) tới 0,75 (đổi nhiều nhất mà còn giữ hoà âm, từ 0,82 là vỡ), `chat_am` false, 30 bước; rồi chồng trống đã duyệt. Viết mới từ lời thì phẳng, không theo mốc đoạn, chỉ khoảng 1/4 đúng Rê thứ.
- Đừng dùng: temperature 0,6; chữ tả tâm trạng để ép giọng thứ; tăng bước quá 25 (số đo gần như không đổi).
- **Điểm yếu cần tai người:** bộ dò giọng của dự án không gọi bản chơi lại nào (0/19) là Rê thứ dù các nốt vẫn đúng thang; bộ dò này lại kém ở đoạn ngắn. `gen_score.py` đo thêm bộ nốt và bậc ba.
- Ba bản đã gửi Danny: `env/cache/ace-xl/ung-vien/` (1 = ACE chơi lại dàn nhạc tự soạn, trống của mình, nguồn không có âm thanh MiniMax; 2 = ACE cover cả bài OST; 3 = ACE tự viết). **OST bản 4 vẫn là nhạc chính thức.**
- Chưa thử: XL turbo, XL base, bộ lập dàn ý 1.7B (3,7 GB, hãng khuyên cho card 16 GB) và 4B (8,4 GB). Bộ lớn hơn chữa được lỗi giọng hay không chỉ là phỏng đoán.

## Bài học về mô hình
- ACE-Step không giữ đúng giọng và BPM yêu cầu (hay lệch 1–2 %, giọng lệch hẳn): luôn đo lại rồi co giãn.
- Bản sinh vượt đỉnh 1,0: lưu số thực 32 bit rồi mới chốt.
- SA3 small-sfx: tốt ở gió, kèn trầm, va đập, tia điện; **kém ở tiếng lấp lánh, hình chiếu bật** (CLAP ~0,1) nên tổng hợp bằng mã. Tiếng thường ngắn hơn số giây yêu cầu.

## Hiệu ứng hình
- Render lại cảnh Blender ra EXR HDR (`logo_passes.py`, ~25 phút cho 330 khung), rồi làm hiệu ứng trên GPU trong ánh sáng tuyến tính (`fx.py`, `logo_vfx.py`): cả cảnh 11 s xong trong ~30 s khi chia 3 đoạn song song. Làm trên MP4 thì vùng cháy đã mất dữ liệu, quầng sáng không đẹp.
- Hiệu ứng bám vật nhờ toạ độ xuất từ Blender (`track.json`), không dò bằng mắt.
- Màu cuối đi qua bảng AgX High Contrast nướng từ Blender (`library/vfx/lut/`) để giống màu gốc.
- Lỗi đã gặp: chớp quá tay làm mất logo; tàn lửa chậm dồn cục ở khớp khi máy lùi; vệt hạt thành chấm khi lấy ít mẫu (phải ≥ 40).
- Logo ở đoạn giữ cuối không méo: so với bản v1 lệch dưới 0,6 điểm ảnh.

## Giới hạn
- `logo_vfx.py` gắn riêng với cảnh logo; cảnh khác dùng lại `fx.py` và các đoạn phim trong thư viện.
- EXR (2,1 GB) và bản nhạc thô nằm ở thư mục tạm trên ổ C, có thể mất; dựng lại từ `requests/*.json` và `logo_passes.py`.
- Các video demo cảnh logo (A, B, B2, C) đã xoá khỏi máy 25/12/2026; ở `library/demo/logo-cutscene/` chỉ còn phần tiếng động.
