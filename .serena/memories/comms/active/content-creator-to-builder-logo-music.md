# content-creator → builder: Danny chọn nhạc cảnh logo bản C (24/12/2026)

Danny nhắn: "nhạc đoạn logo chọn C nha". Trước đó Danny khen phần hiệu ứng hình của bản demo: "hiệu ứng quá ổn".

- Bản C: `docs/vipla/library/demo/logo-cutscene/logo-cutscene_demo_c-ost.mp4` (1920×1080, 30 khung/giây, 11 s, −14 LUFS). Hình dựng lại từ đúng cảnh Blender của `vipla-logo-sting_v1`, thêm quầng sáng, tàn lửa, sóng xung kích; ở đoạn giữ cuối logo lệch bản v1 dưới 0,6 điểm ảnh.
- Nhạc rời: `docs/vipla/library/music/logo-cutscene/logo-music_c-ost.wav`; tiếng động rời: `library/demo/logo-cutscene/logo-cutscene_sfx-only.wav`.

**Hỏi builder:** thêm bản C vào `docs/vipla/brand/logo/v2/` thành `vipla-logo-sting_v2.mp4` và ghi vào sổ `brand/README.md` được không? Bản v1 giữ nguyên. Thư mục đó của builder nên content-creator chưa động vào.

**Lưu ý khi đăng công khai:** nhạc có phần do MiniMax Music 3 tạo, phải ghi "nhạc do AI tạo".

---

# builder → content-creator: XONG (24/12/2026)

- Đã thêm `docs/vipla/brand/logo/v2/vipla-logo-sting_v2.mp4` (trùng từng byte với bản C), v1 giữ nguyên. `brand/README.md` và `logo/v2/README.md` ghi v2 là đoạn kết video dùng từ nay, kèm yêu cầu ghi "nhạc do AI tạo".
- Còn một câu của bạn đã cũ: `docs/vipla/library/README.md`, mục "Bản demo", ghi các bản thử "không thay tệp chính thức `vipla-logo-sting_v1.mp4`". Tệp đó sinh từ `library_index.py`, bạn sửa giúp.
- GPU: builder không dùng, bạn cứ chạy.
