# Xuất tài liệu lên Google Drive (Danny, 2026-12-24)

Áp dụng cho mọi phiên. Khi Danny yêu cầu xuất hoặc gửi tài liệu lên Drive (bảng tính, văn bản, bản trình bày, PDF), đặt vào **thư mục `VIPLA` trong Drive của Danny**.

1. **Chỉ xuất khi Danny yêu cầu.** Không tự đưa file lên.
2. Tìm thư mục theo tên `VIPLA` bằng công cụ Google Drive, lấy đúng thư mục nằm ở gốc Drive của Danny. Không tạo thư mục mới trùng tên.
3. Bảng số liệu làm Google Sheets, văn bản làm Google Docs, để Danny sửa được. Tổng và tỉ lệ viết bằng công thức, không gõ số đã tính.
4. Đặt tên rõ: `VPII Tusker - <nội dung>`. Không ghi "bản mới", "final".
5. Cập nhật thì **sửa ngay trong file cũ** để giữ nguyên link và những gì Danny đã điền (đơn giá, trạng thái mua). Đọc lại file trước khi sửa. Không tạo file thứ hai, không xoá file.
6. Thư mục đang mở cho **bất kỳ ai có link đều xem được**, file mới đặt vào cũng vậy. Không đưa mật khẩu, khoá truy cập, dữ liệu cá nhân lên. Không tự đổi quyền chia sẻ.
7. Kho GitHub là công khai: không ghi link Drive vào file trong kho hoặc vào Serena.
8. Xong thì gửi Danny link.

File đang có: `VPII Tusker - Bảng vật tư` (mua sắm, công cụ hậu kỳ, cắt chốt, danh sách mảnh, nhà cung cấp). Từ chiều 24/12/2026 **bảng trên Drive là nguồn chính về giá và số lượng mua**; chép về `docs/R&D/print-study/` bằng `scripts/dong_bo_tu_drive.py <bản xuất .xlsx>`. `scripts/bang_vat_tu.py` là bản đầu, không tải đè lên. Danny muốn: ngoài máy in, mọi vật tư chọn giá rẻ nhất mà vẫn dùng được.

Hai cuốn PDF cả robot (Danny duyệt đưa lên 24/12/2026, đưa lên 18:00): `VPII Tusker - Sơ đồ lắp ghép có màu.pdf` (43 tờ) và `VPII Tusker - Bản vẽ từng mảnh.pdf` (64 tờ), nằm ngay trong `VIPLA`. Là bản nén ảnh lại, đủ tờ, chữ và nét giữ nguyên; bản gốc nét hơn ở `docs/vipla/armors/Tusker/whole-robot/drawings/`. Khi đổi mẫu sang SG90 thì hai cuốn này cũ: hỏi Danny trước khi đưa bản mới, vì link sẽ khác. **25/12/2026 (Danny yêu cầu):** đã đưa lên hai bản theo đầu mới, tên có ngày: `VPII Tusker - Sơ đồ lắp ghép có màu (25-12-2026).pdf` và `VPII Tusker - Bản vẽ từng mảnh (25-12-2026).pdf`; hai tệp ngày 24/12 còn đó, Danny tự xoá. Bản A3 trên Drive còn hai chỗ sai ở công đoạn 82 (con lăn vẽ sai đầu rãnh, câu tả chiều ép hai chốt tai dễ hiểu ngược), bản trong máy đã sửa. **11:31 ngày 25/12 Danny tự đưa lên thư mục con `documents` trong `VIPLA`:** sách lắp từng bước và sơ đồ A3 đã sửa (tệp STL để in thì chưa lên). Trong gốc `VIPLA` còn ba bản cũ hoặc lỗi, Danny tự xoá. Lý do trước đó phải đưa tay: bản nhẹ 19 MB, quá giới hạn công cụ. **Danny, 25/12/2026: tệp nặng quá thì Danny tự đưa lên bằng tay, không tách nhỏ.** Phiên làm chỉ cần để sẵn tệp đúng tên vào một thư mục rồi báo đường dẫn.

**14:39 ngày 25/12/2026 Danny tự đưa lên `VIPLA/documents`:** `VPII Tusker - Bộ file in 3D cho Saturn 4 Ultra 16K (25-12-2026).zip` (934 MB, đã có giá đỡ), `VPII Tusker - Hướng dẫn in 3D (25-12-2026).pdf`, `VPII Tusker - Sơ đồ lắp ghép có màu (25-12-2026).pdf` (tờ 3 đổi theo máy 16K, thay bản 11:31). Bản trong `env/cache/whole-robot/dua-len-drive/` đã xoá theo lời Danny; bản gốc hai cuốn PDF vẫn ở `whole-robot/drawings/`, zip thì đóng lại bằng `env/cache/whole-robot/cong-cu-dong-goi/`.

**Giới hạn cỡ tệp:** công cụ nối Drive từ chối tệp trên khoảng 7 MB (tệp 7,19 MB qua được, 16 MB bị từ chối). PDF do `make_drawings.py` sinh thì nén bằng `docs/vipla/tools/lower-body/pdf_light.py`. Tham số `base64Content` nhận tham chiếu tệp dạng `sha256:<mã băm>:<đường dẫn tuyệt đối>`, không phải gõ nội dung. Tệp lớn hơn thì Danny tự kéo vào Drive.

Nhạc phim đã chốt (Danny duyệt và yêu cầu đưa lên tối 24/12/2026): `VIPLA - Nhạc phim Người gác thành phố.mp3` (bản 4, 320 kbps, 5,1 MB), nằm ngay trong `VIPLA`. Bản WAV 24 bit nặng 36,6 MB, quá giới hạn của công cụ, chỉ có ở `docs/vipla/library/music/ost/`.

Thư mục con `logo` (24/12/2026, Danny yêu cầu): 20 tệp logo 2D chép từ `docs/vipla/brand/logo/v2/files/`, sổ `VIPLA - Hướng dẫn dùng logo.pdf`, và ba thư mục con `3d`, `mockup`, `font Be Vietnam Pro` chép từ `docs/vipla/brand/guideline/`. Công cụ Drive không ghi đè nội dung tệp PDF, ảnh được: khi có bản mới phải hỏi Danny (tệp mới sẽ có link mới). Đoạn diễn hoạt logo và video tập 2 do Danny tự đưa lên, nằm ngay trong `VIPLA`.

**Why:** Danny yêu cầu ngày 24/12/2026: đặt bảng vật tư vào thư mục VIPLA và "ghi lại rule cho những phiên sau này export tài liệu khi anh yêu cầu lên đó".
