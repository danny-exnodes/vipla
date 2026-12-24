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
