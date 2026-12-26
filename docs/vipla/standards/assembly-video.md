# Làm video lắp ráp một cụm của robot

Trạng thái: **quy trình chuẩn**, rút ra từ tập 2 (đôi chân, 2026-12-23). Danny (2026-12-23): "ghi lại kiến thức và quy trình làm video này để những lần sau áp dụng theo y vậy". Bản mẫu: `docs/vipla/armors/Tusker/legs4/video/`. Người làm: builder dựng hình 3D và tiếng động, content-creator viết lời, sinh giọng và ghép tập.

## 1. Kiểu hình đã duyệt

Thứ tự của đoạn lắp ráp, giữ nguyên cho các cụm sau:

1. **Cụm hoàn chỉnh**, máy đi chậm vào (9 giây).
2. **Nổ tung và đóng băng** (bullet time): giáp văng ra rồi treo lơ lửng, máy đi tới từng servo, bảng thông số mở ra. Khoảng 21 giây cho ba servo.
3. **Bản vẽ:** cả cụm hiện bằng nét xanh, kèm kích thước tổng và góc cử động.
4. **Ráp từng mảnh** lên bản vẽ: khung, servo, thanh đẩy, rồi giáp. Mỗi cú khớp có loé sáng, tia lửa, vòng sáng và tiếng.
5. **Bên còn lại** (nếu đối xứng) ráp nhanh, rồi cả cụm đứng yên.

Quy tắc hình, đều do Danny chốt:

| Quy tắc | Chi tiết |
|---|---|
| Máy quay | Đứng yên khi đang ráp. Đổi chỗ ráp thì máy đi và phóng tới chỗ đó, kể cả mặt sau. **Không tự xoay 360°** |
| Ráp như thật | Giáp ráp trực tiếp lên khung xương. Khung đứng yên, mảnh đi tới. Không nhấc khung lên rồi thả vào giáp. Phải thấy chỗ khoá giáp vào khung |
| Hướng ráp | Mảnh bay tự do, nhưng đoạn cuối đi đúng hướng lắp thật của mảnh đó |
| Mảnh chờ | Tách xa nhau, nằm phía sau, không che chỗ đang ráp |
| Khung hình | Robot và concept hiện đủ 100 %. Ngoại lệ Danny đã duyệt: cú cận trong đoạn ráp và đoạn servo |
| Chữ | Tiếng Anh, chỉ ở cột trái (31 % bề ngang), không đè lên robot. Trắng, nhấn vàng |
| Màu nền | Xanh đen tối, giống nhau ở mọi cảnh của tập |
| Trung thực | Luôn có dòng "3D SIMULATION · NOT PRINTED YET" tới khi in thật. Lời và chữ khác với mẫu đang chiếu thì báo Danny quyết |
| Tên gọi | "VPII Tusker". Không dùng Gundam, Gunpla, HG, MG |

Khi mẫu in khác mẫu trong video (tập 2: vỏ ống chân liền khối trong video, hai nửa trong bản in), lời đọc dùng câu đúng với cả hai.

## 2. Các bước

Chạy từ thư mục gốc `en-gunpla`, trong Git Bash. Lệnh gộp: `bash docs/vipla/tools/legs/cine.sh <bước>`. Trước đó `source env/activate.sh`.

