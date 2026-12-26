"""Chữ của sách lắp từng bước (make_manual.py). Sách kể bằng hình và mũi tên như sách của Bandai và LEGO; chữ chỉ dành cho chỗ làm sai là hỏng mảnh hoặc phải tháo ra (Danny, 25/12/2026).
{tên_khối} được thay bằng mã phải/trái; không gõ mã bằng tay. Nguồn: lời của bước trong build-order.json và texts.py, upper.py. Khoá là số bước, đếm từ 1.
Lời cảnh báo "doa lỗ" và "kẹt thì giũa" do make_manual.py tự thêm từ buy-list.csv và build-order.json."""

DISC = "Đĩa không vào hết: vòng khoá chưa đóng."
WARN = {
    11: "Cắt tai trên của {ankle_servo_lower}, giữ nguyên tai dưới.",
    12: "Cắt cả hai tai của {ankle_servo_upper}.",
    45: "Dừng khi hai bi còn cách chén 3,9 mm.",
    46: "Gạt hai thanh ra 2,25 mm. Dừng khi cụm còn cách chỗ cuối 4 mm.",
    52: "Mũi chân để ngang hoặc hướng lên.",
    69: "Giữ đầu trên của {slide_wire} lệch sang bên 1,7 mm.",
    127: "Kéo lưỡi lò xo của {buttock_rim} ra sau, vào tới nơi mới thả.",
    138: DISC, 152: DISC, 193: DISC, 204: DISC, 214: DISC, 250: DISC, 258: DISC, 277: DISC,
    190: "Chốt nhỏ: ấn thẳng, đừng bẻ ngang.",
    208: "Cắt cả hai tai của {a_wrist_servo}.",
    242: "Giữ {a_cap_roller} bằng đầu {a_cap_groove_pin} luồn qua cửa sổ.",
    244: "Để ló 0,95 mm cho kìm kẹp.",
    245: "Để ló 0,95 mm cho kìm kẹp.",
    287: "Chỉ lắp khi robot rời giá đỡ.",
    247: "Đẩy tới khi đầu chốt thấp hơn đáy rãnh 0,15 mm.",
}
HAND = {5: 6, 7: 8, 12: 23, 25: 27, 26: 28, 38: 92, 64: 67, 65: 67, 66: 67, "83a": 83, 126: 131, 136: 137, 150: 151, 167: 171, 168: 171, 169: 171, 170: 171, 191: 192, 202: 203, 212: 213, 242: 247, 248: 249, 256: 257, 275: 276}      # mảnh chưa bấm, còn tuột: giữ tay tới bước này
ZERO = {139, 143, 148, 166, 198, 205, 208, 251}                        # đưa servo về góc 0 trước khi lồng
PRESS = {"105a", 114, 115, 116, "117a", 118}                          # ép chặt theo lời của bước, build-order.json không ghi cờ press_fit
SAME = {48: 47, 50: 49}                                               # hai lần kiểm của cùng một động tác: vẽ chung một hình, ghi cả hai số
