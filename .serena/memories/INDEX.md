# Memory Index

## Services
- `mem:services/workbench` — bàn thợ `docs/R&D/workbench`: lệnh kiểm tra và trang xem 3D cho mọi cụm robot; cách dùng, giới hạn, các kiểu "đạt sai" đã gặp
- `mem:services/whole-robot-package` — mã sinh gói in, sơ đồ lắp ghép và bộ kiểm độc lập cả robot (`docs/vipla/tools/lower-body`): bản đồ mã, bài học. Checkpoint của vai này: `checkpoint/builder-*` (trước 24/12/2026 tên `checkpoint/claude-main-*`)

## Decisions
- `mem:decisions/no-glue-no-screws` — **BẮT BUỘC (Danny, 2026-12-23):** không keo, không ốc vít; mọi liên kết kiểu Gundam (chốt, lỗ, ngàm, khớp bấm)
- `mem:decisions/armor-split-halves` — **BẮT BUỘC (Danny, 2026-12-23):** vỏ ống chân chia hai nửa ốp hai bên khung; đường ghép che bằng mảng giáp đè, chỗ lộ thêm mảnh carbon; mọi cụm được tự thêm giáp phụ lớp ngoài để che mối ghép
- `mem:decisions/shoulder-weapon-not-chin` — **Danny, 2026-12-24:** ống trắng dưới cằm trong concept là vũ khí gắn trên vai, không phải cằm; tạm thời bỏ qua
- `mem:decisions/naming-convention` — format tên mẫu robot: `VPI Tusker` (VP = Vipla, số La Mã = đời khung, mật danh giáp)
- `mem:decisions/export-to-drive-vipla` — **quy tắc (Danny, 2026-12-24):** khi Danny yêu cầu xuất tài liệu lên Drive thì đặt vào thư mục `VIPLA`; sửa trong file cũ, giữ link
- `mem:decisions/docs-structure` — bộ tài liệu chuẩn ở `docs/vipla/`, theo sản phẩm; thư mục gốc chỉ để đối chiếu, không sửa
- `mem:decisions/armor-shell-approach` — giáp sinh bằng mã (vỏ tham số + kiểm tự động); AI chỉ làm ảnh concept
- `mem:decisions/modular-armor-design` — 2026-12-22: giáp mô-đun vẽ từng mảnh (lớp lót + mô-đun), concept chỉ tham chiếu, mép liền; mẫu thử chân trái
- `mem:decisions/leg-v2-and-rust-core` — 2026-12-22: gối hai trục (Danny xác nhận), khung + giáp chân đời 2, lõi Rust thay phần tính nặng
- `mem:decisions/vpii-frame-generation` — khung VPII sinh từ concept; ua_yaw bị động (22 servo); lỗ/chốt lục giác; thu tầm tư thế khi chạm
- `mem:decisions/git-repo-scope` — kho `danny-exnodes/vipla` công khai; bỏ `.sl1` và phần cài đặt `env/`; kiểu file nào qua LFS; **cách commit/push và các bẫy đã gặp**
- `mem:decisions/serena-mcp-startup` — Serena mất kết nối khi nhiều phiên mở cùng lúc (quá hạn 30 giây); cách nối lại và cách phòng

