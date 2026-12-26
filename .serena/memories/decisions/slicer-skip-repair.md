# Mở tệp in trong phần mềm cắt lớp: chọn Skip, không chọn Repair

**Chuyện đã xảy ra (Danny tìm ra, 26/12/2026):** phần mềm cắt lớp trên MacBook của Danny báo "Model thu-ban-chan-trai-co-gia-do is damaged. Perform automatic repair?". Danny chọn Repair, tệp `.goo` chỉ còn 8 trong 11 mảnh. Mất đúng ba vỏ ít tam giác nhất: H48, H50, H52 (6 388 đến 7 872 tam giác; mảnh còn ít nhất 20 558). Một bài thử SatelLite cũng ghi "individual parts of the model disappear after repair": https://en.techreviewer.de/elegoo-mars-5-ultra-satellite-test/

**Quy tắc:** chọn `Skip`; đếm mảnh so với sơ đồ trước khi Slice, đếm lại chân đế ở lớp đầu sau khi Slice. Áp dụng cho mọi bàn in, nặng nhất là bàn nhiều mảnh nhỏ (`ban-den-06` 67 mảnh, `ban-den-07` 55 mảnh).

**Tệp của mình có hỏng không:** không. `env/cache/whole-robot/cong-cu-dong-goi/soi_luoi.py` trên bàn chân trái: 0 cạnh hở, 0 cạnh chung trên hai mặt, 0 mặt trùng; PrusaSlicer và UVtools cắt sạch. Chỉ có tam giác rất mảnh (khoảng 1 200 cạnh dưới 1 µm), nghi đây là cái làm phần mềm báo hỏng; **chưa kiểm** trên đúng phần mềm đó. `den-1` và `ban-den-05` mỗi bàn có một cạnh chung trên hai mặt, cắt lớp vẫn sạch.

**Có thể làm sau, khi Danny muốn hết cảnh báo:** `sach_luoi.py` (cùng thư mục) bỏ phần lớn cạnh cực ngắn; cần Danny mở thử một tệp để biết có hết báo không.
