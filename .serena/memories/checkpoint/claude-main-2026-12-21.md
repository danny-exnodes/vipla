# Checkpoint: claude-main — 2026-12-21

## What was done
- Danny chốt lộ khung ≤ 2 %; duyệt: dời servo/sửa khung vai–cổ chân theo đề xuất, làm giáp hiện tại liền lạc hơn, kiểm các gờ lồi có cần cho khung không.
- Vòng r2 (sao lưu scratchpad/backup_r2): verify 8/8, lộ 5,35 %, chính xác 84,1 %.
- Khung (build_frame/place_modules), phát hiện + sửa:
  - Gờ vai KHÔNG phải giá chữ U vai gập mà là thanh khâu cha của sh_roll chĩa lên. PARENT_BACK = {sh_roll, ankle_roll}: khâu cha bắt vào lưng hộp servo → hết lồi ở vai và cổ chân.
  - Vai gập (sh_pitch): bảng khớp axial=True (khâu con dọc trục, horn bắt thẳng). Thử remote 3 kiểu (nách, giữa ngực, sau bả vai) đều chặn bắp tay → bỏ (FORCE_REMOTE chỉ elbow; REMOTE_DIRS/SHAFT_IN để trống/không dùng).
  - Lỗi cũ: khâu giữa (hông/bụng/đầu) bị xoá gần hết cột bắt giáp do bước giữ đối xứng → carve(carv_keep=KEEP_POSTS).
  - Kết quả khung: 0 tư thế bị thu tầm (trước 19, sh_roll bị giới hạn −102°), 256 lỗ (trước 182; đầu 31, bụng 20, hông 28), khung lồi ngoài concept ~10,0 → 4,3 cm³ (còn bàn chân: thanh giá chữ U xoay ngang cổ chân).
  - joint_armor AXIAL thêm waist_yaw, neck_yaw (R 24), sh_pitch_R (R 40).
- r3 (bản hiện tại trong dự án, sao lưu scratchpad/backup_r3): verify 8/8, lộ 5,8 %, chính xác 82,4 % (bỏ 2 mảnh sau vai: khung vai không có lỗ −Y). r4 thử chia vai theo X: tệ hơn (6,14 %, 81,0 %) → đã khôi phục r3.
- make_shell --cross-jobs (khoét chéo 2 tiến trình, --mem-free 90): 2 lần trước bị Claude Code dừng vì thiếu RAM.
- Chờ Danny: giáp vai bản lề tự nâng theo sh_roll (đề xuất) hay giảm tầm giơ tay ~100°.

## Next steps
- Đọc r3 (verify, accuracy_r3, exposure_r3). Làm "liền lạc": làm mượt mép khoét/lỗ vụn (đóng hình thái vùng bị khoét), bỏ mảnh vụn.
- Báo Danny: gờ vai/cổ chân không cần → đã bỏ; gờ bàn chân còn cần (giá chữ U servo SCS0009).

## Blockers / Risks
- RAM: make_shell --jobs 3 --mem-free 80.
