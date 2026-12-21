# R&D: khung xương, giáp và khớp của mô hình robot lắp ráp

Thư mục nghiên cứu của phiên `researcher` (bắt đầu 2026-12-21). Chỉ chứa tài liệu nghiên cứu và ý kiến tư vấn; không có mã, không thay thế bộ tài liệu chuẩn ở `docs/vipla/`.

## Đọc theo thứ tự nào

| File | Nội dung | Mức tin cậy |
|---|---|---|
| [`03-council-review.md`](03-council-review.md) | **Đọc trước.** Kết luận hội đồng về đề xuất ba lớp (khung, giáp trượt, giáp chi tiết) và hướng cải tiến VPII; ba câu hỏi cho Danny | Ý kiến tư vấn, chưa duyệt, chưa thử |
| [`01-frame-armor-joint-research.md`](01-frame-armor-joint-research.md) | Tổng hợp đợt 1: kiến trúc khung theo hãng (Bandai, Kotobukiya, Kaiyodo, hãng Trung Quốc), cơ cấu giáp liên động theo vùng cơ thể, kiểu khớp, số liệu lắp ghép cho in 3D, bảng bằng sáng chế | Viết khi chưa xem hình; có phần đính chính ở đầu file. Mục §8 đã được thay bằng kết luận hội đồng |
| [`figures/patents/FIGURE-NOTES.md`](figures/patents/FIGURE-NOTES.md) | Phân tích **hình vẽ thật** của 10 bằng sáng chế: vị trí trục, rãnh, chuỗi chuyển động, cách làm lại với khớp một trục | Tỉ lệ đo trên hình bằng sáng chế chỉ là ước lượng |
| [`figures/layers/LAYER-NOTES.md`](figures/layers/LAYER-NOTES.md) | Kiểm chứng đề xuất ba lớp bằng ảnh kit thật (Motor Nuclear, Moshow, IN ERA+, Bandai) | Ảnh Motor Nuclear phần lớn là khung video 480×270 |
| [`figures/runners/RUNNER-NOTES.md`](figures/runners/RUNNER-NOTES.md) | Runner và cách chia chi tiết: cổng phun, tách màu, khuôn trượt, runner in resin; đối chiếu với `runner-plan.md` của dự án | Không nguồn nào công bố kích thước cổng, thành, chốt của Bandai |

## Cấu trúc

```
docs/R&D/
├── README.md
├── 01-frame-armor-joint-research.md   tổng hợp đợt 1
├── 03-council-review.md               kết luận hội đồng
├── sources/                           4 báo cáo tra cứu gốc (tiếng Anh, nguyên văn)
│   ├── 01-patents-bandai-joints-linked-armor.md
│   ├── 02-japanese-kits-mechanism-teardown.md
│   ├── 03-chinese-makers-frames-joints.md
│   └── 04-3d-print-design-rules-linkages.md
├── council/                           báo cáo nguyên văn của 4 ghế hội đồng
│   ├── seat-1-mechanism.md
│   ├── seat-2-manufacturing.md
│   ├── seat-3-product-design.md
│   └── seat-4-red-team.md
└── figures/
    ├── patents/    138 hình bằng sáng chế, 14 thư mục; INDEX.md, FIGURE-NOTES.md
    ├── layers/     44 ảnh kit thật theo hãng; SOURCES.md, LAYER-NOTES.md
    └── runners/    30 ảnh runner, khuôn, sơ đồ; SOURCES.md, RUNNER-NOTES.md
```

Không có file `02-`: phần "đợt 2" là ba file NOTES trong `figures/`.

## Quy ước

- **Hình bằng sáng chế** (`figures/patents/`) là tài liệu công bố chính thức.
- **Ảnh trong `figures/layers/` và `figures/runners/` là ảnh của bên thứ ba** (bài đánh giá, sách hướng dẫn, báo chí), **chỉ dùng tham khảo nội bộ, không phát hành lại**. Mỗi ảnh có nguồn trong `SOURCES.md` cùng thư mục.
- Các file trong `sources/` và `council/` được trích bằng mã từ bản ghi phiên, không gõ lại.
- Tình trạng pháp lý của bằng sáng chế là ước tính của Google Patents, không phải kết luận pháp lý; chưa tra ở Việt Nam.
- Chỗ chưa biết ghi `?`. Chỗ là suy luận được ghi rõ là suy luận.

## Chưa làm được

- Chưa có ảnh nào chứng minh lớp giáp trượt trên kit Motor Nuclear; cần ảnh hoặc video từ kit thật.
- Chưa tìm được trang sách hướng dẫn đầy đủ hay sơ đồ runner của Motor Nuclear; không có ảnh CangDao, IN ERA+ Fenrir, MGEX.
- Ba bằng sáng chế chưa có hình hoặc chưa phân tích: JP6285394B2 (không tải được), JP7642914B1, JP2021062214A, JP3136840U (đã lưu, chưa xem).
- Không ghế hội đồng nào chạy mã, đo hay in.