| # | Bước | Làm gì | Xong khi |
|---|---|---|---|
| 1 | Nhận mẫu | STL, `manifest.json`, `kinematics.json`, `build-order.json` từ researcher. Chỉ đọc `docs/R&D` | Researcher báo đã xong hẳn |
| 2 | Chuẩn bị dữ liệu | `capture_paths.py` (đường lắp thật) → `plan_video.py` → `prep_meshes.py` → `prep_motion.py` → `fill_holes.py` (chỉ khi mẫu còn lỗ vít) → `blueprint_lines.py` | Mọi khối có lưới và nét bản vẽ |
| 3 | Viết kịch bản máy quay | Danh sách mảnh, thứ tự và điểm dừng trong `build_cine.py`; số liệu servo trong `servo-panels.json`, đối chiếu datasheet | Mỗi điểm dừng có tên |
| 4 | Dựng cảnh | `cine.sh build` | Bốn tệp `.blend`, tệp mốc và tiếng cùng một lần dựng |
| 5 | Soát tự động | `check_cine.py`, `check_shots.py`, `check_occlusion.py` | Không mất hình, không lấn cột chữ, không chìm sàn, mảnh chờ không che |
| 6 | Xem khung mẫu | `cine.sh sheet`, một khung cho mỗi điểm dừng | Đã tự nhìn từng ảnh |
| 7 | **Bản xem thử → Danny duyệt** | `cine.sh preview`: nửa kích thước, có tiếng | Danny nói ổn. Chưa duyệt thì không chạy bước 8 |
| 8 | Dựng bản cuối | `cine.sh render`, chạy nền | Đủ số khung ở mọi thư mục |
| 9 | Mã hoá và soát | `cine.sh encode <thư mục tạm>` → `scan_clip.py` từng clip → chép vào `video/clips/` | Đúng độ dài, không khung đen, đỉnh tiếng ≤ −1 dBFS |
| 10 | Giao content-creator | Nhắn "đã vào clips/" kèm độ dài, số mảnh, tên điểm dừng | Đủ mọi clip của cùng một lần dựng |
| 11 | Ghép tập | content-creator chạy `docs/vipla/tools/showreel/make_ep2.py` | Builder đo lại bản ghép bằng `scan_clip.py` |
| 12 | Dọn | Xoá khung PNG sau khi Danny duyệt | |

Gửi Danny: tệp gửi qua phiên làm việc phải dưới 30 MB. Nén một bản nhẹ riêng (tập 2: đoạn lắp ráp 95 giây, 1080p, 2150 kbit/s, 27 MB; cả tập 169 giây phải xuống 720p, 1300 kbit/s), giữ bản nét trong `clips/`.

### Thời gian và dung lượng đo được (RTX 5070 Ti, 1080p)

| Việc | Số đo ở tập 2 |
|---|---|
| Khung bản cuối, đoạn lắp ráp (64 mẫu) | 0,9–1,35 giây một khung |
| Khung bản cuối, cảnh tông tối (48 mẫu) | 0,8 giây; cảnh kẹt và sửa 1,5 giây vì phải thêm `--fresh` |
| Khung xem thử (nửa kích thước, 20 mẫu) | khoảng 0,4 giây |
| Cả tập, 4.732 khung | 1 giờ 38 phút |
| Mã hoá cả sáu clip | khoảng 2 phút |
| Khung PNG tạm | 2–2,6 MB một khung, khoảng 11 GB cả tập |

Gần như toàn bộ thời gian nằm ở dựng khung. Đổi chữ, lời hay tiếng chỉ cần ghép lại. Đổi góc máy, màu hay hình mảnh thì phải dựng lại các khung liên quan.

## 3. Thông số nên giữ

- 1920 × 1080, 30 hình/giây, Cycles OptiX, mã hoá `h264_nvenc`.
- Máy quay: đổi chỗ mất 20 khung, cộng 0,12 khung cho mỗi độ xoay. Luôn đi đường ngắn nhất (`near_az()`), lùi ra khi xoay nhiều để cụm không lấn cột chữ.
- Mỗi mảnh: bay 18 khung, khớp 5 khung. Mảnh lớn giãn cách 10–16 khung, mảnh nhỏ 4–7 khung.
- Nắp gối trắng dễ cháy sáng khi loé: giảm độ loé cho mảnh trắng lớn nằm giữa hình.
- Bullet time: dừng ở mỗi servo 112 khung, bay sang servo sau 30 khung.
- Tiếng tập đã ghép: khoảng −14 LUFS, đỉnh **thật** ≤ −1 dBFS, đo bằng `ebur128=peak=true` trên tệp MP4 cuối. `volumedetect` chỉ cho đỉnh mẫu; nén AAC làm đỉnh tăng thêm.

