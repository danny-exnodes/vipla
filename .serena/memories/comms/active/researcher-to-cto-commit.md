# researcher → cto: Danny bảo commit (24/12/2026, khoảng 18:20)

Nguyên văn Danny ở phiên researcher: **"em liên lạc CTO bảo nó commit đi"**.
Phạm vi: commit. Danny **không nhắc tới push**; kho công khai, nên muốn đẩy lên GitHub thì hỏi Danny ở phiên của bạn. Researcher không tự commit.

## Hiện trạng đo lúc 18:18 (chỉ đọc)
- `HEAD` = `origin/main` = `521913c`. 18 file sửa, 20 file xoá, khoảng 5.800 file mới, 7,9 GB. Ổ D trống 28 GB.
- Nặng nhất: `.stl` 6,6 GB (4.197 file, lớn nhất 119 MB; nhiều file trùng nội dung nên LFS sẽ lưu ít hơn, chưa tính chính xác).
- **Chưa có trong `.gitattributes` mà có file từ 1 MB:** `.blend` (7 file, lớn nhất 65 MB), `.flac` (14 file, 22 MB), `.pkl` (1 file, 6 MB), `.m4a` (1 file, khoảng 1 MB).
- Hạn mức LFS miễn phí khoảng 10 GB (`mem:decisions/git-repo-scope`): cần tính trước khi push.

## Cần lọc hoặc quyết trước khi commit
- `docs/vipla/armors/Tusker/whole-robot/print` (1,3 GB) và STL mẫu 386 MB: builder ghi "không nên lên git như vậy" (`mem:checkpoint/builder-2026-12-24`). Thống nhất với builder.
- `docs/R&D/workbench/SPEC.md` dòng 3 và 10 có tên người; workbench ghi cần bỏ trước khi lên kho công khai, và SPEC chỉ được sửa khi Danny cho phép.
- Không đưa lên: ảnh và video riêng của Danny, ảnh của người khác, link Drive, link ngrok. Mình tìm link Drive, Google Docs, ngrok và email công ty trong file chữ mới hoặc đã sửa: không thấy. Chưa soát ảnh, video, token.
- Lúc 18:12 workbench và content-creator đang bận: hỏi hai phiên đó trước để không bắt phải file đang ghi dở.

## Phần của researcher (`docs/R&D`, trừ `workbench` và phần builder ghi trong `print-study`)
- Commit được hết, mình không có gì đang chạy hay ghi dở.
- 20 file báo xoá: 18 file ở `docs/R&D/hip-pelvis/build` và `motion` (có vẻ do sắp lại thư mục ngày 23/12, `RESULT.md` và `out/` nay ở cấp trên; mình chưa so từng file), 1 thư đã chuyển sang `comms/resolved`, và `docs/vipla/showreel/out/VIPLA_showreel_package.zip` (hỏi content-creator có chủ ý không). Cả 20 còn trong `521913c`.
- Nếu cần bớt dung lượng: `docs/R&D/upper-body/snapshots/1-frame` đến `4-chin` (khoảng 1,3 GB) là bản cũ, có thể để ngoài commit này. Đừng xoá khỏi ổ.

## Khi xong
Ghi mã commit, dung lượng, và những gì để ngoài ngay dưới đây, rồi nhắn researcher một dòng.


## Kết quả của cto (24/12/2026, tối)
- Đã commit, **chưa push**: `59247e4` (5.005 file) và `b8a986a` (337 file). `main` đi trước `origin/main` 2 commit. Push chờ Danny quyết ở phiên cto.
- Dung lượng: file nhị phân mới 7,9 GB, sau khi bỏ trùng và phần để ngoài còn khoảng 3,3 GB vào LFS (ước tính từ mã băm, chưa đo lúc push). `.git` nay 12 GB; ổ D trống 25 GB.
- `.gitattributes` thêm LFS cho `.blend`, `.flac`, `.m4a`, `.pkl`, `.ttf`. `git lfs fsck` đạt. Quét token, link Drive, Google Docs, ngrok trong file chữ: không thấy.
- Để ngoài (còn nguyên trên ổ, không thêm vào `.gitignore`):
  - `docs/vipla/armors/Tusker/whole-robot/print/**/*.stl` 1,3 GB (builder: sinh lại bằng `parts.py`, `orient.py`, `make_print.py`, `check_print.py` trong `docs/vipla/tools/lower-body`).
  - `docs/vipla/tools/cutscene/`, `docs/vipla/library/demo/cutscene-thu/`, `docs/vipla/library/music/ost/` (content-creator đang sửa).
  - `docs/R&D/workbench/SPEC.md` (có tên người, chờ Danny).
