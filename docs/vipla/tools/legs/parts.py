"""Tên, mã số và nhóm của mọi khối chân đời 4 (một chân); dùng chung cho bản in, bản vẽ, Blender và video.
Mã: chữ nhóm + số; chân phải số lẻ, chân trái số chẵn kế tiếp (part-numbering.md). A khung resin · G giáp trắng · H giáp đen và chi tiết sơn ·
S servo · V vít · CK trục, thanh, chi tiết cơ khí mua hoặc gia công."""
import ctypes
import json
import os
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[4]
LEG = ROOT / "docs/vipla/armors/Tusker/vpii-modular/leg4_L"
OUT = ROOT / "docs/vipla/armors/Tusker/legs4"
MAN = {p["name"]: p for p in json.loads((LEG / "stl/manifest.json").read_text(encoding="utf-8"))["parts"]}
HOLD = {**dict.fromkeys(("thigh_bone", "thigh_inner_black", "hip_disc", "hip_well", "hip_strut"), "chờ thiết kế hông"),
        **dict.fromkeys(("arch_side_in", "arch_side_out", "thigh_gap", "thigh_shell_outer", "thigh_shell_inner", "thigh_carbon_front", "thigh_carbon_rear", "foot_riser"), "chờ đổi keo sang chốt")}      # chưa in
GLUE = ("arch_side_in", "arch_side_out", "thigh_gap", "wire_stop", "ball_stud_up", "ball_stud_lo")      # thiết kế hiện ghi dán keo, trái quyết định "không keo"

VN = dict(
    thigh_bone="Xương đùi", knee_block="Khối gối hai trục", carrier_out="Vành giữ đĩa gối ngoài", carrier_in="Vành giữ đĩa gối trong", shin_bone="Xương ống chân", servo_clamp_top="Kẹp servo trên", servo_clamp_mid="Kẹp servo giữa",
    ankle_cross="Chữ thập cổ chân", foot_riser="Trụ bàn chân", foot_base="Khung bàn chân",
    thigh_shell_outer="Vỏ đùi ngoài", thigh_shell_inner="Vỏ đùi trong", thigh_gold="Tấm vàng đùi", thigh_carbon_rear="Mảng carbon sau đùi", thigh_carbon_front="Mảng carbon trước đùi", thigh_inner_black="Lớp lót đen đùi",
    thigh_gap="Nẹp khe carbon", hip_well="Hốc đĩa hông", hip_disc="Đĩa hông", thigh_slot="Khe lưới đùi", hip_strut="Thanh chống hông", arch_side_in="Vòm sau gối, nửa trong", arch_side_out="Vòm sau gối, nửa ngoài", front_plate="Tấm trượt trước đùi",
    knee_cap="Chụp gối", knee_skirt="Viền đen quanh gối", knee_disc_out="Đĩa gối ngoài", knee_disc_in="Đĩa gối trong", knee_hub_out="Moay-ơ gối ngoài", knee_hub_in="Moay-ơ gối trong", knee_drum_out="Ống tròn sau gối, ngoài", knee_drum_in="Ống tròn sau gối, trong",
    knee_barrel="Trống sau gối", knee_link_bar="Thanh ngang sau gối", knee_barrel_gap="Đế trống sau gối", knee_post_frame="Khung cột sau gối", knee_post_insert="Lõi cột sau gối", cup_liner_out="Lót miệng ống chân, ngoài", cup_liner_inn="Lót miệng ống chân, trong",
    shin_shell="Vỏ ống chân", calf_strip="Dải carbon bắp chân", ankle_core="Vòng đen cổ chân", ankle_column="Trụ che cổ chân", ankle_disc_out="Đĩa cổ chân ngoài", ankle_disc_in="Đĩa cổ chân trong",
    toe_cap="Mũi giày", instep_plate="Mu bàn chân", heel_shell="Gót", heel_tab="Nẹp gót", foot_disc_out="Đĩa nhỏ bàn chân, ngoài", foot_disc_in="Đĩa nhỏ bàn chân, trong", foot_strap="Dải đen bàn chân", foot_core="Lõi bàn chân", sole_welt="Viền đế", sole_outsole="Đế",
    knee_servo="Servo gối STS3032", ankle_servo_upper="Servo cổ chân trên SCS0009", ankle_servo_lower="Servo cổ chân dưới SCS0009", knee_horn="Tay quay servo gối", ankle_horn_upper="Tay quay cổ chân trên", ankle_horn_lower="Tay quay cổ chân dưới",
    knee_link="Thanh kéo gối", ankle_rod_upper="Thanh đẩy cổ chân trên", ankle_rod_lower="Thanh đẩy cổ chân dưới", knee_pin_upper="Trục gối trên", knee_pin_lower="Trục gối dưới", link_dowel="Chốt thanh kéo", link_sleeve="Ống lót thanh kéo",
    ankle_pin_pitch="Trục gập cổ chân", ankle_pin_roll="Trục nghiêng cổ chân", ankle_hub_out="Moay-ơ cổ chân ngoài", ankle_hub_in="Moay-ơ cổ chân trong", ball_stud_up="Bi thanh trên", ball_stud_lo="Bi thanh dưới",
    slide_rod_1="Ray trượt 1", slide_rod_2="Ray trượt 2", slide_wire="Dây kéo tấm trượt", wire_stop="Vòng chặn dây")


