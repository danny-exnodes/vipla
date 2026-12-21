# Cổng chất lượng: ≥ 90 % giống concept trước khi in (Danny, 2026-12-19)

Danny: "chưa bắt đầu in khi bản vẽ chưa đạt mức hoàn hảo, ít nhất 90 % so với concept". Cho phép mở rộng nghiên cứu phương pháp của các hãng mô hình; muốn phương pháp mới để lập hãng mô hình mới.

- Thước đo: `tools/armor-shell/visual_accuracy_bl.py` (Blender BVH, 8 hướng, lệch ≤ 2 mm, so với `sculpt/fit2/concept_on_frame.stl`). Phụ: `coverage.py`.
- Hiện tại 47,3 %. Trần giáp cứng với khung VPI: 81 % (134 tư thế) / 83,3 % (đứng yên). Nguyên nhân: khung lộ ra ngoài concept (vai, bắp tay, bàn tay, bàn chân 54–68 % mặt khung). Chuyển động chỉ tốn ~2 %.
- Hướng chính: "concept trước, khung sau" — CR-004 (khung sinh trong vùng được phép = concept co 3,5 mm). Ước 93–96 %.
- Báo cáo: `docs/vipla/research/2026-12-19-fidelity-90.md`; phương pháp các hãng: `standards/armor-design-methods.md`.
