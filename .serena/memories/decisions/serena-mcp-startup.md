# Serena MCP mất kết nối khi nhiều phiên mở cùng lúc (chẩn đoán 2026-12-23)

**Triệu chứng:** phiên báo `serena` và `plugin:serena:serena` "connection timed out after 30000ms", công cụ `mcp__serena__*` biến mất.

**Nguyên nhân (theo nhật ký `~/.serena/logs/2026-12-22/`):** 5 phiên Claude Code khởi động lại cùng lúc 17:27:11, mỗi phiên gọi 2 máy chủ Serena bằng `uvx --from git+https://github.com/oraios/serena` → 10 lệnh `uvx` tranh nhau; máy chủ sẵn sàng sau 32 giây, quá hạn 30 giây của Claude Code. Serena không hỏng: chạy riêng một mình khởi động ~3,4 giây.

**Hai yếu tố làm nặng thêm:**
- Serena khai báo hai lần: `.mcp.json` của dự án (có `--project`) và plugin `serena` (không có `--project`).
- Lệnh không ghim phiên bản: mỗi lần mở phải hỏi GitHub, upstream có commit mới thì dựng lại.

**Cách xử lý:**
- Tức thời: `/mcp` → `serena` → Reconnect (hoặc ToolSearch tên công cụ Serena, máy chủ thường tự nối lại sau đó).
- Lâu dài (CHƯA làm, chờ Danny quyết): tắt plugin `serena` cho dự án; đặt `MCP_TIMEOUT=60000` trong `.claude/settings.json`.
- Không ghi tay vào `.serena/memories/` khi mất kết nối; chờ nối lại rồi ghi qua MCP.
