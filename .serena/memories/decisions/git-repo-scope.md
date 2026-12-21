# Phạm vi kho git (chốt 2026-12-21, Danny)

Kho: `github.com/danny-exnodes/vipla`, nhánh `main`, remote SSH. Kho **PUBLIC**; Danny đã xác nhận chủ ý đẩy công khai toàn bộ thiết kế và bộ nhớ `.serena`.

- **Không đưa vào git** (`.gitignore`): `*.sl1` (file lát cắt resin, sinh lại từ `.stl` cùng thư mục, ~10 GB) và phần cài đặt trong `env/` (`venv`, `uv-cache`, `tools`, `models`, `blender-site`, `mpl`, `selftest`). Giữ `env/README.md`, `requirements*.txt`, `activate.sh`, `shims/`.
- **Git LFS** (`.gitattributes`): ngoài nhóm Unity có sẵn, thêm `stl ply npy npz pdf gif`. Kiểu file nhị phân mới > 1 MB phải thêm vào LFS trước khi commit (GitHub chặn file > 100 MB).
- Vì kho công khai: không ghi bí mật, dữ liệu cá nhân vào tài liệu, memory, checkpoint. `.mcp.json` chỉ dùng `${BIẾN}`.

**Why:** hạn mức LFS tài khoản miễn phí ~10 GB, ổ D: gần đầy; `.sl1` và env đều dựng lại được.
