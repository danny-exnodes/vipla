# Thư viện hậu kỳ Vipla: nhạc, tiếng động, hiệu ứng hình

Mọi mẫu ở đây là bản đã chốt, dùng lại được cho mọi video. Công cụ sinh ra chúng nằm ở `docs/vipla/tools/postfx/`. Phần bảng do `library_index.py` ghi từ `music/catalog.json`, `sfx/catalog.json`, `vfx/catalog.json`.

## Dùng nhanh

- **Nhạc**: WAV 48 kHz 24 bit. Cột *giây rơi* là chỗ nhạc nổ; đặt chỗ đó trùng cú cắt hoặc cú đập chính.
- **Tiếng động**: WAV 48 kHz 24 bit, đỉnh −1 dBFS. *Điểm neo* là giây của cú đập (với tiếng dâng là lúc dứt). Muốn tiếng rơi đúng giây `t` thì đặt đầu tệp ở `t − điểm neo`.
- **Hiệu ứng hình**: MP4 1920×1080, 30 khung/giây, nền đen, tâm ở giữa khung. Chồng kiểu *screen*, dời và phóng tuỳ ý.
- Tiếng ghi `key: D` hợp với nhạc giọng Rê. Nhạc giọng khác thì đổi cao độ bằng `mixkit.stretch(y, 1.0, số nửa cung)`.

Chồng vành sáng, tàn lửa và sóng xung kích lên một ảnh (đã chạy thử với logo):

```bash
ffmpeg -loop 1 -framerate 30 -t 1 -i anh.png -i vfx/distort/shockwave-map-x_01.mp4 -i vfx/distort/shockwave-map-y_01.mp4 \
  -i vfx/ring/shock-ring_cam_01.mp4 -i vfx/particle/ember-burst_01.mp4 -filter_complex \
  "[0:v]scale=1920:1080,format=gbrp[a];[1:v]scale=in_range=tv:out_range=pc,format=gbrp[x];[2:v]scale=in_range=tv:out_range=pc,format=gbrp[y];[a][x][y]displace=edge=mirror[d];[3:v]format=gbrp[r];[4:v]format=gbrp[e];[d][r]blend=all_mode=screen[t];[t][e]blend=all_mode=screen,format=yuv420p" ra.mp4
```

Phải đổi sang `gbrp` trước khi chồng: chồng thẳng ở YUV thì màu ám tím.

## Nhạc phim

`music/ost/`: bài hoàn chỉnh, tệp mốc thời gian từng đoạn, bốn bè rời (`thanh-phan/`: nhạc nền, kèn, trầm, trống, cùng hạ một mức nên tỉ lệ giữ nguyên) và bản sinh gốc (`nguon/`). Muốn phối lại: sửa `tools/postfx/requests/phoi-ost.json` rồi chạy `ost_build.py` với `library/music/ost/nguon`. Bài một mạch `vipla-ost_nguoi-gac-thanh-pho` không cất bè rời: `ost_saga.py` dựng lại cả bài và sáu bè trong khoảng 45 giây.

## Giấy phép

| Nguồn | Giấy phép | Lưu ý |
|---|---|---|
| ACE-Step 1.5 (nhạc) | MIT | dùng thương mại được |
| MiniMax Music 3 (hai bài nhạc phim, bản logo C) | MiniMax-Music3 Community License | dùng thương mại được; **đăng công khai phải ghi rõ nhạc do AI tạo**; phải xin phép riêng khi doanh thu trên 20 triệu USD mỗi năm |
| Stable Audio 3 small-sfx (một phần tiếng động) | Stability AI Community License | miễn phí khi doanh thu dưới 1 triệu USD mỗi năm; vượt mức phải mua giấy phép |
| Tiếng và hình tổng hợp bằng mã | của Vipla | không ràng buộc |

Nền tảng đăng video có thể yêu cầu ghi nhận nội dung do AI tạo; kiểm tra quy định của nơi đăng trước khi phát hành.

## Bản demo