def group(n):
    p = MAN[n]
    if n.startswith(("screw", "set_screw")):
        return "V"
    if "_servo" in n:
        return "S"
    if n.startswith("set_plug"):
        return "B"                                                                  # bột trám, không phải chi tiết in
    if p["kind"] == "shell" and n not in ("slide_rod_1", "slide_rod_2", "slide_wire", "wire_stop"):
        return "G" if p["colour"] in ("white", "gold") else "H"
    return "A" if "resin" in p["what"] else "CK"


def codes():
    """{khối: {"R": mã, "L": mã}}"""
    o, k = {}, {}
    for n in MAN:
        g = group(n)
        i = k.get(g, 0)
        k[g] = i + 1
        o[n] = {"R": f"{g}{2 * i + 1}", "L": f"{g}{2 * i + 2}"}
    return o


PRINT = [n for n in MAN if group(n) in "AGH"]
PAINT = {"white": "Nhựa trắng: lót, sơn trắng, phủ bóng 2 thành phần", "gold": "Nhựa trắng: sơn vàng mờ ánh kim", "carbon": "Nhựa đen: đen bóng, decal carbon, phủ bán bóng", "black": "Nhựa đen: để trần hoặc phủ mờ",
         "mesh": "Nhựa đen: sơn hạt đen mịn (giả lưới)", "gunmetal": "Nhựa đen: đen bóng rồi sơn kim loại tối", "light": "Nhựa đen: sơn kim loại sáng"}
RESIN = lambda n: "trắng" if MAN[n]["colour"] in ("white", "gold") else "đen"


def banned():
    """Khối trái quy tắc "không keo, không ốc vít" (mem:decisions/no-glue-no-screws): phải rỗng mới được làm bản in và video lắp ráp."""
    pat = re.compile(r"screw|glue|tapp|thread|filler|\bnuts?\b|\bM\d(\.\d)?\b", re.I)
    return [n for n, p in MAN.items() if pat.search(n + " " + p["what"])]


def low():
    """Ưu tiên thấp, 2 luồng: nhường CPU cho researcher."""
    for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[k] = "2"
    k32 = ctypes.windll.kernel32
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    k32.SetPriorityClass(ctypes.c_void_p(k32.GetCurrentProcess()), 0x4000)


if __name__ == "__main__":
    from collections import Counter
    print(Counter(map(group, MAN)), len(PRINT), "khối in mỗi chân; thiếu tên:", [n for n in MAN if n not in VN and group(n) not in "VB"])
