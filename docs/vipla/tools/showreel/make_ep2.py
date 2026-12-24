#!/usr/bin/env python3
"""Ghép tập 2 (chân VPII Tusker) từ clip của builder, lời đọc đã sinh và khung cuối tập 1.

  python make_ep2.py --repo <en-gunpla> --work <thư mục tạm> --out <thư mục xuất>

Chỉ ghép: hình 3D do builder dựng (legs4/video/clips), ở đây thêm thanh trên, chữ cột trái, chuyển cảnh và trộn
tiếng. Mã hoá hình bằng GPU (h264_nvenc); CPU chỉ vẽ vài ảnh chữ. Kịch bản: legs4/video/kich-ban.md.
Chữ chỉ đặt ở cột trái (31 % bề ngang) hoặc hàng trên cùng, không đè lên robot.
"""
import argparse, json, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_showreel import text, bar, WHITE, GOLD, RED, GREY   # cùng phông và màu với tập 1

W, H, FPS = 1920, 1080, 30
X = 96                                    # lề trái của cột chữ
# Lời đọc → tên điểm máy quay trong assembly-events.json (builder giữ nguyên các tên này)
CAM_VO = [("E2-08d", "Bản vẽ"), ("E2-09", "Khung ống chân"), ("E2-09b", "Vỏ ống chân"), ("E2-10a", "Gối"), ("E2-10b", "Cổ chân"), ("E2-10c", "Bàn chân"),
          ("E2-11", "Servo gối"), ("E2-11b", "Ghép gối"), ("E2-12", "Giáp đùi ngoài"), ("E2-13", "Chân phải")]
CH = ["PREVIOUSLY", "THE LEGS", "THE PROBLEM", "THE FIX", "ASSEMBLY", "IN MOTION", "WHAT'S NEXT"]
SIM = "3D SIMULATION  ·  NOT PRINTED YET"

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode: sys.exit("ffmpeg lỗi:\n" + " ".join(cmd)[:600] + "\n" + r.stderr[-1500:])

def clip_dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True)
    return round(float(r.stdout.strip()), 3)

def png(path, fn):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fn(ImageDraw.Draw(im, "RGBA")); im.save(path); return path

def hud(d, n, sim=True, center=None):
    text(d, 60, 20, "VIPLA", 22, WHITE, track=6); text(d, 170, 20, "VPII TUSKER", 22, GOLD, track=6)
    text(d, W - 60, 20, f"EP 02   ·   {n:02d} / {len(CH):02d}   {CH[n - 1]}", 22, GREY, anchor="r", track=5)
    if center: text(d, W / 2, 20, center, 22, GOLD, anchor="m", track=8)
    elif sim: text(d, W / 2, 21, SIM, 19, GREY, anchor="m", bold=False, track=4)

def shade(d, h=78, a0=180):
    """Dải tối mờ dần ở hàng trên: ở các cú cận của đoạn lắp ráp, nét bản vẽ chạy sau thanh trên làm khó đọc dòng 'mô phỏng'."""
    al = (a0 * (1 - np.arange(h) / h) ** 1.5).astype("uint8")
    arr = np.zeros((h, W, 4), "uint8"); arr[..., :3] = (6, 8, 12); arr[..., 3] = al[:, None]
    d._image.paste(Image.fromarray(arr, "RGBA"), (0, 0))