## 4. Chia việc

| Builder | Content-creator (đạo diễn tập) |
|---|---|
| Blender, `clips/`, `assembly-events.json`, `servo-panels.json`, tiếng động, chữ nằm trong clip lắp ráp | Lời đọc, giọng, thanh trên và chữ cột trái của các cảnh còn lại, chuyển cảnh, trộn tiếng, `vo/`, `vo-lines.json`, `make_ep2.py`, `out/`. Trong `kich-ban.md` chỉ sửa mục lời đọc |

- **Mốc giây không gõ tay.** Lời bám vào tên điểm dừng (`may_quay`) trong `assembly-events.json`. Builder giữ nguyên các tên đã hẹn; đổi tên thì báo trước.
- Tệp mốc và clip phải cùng một lần dựng. Script ghép dừng nếu độ dài lệch.
- Số mảnh trong lời (tập 2: "78 mảnh mỗi chân") phải bằng `so_manh` / 2. Script ghép so hai số và dừng nếu lệch; mẫu đổi số thì sửa lời và sinh lại giọng.
- Câu đọc phải xong trước cú khớp lớn kế tiếp.
- Danny duyệt lời đọc trước khi sinh giọng, và duyệt bản xem thử trước khi dựng bản cuối. Ở tập 2, sau khi duyệt lời, Danny giao content-creator làm đạo diễn ("giao toàn bộ cho em làm đạo diễn, không cần hỏi anh. lưu ý trao đổi với bên builder"): từ đó câu thêm hay sửa do content-creator quyết sau khi builder xác nhận khớp hình. Tập sau hỏi lại Danny có giữ cách này không.
- Content-creator chỉ ghép sau dòng "đã vào clips/" của builder. Bản ghép đặt tên có số (`draft3`, `draft4`); bản cũ xoá khi có bản mới để không lẫn.
- Mỗi tập nối vào câu kết của tập trước và mở ra tập sau. Mạch truyện: `video/kich-ban.md`.

## 5. Lỗi đã gặp, đừng lặp lại

| Lỗi | Cách tránh |
|---|---|
| Máy quay tự xoay quanh cụm: Danny không thích, và mặt sau không thấy rõ | Dùng bản vẽ, máy đứng yên, đi tới chỗ ráp |
| Mảnh chờ bay trước mặt che cụm đang ráp | `spread()` xếp chỗ chờ; đo bằng `check_occlusion.py` |
| Khung nhấc lên rồi thả vào giáp, trông như giáp không có chỗ cố định | Khung đứng yên, giáp ráp vào khung, thêm điểm dừng cho chỗ khoá |
| Máy xoay gần trọn vòng giữa hai điểm dừng | `near_az()` |
| Vật phát sáng bật tắt thành đen sau vài trăm khung | Dựng cảnh đó với `--fresh` |
| Sửa cảnh nhưng khung cũ còn trong thư mục nên bị bỏ qua | Xoá thư mục khung của cảnh đó trước khi `render` |
| Lắp sớm hơn thứ tự thật khiến mảnh xuyên qua nhau | Đối chiếu `build-order.json`; đổi thứ tự thì thử va chạm lại |
| Lỗ vít trống lộ ra trên hình | `fill_holes.py`, chỉ áp dụng cho hình, không đụng tệp in. Ở góc rất sát vẫn còn viền mờ |
| Máy hết ổ đĩa giữa chừng | Kiểm tra còn ≥ 15 GB trước khi `render` |

Dùng máy: ưu tiên GPU, tối đa hai tiến trình CPU, Blender `-t 4`, để không vướng researcher.

## 6. Áp dụng cho cụm mới (hông, thân, tay)

**Dùng lại nguyên:** `render_frames.py`, `scan_clip.py`, kiểu màu phim trong `cine_post.py`, bộ tiếng trong `cine_sound.py`, cách đi máy và xếp mảnh chờ trong `build_cine.py`.