- `mem:decisions/leg-concept-match-adopted` — 2026-12-22/23: chân theo mẫu khớp concept (đã duyệt); góc tối thiểu gối 90°, mũi chân ±18°, nghiêng ±9°
- `mem:decisions/assembly-video-workflow` — **quy trình chuẩn làm video lắp ráp (Danny, 2026-12-23), đọc trước khi làm tập mới**; tài liệu: `docs/vipla/standards/assembly-video.md`
- `mem:decisions/video-director-and-delivery` — content-creator làm đạo diễn, bàn với builder trước khi ghép; cách giao tệp lớn cho Danny (giới hạn dung lượng, ngrok, kiểm tra cổng)
- `mem:decisions/postfx-sound-and-vfx` — hậu kỳ video: mô hình nhạc và tiếng động chạy tại máy, giấy phép, cách làm nhạc khớp hình, hiệu ứng GPU; thư viện mẫu ở `docs/vipla/library/README.md`
- `mem:decisions/cutscene-robot-film` — phim ngắn 2 phút "Bảo vệ thành phố" (Danny hỏi 2026-12-24): đoạn thử 6 giây có chuyển động đã gửi, được dùng vài cảnh cận, cả phim **chờ Danny duyệt**
- `mem:decisions/video-and-machine-rules` — video luôn hiện đủ robot, chữ ở cột riêng; builder và content-creator dùng GPU, nhường CPU cho researcher
- `mem:decisions/leg-video-blueprint` — đoạn lắp ráp kiểu blueprint đã duyệt; khung đứng yên, giáp ráp vào khung
- `mem:decisions/official-logo` — **BẮT BUỘC (Danny, 2026-12-24):** logo chữ V hai mảnh khớp là logo chính thức cho mọi thứ từ nay; tệp và sổ hướng dẫn dùng logo (2D, 3D, một màu, có màu, mockup) ở `docs/vipla/brand/README.md`; bản màu (nửa phải vàng) và phông Be Vietnam Pro đã duyệt 24/12
- `mem:decisions/workbench-public-page` — **Danny, 2026-12-24:** trang xem robot phải chạy tốt trên điện thoại và đẹp để cho nhà đầu tư xem; hai chế độ, link công khai chỉ xem, bẫy ngrok
- `mem:decisions/fidelity-gate-90` — mốc giống concept ≥ 90 % **đã bỏ cho bản nháp** (Danny, 2026-12-24); vẫn đo để biết
- `mem:decisions/battery-in-stand` — **Danny, 2026-12-24:** tạm thời đặt pin trong đế trưng bày; hình đế bản 2 (chạc ba) đã duyệt 24/12; số đo tầm với của robot
- `mem:backlog/researcher-sg90-model-fixes` — các chỗ phải sửa trong mẫu khi đổi sang SG90, chờ servo mẫu
- `mem:decisions/cheap-servos` — **BẮT BUỘC (Danny, 2026-12-24):** sẽ sản xuất hàng loạt, giá thành phải chạm đáy; SG90 cho cả 22 khớp, thử loại rẻ trước (Danny đã cho mua gói 6 con để thử, tự đặt hàng); ổ servo trong khung sẽ đổi
- `mem:decisions/print-materials-suppliers` — máy in, resin, nơi mua; Danny đã trả lời: có phòng hút khí, nguồn 12 V kín, không in ở tiệm ngoài
- `mem:decisions/upper-body-join-knowledge` — ghép đệm vai, cột sống, kiếm: thứ tự, bẫy dễ sai, giới hạn bộ nhớ khi chạy kiểm
- `mem:decisions/frame-ownership` — Claude chịu trách nhiệm cả khung xương
- `mem:decisions/resin-production` — giáp in resin MSLA; quy trình và máy giả định

## Active Comms
- `mem:comms/active/researcher-to-cto-commit` — **Danny bảo commit (24/12, 18:20):** hiện trạng, kiểu file chưa qua LFS, thứ phải lọc; Danny chưa nói tới push
- `mem:comms/active/researcher-cleanup-2026-12-24` — **dọn ổ C và D: đã xong 24/12 (C trống 57 GB, D trống 28 GB); bài học và thứ không được dọn**
- `mem:comms/active/content-creator-to-researcher-cleanup` — thứ bỏ được (~14 GB trên ổ C) và không được xoá của content-creator; researcher đã dọn 24/12 lúc 17:49, phần "KHÔNG được xoá" còn hiệu lực
- `mem:comms/active/workbench-to-researcher-cleanup` — thứ bỏ được và không được xoá của bàn thợ, chờ Danny duyệt
- `mem:comms/active/builder-to-researcher-leg-snap` — đổi chân sang chốt và ngàm: 52 khối phải sửa, yêu cầu bàn giao
- `mem:comms/active/builder-to-researcher-shin-halves` — sửa ống chân thành hai nửa, mảng giáp đè, mảnh carbon che đường ghép
- `mem:comms/active/builder-to-content-creator-leg-video` — video lắp ráp chân: XONG, Danny đã đăng (2026-12-24); từ tập sau dùng logo mới
- `mem:comms/active/researcher-to-builder-whole-robot` — **cả robot (24/12):** builder đã xong gói in và sơ đồ lắp có màu (`docs/vipla/armors/Tusker/whole-robot/README.md`); 51 loại mảnh chờ servo SG90; quy tắc `avoid` 24 hộp còn hai khe hở C và D (cuối thư, 17:05), researcher vá trước khi robot chạy
- `mem:comms/active/builder-to-researcher-cleanup` — thứ bỏ được (khoảng 19 GB) và không được xoá của builder, chờ Danny duyệt
- `mem:comms/active/researcher-to-builder-material-table` — bảng vật tư: builder đã xong giá rẻ nhất và danh sách công cụ hậu kỳ (24/12); còn 4 việc researcher xem

## Backlog
- `mem:backlog/upper-body-crunch-servo-and-steps` — servo gập bụng quá tải (2,27 / 1,5 kg·cm) và ba bước lắp đi xuyên mảnh, tìm ra bằng kiểm tra đủ của bàn thợ