def cap(d, y, s, col=GOLD): text(d, X, y, s, 21, col, track=7)
def title(d, y, s, size=58, col=WHITE): text(d, X, y, s, size, col, track=3)
def rule(d, y, w=300): bar(d, X, y, X + w, y + 3, GOLD)
def small(d, y, s, col=GREY): text(d, X, y, s, 22, col, bold=False, track=3)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--repo", required=True); ap.add_argument("--work", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--name", default="vipla_ep2_legs_draft4", help="tên tệp xuất, không đuôi")
    ap.add_argument("--no-screw-line", action="store_true", help="dùng bản E2-08n (\"78 mảnh mỗi chân.\"), bỏ câu \"Không một con vít\"")
    a = ap.parse_args()
    R = a.repo.rstrip("/\\"); Wk = a.work; os.makedirs(Wk, exist_ok=True); os.makedirs(a.out, exist_ok=True)
    V = R + "/docs/vipla/armors/Tusker/legs4/video"; C = V + "/clips"
    EP1 = R + "/docs/vipla/showreel/out/vipla_vpii_tusker_showreel_vo.mp4"
    LOGO = R + "/docs/vipla/brand/logo/v2/vipla-logo-sting_v1_still.png"   # logo chính thức từ 2026-12-24; bản draft4 dùng logo cũ
    vo = {}
    for f in os.listdir(V + "/vo"):
        if f.endswith(".wav"):
            with wave.open(V + "/vo/" + f) as w: vo[f[:-4]] = w.getnframes() / w.getframerate()

    # ---- cảnh: (tên, nguồn hình, độ dài, bộ lọc nền, [(ảnh chữ, vào, ra)], kiểu vào, kiểu ra)
    P = lambda n, fn: png(f"{Wk}/ov_{n}.png", fn)
    scenes = []
    # 1. Nhắc lại tập 1: lấy đúng đoạn cuối tập 1 (thanh đo 86 %), che thanh trên/dưới cũ
    scenes.append(dict(name="s00", inp=["-ss", "89.16", "-t", "6.56", "-i", EP1], dur=6.56,
        base="eq=saturation=0.7,drawbox=0:0:1920:62:black:fill,drawbox=0:1014:1920:66:black:fill",
        ov=[(P("s00_hud", lambda d: hud(d, 1, center="PREVIOUSLY  ·  EPISODE 01")), 0, None)], fin="black", fout="white"))
    # 2. Mở: đôi chân
    def o_md(d): cap(d, 330, "EPISODE 02"); title(d, 366, "THE LEGS", 84); rule(d, 470); small(d, 496, "FROM THE GROUND UP")
    scenes.append(dict(name="mo", inp=["-i", C + "/mo-dau.mp4"], dur=7.2, base="tpad=stop_mode=clone:stop_duration=1.2",
        ov=[(P("mo_hud", lambda d: hud(d, 2)), 0, None), (P("mo_t", o_md), 0.6, None)], fin="white", fout=None))
    # 3–4. Kẹt và sửa
    # Mốc chữ theo builder (2026-12-23): gối đỏ 4,9–6,2 · cổ chân đỏ 6,9 · sau gối 18,6 · mu bàn chân 20,7 · tấm trượt 22,5–24,8 · góc sau 27,0
    def o_p1(d): cap(d, 330, "THE PROBLEM"); rule(d, 366, 220)
    def o_p2(d): title(d, 400, "19°", 190, RED); title(d, 610, "KNEE JAMS", 50)
    def o_p3(d): small(d, 690, "ANKLE: ALMOST NO TRAVEL", WHITE)
    def o_f1(d): cap(d, 330, "THE FIX"); rule(d, 366, 220)
    def item(y, k, s): return lambda d: (text(d, X, y, k, 30, GOLD, track=4), text(d, X + 120, y, s, 30, WHITE, track=3))
    def o_f5(d): title(d, 640, "19°  →  90°", 76, GOLD); small(d, 740, "KNEE BEND, FULL ARMOUR ON")
    def o_t(d): cap(d, 330, "THE TRADE-OFF"); rule(d, 366, 220); title(d, 400, "A WIDER GAP", 46); title(d, 458, "BEHIND THE KNEE", 46)
    scenes.append(dict(name="ket", inp=["-i", C + "/ket-va-sua.mp4"], dur=30.5, base="null",
        ov=[(P("k_hud3", lambda d: hud(d, 3)), 0, 15.0), (P("k_hud4", lambda d: hud(d, 4)), 15.0, None),
            (P("k_p1", o_p1), 0.5, 14.7), (P("k_p2", o_p2), 5.8, 14.7), (P("k_p3", o_p3), 6.9, 14.7),
            (P("k_f1", o_f1), 15.3, 27.0), (P("k_f2", item(410, "TRIM", "BEHIND THE KNEE")), 18.6, 27.0),
            (P("k_f3", item(466, "TRIM", "INSTEP PLATE")), 20.7, 27.0), (P("k_f4", item(522, "SLIDE", "FRONT KNEE PLATE")), 23.0, 27.0),
            (P("k_f5", o_f5), 25.4, 27.0), (P("k_t", o_t), 27.4, None)], fin="white", fout=None))
    # 5. Lắp ráp (clip có chữ và tiếng của builder)
    LD = clip_dur(C + "/lap-rap-co-chu.mp4")               # độ dài đoạn lắp ráp có thể đổi khi builder dựng lại
    ev = json.load(open(V + "/assembly-events.json", encoding="utf-8"))
    if abs(ev["giay"] - LD) > 0.2:                          # mốc và clip phải cùng một lần dựng của builder
        sys.exit(f"assembly-events.json ghi {ev['giay']} giây nhưng lap-rap-co-chu.mp4 dài {LD} giây: mốc và clip không cùng bản, hỏi builder")
    scenes.append(dict(name="lap", inp=["-i", C + "/lap-rap-co-chu.mp4"], dur=LD, base="null",
        ov=[(P("l_hud", lambda d: (shade(d), hud(d, 5))), 0, None)], fin="white", fout=None))
    # 6. Chuyển động
    def o_c0(d): cap(d, 330, "IN MOTION"); rule(d, 366, 220)
    def deg(y, k, v): return lambda d: (text(d, X, y + 14, k, 30, WHITE, track=4), text(d, X + 480, y, v, 58, GOLD, anchor="r", track=2))
    scenes.append(dict(name="cd", inp=["-i", C + "/chuyen-dong.mp4"], dur=16.0, base="null",
        ov=[(P("c_hud", lambda d: hud(d, 6)), 0, None), (P("c_0", o_c0), 0.5, None), (P("c_1", deg(400, "KNEE", "90°")), 5.2, None),
            (P("c_2", deg(480, "ANKLE", "±18°")), 9.0, None), (P("c_3", deg(560, "ROLL", "±9°")), 12.2, None)], fin="white", fout=None))
    # 7. Kết
    def o_e1(d): cap(d, 330, "VPII TUSKER"); title(d, 366, "THE LEGS", 64); rule(d, 452)
    def o_e2(d): cap(d, 520, "NEXT EPISODE"); title(d, 556, "THE HIPS", 64)
    scenes.append(dict(name="kt", inp=["-i", C + "/ket-thuc.mp4"], dur=10.0, base="null",
        ov=[(P("e_hud", lambda d: hud(d, 7)), 0, None), (P("e_1", o_e1), 0.6, None), (P("e_2", o_e2), 6.6, None)], fin="white", fout="black"))
    # 8. Logo
    scenes.append(dict(name="logo", inp=["-loop", "1", "-framerate", "30", "-t", "3.3", "-i", LOGO], dur=3.3,
        base="setsar=1", ov=[], fin="white", fout="black"))

    total = sum(s["dur"] for s in scenes)
    gold = f"{Wk}/gold.png"; Image.new("RGBA", (W, 4), GOLD + (255,)).save(gold)
    t0 = 0.0; parts = []; starts = {}
    for s in scenes:
        starts[s["name"]] = t0; D = s["dur"]
        cmd = ["ffmpeg", "-y", "-v", "error"] + s["inp"]
        for pth, _, _ in s["ov"]: cmd += ["-loop", "1", "-framerate", "30", "-t", f"{D}", "-i", pth]
        cmd += ["-loop", "1", "-framerate", "30", "-t", f"{D}", "-i", gold]
        fc = f"[0:v]{s['base']},fps=30,format=yuv420p,trim=duration={D},setpts=PTS-STARTPTS[b0];"
        for k, (_, tin, tout) in enumerate(s["ov"], 1):
            f = f"[{k}:v]format=rgba,fade=t=in:st={tin}:d=0.3:alpha=1"
            if tout is not None: f += f",fade=t=out:st={tout - 0.3}:d=0.3:alpha=1"
            fc += f + f"[o{k}];[b{k - 1}][o{k}]overlay=eof_action=pass[b{k}];"
        n = len(s["ov"])
        last = f"[b{n}]"
        if s["name"] != "logo":                                    # thanh tiến độ vàng ở đáy
            fc += f"{last}[{n + 1}:v]overlay=x='-1920+1920*({t0}+t)/{total}':y=1076:eof_action=pass[pg];"; last = "[pg]"
        tail = []
        if s["fin"]: tail.append(f"fade=t=in:st=0:d={0.2 if s['fin'] == 'white' else 0.4}:color={s['fin']}")
        if s["fout"]: tail.append(f"fade=t=out:st={D - (0.2 if s['fout'] == 'white' else 0.4)}:d={0.2 if s['fout'] == 'white' else 0.4}:color={s['fout']}")
        fc += last + (",".join(tail) if tail else "null") + "[v]"
        out = f"{Wk}/seg_{s['name']}.mp4"
        run(cmd + ["-filter_complex", fc, "-map", "[v]", "-an", "-r", "30", "-c:v", "h264_nvenc", "-preset", "p6", "-tune", "hq",
                   "-rc", "vbr", "-cq", "19", "-b:v", "0", "-g", "60", "-pix_fmt", "yuv420p", out])
        parts.append(out); t0 += D; print("xong cảnh", s["name"], f"{D:.2f}s", flush=True)
    lst = f"{Wk}/list.txt"; open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    silent = f"{Wk}/video.mp4"; run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent])

    # ---- tiếng: lời đặt theo mốc; tiếng động của clip lắp ráp tự hạ khi có lời
    L = starts["lap"]
    # Lời trong đoạn lắp ráp bám mốc của builder (assembly-events.json), không gõ giây bằng tay:
    # câu bắt đầu khi máy quay vừa rời sang cụm mới (di + 0,2), tức là trước cú đóng đầu tiên của cụm.
    cam = {m["ten"]: m for m in ev["may_quay"]}
    sv = ev["servo"]
    E08 = "E2-08n" if a.no_screw_line else "E2-08"      # Danny (2026-12-23) giữ câu "Không một con vít"; bản thay thế để sẵn
    asm = [(E08, ev["no_tung"] + 0.47), ("E2-08b", sv[0]["toi"] + 0.4), ("E2-08c1", sv[1]["toi"] + 0.4), ("E2-08c2", sv[2]["toi"] + 0.4)]
    for k, ten in CAM_VO:
        if k not in vo: sys.exit(f"thiếu tệp tiếng vo/{k}.wav")
        if ten not in cam: sys.exit(f"assembly-events.json không còn điểm máy quay tên '{ten}' (cần cho lời {k}): hỏi builder")
        asm.append((k, cam[ten]["di"] + 0.2))
    asm.sort(key=lambda x: x[1])
    # Câu E2-08 đọc số mảnh mỗi chân: phải khớp số builder ghi (so_manh = cả hai chân), kẻo đọc số của mẫu cũ
    said = next(x["text"] for x in json.load(open(V + "/vo-lines.json", encoding="utf-8"))["lines"] if x["id"] == E08)
    if "so_manh" not in ev: print("  !! assembly-events.json chưa có so_manh: CHƯA kiểm được số mảnh trong câu E2-08", flush=True)
    elif str(ev["so_manh"] // 2) not in said: sys.exit(f"câu E2-08 đọc '{said}' nhưng mẫu có {ev['so_manh'] // 2} mảnh mỗi chân: sửa lời và sinh lại giọng")
    for k, t in asm:
        hit = [c for c in ev["cu_lon"] if t - 0.1 < c < t + vo[k] + 0.1]
        nxt = min((x["giay"] for x in ev["dong"] if x["giay"] > t), default=None)
        print(f"  {k:<8} {t:6.2f}–{t + vo[k]:6.2f}  cú đóng kế {nxt}" + (f"  !! trùng cú lớn {hit}" if hit else ""), flush=True)
    cues = [("E2-01", 0.35), ("E2-02", starts["mo"] + 0.3),
            ("E2-03", starts["ket"] + 0.5), ("E2-04", starts["ket"] + 10.2), ("E2-05", starts["ket"] + 15.4), ("E2-06", starts["ket"] + 27.4),
            ("E2-07", L + 0.3)] + [(k, L + t) for k, t in asm] + [
            ("E2-17a", starts["cd"] + 0.4), ("E2-17b", starts["cd"] + 5.3), ("E2-17c", starts["cd"] + 9.0), ("E2-17d", starts["cd"] + 12.2),
            ("E2-18", starts["kt"] + 0.7)]
    for i in range(len(cues) - 1):
        k, t = cues[i]
        if t + vo[k] > cues[i + 1][1] - 0.05: sys.exit(f"lời {k} đè lên {cues[i + 1][0]}")
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", C + "/lap-rap-co-chu.mp4"]
    for k, _ in cues: cmd += ["-i", f"{V}/vo/{k}.wav"]
    fc = "".join(f"[{i + 1}:a]aresample=48000,adelay={int(t * 1000)}:all=1[v{i}];" for i, (_, t) in enumerate(cues))
    fc += "".join(f"[v{i}]" for i in range(len(cues))) + f"amix=inputs={len(cues)}:normalize=0,volume=7dB,alimiter=limit=0.8:level=0,apad=whole_dur={total:.3f},asplit=2[vo][sc];"
    fc += f"[0:a]aresample=48000,afade=t=in:st=0:d=0.4,afade=t=out:st={LD - 0.67:.2f}:d=0.6,volume=1.7dB,adelay={int(L * 1000)}:all=1,apad=whole_dur={total:.3f}[fx];"
    fc += "[fx][sc]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=350[duck];[duck][vo]amix=inputs=2:normalize=0,alimiter=limit=0.59:level=0[m]"
    mix = f"{Wk}/mix.wav"; run(cmd + ["-filter_complex", fc, "-map", "[m]", "-ac", "2", "-t", f"{total:.3f}", mix])
    final = a.out + f"/{a.name}.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-i", silent, "-i", mix, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final])
    json.dump({"fps": FPS, "total_s": round(total, 3), "scenes": [{"name": s["name"], "start_s": round(starts[s["name"]], 3), "dur_s": s["dur"]} for s in scenes],
               "vo": [{"id": k, "start_s": round(t, 3), "dur_s": round(vo[k], 3)} for k, t in cues]}, open(a.out + "/ep2-timeline.json", "w", encoding="utf-8"), indent=1)
    print("xong:", final, f"{total:.2f}s")

if __name__ == "__main__":
    main()