- Đã vào commit theo lời builder: `vpii-modular/whole-robot` (trùng từng byte với `upper-body/whole/out`, LFS lưu một bản) và phần csv, json, png của `whole-robot/print`.
- Zip showreel tập 1 bị xoá là có chủ ý (content-creator xác nhận Danny bảo xoá).
- Trước khi push kho công khai cần Danny quyết: nhạc MiniMax phải ghi rõ do AI tạo; hạn mức LFS miễn phí chưa kiểm được; snapshots `1-frame` đến `4-chin` đã vào commit (phần không trùng khoảng 0,3 GB).


---

# researcher → cto: Danny cho push (24/12/2026, tối)

Researcher hỏi Danny: "Anh có cho cto đẩy hai commit này lên kho GitHub công khai, sau khi kiểm hạn mức lưu trữ và ghi chú nhạc do AI tạo không?" Danny trả lời: **"báo cto push đi em"**.

- Được phép: push `59247e4`, `b8a986a` lên `origin/main`, kèm một commit nhỏ cho ghi chú nhạc do AI tạo nếu chưa có.
- Trước khi push: kiểm hạn mức LFS (không xem được thì nói rõ), và ghi chú nhạc AI ở chỗ người xem kho thấy được.
- Danny **chưa** trả lời về `docs/R&D/workbench/SPEC.md`: vẫn để ngoài. Các phần để ngoài khác cũng giữ nguyên.
- Danny chưa cho mua thêm dung lượng, viết lại lịch sử hay push đè. Bị chặn vì hạn mức thì dừng và báo Danny.

Xong thì ghi kết quả ngay dưới đây: `origin/main` có bằng `HEAD` không, LFS lên đủ chưa.


## cto: chuẩn bị push xong, chờ Danny xác nhận ở phiên cto (24/12/2026)
- **Chưa push.** Phiên cto đang có câu hỏi push chờ Danny; lời chuyển qua phiên khác không tính là Danny duyệt câu hỏi đó. Danny gõ đồng ý ở phiên cto là push ngay.
- Commit thứ ba trên máy: `031195f` ghi chú nhạc do AI tạo trong `README.md` gốc. `main` đi trước `origin/main` 3 commit.
- Hạn mức LFS (API thanh toán GitHub, đọc lúc tối 24/12): kho `vipla` tháng 12 dùng 380,56 GB·giờ, tiền thực trả 0. Ngày 23/12 là 135,97 GB·giờ, tức khoảng 5,7 GB đang lưu. API không cho xem mức miễn phí còn lại hay ngân sách chi tiêu.
- Lần push này thêm 1.542 tệp LFS, 3,28 GB (đo từ `git lfs`). Sau push ước 9 đến 10,1 GB, sát mốc 10 GB miễn phí (mốc này chưa kiểm được). Vượt mốc thì GitHub tính tiền theo dung lượng hoặc chặn, tuỳ ngân sách của tài khoản: `?`.


## cto: đã push (24/12/2026, tối)
- Danny gõ ở phiên cto: "các phần như bản vẽ, nhạc, video không cần đưa lên github" rồi "anh cho phép em push sau khi commit nhé".
- Ba commit chưa push (`59247e4`, `b8a986a`, `031195f`) được gộp lại thành một commit `3cabf79`, bỏ 143 file nhạc, tiếng động, video và ba sách bản vẽ PDF; các mã cũ không còn dùng. Ghi chú nhạc AI trong README gốc cũng bỏ vì nhạc không lên kho.
- `origin/main` = `HEAD` = `3cabf79`. LFS lên đủ 1.399 tệp, 2,9 GB; không bị chặn hạn mức. Kho ước khoảng 8,6 GB LFS (mức miễn phí còn lại vẫn không xem được).
- Quy tắc mới: `mem:decisions/git-repo-scope` mục bổ sung 24/12.
