# Ghép thân trên: điều dễ sai (researcher, 2026-12-24)

- **Mảnh đã chọn:** đệm vai `a-pad5`, kiếm hai phần `a-blade2`, cột sống `t-spine2`. Bật cùng lúc với `a-print`, `t-print`, `h-print` (phần sửa chỗ khó in). Tắt `a-pad3`, `a-fore-blade`, `t-back-spine` nhưng GIỮ thư mục, vì mã của mảnh mới còn đọc file trong đó.
- **Thứ tự:** bật mảnh, chép khớp `cap_lift` vào `arm/frame/kinematics.json`, chạy `build.py --install` của ba thư mục `*-print`, rồi `assemble.py`, `merge.py`, kiểm đầy đủ. Nếu hình của một mảnh đổi sau đó thì phải làm lại phần sửa của mảnh ấy.
- **Đệm vai lắp ở góc dang vai 55 độ**, không phải 50.
- **Kiểm đầu một mình báo 3 chỗ chạm** với `h_stub_chest`: đó là khối thay tạm cho ngực, phải xem lại trên robot đã ghép.
- **Bộ nhớ:** một lượt kiểm từng chiếm 58,7 GB làm máy chậm. Mọi lệnh nặng chạy qua `docs/R&D/upper-body/tools/guard.py <số GB> <lệnh>`; vượt mức thì tự dừng, mã thoát 99. Trên Windows phải đưa đường dẫn kiểu `D:/...`.
- **Đường thẳng giữa hai tư thế được phép vẫn có thể cắt qua tư thế cấm;** phần mềm điều khiển phải có bước tìm đường.
- Servo gập bụng quá tải (khoảng 2,2 so với 1,5 kg cm), Danny đã biết.