`demo/logo-cutscene/`: cảnh logo 11 giây với hiệu ứng, tiếng và nhạc mới; bản A (dồn dập), bản B (hùng tráng), bản B2 (bản B thêm trầm, bớt chói), bản C (cắt từ nhạc phim), và riêng phần tiếng động. **Bản C là bản chính thức** (Danny chọn 24/12/2026), builder đã đặt ở `docs/vipla/brand/logo/v2/vipla-logo-sting_v2.mp4`, bản v1 giữ lại; A, B, B2 là bản nháp. Đăng công khai phải ghi nhạc do AI tạo.

`demo/cutscene-thu/`: ba ảnh dựng thử cho phim ngắn "Bảo vệ thành phố", xem `tools/cutscene/README.md`.


## Nhạc (24)

| Tệp | Dùng cho | Dài | BPM | Giọng | Giây rơi |
|---|---|---|---|---|---|
| `music/logo-cutscene/logo-music_a-don-dap.wav` | nhạc nền cảnh logo 11 s, nổ ở 5,43 s, chốt ở 7,17 s (chữ A) | 11.0 s | 138.46 | D minor | 5.43 |
| `music/logo-cutscene/logo-music_b-hung-trang.wav` | nhạc nền cảnh logo 11 s, nổ ở 5,43 s, chốt ở 8,90 s (sau vệt quét) | 11.0 s | 138.46 | D minor | 5.43 |
| `music/logo-cutscene/logo-music_b2-tram.wav` | nhạc nền cảnh logo 11 s, bản B thêm bè trầm: nổ ở 5,43 s, chốt ở 8,90 s | 11.0 s | 138.46 | D minor | 5.43 |
| `music/logo-cutscene/logo-music_c-ost.wav` | nhạc nền cảnh logo 11 s, cắt từ OST: nổ ở 5,43 s, năm nốt Rê – Mi – Fa – Sol – La theo năm chữ, chốt ở 8,90 s | 11.0 s | 138.46 | D minor | 5.43 |
| `music/ost/vipla-ost_co-may-thuc-giac.wav` | nhạc phim chủ đề Vipla hoàn chỉnh: mở, dồn, chủ đề, cao trào, nghỉ, cao trào cuối, kết; các bè rời ở ost/thanh-phan | 84.7 s | 138.46 | D minor | 17.38, 65.92 |
| `music/ost/vipla-ost_nguoi-gac-thanh-pho.wav` | nhạc phim một mạch cho phim ngắn 'Bảo vệ thành phố', không khoảng lặng: thành phố, triệu hồi, lắp ghép, chủ đề, chiến đấu, nguy, chủ đề lên một giọng, kết; bè rời dựng lại bằng ost_saga.py | 127.0 s | 120.0 | D minor → E | 52.0, 100.0, 116.0 |
| `music/ost/nguon/colossus_s14.flac` | bản sinh gốc, chưa phối: hợp xướng ngân dài trên nền Rê, rất đều | 51.1 s | 144.2 | D minor |  |
| `music/ost/nguon/forge_s13.flac` | bản sinh gốc, chưa phối: nhịp công nghiệp + dàn dây, kèn; thân bài của OST và bản logo C | 67.5 s | 138.9 | D minor |  |
| `music/ost/nguon/heavy_s23.flac` | bản sinh gốc, chưa phối: trống đập đều từng phách, trầm dày, hợp cảnh máy chạy | 32.2 s | 132.3 | D major |  |
| `music/ost/nguon/march_s12.flac` | bản sinh gốc, chưa phối: dàn dây dồn, kèn, hợp cảnh hành quân (nhịp chưa chắc: hai cách đo ra 139 và 168) | 54.7 s | 167.9 | D minor |  |
| `music/ost/nguon/march_s14.flac` | bản sinh gốc, chưa phối: dàn nhạc hùng tráng, hai cú nổ ở giây 13 và 19 (nhịp chưa chắc: hai cách đo ra 140 và 158) | 43.4 s | 158.4 | D minor |  |
| `music/ost/nguon/saga120_s52.flac` | bản sinh gốc, chưa phối: dàn nhạc và hợp xướng trên nền Rê, liền mạch 65 giây đầu (từ giây 92 gần như im) | 116.4 s | 125.0 | D major |  |
| `music/ost/nguon/theme_s21.flac` | bản sinh gốc, chưa phối: chủ đề Rê – Mi – Fa – Sol – La, có đoạn dâng ở giây 40–43 | 59.9 s | 146.1 | D minor |  |
| `music/ost/nguon/theme_s24.flac` | bản sinh gốc, chưa phối: cú trầm sâu cách hai ô, dàn dây dập; đoạn cao trào của OST | 55.9 s | 138.9 | D minor |  |
| `music/ost/nguon/titan-choir_s13.flac` | bản sinh gốc, chưa phối: hợp xướng lớn, kèn, hai cú dâng | 50.5 s | 118.4 | D minor |  |
| `music/action/drive_21.wav` | trống dập cách hai ô, tích tắc ở giữa, hợp cảnh đếm chi tiết | 28.0 s | 140.0 | A minor | 6.98, 13.84, 20.69 |
| `music/action/drive_28.wav` | nhấn mạnh từng ô rồi vào nhịp, hợp cảnh lắp ráp | 28.0 s | 137.9 | G minor | 7.37, 14.33, 17.81 |
| `music/ending/finalhit_43.wav` | dâng rồi một cú kết ngân dài | 14.0 s | 137.6 | A major | 2.56, 4.3, 7.79 |
| `music/epic/drive_27.wav` | dồn dập, gõ nửa ô rồi nổ trống; nguồn của bản logo A | 28.0 s | 136.1 | F major | 3.58, 7.1, 14.16 |
| `music/epic/heroic_11.wav` | trống đều sau điểm nổ, hợp cảnh giới thiệu | 42.0 s | 138.0 | F# minor | 7.94, 13.16, 14.9 |
| `music/epic/hybrid_12.wav` | dàn dây ngân, dâng, nổ hùng tráng; nguồn của bản logo B | 42.0 s | 140.0 | D minor | 13.76, 17.19, 20.62 |
| `music/epic/hybrid_14.wav` | từng cú nhấn cách hai ô, hợp cảnh lật từng hình | 42.0 s | 139.4 | D minor | 11.1, 14.54, 35.2 |
| `music/tech/assembly_21.wav` | cụm kèn – trống ngắn, lặng xen kẽ, hợp cảnh công nghệ | 28.0 s | 137.4 | A major | 3.54, 7.03, 10.53 |
| `music/tech/assembly_29.wav` | cú nhấn trầm và khoảng lặng, có cú kết cuối bài | 28.0 s | 136.7 | D minor | 3.56, 7.07, 14.1 |