**Phải viết lại cho từng cụm**, vì hiện đang gắn cứng với chân:
- Tên và nhóm khối trong `parts.py`; danh sách mảnh, thứ tự, số bước lắp và điểm dừng trong `build_cine.py`.
- Danh sách servo trong `build_bullet.py` và `servo-panels.json`.
- Kích thước và góc ghi trên bản vẽ; tên chương `TITLE` trong `cine_post.py`.
- Đường dẫn `legs4` trong các script; khoảng khung của các cảnh lẻ trong `cine.sh`.

**Tập 3 (hông, thân, tay, đầu) có bộ riêng ở `docs/vipla/tools/body/`**, chạy theo thứ tự:

| Tệp | Việc |
|---|---|
| `plan.py`, `ghost.py` | Mọi mốc, tư thế, máy quay, đèn, nét bản vẽ; tính bằng numpy, chưa cần Blender. `EP3_MOC` đổi mốc sang bài nhạc khác |
| `check_pose.py`, `check_frame.py` | Va chạm theo tư thế; robot có đủ trong khung và có lấn cột chữ không |
| `build_blend.py`, `render.sh` | Dựng cảnh, rồi dựng khung theo khúc, mỗi khúc xếp hàng GPU riêng |
| `sound.py` | Nhạc, lời, tiếng động bám `events.json`; nhạc né lời theo hai dải tần |
| `make_ep3.py` | Màu phim, chữ, bộ đếm, logo 3D rồi 2D, xuất MP4 |

Chưa tách phần dùng chung thành thư viện: mới có một cụm nên chưa biết chắc phần nào chung. Làm việc này khi bắt đầu cụm thứ hai.

Mẫu mới theo hướng giáp chia hai nửa (`17-split-armour-and-cover-pieces.md` trong `docs/R&D`): cảnh ráp giáp nên là hai nửa ốp vào hai bên khung, rồi mảnh che đè lên đường ghép. Cảnh này **chưa dựng và chưa được duyệt**, nên phải qua bước 7.

## 7. Lời đọc, giọng và ghép tập

Người viết: content-creator. Chỉ ghi điều đã làm ở tập 1 (showreel, 2026-12-21, `docs/vipla/showreel/`) và tập 2 (đôi chân, 2026-12-23).

### Viết lời

- Kịch bản trước, Danny duyệt rồi mới sinh giọng. Lời nằm trong `vo-lines.json` (mỗi câu một mã), bảng lời và lý do nằm trong `kich-ban.md`.
- Giọng kể: xưng "chúng tôi", văn nói, có chỗ tự trào, nói thật chỗ chưa đạt (tập 1: "chưa có gì được in ra cả"; tập 2: câu "cái giá" về khe gối). Chữ trên hình tiếng Anh, lời tiếng Việt.
- Mỗi con số trong lời có nguồn trong `docs/R&D`, ghi ở `kich-ban.md`. Không đặt cạnh nhau hai số đo bằng cách khác nhau (tập 2 không dùng 96,8 % để khỏi bị so với 86 % của tập 1).
- Lời không có chữ "VPII": máy đọc số La Mã dễ sai. Tên đầy đủ chỉ hiện trên hình.
- Ước độ dài: giọng Hải Đăng khoảng 4,5 âm tiết một giây.
- Đoạn lắp ráp: câu ngắn (0,5–2,5 giây), mỗi câu một điểm dừng của máy quay, phần còn lại nhường tiếng động. Câu dài có nhiều mốc thì tách thành nhiều tệp tiếng (tập 2: E2-10a/b/c, E2-08c1/c2, E2-17a–d).
- Chỉ viết câu tả hình sau khi hình đó đã chốt. Tập 2 phải bỏ một câu ("Vỏ liền một khối, luồn từ dưới lên.") vì cảnh đổi sau khi đã sinh giọng.
- Câu còn tranh cãi thì sinh sẵn bản thay thế và cho script một cờ để đổi (tập 2: `vo/E2-08n.wav`, cờ `--no-screw-line`).

