# Checkpoint: claude-main — 2026-12-20 (cuối phiên)

## What was done
- Danny đồng ý chạy tiếp + báo móc vòng ở cằm không có trong concept → skeleton.py `remove_chin_hook` (mở hình thái Ø12 trong hộp trước cổ, bỏ 3 cm³), dựng lại toàn chuỗi.
- build_frame: đầu mút kéo vào trong concept, thanh đi vòng tránh vùng ngoài concept, cắt thanh/cột lộ ra (CLIP 1,8), giá chữ U phạt phần lộ ra (rest-collision weight 1e5, outside weight 3), thanh ra của hộp servo rút ngắn khi lộ. EXIT_ROTATE tắt (làm hỏng vai).
- make_shell: style `allow_glue` giữ mảnh chưa có chốt, đánh dấu "CẦN KEO"; verify tiêu chí 3 tách danh sách cần keo.
- Vòng 6: 42 mảnh (9 cần keo), độ chính xác 86,0 % (chỉ có chốt 79,7 %), trần 93,5 %. Khung 269,6 cm³, 267 lỗ, 0 va chạm 290 tư thế, sh_roll_R −113°.
- Render 8 góc, 10 tư thế, GIF demo/dance (yaw 210), bản vẽ PDF 16 tờ, bàn in giáp 7 (868 ml) + khung 3 (526 ml). CHƯA IN. Báo cáo cập nhật.

## Next steps
- Giáp liên động ở gối/vai (lớn nhất), cột bắt giáp theo mảnh (bỏ keo bụng/vai/bắp tay), hạ giá chữ U vai, hộp servo cổ chân, tạc chi tiết cơ khí.

## Blockers / Risks
- Mỗi vòng make_shell ~70 phút. Kích thước servo giả định. Danny cần duyệt: 22 servo, keo tạm.