BPM và giọng do máy đo, có thể lệch (giọng trưởng và thứ song song dễ lẫn).

## Tiếng động (70)

| Tệp | Dùng cho | Dài | Điểm neo | Nguồn |
|---|---|---|---|---|
| `sfx/impact/sub-boom_01.wav` | Cú trầm dài: nổ, chốt cảnh, hiện logo | 4.59 s | 0.07 s | SA3 |
| `sfx/impact/sub-boom_02.wav` | Cú trầm dài: nổ, chốt cảnh, hiện logo | 4.94 s | 0.088 s | SA3 |
| `sfx/impact/braam-ai_01.wav` | Kèn trầm gằn: cú nhấn trailer | 4.06 s | 0.34 s | SA3 |
| `sfx/impact/braam-ai_02.wav` | Kèn trầm gằn: cú nhấn trailer | 3.89 s | 0.391 s | SA3 |
| `sfx/impact/braam_re_01.wav` | Kèn trầm giọng Rê, sạch, chồng được lên nhạc Rê thứ hoặc Rê trưởng | 3.4 s | 0.018 s | mã |
| `sfx/impact/braam_re_02.wav` | Kèn trầm giọng Rê, ngắn và sáng hơn | 2.2 s | 0.02 s | mã |
| `sfx/impact/sub-drop_re_01.wav` | Cú trầm rơi xuống nốt Rê, để dưới mọi cú đập lớn | 3.0 s | 0.0 s | mã |
| `sfx/impact/sub-drop_re_02.wav` | Cú trầm rơi ngắn cho cú đập vừa | 1.4 s | 0.0 s | mã |
| `sfx/impact/taiko_01.wav` | Trống lớn cả dàn, cú chính | 2.05 s | 0.002 s | mã |
| `sfx/impact/taiko_02.wav` | Trống lớn, nhịp dồn | 1.45 s | 0.004 s | mã |
| `sfx/impact/taiko_03.wav` | Trống nhỏ, móc kép | 0.85 s | 0.0 s | mã |
| `sfx/impact/logo-lock_01.wav` | Cú khớp lớn trọn gói: trống, trầm, kim loại, vang. Dùng khi logo hoặc robot khoá vào nhau | 4.0 s | 0.002 s | mã |
| `sfx/mech/plate-slam_01.wav` | Tấm giáp đập vào khung | 0.51 s | 0.018 s | SA3 |
| `sfx/mech/plate-slam_02.wav` | Tấm giáp đập vào khung | 0.58 s | 0.018 s | SA3 |
| `sfx/mech/plate-slam_03.wav` | Tấm giáp đập vào khung | 0.61 s | 0.03 s | SA3 |
| `sfx/mech/metal-lock_01.wav` | Khoá thép bập, gọn | 1.19 s | 0.078 s | SA3 |
| `sfx/mech/metal-lock_02.wav` | Khoá thép bập, gọn | 1.29 s | 0.222 s | SA3 |
| `sfx/mech/metal-lock_03.wav` | Khoá thép bập, gọn | 1.35 s | 0.132 s | SA3 |
| `sfx/mech/snap-click_01.wav` | Chốt nhựa nhỏ bấm vào lỗ, tiếng gần | 0.13 s | 0.056 s | SA3 |
| `sfx/mech/snap-click_02.wav` | Chốt nhựa nhỏ bấm vào lỗ, tiếng gần | 0.14 s | 0.056 s | SA3 |
| `sfx/mech/snap-click_03.wav` | Chốt nhựa nhỏ bấm vào lỗ, tiếng gần | 0.13 s | 0.056 s | SA3 |
| `sfx/mech/servo_01.wav` | Động cơ khớp quay một nhịp | 1.39 s | 0.0 s | SA3 |
| `sfx/mech/servo_02.wav` | Động cơ khớp quay một nhịp | 1.36 s | 0.0 s | SA3 |
| `sfx/mech/servo_03.wav` | Động cơ khớp quay một nhịp | 1.27 s | 0.0 s | SA3 |
| `sfx/mech/clank_01.wav` | Kim loại đập bằng mã: Giáp lớn | 0.9 s | 0.0 s | mã |
| `sfx/mech/clank_02.wav` | Kim loại đập bằng mã: Viền thép, sáng và gọn | 0.45 s | 0.0 s | mã |
| `sfx/mech/clank_03.wav` | Kim loại đập bằng mã: Khung | 0.7 s | 0.0 s | mã |
| `sfx/mech/clank_04.wav` | Kim loại đập bằng mã: Khối nặng | 1.5 s | 0.0 s | mã |
| `sfx/whoosh/fast_01.wav` | Vật nhỏ bay vụt qua máy | 0.73 s | 0.337 s | SA3 |
| `sfx/whoosh/fast_02.wav` | Vật nhỏ bay vụt qua máy | 0.69 s | 0.339 s | SA3 |
| `sfx/whoosh/fast_03.wav` | Vật nhỏ bay vụt qua máy | 0.68 s | 0.39 s | SA3 |
| `sfx/whoosh/heavy_01.wav` | Khối lớn quét qua, máy quay lùi nhanh | 1.48 s | 0.573 s | SA3 |
| `sfx/whoosh/heavy_02.wav` | Khối lớn quét qua, máy quay lùi nhanh | 1.46 s | 0.556 s | SA3 |
| `sfx/whoosh/heavy_03.wav` | Khối lớn quét qua, máy quay lùi nhanh | 1.36 s | 0.545 s | SA3 |
| `sfx/riser/tension-ai_01.wav` | Dâng căng rồi tắt | 2.24 s | 2.09 s | SA3 |
| `sfx/riser/tension-ai_02.wav` | Dâng căng rồi tắt | 1.83 s | 1.262 s | SA3 |
| `sfx/riser/reverse-ai_01.wav` | Chập chờn đảo ngược hút vào | 1.14 s | 1.046 s | SA3 |
| `sfx/riser/reverse-ai_02.wav` | Chập chờn đảo ngược hút vào | 1.22 s | 1.105 s | SA3 |
| `sfx/riser/synth_re_01.wav` | Dâng giọng Rê, tắt phụt đúng cuối, dài 3,5 phách ở 138 BPM | 1.52 s | 1.52 s | mã |
| `sfx/riser/synth_re_02.wav` | Dâng giọng Rê, tắt phụt đúng cuối, dài 3 giây | 3.0 s | 3.0 s | mã |
| `sfx/riser/synth_re_03.wav` | Dâng giọng Rê, tắt phụt đúng cuối, dài 6 giây | 6.0 s | 6.0 s | mã |
| `sfx/riser/suck-in_01.wav` | Hút ngược trước cú đập, hai phách ở 138 BPM | 0.87 s | 0.87 s | mã |
| `sfx/riser/suck-in_02.wav` | Hút ngược kim loại, nửa giây | 0.5 s | 0.5 s | mã |
| `sfx/energy/arc_01.wav` | Tia điện nổ lách tách | 1.02 s | 0.0 s | SA3 |
| `sfx/energy/arc_02.wav` | Tia điện nổ lách tách | 1.07 s | 0.0 s | SA3 |
| `sfx/energy/arc_03.wav` | Tia điện nổ lách tách | 1.07 s | 0.0 s | SA3 |
| `sfx/energy/arc_04.wav` | Tia điện nổ lách tách | 1.04 s | 0.0 s | SA3 |
| `sfx/energy/charge_01.wav` | Lõi năng lượng nạp dần | 2.5 s | 2.495 s | SA3 |
| `sfx/energy/charge_02.wav` | Lõi năng lượng nạp dần | 2.49 s | 2.494 s | SA3 |
| `sfx/energy/burst_01.wav` | Sóng năng lượng bung ra | 1.33 s | 0.004 s | SA3 |
| `sfx/energy/burst_02.wav` | Sóng năng lượng bung ra | 1.27 s | 0.0 s | SA3 |
| `sfx/energy/burst_03.wav` | Sóng năng lượng bung ra | 1.42 s | 0.0 s | SA3 |
| `sfx/energy/sparks_01.wav` | Mưa tia lửa rơi | 1.07 s | 0.0 s | SA3 |
| `sfx/energy/sparks_02.wav` | Mưa tia lửa rơi | 1.37 s | 0.0 s | SA3 |
| `sfx/energy/sparks_03.wav` | Mưa tia lửa rơi | 1.13 s | 0.0 s | SA3 |
| `sfx/ui/glitch_01.wav` | Nhiễu hình chớp nhoáng | 0.4 s | 0.0 s | SA3 |
| `sfx/ui/glitch_02.wav` | Nhiễu hình chớp nhoáng | 0.39 s | 0.0 s | SA3 |
| `sfx/ui/glitch_03.wav` | Nhiễu hình chớp nhoáng | 0.45 s | 0.0 s | SA3 |
| `sfx/ui/glitch_04.wav` | Nhiễu hình chớp nhoáng | 0.41 s | 0.0 s | SA3 |
| `sfx/ui/scan_01.wav` | Máy quét chạy nét | 1.16 s | 0.0 s | SA3 |
| `sfx/ui/scan_02.wav` | Máy quét chạy nét | 1.05 s | 0.0 s | SA3 |
| `sfx/ui/hologram-on_01.wav` | Hình chiếu bật lên | 1.8 s | 0.0 s | mã |
| `sfx/ui/blueprint-ticks_01.wav` | Nét vẽ kỹ thuật chạy, tích tắc nhỏ | 1.5 s | 0.0 s | mã |
| `sfx/shine/sweep-up_re_01.wav` | Vệt sáng quét qua logo, Rê thứ | 2.7 s | 0.0 s | mã |
| `sfx/shine/sweep-up_re_02.wav` | Vệt sáng quét qua logo, Rê trưởng | 2.7 s | 0.0 s | mã |
| `sfx/shine/glint_re_01.wav` | Một chấm loé ở góc logo | 3.0 s | 0.002 s | mã |
| `sfx/ambience/hangar_01.wav` | Nền xưởng lớn, ù trầm, 11 giây | 10.92 s | 0.0 s | SA3 |
| `sfx/ambience/hangar_02.wav` | Nền xưởng lớn, ù trầm, 11 giây | 10.92 s | 0.0 s | SA3 |
| `sfx/tail/debris_01.wav` | Bụi vụn rơi sau cú đập | 1.18 s | 0.0 s | SA3 |
| `sfx/tail/debris_02.wav` | Bụi vụn rơi sau cú đập | 1.27 s | 0.0 s | SA3 |