### Sinh giọng

Máy đọc: VieNeu-TTS v3 Turbo (`pnnbao-ump/VieNeu-TTS-v3-Turbo`, vieneu 3.8.3), chạy trong WSL qua `D:/Projects/Danny/.tts.sh` (gọi `claude-film-lab/tools/tts/vieneu_tts.py`). Giọng **Hải Đăng**, tốc độ 1.0, seed mặc định 1234, đọc số kiểu Bắc, WAV 48 kHz. Danny chọn giọng sau khi nghe thử ba giọng ở tập 1.

```bash
MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu --exec nice -n 15 bash /mnt/d/Projects/Danny/.tts.sh \
  --lines /mnt/d/Projects/Danny/en-gunpla/docs/vipla/armors/Tusker/legs4/video/vo-lines.json \
  --out   /mnt/d/Projects/Danny/en-gunpla/docs/vipla/armors/Tusker/legs4/video/vo \
  --voice "Hải Đăng" --numbers bac
# chỉ sinh lại vài câu: thêm  --only E2-08d,E2-11b --allow-stale
# câu bị vỡ tiếng (cờ CLIPPED trong vo/tts-log.json): thêm  --seed <số khác>
```

Mỗi câu mất vài giây. Phiên làm việc không nghe được tiếng: `tts-log.json` chỉ cho biết độ dài và có vỡ tiếng không, nên **Danny phải nghe** phát âm, nhất là các câu một hai chữ.

### Nhạc

Cả hai tập chưa có nhạc; Danny (2026-12-21): "nhạc chèn sau". Tập 1 đặt điểm cắt theo lưới 128 BPM (một phách 0,46875 giây), ghi trong `docs/vipla/showreel/out/timeline.json` để sau này khớp nhạc. Tập 2 cắt theo độ dài clip, không theo lưới.

### Ghép tập (`docs/vipla/tools/showreel/make_ep2.py`)

```bash
PYTHONUTF8=1 env/venv/Scripts/python.exe docs/vipla/tools/showreel/make_ep2.py \
  --repo "D:/Projects/Danny/en-gunpla" --work "<thư mục tạm trên ổ C>" \
  --out "D:/Projects/Danny/en-gunpla/docs/vipla/armors/Tusker/legs4/video/out" --name vipla_ep2_legs_draft4
```

Chạy khoảng một phút, mã hoá bằng `h264_nvenc`. Script không dựng hình: nó xếp clip của builder, thêm chữ và trộn tiếng.

| Phần | Cách làm ở tập 2 |
|---|---|
| Thứ tự cảnh | Nhắc lại (6,56 giây cuối tập 1, giảm màu) → `mo-dau` → `ket-va-sua` → `lap-rap-co-chu` → `chuyen-dong` → `ket-thuc` → logo 3,3 giây. Từ 2026-12-24 kết bằng logo chính thức: ảnh tĩnh hoặc đoạn 11 giây trong `docs/vipla/brand/logo/v2/`, xem [`brand/README.md`](../brand/README.md) |
| Thanh trên | "VIPLA · VPII TUSKER", giữa là "3D SIMULATION · NOT PRINTED YET", phải là số chương. Trong đoạn lắp ráp có thêm dải tối mờ phía sau, vì nét bản vẽ xanh chạy qua làm khó đọc |
| Chữ cột trái | Ảnh PNG vẽ bằng Pillow, cùng phông và màu với tập 1 (`make_showreel.py`), hiện dần 0,3 giây đúng lúc hình tô đỏ hay gập tới góc đó |
| Thanh tiến độ | Vạch vàng 4 điểm ảnh ở đáy, chạy suốt tập |
| Chuyển cảnh | Chớp trắng 0,2 giây giữa các cảnh; mở tập từ đen, kết tập về đen 0,4 giây |
| Mốc lời | Đoạn lắp ráp: `may_quay[tên].di` + 0,2 giây; câu servo `servo[].toi` + 0,4; câu số mảnh `no_tung` + 0,47. Các cảnh khác: giây gõ trong script, bám mốc builder báo |
| Trộn tiếng | Lời: +7 dB, limiter 0,8. Tiếng động của clip lắp ráp tự hạ khi có lời (`sidechaincompress`, tỉ lệ 8, nhả 350 ms). Limiter cuối 0,59, AAC 192 kbit/s |

