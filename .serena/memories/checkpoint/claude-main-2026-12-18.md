# Checkpoint: claude-main — 2026-12-18

## What was done
- Tên VPI / Tusker; bộ tài liệu `docs/vipla/`; CR-001 (lắp không vít), concept Tusker chốt (`concept/vipla_space_s7002_v07_e8001.png`).
- Môi trường `env/` (venv, uv cache, mpl, blender-site/trimesh cho Blender, scikit-image, fast-simplification). Công cụ ComfyUI từ `claude-film-lab`.
- Phiên handoff (Danny giao toàn quyền): hội đồng 3+1 chọn vỏ tham số (`mem:decisions/armor-shell-approach`). Viết `tools/armor-shell/` (keepout, make_shell, verify_shell, render_assembly), `tools/armor-interface/hardpoint_audit.py`; sửa `runner.py` (tách runner, ≥2 cuống cho mảnh dài), `armor_assembly.py` (VIPLA_BLENDER_SITE).
- Kết quả `armors/Tusker/shell/`: 22 mảnh, 75 chốt, 13 runner, 3 PDF, 10/10 tiêu chí đạt, lặp lại 24/24 byte. Báo cáo `REPORT.md`. CR-002 (26 lỗ bị quét, lỗ khuất dưới bao: mũ, lưng, vai).

## Current state
- Kỹ thuật đạt; thẩm mỹ xa concept; vai/bụng/hông bên không có giáp.
- `C:\renders` (rỗng, do Blender ghi nhầm lần trước) vẫn còn: Danny tự xoá.
- ComfyUI có thể vẫn chạy nền cổng 8188.

## Next steps
- Danny quyết: hướng dựng dáng (chỉnh style vs người dựng Blender), cách hoàn thiện mặt bóng; gửi CR-001/002; in mẫu thử dung sai chốt.

## Blockers / Risks
- Chân 43/45 g (sát ngân sách). Dung sai chốt chưa in thử. `crunch` sf 0,93. Chưa tra cứu nhãn hiệu.