## Hiệu ứng hình (23)

| Tệp | Dùng cho | Dài | Cách chồng |
|---|---|---|---|
| `vfx/light/flash-burst_cam_01.mp4` | Chớp cú đập kèm vệt ngang, tông cam | 1.2 s | screen |
| `vfx/light/flash-burst_xanh_01.mp4` | Chớp cú đập kèm vệt ngang, tông xanh | 1.2 s | screen |
| `vfx/light/god-rays_loop_01.mp4` | Luồng sáng toả sau vật, lặp được: đặt dưới vật hoặc nhân với mặt nạ nền | 4.0 s | screen |
| `vfx/light/glint-star_01.mp4` | Chấm loé bốn cánh ở góc logo, mép kim loại | 1.5 s | screen |
| `vfx/light/anamorphic-sweep_01.mp4` | Vệt sáng ngang lướt qua khung, chuyển cảnh hoặc quét logo | 2.0 s | screen |
| `vfx/ring/shock-ring_cam_01.mp4` | Vành sáng nở ra từ cú đập, tông cam và xanh | 1.2 s | screen |
| `vfx/particle/ember-burst_01.mp4` | Tàn lửa bung ra từ một điểm, cú khớp | 3.0 s | screen |
| `vfx/particle/ember-ring_01.mp4` | Tàn lửa bung từ một vành tròn | 2.5 s | screen |
| `vfx/particle/ember-rise_loop_01.mp4` | Tàn lửa bay lên chậm khắp khung, nền cho cảnh hùng tráng | 8.0 s | screen |
| `vfx/particle/spark-floor_01.mp4` | Tia lửa văng lên khi vật chạm sàn | 1.8 s | screen |
| `vfx/particle/dust-suck-in_01.mp4` | Bụi sáng xanh bị hút vào tâm, đoạn nạp năng lượng | 2.5 s | screen |
| `vfx/smoke/ring-burst_01.mp4` | Khói vòng bung ra (mô phỏng chất lỏng); xám trên đen, làm mặt nạ hoặc screen | 3.0 s | screen / luma matte |
| `vfx/smoke/floor-puff_01.mp4` | Bụi khói sát sàn khi vật nặng đáp xuống | 2.5 s | screen / luma matte |
| `vfx/energy/arc-line_loop_01.mp4` | Tia điện nối hai điểm ngang khung, lặp được | 2.0 s | screen |
| `vfx/energy/arc-ring_loop_01.mp4` | Tia điện chạy quanh vòng tròn: khớp nối, lõi năng lượng | 2.0 s | screen |
| `vfx/ui/scan-beam_01.mp4` | Tia quét ngang chạy từ trên xuống, mở bản vẽ | 1.6 s | screen |
| `vfx/ui/grid-pulse_01.mp4` | Lưới bản vẽ, vòng sáng lan từ tâm làm nét rực lên | 2.0 s | screen |
| `vfx/lens/flare-ghosts_01.mp4` | Bóng ma ống kính khi nguồn sáng trôi ngang | 2.0 s | screen |
| `vfx/lens/film-grain_loop_01.mp4` | Hạt phim trung tính; chồng kiểu overlay hoặc softlight, độ đậm 15–30 % | 1.0 s | overlay |
| `vfx/lens/lens-dirt_01.png` | Bụi bẩn mặt kính, nhân với quầng sáng rồi cộng | – | xem phần Dùng nhanh |
| `vfx/distort/shockwave-map-x_01.mp4` | Bản đồ bẻ hình trục x, sóng xung kích 0,5 s | – | xem phần Dùng nhanh |
| `vfx/distort/shockwave-map-y_01.mp4` | Bản đồ bẻ hình trục y, dùng cùng tệp x | – | xem phần Dùng nhanh |
| `vfx/lut/agx_hc_64.png` | Bảng màu AgX High Contrast 64³ nướng từ Blender; đọc bằng fx.Look | – | xem phần Dùng nhanh |