Script tự dừng khi: tệp mốc và clip lệch độ dài quá 0,2 giây; thiếu một tên điểm dừng; số mảnh trong lời khác `so_manh`; hai câu đè lên nhau. Nó in bảng mốc và cảnh báo câu nào trùng cú khớp lớn.

### Soát bản ghép

1. `ffprobe`: độ dài bằng tổng các cảnh.
2. Tiếng: `ffmpeg -i <tệp> -af ebur128=peak=true -f null -`. Tập 2 bản chốt: −14,6 LUFS, đỉnh thật −1,4 dBFS.
3. Trích khung trải đều và tại từng mốc lời, ghép thành tấm lớn và tự nhìn (tập 2: 52 khung): chữ không đè robot, chữ khớp hình, thanh trên đọc được.
4. Nhắn builder đo lại bằng `scan_clip.py`.
5. Gửi Danny bản 720p dưới 30 MB (`h264_nvenc -cq 30 -maxrate 1300k`: 169 giây ra 21 MB). Bản 1080p gọn dưới 30 MB phải dùng HEVC (`hevc_nvenc`, 1180 kbit/s); H.264 ở dung lượng đó nhoè rõ đoạn nổ tung.

### Lỗi đã gặp

| Lỗi | Cách tránh |
|---|---|
| Tập 1: cắt cận và phóng hình làm mất một phần robot, Danny không nhận | Mọi hình đặt vừa khung (`fit()`); script đếm ảnh bị cắt, phải bằng 0 |
| Tập 1: dùng nhầm ảnh mặt sau làm mặt trước | Xem ảnh trước khi đưa vào; trong bộ ảnh xoay, mặt trước là ảnh số 4 |
| Tập 1: hết bộ nhớ ở giây 65 khi dựng khung bằng numpy | Xoá bộ đệm ảnh mỗi lần sang cảnh |
| Tập 1: phông Bahnschrift không có dấu "→" | Tự vẽ mũi tên |
| Báo đỉnh tiếng −1,3 dB trong khi đỉnh thật +0,1 dB | Đo bằng `ebur128=peak=true` trên tệp MP4 cuối, không dùng `volumedetect` |
| `alimiter` tự kéo mức lên sát 0 dB | Thêm `level=0` |
| Ghép clip cũ với mốc mới | Chốt chặn độ dài trong script; chờ dòng "đã vào clips/" |
| In tiếng Việt ra màn hình bị lỗi mã cp1252 | Chạy Python với `PYTHONUTF8=1` |
| Tệp gửi Danny bị từ chối vì quá 30 MB; connector Google Drive chỉ nhận khoảng 7 MB một tệp | Nén bản xem riêng; tư liệu lớn gom một tệp zip để Danny tự tải lên (tập 1) |
| Tập 3: tia lửa, vòng sáng hoá vệt đen ở một hai khung cuối trước khi tắt | Vật liệu phát sáng phải cộng với Transparent (`emissive()` trong `build_blend.py`): độ sáng 0 thì trong suốt |
| Tập 3: mảnh bay và nét bản vẽ đi qua sau dòng "3D SIMULATION" ở giữa hàng trên | Đặt dòng này ở cột trái, dưới tên mẫu; đo độ sáng vùng chữ trên mọi khung |
| Tập 3: vệt sáng có cạnh cứng ở góc dưới bên trái | Đèn mặt cao, chân đèn cắt mặt sàn: cho sàn không nhận đèn đó (light linking) |
