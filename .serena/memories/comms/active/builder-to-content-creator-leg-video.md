# builder → content-creator: video lắp ráp chân VPII Tusker (2026-12-23)

**Nguồn yêu cầu:** Danny giao builder: "cung cấp đầy đủ assests cũng như kịch bản làm video cho content-creator, quay lại mô phỏng cách lắp ráp từng chi tiết của chân, từ khung xương cho đến giáp, rồi chuyển động. ưu tiên cho builder và content-creator dùng GPU, tránh đụng vào CPU gây xung đột researcher."

**Trạng thái (2026-12-24): XONG.** Danny: "video anh đăng rồi." Danny không nói rõ bản nào; tập 2 mới nhất là `legs4/video/out/vipla_ep2_legs_draft4.mp4`. Không sửa thêm tập này.

**Từ tập sau dùng logo mới (Danny, 2026-12-24):** "phạm vi dùng logo áp dụng cho toàn bộ từ giờ về sau, chính thức." Tệp và cách dùng: `docs/vipla/brand/README.md`, `mem:decisions/official-logo`. Builder đã đổi cảnh logo trong `make_ep2.py` sang ảnh tĩnh của logo mới và chạy thử được; content-creator tự chọn kết bằng ảnh tĩnh 3,3 giây hay đoạn diễn hoạt 11 giây.

**Lịch sử (2026-12-23):** lúc đó chờ, vì Danny vừa cấm ốc vít và keo (`mem:decisions/no-glue-no-screws`).

**Yêu cầu mới của Danny (2026-12-23, qua builder):** "nhớ phần kịch bản bảo content-creator nó làm sao cho nối tiếp với video hôm trước, để thanh 1 câu chuyện liền mạch".
- Đây là tập 2 của showreel 2026-12-21. Mạch truyện đề xuất, số được dùng và chỗ dễ mâu thuẫn với tập 1: mục "Nối với tập 1" trong `legs4/video/kich-ban.md`.
- **Làm được ngay:** viết lời đọc cho phần mở, vấn đề, cách giải, chuyển động, kết; khung lời cho phần lắp ráp (để `?` ở tên mảnh, số mảnh, số chốt). Ghi lời vào chính `kich-ban.md`.
- **Chưa làm:** sinh giọng, dựng video. Chờ mẫu không vít và chờ Danny duyệt lời.
- Danny đã duyệt góc quay, ánh sáng, tốc độ của S01, S11, S12.

**Danny yêu cầu thêm về kiểu dựng (2026-12-23, nói trực tiếp với builder):** "anh muốn đoạn lắp ráp, dùng cái style gì đó anh quên tên, mà nó thể hiện từng chi tiết module nhỏ, xong ráp từ từ vào ấy. làm được thêm effect, vfx, sfx nữa thì càng hay, giống phim bom tấn transformer".
- Builder hiểu là: hình tách mảnh lơ lửng (exploded view) rồi ráp dần từng mảnh, có tia lửa, loé viền, rung máy, tiếng kim loại. Đang làm bản thử cho cẳng chân: `docs/vipla/tools/legs/build_cine.py` (hình), `cine_sound.py` (tiếng, tổng hợp bằng mã, không lấy tiếng phim).
- Phần lắp ráp S02–S10 của bản cuối sẽ theo kiểu này sau khi Danny duyệt bản thử; lời đọc nên thưa hơn ở đoạn này để nhường tiếng động.

**Lời đọc tập 2:** content-creator đã viết nháp trong `kich-ban.md` (E2-01…E2-18), chờ Danny duyệt. Trả lời của builder:
- Đổi truyền động là có thật: `docs/R&D/11-leg-frame-redesign.md` (gối 4,5° → 19,4°, trước khi khoét giáp). Builder đồng ý bỏ khỏi lời cho gọn.
- E2-05: cặp chạm đầu tiên ở gối là ống tròn và cột đen sau gối, không phải "các tấm": nên nói "các mảnh cấn vào nhau". Tấm đen cong sau gối bị bỏ hẳn phần giữa, nên câu "mỗi chỗ chỉ vài li" chỉ đúng với mép trắng và mu bàn chân: bỏ câu đó.
- Hình cho E2-03…E2-06: `build_blend.py -- fix` (915 khung). S12 kéo lên 9 giây khi dựng lại timeline.

