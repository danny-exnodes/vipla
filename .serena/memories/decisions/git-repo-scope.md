# Phạm vi kho git (chốt 2026-12-21, Danny)

Kho: `github.com/danny-exnodes/vipla`, nhánh `main`, remote SSH. Kho **PUBLIC**; Danny đã xác nhận chủ ý đẩy công khai toàn bộ thiết kế và bộ nhớ `.serena`.

- **Không đưa vào git** (`.gitignore`): `*.sl1` (file lát cắt resin, sinh lại từ `.stl` cùng thư mục, ~10 GB) và phần cài đặt trong `env/` (`venv`, `uv-cache`, `tools`, `models`, `blender-site`, `mpl`, `selftest`, `cache`). Giữ `env/README.md`, `requirements*.txt`, `activate.sh`, `shims/`.
- **Git LFS** (`.gitattributes`): ngoài nhóm Unity có sẵn, thêm `stl ply npy npz pdf gif zip`. Kiểu file nhị phân mới > 1 MB phải thêm vào LFS trước khi commit (GitHub chặn file > 100 MB).
- Vì kho công khai: không ghi bí mật, dữ liệu cá nhân vào tài liệu, memory, checkpoint. `.mcp.json` chỉ dùng `${BIẾN}`.

**Why:** hạn mức LFS tài khoản miễn phí ~10 GB, ổ D: gần đầy; `.sl1` và env đều dựng lại được.

## Cách commit và push (kinh nghiệm 2026-12-21 → 23)

1. `git add -A`, rồi kiểm trước khi commit: file ngoài LFS > 1 MB, mẫu token/khoá (`git grep --cached`), email/đường dẫn cá nhân.
2. Push lớn (vài GB LFS) hay bị GitHub đóng SSH ngay sau khi tải LFS xong ("Connection to github.com closed by remote host"). **Chỉ cần `git push` lại**: LFS đã lên rồi, lần hai xong trong vài giây. Chạy nền vì quá 10 phút.
3. Kiểm xong bằng `git fetch` rồi so `git rev-parse HEAD` với `origin/main`.
4. `git-lfs` từng tạo thư mục rác `dev/null/` (hook) ngay trong dự án; đã chặn bằng `/dev/` trong `.gitignore` và `core.hooksPath=.git/hooks` cục bộ. Thấy lại thì xoá, không commit.
5. `.git` giữ bản sao mọi file LFS (8,2 GB ngày 24/12). **Đừng chạy `git lfs prune` khi còn việc chưa commit:** 3,1 GB nó đòi xoá ngày 24/12 (1.322 file) KHÔNG có trên GitHub, `--verify-remote` không báo vì chưa commit nào nhắc tới chúng. Phải thêm `--verify-unreachable --when-unverified=continue` mới thấy. Trong đó 1,6 GB trùng file đang có trong thư mục làm việc, 1,5 GB là bản cũ chỉ còn ở đó. Researcher đã giữ nguyên.
6. Ảnh trong `README.md` gốc là file LFS: hiển thị được trên GitHub, mỗi lượt xem tính băng thông LFS.
7. `user.name` chỉ đặt cục bộ trong kho (`danny-exnodes`); email commit lấy từ cấu hình global và hiện công khai.


## Bổ sung 24/12/2026: không đưa nhạc, video, bản vẽ lên GitHub
- Danny (phiên cto): "các phần như bản vẽ, nhạc, video không cần đưa lên github".
- `.gitignore` chặn `*.mp4 *.mov *.wav *.flac *.m4a *.mp3 *.ogg` và `docs/vipla/armors/**/drawings/*.pdf`. File loại này đã push trước đó vẫn được theo dõi, chưa gỡ (gỡ hay không: chờ Danny).
- "Bản vẽ" hiểu là sách bản vẽ PDF; ảnh PNG, mã vẽ, `catalog.json` và README của thư viện vẫn commit.
- STL trong `whole-robot/print` để ngoài theo builder (sinh lại được), chưa có trong `.gitignore`.
- Hạn mức LFS: API `users/<tên>/settings/billing/usage?year=&month=` (token keyring có scope `user`) cho số GB·giờ theo ngày; chia 24 ra số GB đang lưu. Không xem được mức miễn phí còn lại.
- Push kho công khai: cần Danny đồng ý ở chính phiên làm; lời chuyển qua phiên khác không đủ.
