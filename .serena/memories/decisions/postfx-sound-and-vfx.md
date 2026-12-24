# Hậu kỳ video: nhạc, tiếng động, hiệu ứng hình (2026-12-24)

Danny giao content-creator tự nghiên cứu và làm riêng phần này. Thư viện mẫu đã chốt: `docs/vipla/library/README.md`. Công cụ: `docs/vipla/tools/postfx/`. **Tai Danny là người chấm cuối cùng: agent không nghe được, chỉ đo.**

## Mô hình âm thanh chạy tại máy (giấy phép đọc từ Hugging Face ngày 24/12)

| Mô hình | Cỡ | Giấy phép | Kết luận |
|---|---|---|---|
| ACE-Step 1.5 turbo | 6,3 GB | MIT | **đang dùng cho nhạc**; 42 s nhạc sinh trong ~6 s GPU |
| Stable Audio 3 small-sfx | 3,5 GB | Stability Community (miễn phí khi doanh thu < 1 triệu USD/năm) | **đang dùng cho tiếng động**; 120 mẫu trong khoảng 1–2 phút |
| CLAP larger_clap_general | 0,8 GB | Apache-2.0 | chấm độ khớp lời mô tả |
| MiniMax Music 3 (int8) | 11,9 GB | MiniMax-Music3 Community License: thương mại được (xin phép riêng khi doanh thu > 20 triệu USD/năm); **video công khai phải ghi rõ nhạc do AI tạo** | **đang dùng cho nhạc phim** từ 24/12: giữ đúng giọng Rê thứ 17/17 bản, không tự hát, nhịp đều; yếu ở dải trầm nên phải phối thêm bè trầm |
| Stable Audio 3 medium; ACE-Step XL; MOSS-SoundEffect | 9–17 GB | Stability; MIT; Apache-2.0 | chưa thử: thiếu ổ đĩa |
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

### Bản 2 và bản 3 của bài hai: bass và trống (24/12, tối)
- Danny nghe bản 1: "nhạc mới đỉnh, đúng ý anh", xin thêm bass và nhấn mạnh "thùng thùng". Bản 2: "cú thùng thùng làm lại khá hay" nhưng trống "hơi chát", nghe như "1 trống đơn", bass dày mà "không được sâu"; muốn như phim viking: "dồn dập, chắc, trầm, nặng và vang". **Bản 3 chờ Danny nghe**; bản 2 giữ ở `library/music/ost/vipla-ost_nguoi-gac-thanh-pho_ban2.flac` tới khi Danny chọn.
- **Dàn trống:** `mixkit.dan_trong()` cộng nhiều người đánh lệch nhau 6–11 ms, âm bồi theo mặt trống da thật (1; 1,59; 2,14…), dùi nỉ, **không bẻ méo** (bẻ méo chính là chỗ gây chát). `ost_saga.py`: ba tốp `lon`/`vua`/`khung` (12, 11, 13 người), vang tối 3,8 s.
- **Dồn dày thì cú nhấn chìm:** bản đầu của dàn trống chỉ còn nổi 1 dB so với ngay trước nó (bản 2: 5 dB). Chữa bằng ba thứ: tách lớp nhấn `NH` khỏi lớp dồn `D`; `nhuong()` cho các bè và lớp dồn lùi trước cú nhấn; `bit()` bịt tiếng ngân cũ 0,1 s trước cú nhấn kế.
- **Đo bản 3 so với bản 2:** dải 20–45 Hz +5,7 dB; riêng lớp trống 500 Hz–2 kHz −6 dB; cú nhấn nổi 4,7 dB loa lớn (cũ 5,0), 2,8 dB điện thoại (cũ 3,4); chỗ hụt lớn nhất 2 dB. Công cụ: `ost_drums.py`, `ost_flow.py`.
- MiniMax sinh riêng tiếng trống không dùng được (4 bản: sai nhịp, 90–150 BPM thay vì 120, năng lượng dồn vào 500 Hz–2 kHz): trống tự tổng hợp.
- Nhạc cảnh logo: Danny chọn bản C, builder đã đặt thành `brand/logo/v2/vipla-logo-sting_v2.mp4`.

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
- Demo ở `library/demo/logo-cutscene/` **không thay** tệp logo chính thức của builder khi Danny chưa duyệt.
