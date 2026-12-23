# R&D: khung xương, giáp và khớp của mô hình robot lắp ráp

Thư mục nghiên cứu của phiên `researcher` (bắt đầu 2026-12-21). Chỉ chứa tài liệu nghiên cứu và ý kiến tư vấn; mã chỉ để tính và vẽ trong `figures/`, không thay thế bộ tài liệu chuẩn ở `docs/vipla/`.

## Đọc theo thứ tự nào

| File | Nội dung | Mức tin cậy |
|---|---|---|
| [`09-leg-straight-concept-match.md`](09-leg-straight-concept-match.md) | Chân đứng thẳng khớp concept: giải pháp, điểm chấm, giới hạn; mô hình và ảnh ở `leg-straight/` | Mô hình 3D đã chấm; chưa in |
| [`10-leg-motion-limits.md`](10-leg-motion-limits.md) | Góc mở tối đa của khung **cũ** (22/12), chỗ cản, lực servo | Khung đã thay ở báo cáo 11 |
| [`11-leg-frame-redesign.md`](11-leg-frame-redesign.md) | Khung gối và cụm đẩy cổ chân sửa lại, góc trước và sau; mã và ảnh ở `leg-straight/` | Đã mô phỏng và kiểm độc lập; chưa in |
| [`12-leg-complete-motion.md`](12-leg-complete-motion.md) | **Mới nhất.** Chân đủ giáp gập gối 90°, cổ chân 18° và 9°; chỗ khoét, thời gian từng bước; mã và ảnh ở `leg-sliding/` | Đã mô phỏng và kiểm độc lập; chưa in |
| [`08-leg-concept-match.md`](08-leg-concept-match.md) | **Số liệu sai tỉ lệ, đã thay bằng 09.** So giáp chân trái đời 3 với concept: bảng đo, bảng SHIN/THIGH đề xuất, đĩa khớp, câu hỏi cho Danny | Đo trên ảnh + tính; chưa dựng thử |
| [`07-rg-frame-hip-and-other-joints.md`](07-rg-frame-hip-and-other-joints.md) | Hông, eo, vai, khuỷu, cổ chân của khung RG cùng mẫu kit của Danny; vị trí trục hông VPII; đính chính vị trí servo gối | Ảnh, sách hướng dẫn + tính toán |
| [`06-inner-frame-mechanics-and-servo-layout.md`](06-inner-frame-mechanics-and-servo-layout.md) | Nguyên lý khung xương các hãng; số đo cơ cấu trượt trong đùi từ video kit của Danny (Bandai RG Strike Freedom); phương án gối hai trục và bố trí 22 servo khi gắn giá đỡ | Số đo + tính toán; phương án chưa thử |
| [`05-builder-h1-h3-findings-review.md`](05-builder-h1-h3-findings-review.md) | Đọc kết quả H1–H3, H6 của builder: lộ khung 8,95 % khi đứng, phần lớn là chỗ hở tĩnh; tịnh tiến hợp ở hông và vai (≤ 6 mm), không hợp ở gối và khuỷu (trên 40 mm) | Số của builder + nhận xét của researcher |
| [`04-owner-decisions-and-revised-direction.md`](04-owner-decisions-and-revised-direction.md) | **Đọc trước.** Quyết định của Danny sau hội đồng (lớp trượt tịnh tiến ở gối, hông, bắp tay, bắp đùi; mục tiêu che phủ toàn bộ khung; cho in mẫu kỹ thuật) và hướng kỹ thuật đã chỉnh; danh sách việc chờ phép chuyển cho builder | Quyết định của Danny + đề xuất chưa thử |
| [`03-council-review.md`](03-council-review.md) | Kết luận hội đồng về đề xuất ba lớp (khung, giáp trượt, giáp chi tiết) và hướng cải tiến VPII; ba câu hỏi cho Danny | Ý kiến tư vấn, chưa duyệt, chưa thử |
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
├── 04-owner-decisions-and-revised-direction.md   quyết định của Danny + hướng đã chỉnh
├── 05-builder-h1-h3-findings-review.md          đọc kết quả H1–H3, H6 của builder
├── 06-inner-frame-mechanics-and-servo-layout.md   khung các hãng, gối hai trục, bố trí servo
├── 07-rg-frame-hip-and-other-joints.md            hông và các khớp khác của khung RG
├── 08-leg-concept-match.md                        giáp chân trái so với concept
├── 09-leg-straight-concept-match.md               chân đứng thẳng khớp concept
├── 10-leg-motion-limits.md                       góc mở tối đa của chân
├── 11-leg-frame-redesign.md                      khung gối, cụm đẩy cổ chân mới
├── 12-leg-complete-motion.md                     chân đủ giáp cử động được
├── leg-sliding/                                  chân đủ giáp cử động, danh sách chỗ khoét, hai hướng đã thử
├── leg-straight/                                 camera, bản đồ mảnh, mô hình chân thử, ảnh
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
    ├── frames-bandai/, frames-other/   khung xương; FRAME-NOTES.md, SOURCES.md
    ├── servo-drive/        số liệu servo, cách dẫn động; DRIVE-NOTES.md
    ├── owner-kit/          ảnh, video kit của Danny và phép đo gối
    ├── vpii-frame-study/   mã tính và hình vẽ phương án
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