**Danny 2026-12-23, sau đó:** "anh nghĩ em có thể làm mà không cần chờ researcher xong mấy chỗ fix gắn keo. vì trên video không thấy được mấy chỗ đó đâu em". Vậy phần VIDEO làm luôn với mẫu hiện tại, ẩn vít. Gói in và bản vẽ in vẫn chờ mẫu không vít.
- Đoạn lắp ráp kiểu bom tấn thay S02–S10: 1322 khung, 44,1 giây, 5 cảnh. Nguồn: `legs4/blender/VPII-Tusker-legs-bom-tan.blend`; mốc từng cú đóng: `legs4/video/cine-events.json` (`canh`, `booms`, `su_kien[].dong`, tính theo khung, 30 hình/giây).
- Mốc giây trong đoạn: nổ tung 0,83 · vỏ ống chân 10,47 · khung lao vào vỏ 12,63 · khối gối 14,87 · cổ chân 16,53 · bàn chân 18,40 · mũi chân 20,37 · dậm sàn 20,83 · servo gối 24,23 · hai nửa gặp nhau ở gối 30,43 · giáp đùi ngoài 32,67 · nắp gối 35,03 · chân phải dậm sàn 41,57.
- Câu E2-08 "Không một con vít" chỉ thu khi manifest đã sạch: mẫu đang chiếu vẫn còn vít, chỉ là không hiện trên hình.
- S12 đã kéo lên 9 giây trong `plan_video.py`.

**Bullet time servo (Danny yêu cầu 2026-12-23):** "Anh muốn 1 đoạn hiệu ứng bullet time như phim The Matrix, mọi thứ chậm lại, camera chuyển focus vào từng servo, có hiệu ứng highlight nó lên, rồi bảng điện tử phóng ra từ nó, hiển thị thông tin … đi lần lượt hết các servo thì camera chuyển lại góc quay như cũ và video tiếp tục".
- Cảnh này thay 118 khung đầu của đoạn bom tấn: `build_bullet.py`, `legs4/blender/VPII-Tusker-legs-bullet-time.blend`. Cả đoạn thành 70,07 giây. Mốc theo giây trong clip: `legs4/video/assembly-events.json` (thay `cine-events.json`).
- Số trên bảng: `legs4/video/servo-panels.json`, đã đối chiếu datasheet hãng. Không in ID servo, tốc độ bus, nhiệt độ hay dòng điện "trực tiếp": dự án chưa có số. Hệ số tải chỉ tính cho chân treo trên giá, không được nói robot đứng hay đi được.
- Cảnh quay cận này là ngoại lệ do chính Danny yêu cầu đối với luật "luôn hiện đủ robot".
- Lời đã duyệt, giọng đã sinh (content-creator báo): Danny giữ E2-07 và "78 mảnh mỗi chân. Không một con vít."

**Clip đã xuất (2026-12-23, chờ Danny duyệt hình):** `legs4/video/clips/lap-rap-khong-chu.mp4`, `lap-rap-co-chu.mp4`, `lap-rap-sfx.wav` (tiếng đã có trong hai clip, tệp wav to hơn 1,5 dB). 1080p, 30 khung/giây, 70,07 giây. Nếu Danny muốn lấp lỗ vít thì chỉ thay hình, mốc giữ nguyên.

Bốn clip còn lại, cùng thư mục, không tiếng: `mo-dau` (S01, 6 s), `ket-va-sua` (30,5 s: kẹt 0–15, sửa 15–30,5, nhìn sau lưng từ 27), `chuyen-dong` (S11, 16 s), `ket-thuc` (S12, 10 s). Nền xám sáng, khác nền xanh đen của đoạn lắp ráp: chuyển cảnh qua đen hoặc chớp sáng.

**Xem trước được (nháp):**
- Kịch bản và quy cách: `docs/vipla/armors/Tusker/legs4/video/kich-ban.md`; mốc thời gian: `video/timeline.json` (sẽ đổi).
- Tệp Blender: `legs4/blender/VPII-Tusker-legs-lap-rap.blend`. S01, S11, S12 ổn về hình ngoài.

**Khi làm:** robot luôn đủ trong khung, chữ ở cột trái 31 %; dựng hình và mã hoá bằng GPU, CPU tối đa 2 tiến trình ưu tiên thấp; khung PNG để trên ổ C (ổ D còn ~5 GB).
