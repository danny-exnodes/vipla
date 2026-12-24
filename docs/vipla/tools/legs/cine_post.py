"""Hậu kỳ đoạn bom tấn: loé sáng, vệt sáng ngang, tối góc, chữ ở cột trái (không đè lên hình), ghép tiếng, mã hoá bằng GPU.

    "$VIPLA_PY" docs/vipla/tools/legs/cine_post.py <thư mục đoạn dẫn vào> <thư mục bullet time> <thư mục khung chính> <tiếng.wav> <ra.mp4> [--khong-chu]
    "$VIPLA_PY" docs/vipla/tools/legs/cine_post.py --clip <thư mục khung> <số khung đầu> <ra.mp4>      cảnh lẻ, chỉ chỉnh màu

Đoạn dẫn vào dài E["lead"] khung nằm trước khung 1; bullet time thay 118 khung đầu của khung chính. Bản --khong-chu để content-creator tự đặt chữ."""
import pathlib
import subprocess
import sys

import cine_events

E = cine_events.load()
fps, N = E["fps"], E["frames"]
TITLE = [("EXPLODED VIEW", "BOTH LEGS"), ("SHIN / ANKLE / FOOT", "LEFT LEG"), ("THIGH", "LEFT LEG"), ("KNEE LOCK / ARMOR", "LEFT LEG"), ("RIGHT LEG", "FULL ASSEMBLY")]


# màu phim, dùng chung cho mọi cảnh của tập
LOOK = ("[z]format=gbrp,split=3[a][b][c];"
        "[b]scale=960:540,colorlevels=rimin=0.62:gimin=0.62:bimin=0.62,gblur=sigma=16,scale=1920:1080[bloom];"                      # loé quanh vùng sáng
        "[c]scale=480:270,colorlevels=rimin=0.80:gimin=0.80:bimin=0.80,gblur=sigma=46:sigmaV=0.8,colorchannelmixer=rr=0.5:gg=0.8:bb=1.3,scale=1920:1080[streak];"   # vệt ngang kiểu ống kính điện ảnh
        "[a][bloom]blend=all_mode=screen:all_opacity=0.55[x];[x][streak]blend=all_mode=screen:all_opacity=0.60[y];"
        "[y]curves=all='0/0 0.10/0.10 0.35/0.42 0.7/0.80 1/1',vignette=angle=0.42,format=yuv444p,noise=alls=3:allf=t,")


def clip(src, start, out):
    """Một cảnh lẻ: chỉ chỉnh màu phim, không chữ, không tiếng."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-threads", "4", "-framerate", str(fps), "-start_number", start, "-i", str(pathlib.Path(src) / "f%05d.png"), "-filter_complex", "[0:v]null[z];" + LOOK + "format=yuv420p[v]", "-map", "[v]",
                    "-c:v", "h264_nvenc", "-preset", "p7", "-cq", "19", "-b:v", "0", "-movflags", "+faststart", out], check=True)
    print("xong", out)


def ts(f):
    s = max(0, (f - 1 + E["lead"]) / fps)
    return f"{int(s // 3600)}:{int(s // 60) % 60:02d}:{s % 60:05.2f}"


def main(lead, bul, src, wav, out, clean=False):
    A = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1920", "PlayResY: 1080", "", "[V4+ Styles]",
         "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding"]
    st = lambda n, size, col, sp, b=0: A.append(f"Style: {n},Bahnschrift,{size},{col},&H00FFFFFF,&H00000000,&H00000000,{b},0,0,0,100,100,{sp},0,1,0,0,7,0,0,0,1")
    st("to", 46, "&H00ECF0F0", 3, -1)                                  # trắng 240,240,236; vàng 201,162,74 như tập 1 (ASS ghi BGR)
    st("vang", 24, "&H004AA2C9", 6)
    st("so", 92, "&H00ECF0F0", 2, -1)
    st("nho", 24, "&H00908882", 3)
    A += ["", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    say = lambda a, b, s, x, y, t, fx="": A.append(f"Dialogue: 0,{ts(a)},{ts(b)},{s},,0,0,0,,{{\\pos({x},{y}){fx}}}{t}")
    for c, (big, small) in zip(E["canh"], TITLE):
        a, b = c["start"] + 3, c["end"] + 1
        if c is E["canh"][0]:                                          # chữ tắt khi thời gian chậm lại: nhường màn hình cho bảng điện tử
            b = E["bullet"]["dong_bang"] + 6
        say(a, b, "vang", 90, 150, small, "\\fad(200,120)")
        words = big.split(" / ")
        for i, w in enumerate(words):
            say(a + 3 * i, b, "to", 90, 186 + 54 * i, w, "\\fad(200,120)")
        say(a, b, "vang", 90, 200 + 54 * len(words), "{\\p1}m 0 0 l 300 0 300 3 0 3{\\p0}", "\\fscx0\\t(0,500,\\fscx100)")
    ev = sorted(E["su_kien"], key=lambda e: e["dong"])
    n = 0
    for i, e in enumerate(ev):                                         # bộ đếm và tên mảnh vừa đóng; hai khung xương trái có sẵn từ đầu cảnh
        n += e["so_manh"] + (i == 0) + (e["ten"] == "knee_servo" and e["chan"] == "L")
        end = min(ev[i + 1]["dong"] if i + 1 < len(ev) else N + 1, next(c["end"] for c in E["canh"] if c["start"] <= e["dong"] <= c["end"]) + 1)
        if end <= e["dong"]:
            continue
        pop = "\\fscx112\\fscy112\\t(0,120,\\fscx100\\fscy100)" if end - e["dong"] > 3 else ""
        say(e["dong"], end, "so", 90, 820, f"{n:03d}", pop)
        say(e["dong"], end, "nho", 262, 876, f"/ {E['so_manh']} PARTS")
        say(e["dong"], end, "vang", 90, 930, e["ten"].replace("_", " ").upper())
    assert n == E["so_manh"], (n, E["so_manh"])
    ass = pathlib.Path(src) / "chu.ass"
    ass.write_text("\n".join(A) + "\n", encoding="utf-8-sig")
    vf = "[0:v][1:v][2:v]concat=n=3:v=1[z];" + LOOK + ("" if clean else "ass=chu.ass,") + "format=yuv420p[v]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-threads", "4", "-framerate", str(fps), "-i", str(pathlib.Path(lead).resolve() / "f%05d.png"), "-framerate", str(fps), "-i", str(pathlib.Path(bul).resolve() / "f%05d.png"), "-framerate", str(fps), "-start_number", str(E["bullet"]["thay"] + 1), "-i", "f%05d.png", "-i", str(pathlib.Path(wav).resolve()), "-filter_complex", vf, "-map", "[v]", "-map", "3:a", "-af", "volume=-1.5dB",
                    "-c:v", "h264_nvenc", "-preset", "p7", "-cq", "19", "-b:v", "0", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", str(pathlib.Path(out).resolve())], cwd=src, check=True)
    print("xong", out)


if __name__ == "__main__":
    if sys.argv[1] == "--clip":
        clip(*sys.argv[2:5])
    else:
        main(*sys.argv[1:6], clean="--khong-chu" in sys.argv)
